from __future__ import annotations

import secrets
from urllib.parse import urlencode

from flask import Blueprint, jsonify, redirect, request, session

from app.auth import (
    build_keycloak_authorization_url,
    close_current_session,
    create_demo_token,
    exchange_keycloak_code,
    generate_pkce_pair,
    get_current_user,
    get_keycloak_settings,
    make_auth_response,
    normalize_keycloak_profile,
    token_required,
    upsert_oauth_user,
    verify_keycloak_id_token,
)
from app.errors import ApiError
from app.nosql_logger import log_event


auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.get("/config")
def auth_config():
    """Devuelve estado de configuración de Keycloak sin exponer secretos."""
    configured = True
    try:
        settings = get_keycloak_settings()
        redirect_uri = settings.redirect_uri
        scope = settings.scope
        client_id = settings.client_id
        issuer = settings.issuer
    except ApiError:
        configured = False
        redirect_uri = "http://localhost:8000/api/auth/oidc/callback"
        scope = "openid email profile"
        client_id = None
        issuer = None
    return jsonify({
        "oidc_keycloak_configurado": configured,
        "provider": "keycloak",
        "issuer": issuer,
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "scope": scope,
        "token_type": "Bearer",
        "login_web": "/api/auth/oidc/login",
        "login_api": "/api/auth/oidc/login?mode=api",
        "callback": "/api/auth/oidc/callback",
        "id_token_api": "/api/auth/oidc/id-token",
        "logout": "/api/auth/logout",
        "me": "/api/auth/me",
        "seguridad": [
            "Authorization Code Flow",
            "PKCE S256",
            "state CSRF",
            "id_token verificado vía JWKS (RS256, issuer, audience, exp)",
            "logout local con cierre de sesión SSO en Keycloak cuando aplica",
        ],
    })


@auth_bp.get("/oidc/login")
def keycloak_login():
    """Inicia el flujo OpenID Connect con Keycloak.

    Flujo web:
      GET /api/auth/oidc/login?next=/app
      Redirige a Keycloak y luego vuelve al callback configurado.

    Flujo API/Postman:
      GET /api/auth/oidc/login?mode=api
      Devuelve authorization_url, state y code_verifier para completar el intercambio.
    """
    settings = get_keycloak_settings()
    state = secrets.token_urlsafe(32)
    code_verifier, code_challenge = generate_pkce_pair()
    session["oidc_state"] = state
    session["oidc_code_verifier"] = code_verifier
    session["oidc_next"] = request.args.get("next") or "/app"
    prompt = request.args.get("prompt")
    authorization_url = build_keycloak_authorization_url(
        state=state,
        settings=settings,
        code_challenge=code_challenge,
        prompt=prompt,
    )

    mode = request.args.get("mode", "web")
    log_event("INFO", "OIDC_START", "usuarios", "Inicio de flujo OIDC Keycloak", {"mode": mode})

    if mode == "api":
        return jsonify({
            "provider": "keycloak",
            "authorization_url": authorization_url,
            "state": state,
            "code_verifier": code_verifier,
            "code_challenge_method": "S256",
            "redirect_uri": settings.redirect_uri,
            "scope": settings.scope,
            "token_endpoint_local": "/api/auth/oidc/token",
            "message": "Abre authorization_url, acepta permisos y usa el code junto con state y code_verifier en /api/auth/oidc/token.",
        })
    return redirect(authorization_url)


def _validate_state(received_state: str | None):
    expected_state = session.get("oidc_state")
    if not expected_state:
        raise ApiError(400, "State OIDC no encontrado en sesión. Inicia nuevamente desde /api/auth/oidc/login")
    if received_state != expected_state:
        raise ApiError(400, "CSRF protection failed: el state no coincide con la sesión OIDC")


