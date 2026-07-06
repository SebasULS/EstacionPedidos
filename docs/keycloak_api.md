# OpenID Connect con Keycloak — Estación de Pedidos

El backend usa **OAuth 2.0 Authorization Code Flow con PKCE** contra un realm de **Keycloak** para iniciar sesión. Después de validar el `id_token` (firma JWKS, issuer, audience y expiración), Flask emite un **Bearer token local** para consumir la API REST del sistema.

## Seguridad implementada

- Authorization Code Flow con Keycloak como Identity Provider (OIDC estándar).
- PKCE S256 mediante `code_verifier` y `code_challenge`.
- Validación `state` para protección CSRF.
- Verificación de `id_token` con la librería `PyJWT` contra el JWKS del realm (`/protocol/openid-connect/certs`), validando firma RS256, `iss`, `aud` y expiración.
- Alta o actualización del usuario en SQLite a partir del `sub` y `email` del token.
- Registro de sesión local en tabla `sesiones_api`.
- Cierre de sesión local invalidando el Bearer token.
- Cierre de sesión SSO en Keycloak (`end_session_endpoint`) usando el `refresh_token`, cuando el login fue por Keycloak.
- Registro de eventos OIDC en log NoSQL JSONL.

## 1. Instalar Keycloak sin Docker

Keycloak se distribuye como un paquete standalone basado en Quarkus. No se necesita Docker: solo Java.

### Requisitos

- **Java 17 o 21 (JDK)**. Verifica con `java -version`.

### Descarga e instalación

```bash
# Linux / macOS
cd ~
curl -L -o keycloak.zip https://github.com/keycloak/keycloak/releases/download/26.0.7/keycloak-26.0.7.zip
unzip keycloak.zip
cd keycloak-26.0.7
```

En Windows, descarga el `.zip` desde https://www.keycloak.org/downloads, descomprímelo y usa `bin\kc.bat` en vez de `bin/kc.sh`.

> Revisa en la página de descargas cuál es la versión más reciente; el comando anterior es un ejemplo con una versión concreta.

### Arrancar en modo desarrollo

```bash
# Linux / macOS
bin/kc.sh start-dev

# Windows
bin\kc.bat start-dev
```

Esto levanta Keycloak en `http://localhost:8080` con base de datos embebida (H2), ideal para desarrollo local. La primera vez pedirá crear un usuario administrador (o defínelo antes con las variables `KC_BOOTSTRAP_ADMIN_USERNAME` / `KC_BOOTSTRAP_ADMIN_PASSWORD`).

Deja esta terminal corriendo; Flask correrá en otra terminal/puerto (8000) como siempre.

## 2. Crear el Realm y el Client

1. Entra a `http://localhost:8080` y accede al **Admin Console** con el usuario administrador.
2. Arriba a la izquierda, donde dice "master", crea un **Realm** nuevo llamado `estacion-pedidos`.
3. Dentro del realm, ve a **Clients → Create client**:
   - **Client ID:** `estacion-pedidos-api`
   - **Client type:** OpenID Connect
   - Siguiente →
   - **Client authentication:** ON (esto lo hace "confidencial", con client secret)
   - **Authorization Code Flow:** habilitado (Standard flow)
   - **Direct access grants:** puedes dejarlo habilitado para pruebas
   - Siguiente →
   - **Valid redirect URIs:** `http://localhost:8000/api/auth/oidc/callback`
   - **Web origins:** `http://localhost:8000`
   - Guardar.
4. Ve a la pestaña **Credentials** del client recién creado y copia el **Client secret**.
5. (Opcional) Ve a **Realm settings → General → Endpoints → OpenID Endpoint Configuration** para ver el documento de descubrimiento OIDC del realm.

## 3. Crear un usuario de prueba

1. En el menú lateral, ve a **Users → Add user**.
2. Completa `Username`, `Email` (marca "Email verified" en ON) y guarda.
3. Ve a la pestaña **Credentials** del usuario → **Set password** → define una contraseña y desactiva "Temporary" para no forzar el cambio en el primer login.

## 4. Variables de entorno

Crea un archivo `.env` en la raíz del proyecto a partir de `.env.example`:

