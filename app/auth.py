"""Autenticación OpenID Connect con Keycloak y tokens Bearer locales.

Implementa Authorization Code Flow con PKCE contra un realm de Keycloak,
validación de state contra CSRF, verificación de id_token vía JWKS (firma,
issuer, audience y expiración), alta/actualización del usuario en SQLite,
emisión de token Bearer local y cierre de sesión con logout en Keycloak
(end_session_endpoint) cuando corresponde.
"""
from __future__ import annotations

import base64
import hashlib
import os
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Callable
from urllib.parse import urlencode

import jwt
import requests
from flask import current_app, g, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from jwt import PyJWKClient

from app.db import fetch_one, transaction
from app.errors import ApiError
from app.nosql_logger import log_event

DEFAULT_SCOPE = "openid email profile"

# Cache simple en memoria del PyJWKClient por issuer, para no golpear el
# endpoint JWKS de Keycloak en cada request.
_jwks_clients: dict[str, PyJWKClient] = {}


@dataclass(frozen=True)
class KeycloakSettings:
    server_url: str      # p.ej. http://localhost:8080
    realm: str            # p.ej. estacion-pedidos
    client_id: str
    client_secret: str
    redirect_uri: str
    scope: str = DEFAULT_SCOPE

    @property
    def issuer(self) -> str:
        return f"{self.server_url}/realms/{self.realm}"

    @property
    def authorization_endpoint(self) -> str:
        return f"{self.issuer}/protocol/openid-connect/auth"

    @property
    def token_endpoint(self) -> str:
        return f"{self.issuer}/protocol/openid-connect/token"

    @property
    def userinfo_endpoint(self) -> str:
        return f"{self.issuer}/protocol/openid-connect/userinfo"

    @property
    def jwks_uri(self) -> str:
        return f"{self.issuer}/protocol/openid-connect/certs"

    @property
    def end_session_endpoint(self) -> str:
        return f"{self.issuer}/protocol/openid-connect/logout"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def sqlite_datetime(value: datetime) -> str:
    return value.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def get_serializer() -> URLSafeTimedSerializer:
    secret = current_app.config.get("SECRET_KEY")
    if not secret:
        raise ApiError(500, "SECRET_KEY no configurado")
    return URLSafeTimedSerializer(secret_key=secret, salt="estacion-pedidos-api-token")


def generate_pkce_pair() -> tuple[str, str]:
    """Genera code_verifier y code_challenge para OAuth 2.0 PKCE S256."""
    verifier = secrets.token_urlsafe(64)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
    return verifier, challenge