@auth_bp.get("/oidc/callback")
def keycloak_callback():
    """Callback web configurado como Valid Redirect URI en el client de Keycloak."""
    if request.args.get("error"):
        raise ApiError(401, f"Keycloak devolvió error: {request.args.get('error')}")

    code = request.args.get("code")
    state = request.args.get("state")
    if not code:
        raise ApiError(400, "Parámetro code obligatorio")
    _validate_state(state)

    code_verifier = session.get("oidc_code_verifier")
    tokens = exchange_keycloak_code(code, code_verifier=code_verifier)
    id_token = tokens.get("id_token")
    if not id_token:
        raise ApiError(401, "Keycloak no devolvió id_token")

    claims = verify_keycloak_id_token(id_token)
    user = upsert_oauth_user(normalize_keycloak_profile(claims))
    auth_payload = make_auth_response(
        user,
        provider="keycloak",
        keycloak_access_token=tokens.get("access_token"),
        keycloak_refresh_token=tokens.get("refresh_token"),
    )

    wants_json = request.args.get("format") == "json" or "application/json" in request.headers.get("Accept", "")
    session.pop("oidc_state", None)
    session.pop("oidc_code_verifier", None)
    next_url = session.pop("oidc_next", None) or "/app"

    if wants_json:
        return jsonify(auth_payload)

    fragment = urlencode({
        "access_token": auth_payload["access_token"],
        "token_type": auth_payload["token_type"],
        "auth": "ok",
    })
    return redirect(f"{next_url}#{fragment}")


@auth_bp.post("/oidc/token")
def keycloak_token_api():
    """Intercambia authorization code por token local Bearer desde cliente API.

    Para Postman o frontend desacoplado, usa primero /oidc/login?mode=api,
    abre authorization_url y luego envía code, state y code_verifier.
    """
    payload = request.get_json(silent=True) or {}
    code = payload.get("code")
    if not code:
        raise ApiError(400, "Campo code obligatorio")

    received_state = payload.get("state")
    expected_state = session.get("oidc_state")
    if expected_state:
        _validate_state(received_state)
    elif not received_state:
        raise ApiError(400, "Campo state obligatorio para flujo API OIDC")

    code_verifier = session.get("oidc_code_verifier") or payload.get("code_verifier")
    if not code_verifier:
        raise ApiError(400, "Campo code_verifier obligatorio para PKCE")

    tokens = exchange_keycloak_code(code, redirect_uri=payload.get("redirect_uri"), code_verifier=code_verifier)
    id_token = tokens.get("id_token")
    if not id_token:
        raise ApiError(401, "Keycloak no devolvió id_token")
    claims = verify_keycloak_id_token(id_token)
    user = upsert_oauth_user(normalize_keycloak_profile(claims))
    session.pop("oidc_state", None)
    session.pop("oidc_code_verifier", None)
    return jsonify(make_auth_response(
        user,
        provider="keycloak",
        keycloak_access_token=tokens.get("access_token"),
        keycloak_refresh_token=tokens.get("refresh_token"),
    ))


@auth_bp.post("/oidc/id-token")
def keycloak_id_token_api():
    """Valida un id_token de Keycloak (obtenido por otro cliente) y devuelve token local Bearer."""
    payload = request.get_json(silent=True) or {}
    id_token = payload.get("id_token")
    if not id_token:
        raise ApiError(400, "Campo id_token obligatorio")
    claims = verify_keycloak_id_token(id_token)
    user = upsert_oauth_user(normalize_keycloak_profile(claims))
    return jsonify(make_auth_response(user, provider="keycloak"))


@auth_bp.post("/demo-login")
def demo_login():
    """Genera un token local para presentación offline o pruebas Postman."""
    return jsonify(create_demo_token())


@auth_bp.get("/me")
@token_required
def me():
    return jsonify({"authenticated": True, "user": get_current_user(required=True)})


@auth_bp.get("/protegido")
@token_required
def protected_example():
    user = get_current_user(required=True)
    return jsonify({
        "ok": True,
        "message": "Endpoint protegido accedido con Bearer token",
        "user": user,
    })


@auth_bp.post("/logout")
def logout():
    """Cierra sesión local y, si el login fue Keycloak, termina la sesión SSO."""
    result = close_current_session()
    session.clear()
    return jsonify({
        **result,
        "message": "Sesión cerrada. El token Bearer local quedó invalidado; si existía sesión Keycloak, se intentó cerrarla también.",
    })