```env
SECRET_KEY=cambia-esta-clave-por-una-larga-y-segura
KEYCLOAK_SERVER_URL=http://localhost:8080
KEYCLOAK_REALM=estacion-pedidos
KEYCLOAK_CLIENT_ID=estacion-pedidos-api
KEYCLOAK_CLIENT_SECRET=PEGA_AQUI_EL_CLIENT_SECRET_COPIADO_EN_EL_PASO_2
KEYCLOAK_REDIRECT_URI=http://localhost:8000/api/auth/oidc/callback
KEYCLOAK_SCOPE=openid email profile
OAUTH_DEFAULT_ROLE_ID=2
```

> El `KEYCLOAK_CLIENT_SECRET` no debe subirse a GitHub. Si fue expuesto, regenéralo desde la pestaña Credentials del client en Keycloak.

## 5. Flujo web

1. Arranca Keycloak (`bin/kc.sh start-dev`) y luego Flask (`python run.py` o como definas en tu README).
2. Entra a la aplicación:

```txt
http://localhost:8000/app
```

3. Presiona **Continuar con Keycloak**.
4. Keycloak muestra su propia pantalla de login; el usuario se autentica con el usuario de prueba creado en el paso 3.
5. Keycloak redirige al callback:

```txt
GET /api/auth/oidc/callback
```

6. Flask valida el `id_token`, crea/actualiza el usuario local, genera el Bearer token local y redirige al frontend:

```txt
/app#access_token=<TOKEN_LOCAL>&token_type=Bearer&auth=ok
```

7. Vue guarda el token en `localStorage` y consume los endpoints protegidos.

## Endpoints principales

```http
GET  /api/auth/config
GET  /api/auth/oidc/login
GET  /api/auth/oidc/login?mode=api
GET  /api/auth/oidc/callback
POST /api/auth/oidc/token
POST /api/auth/oidc/id-token
POST /api/auth/demo-login
GET  /api/auth/me
GET  /api/auth/protegido
POST /api/auth/logout
```

## Flujo API/Postman

1. Obtener URL de autorización:

```http
GET http://localhost:8000/api/auth/oidc/login?mode=api
```

La respuesta devuelve `authorization_url`, `state` y `code_verifier`.

2. Abrir `authorization_url` en el navegador, iniciar sesión en Keycloak con el usuario de prueba y copiar el `code` recibido en el callback (quedará en la URL de redirección, aunque el navegador muestre error porque Postman no atiende esa ruta — el `code` sigue siendo válido).

3. Intercambiar el código por Bearer token local:

```http
POST http://localhost:8000/api/auth/oidc/token
Content-Type: application/json

{
  "code": "CODIGO_DEVUELTO_POR_KEYCLOAK",
  "state": "STATE_DEVUELTO_POR_LOGIN_API",
  "code_verifier": "CODE_VERIFIER_DEVUELTO_POR_LOGIN_API",
  "redirect_uri": "http://localhost:8000/api/auth/oidc/callback"
}
```

4. Usar el Bearer token:

```http
GET http://localhost:8000/api/auth/me
Authorization: Bearer <access_token_local>
```

5. Cerrar sesión:

```http
POST http://localhost:8000/api/auth/logout
Authorization: Bearer <access_token_local>
```

## Tablas relacionadas

- `usuarios`: usuario local del sistema.
- `oauth_cuentas`: vínculo entre usuario local y cuenta Keycloak (`proveedor = 'keycloak'`, `proveedor_user_id` = claim `sub`).
- `sesiones_api`: sesiones Bearer locales activas/cerradas, con `jti`, proveedor y tokens de Keycloak (`keycloak_access_token`, `keycloak_refresh_token`) para poder cerrar la sesión SSO.

## Notas de producción

- En producción, Keycloak debe correr detrás de HTTPS (ya sea con un proxy inverso como Nginx, o el modo `start` de `kc.sh` con certificados propios) y `KEYCLOAK_SERVER_URL`/`KEYCLOAK_REDIRECT_URI` deben apuntar a esas URLs HTTPS.
- La base de datos embebida H2 de `start-dev` no es apta para producción; para eso, Keycloak soporta PostgreSQL, MySQL, etc. configurables sin Docker.
- Considera restringir el `Client authentication` y usar roles/scopes de Keycloak para mapear a los roles internos del sistema (`roles`, `id_rol`) en vez de asignar siempre el rol por defecto.