def create_access_token(
    user: dict[str, Any],
    provider: str = "local",
    keycloak_access_token: str | None = None,
    keycloak_refresh_token: str | None = None,
) -> str:
    """Crea un Bearer token local y registra su sesión en SQLite.

    Los tokens de Keycloak no se exponen al frontend. Se guardan asociados
    al jti local para poder cerrar sesión en Keycloak (SSO logout) cuando el
    usuario cierre sesión en la API.
    """
    expires_seconds = int(current_app.config.get("ACCESS_TOKEN_EXPIRES_SECONDS", 86400))
    now = utc_now()
    expires_at = now + timedelta(seconds=expires_seconds)
    jti = secrets.token_urlsafe(32)
    payload = {
        "id_usuario": user["id_usuario"],
        "email": user["email"],
        "nombre": user.get("nombre"),
        "id_rol": user.get("id_rol"),
        "provider": provider,
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = get_serializer().dumps(payload)
    with transaction() as conn:
        conn.execute(
            """
            INSERT INTO sesiones_api
            (id_usuario, jti, proveedor, keycloak_access_token, keycloak_refresh_token, creado_en, expira_en)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user["id_usuario"],
                jti,
                provider,
                keycloak_access_token if provider == "keycloak" else None,
                keycloak_refresh_token if provider == "keycloak" else None,
                sqlite_datetime(now),
                sqlite_datetime(expires_at),
            ),
        )
    return token


def decode_access_token(token: str) -> dict[str, Any]:
    max_age = int(current_app.config.get("ACCESS_TOKEN_EXPIRES_SECONDS", 86400))
    try:
        data = get_serializer().loads(token, max_age=max_age)
    except SignatureExpired as exc:
        raise ApiError(401, "Token expirado") from exc
    except BadSignature as exc:
        raise ApiError(401, "Token inválido") from exc
    if not data.get("jti"):
        raise ApiError(401, "Token sin identificador de sesión")
    return data


def get_bearer_token() -> str | None:
    header = request.headers.get("Authorization", "")
    if header.lower().startswith("bearer "):
        return header.split(" ", 1)[1].strip()
    return None


def get_current_user(required: bool = True) -> dict[str, Any] | None:
    token = get_bearer_token()
    if not token:
        if required:
            raise ApiError(401, "Token Bearer requerido")
        return None
    claims = decode_access_token(token)

    active_session = fetch_one(
        """
        SELECT id_sesion, id_usuario, jti, proveedor, expira_en, cerrado_en
        FROM sesiones_api
        WHERE jti = ?
          AND cerrado_en IS NULL
          AND datetime(expira_en) > datetime('now')
        """,
        (claims["jti"],),
    )
    if not active_session:
        raise ApiError(401, "Sesión expirada o cerrada")

    user = fetch_one(
        """
        SELECT u.id_usuario, u.nombre, u.email, u.id_rol, u.activo, u.creado_en,
               oc.avatar_url, oc.proveedor
        FROM usuarios u
        LEFT JOIN oauth_cuentas oc ON oc.id_usuario = u.id_usuario AND oc.proveedor = 'keycloak'
        WHERE u.id_usuario = ?
        """,
        (claims["id_usuario"],),
    )
    if not user or int(user.get("activo", 0)) != 1:
        raise ApiError(401, "Usuario no autorizado o inactivo")
    g.current_user = user
    g.token_claims = claims
    g.api_session = active_session
    return user


def token_required(view: Callable[..., Any]) -> Callable[..., Any]:
    from functools import wraps

    @wraps(view)
    def wrapper(*args: Any, **kwargs: Any):
        get_current_user(required=True)
        return view(*args, **kwargs)

    return wrapper


def get_keycloak_settings() -> KeycloakSettings:
    server_url = (current_app.config.get("KEYCLOAK_SERVER_URL") or os.getenv("KEYCLOAK_SERVER_URL") or "").rstrip("/")
    realm = current_app.config.get("KEYCLOAK_REALM") or os.getenv("KEYCLOAK_REALM")
    client_id = current_app.config.get("KEYCLOAK_CLIENT_ID") or os.getenv("KEYCLOAK_CLIENT_ID")
    client_secret = current_app.config.get("KEYCLOAK_CLIENT_SECRET") or os.getenv("KEYCLOAK_CLIENT_SECRET")
    redirect_uri = current_app.config.get("KEYCLOAK_REDIRECT_URI") or os.getenv("KEYCLOAK_REDIRECT_URI")
    scope = current_app.config.get("KEYCLOAK_SCOPE") or os.getenv("KEYCLOAK_SCOPE", DEFAULT_SCOPE)
    if not redirect_uri:
        redirect_uri = "http://localhost:8000/api/auth/oidc/callback"
    if not (server_url and realm and client_id and client_secret):
        raise ApiError(
            503,
            "Keycloak no configurado. Define KEYCLOAK_SERVER_URL, KEYCLOAK_REALM, "
            "KEYCLOAK_CLIENT_ID y KEYCLOAK_CLIENT_SECRET en variables de entorno.",
        )
    return KeycloakSettings(
        server_url=server_url,
        realm=realm,
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=redirect_uri,
        scope=scope,
    )


def build_keycloak_authorization_url(
    state: str,
    settings: KeycloakSettings,
    code_challenge: str,
    prompt: str | None = None,
) -> str:
    params = {
        "client_id": settings.client_id,
        "redirect_uri": settings.redirect_uri,
        "response_type": "code",
        "scope": settings.scope,
        "state": state,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
    }
    if prompt:
        params["prompt"] = prompt
    return f"{settings.authorization_endpoint}?{urlencode(params)}"


def exchange_keycloak_code(code: str, redirect_uri: str | None = None, code_verifier: str | None = None) -> dict[str, Any]:
    settings = get_keycloak_settings()
    data = {
        "code": code,
        "client_id": settings.client_id,
        "client_secret": settings.client_secret,
        "redirect_uri": redirect_uri or settings.redirect_uri,
        "grant_type": "authorization_code",
    }
    if code_verifier:
        data["code_verifier"] = code_verifier
    try:
        response = requests.post(settings.token_endpoint, data=data, timeout=12)
    except requests.RequestException as exc:
        raise ApiError(502, f"No se pudo conectar con Keycloak: {exc}") from exc
    if response.status_code >= 400:
        raise ApiError(response.status_code, f"Keycloak rechazó el intercambio del código OAuth: {response.text}")
    return response.json()


def _get_jwks_client(settings: KeycloakSettings) -> PyJWKClient:
    client = _jwks_clients.get(settings.issuer)
    if client is None:
        client = PyJWKClient(settings.jwks_uri, cache_keys=True, lifespan=300)
        _jwks_clients[settings.issuer] = client
    return client


def verify_keycloak_id_token(id_token: str) -> dict[str, Any]:
    """Valida la firma RS256 del id_token contra el JWKS del realm y sus claims."""
    settings = get_keycloak_settings()
    try:
        signing_key = _get_jwks_client(settings).get_signing_key_from_jwt(id_token)
        claims = jwt.decode(
            id_token,
            signing_key.key,
            algorithms=["RS256"],
            audience=settings.client_id,
            issuer=settings.issuer,
            options={"require": ["exp", "iat", "sub"]},
        )
    except jwt.PyJWTError as exc:
        raise ApiError(401, f"id_token inválido o rechazado: {exc}") from exc
    except requests.RequestException as exc:
        raise ApiError(502, f"No se pudo obtener JWKS de Keycloak: {exc}") from exc

    if not claims.get("email"):
        raise ApiError(401, "El id_token no contiene email")
    if "email_verified" in claims and not claims.get("email_verified"):
        raise ApiError(401, "Keycloak no confirmó la verificación del correo")
    return claims


def normalize_keycloak_profile(claims: dict[str, Any]) -> dict[str, Any]:
    email = claims.get("email")
    sub = claims.get("sub")
    if not email or not sub:
        raise ApiError(401, "El perfil OIDC no contiene email o sub")
    nombre = claims.get("name") or claims.get("preferred_username") or claims.get("given_name") or email
    return {
        "proveedor": "keycloak",
        "proveedor_user_id": str(sub),
        "email": email.lower(),
        "nombre": nombre,
        "avatar_url": claims.get("picture"),
    }


def get_default_role_id(conn) -> int:
    configured = current_app.config.get("OAUTH_DEFAULT_ROLE_ID") or os.getenv("OAUTH_DEFAULT_ROLE_ID")
    if configured:
        return int(configured)
    row = conn.execute("SELECT id_rol FROM roles WHERE nombre = 'Mozo'").fetchone()
    if row:
        return int(row["id_rol"])
    conn.execute("INSERT OR IGNORE INTO roles (id_rol, nombre, descripcion) VALUES (2, 'Mozo', 'Registra pedidos y consulta historial')")
    return 2


def upsert_oauth_user(profile: dict[str, Any]) -> dict[str, Any]:
    """Crea o actualiza usuario local a partir del perfil OIDC validado."""
    proveedor = profile["proveedor"]
    proveedor_user_id = profile["proveedor_user_id"]
    email = profile["email"]
    nombre = profile["nombre"]
    avatar_url = profile.get("avatar_url")

    with transaction() as conn:
        oauth_row = conn.execute(
            """
            SELECT oc.id_usuario
            FROM oauth_cuentas oc
            WHERE oc.proveedor = ? AND oc.proveedor_user_id = ?
            """,
            (proveedor, proveedor_user_id),
        ).fetchone()

        if oauth_row:
            id_usuario = int(oauth_row["id_usuario"])
            conn.execute(
                "UPDATE usuarios SET nombre = ?, email = ?, activo = 1 WHERE id_usuario = ?",
                (nombre, email, id_usuario),
            )
            conn.execute(
                """
                UPDATE oauth_cuentas
                SET email = ?, nombre = ?, avatar_url = ?, ultimo_login = datetime('now')
                WHERE proveedor = ? AND proveedor_user_id = ?
                """,
                (email, nombre, avatar_url, proveedor, proveedor_user_id),
            )
        else:
            existing_user = conn.execute("SELECT id_usuario FROM usuarios WHERE email = ?", (email,)).fetchone()
            if existing_user:
                id_usuario = int(existing_user["id_usuario"])
                conn.execute("UPDATE usuarios SET nombre = ?, activo = 1 WHERE id_usuario = ?", (nombre, id_usuario))
            else:
                default_role = get_default_role_id(conn)
                cursor = conn.execute(
                    """
                    INSERT INTO usuarios (nombre, email, password_hash, id_rol, activo)
                    VALUES (?, ?, ?, ?, 1)
                    """,
                    (nombre, email, "OIDC_KEYCLOAK_NO_PASSWORD", default_role),
                )
                id_usuario = int(cursor.lastrowid)

            conn.execute(
                """
                INSERT INTO oauth_cuentas
                (id_usuario, proveedor, proveedor_user_id, email, nombre, avatar_url, ultimo_login)
                VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
                """,
                (id_usuario, proveedor, proveedor_user_id, email, nombre, avatar_url),
            )

        user = dict(
            conn.execute(
                """
                SELECT u.id_usuario, u.nombre, u.email, u.id_rol, u.activo, u.creado_en,
                       oc.avatar_url, oc.proveedor
                FROM usuarios u
                LEFT JOIN oauth_cuentas oc ON oc.id_usuario = u.id_usuario AND oc.proveedor = 'keycloak'
                WHERE u.id_usuario = ?
                """,
                (id_usuario,),
            ).fetchone()
        )

    log_event("INFO", "OIDC_LOGIN", "usuarios", "Inicio de sesión Keycloak exitoso", {"id_usuario": user["id_usuario"], "email": user["email"], "proveedor": proveedor})
    return user


def make_auth_response(
    user: dict[str, Any],
    provider: str = "keycloak",
    keycloak_access_token: str | None = None,
    keycloak_refresh_token: str | None = None,
) -> dict[str, Any]:
    return {
        "token_type": "Bearer",
        "access_token": create_access_token(
            user,
            provider=provider,
            keycloak_access_token=keycloak_access_token,
            keycloak_refresh_token=keycloak_refresh_token,
        ),
        "expires_in": int(current_app.config.get("ACCESS_TOKEN_EXPIRES_SECONDS", 86400)),
        "user": user,
    }


def end_keycloak_session(refresh_token: str) -> dict[str, Any]:
    """Cierra la sesión SSO en Keycloak invalidando el refresh_token.

    Si falla, no bloquea el logout local: el Bearer local igual se invalida.
    """
    settings = get_keycloak_settings()
    try:
        response = requests.post(
            settings.end_session_endpoint,
            data={
                "client_id": settings.client_id,
                "client_secret": settings.client_secret,
                "refresh_token": refresh_token,
            },
            timeout=8,
        )
        return {"revoked": response.status_code in (200, 204), "status_code": response.status_code, "detail": response.text[:300]}
    except requests.RequestException as exc:
        return {"revoked": False, "status_code": None, "detail": str(exc)}


def close_current_session() -> dict[str, Any]:
    """Cierra el token Bearer actual y termina la sesión SSO en Keycloak cuando existe refresh_token."""
    token = get_bearer_token()
    if not token:
        return {"logout": True, "local_session_closed": False, "keycloak_revoked": False}

    claims = decode_access_token(token)
    jti = claims["jti"]
    session_row = fetch_one(
        "SELECT id_sesion, proveedor, keycloak_access_token, keycloak_refresh_token FROM sesiones_api WHERE jti = ?",
        (jti,),
    )
    if not session_row:
        return {"logout": True, "local_session_closed": False, "keycloak_revoked": False}

    keycloak_result = {"revoked": False}
    refresh_token = session_row.get("keycloak_refresh_token")
    if session_row.get("proveedor") == "keycloak" and refresh_token:
        keycloak_result = end_keycloak_session(refresh_token)

    with transaction() as conn:
        conn.execute(
            "UPDATE sesiones_api SET cerrado_en = datetime('now') WHERE jti = ? AND cerrado_en IS NULL",
            (jti,),
        )

    log_event(
        "INFO",
        "OIDC_LOGOUT",
        "sesiones_api",
        "Cierre de sesión OIDC/API",
        {"id_usuario": claims.get("id_usuario"), "provider": claims.get("provider"), "keycloak_revoked": keycloak_result.get("revoked")},
    )
    return {
        "logout": True,
        "local_session_closed": True,
        "keycloak_revoked": bool(keycloak_result.get("revoked")),
        "keycloak_revoke_detail": keycloak_result,
    }


def create_demo_token() -> dict[str, Any]:
    if not current_app.config.get("ALLOW_DEMO_AUTH", True):
        raise ApiError(403, "Login demo deshabilitado")
    with transaction() as conn:
        conn.execute("INSERT OR IGNORE INTO roles (id_rol, nombre, descripcion) VALUES (1, 'Administrador', 'Acceso total al sistema')")
        conn.execute(
            """
            INSERT OR IGNORE INTO usuarios (id_usuario, nombre, email, password_hash, id_rol, activo)
            VALUES (1, 'Administrador Demo', 'admin@estacion.local', 'demo_hash_no_productivo', 1, 1)
            """
        )
        user = dict(conn.execute("SELECT id_usuario, nombre, email, id_rol, activo, creado_en FROM usuarios WHERE id_usuario = 1").fetchone())
    log_event("INFO", "DEMO_LOGIN", "usuarios", "Token demo generado para pruebas API", {"id_usuario": user["id_usuario"]})
    return make_auth_response(user, provider="demo")
