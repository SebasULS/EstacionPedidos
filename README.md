# Estación de Pedidos

Aplicación full-stack construida con **Flask** en el backend y **Vue.js 3** en el frontend. Integra autenticación con **OAuth 2.0 Authorization Code** usando **Keycloak** como proveedor externo, una base **relacional** para el dominio principal y un almacenamiento **NoSQL** para trazabilidad y auditoría.

## Resumen técnico

- Backend: Flask 3 + Flask-CORS + Requests + PyJWT.
- Frontend: SPA en Vue.js 3 servida desde Flask.
- Base relacional: SQLite para usuarios, pedidos, productos, inventario, pagos y sesiones.
- Base NoSQL: JSONL para logs, auditoría y eventos flexibles.
- OAuth 2.0: Keycloak como Authorization Server externo.
- Pruebas: Pytest.
- Prueba de API: Postman.

## Arquitectura

1. El usuario inicia sesión desde el frontend.
2. El frontend redirige a Keycloak.
3. Keycloak autentica al usuario y devuelve un `code` al callback del backend.
4. El backend intercambia ese `code` por tokens en server-to-server.
5. El backend valida el token con JWKS y protege los endpoints.
6. El frontend consume la API y solo muestra los datos del usuario autenticado.

## Bases de datos

### SQLite

Se usa para la información estructurada del negocio:

- usuarios y roles
- productos y categorías
- mesas y pedidos
- detalle de pedidos
- transacciones y pagos
- inventario y movimientos
- cuentas OAuth vinculadas al usuario local
- sesiones de API

### JSONL NoSQL

Se usa para datos flexibles y de trazabilidad:

- logs de autenticación OAuth
- auditoría de cambios y operaciones
- eventos de integración
- historial operativo sin esquema rígido

La justificación es separar datos transaccionales del dominio de eventos variables o de auditoría, evitando sobrecargar la base relacional con registros que crecen rápido y no siempre tienen la misma estructura.

## OAuth 2.0 con Keycloak

El proveedor de identidad es **Keycloak** y se usa el flujo **Authorization Code** con **PKCE**.

### Flujo esperado

1. El usuario hace clic en login.
2. La app redirige a Keycloak.
3. El usuario se autentica y acepta el consentimiento.
4. Keycloak devuelve el `code` al backend.
5. El backend intercambia el `code` por tokens.
6. El backend valida la firma del token con JWKS, además de `iss`, `aud` y expiración.
7. La app usa el identificador del usuario (`sub`) para devolver solo sus propios datos.

### Por qué Keycloak

- Permite demostrar un proveedor real de terceros.
- Soporta Authorization Code, PKCE, JWKS y logout de sesión.
- Facilita explicar el flujo completo sin implementar un servidor OAuth propio.

## Variables de entorno OAuth

```env
KEYCLOAK_SERVER_URL=http://localhost:8080
KEYCLOAK_REALM=estacion-pedidos
KEYCLOAK_CLIENT_ID=estacion-pedidos-api
KEYCLOAK_CLIENT_SECRET=PEGAR_AQUI_EL_CLIENT_SECRET_GENERADO_EN_KEYCLOAK
KEYCLOAK_REDIRECT_URI=http://localhost:8000/api/auth/oidc/callback
KEYCLOAK_SCOPE=openid email profile
```

## 1. Levantar Keycloak con Docker

La forma recomendada en este proyecto es levantar Keycloak con Docker para simplificar la demo y repetir el entorno en cualquier máquina.

### Levantar el contenedor

```bash
docker compose -f docker-compose.keycloak.yml up -d
```

Esto levanta Keycloak en `http://localhost:8080` con un volumen persistente para los datos del entorno de desarrollo. La primera vez ya queda creado el usuario administrador definido en el compose.

Deja ese contenedor corriendo; Flask correrá en otra terminal/puerto (8000) como siempre.

## 2. Crear el Realm y el Client

1. Entra a `http://localhost:8080` y accede al **Admin Console** con el usuario administrador (que están en el docker-compose.keycloak.yml)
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

Crea un archivo `.env` en la raíz del proyecto a partir de `.env.example` y reemplaza los valores:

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

## 5. Flujo web

1. Arranca Keycloak (`bin/kc.sh start-dev`) y luego ejecutas:

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python -m app.seed
python run.py
```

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


## Accesos

- API: http://localhost:8000/api/health
- Frontend: http://localhost:8000/app
- Base de datos: `data/estacion_pedidos.db`
- Log NoSQL: `data/logs_nosql.jsonl`
- Configuración OAuth: `GET /api/auth/config`

## Endpoints clave

### Autenticación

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

### Funcionalidad operativa

```http
POST  /api/funcionalidad/pedidos
PATCH /api/funcionalidad/pedidos/<id_pedido>/estado
POST  /api/funcionalidad/pedidos/<id_pedido>/pago
POST  /api/funcionalidad/inventario/ajuste
GET   /api/funcionalidad/pedidos/<id_pedido>/auditoria
GET   /api/productos/disponibles?limit=100
GET   /api/productos/buscar?q=hamburguesa&limit=50
```

### Reportes

```http
GET /api/reportes/ventas
GET /api/reportes/productos-mas-vendidos
GET /api/reportes/stock-bajo
GET /api/reportes/pedidos-por-estado
GET /api/reportes/fondo-social
```

### Integraciones

```http
GET  /api/sunat/config
GET  /api/sunat/ruc/<ruc>
GET  /api/sunat/dni/<dni>
GET  /api/sunat/comprobantes
POST /api/sunat/comprobantes
POST /api/sunat/pedidos/<id_pedido>/boleta
POST /api/sunat/pedidos/<id_pedido>/factura
```

## Frontend Vue.js

El frontend se sirve desde Flask sin compilación adicional y la ruta principal es:

```txt
http://localhost:8000/app
```

Al abrir esta ruta, Vue muestra primero la pantalla de login. El dashboard y los módulos operativos se cargan solo después de iniciar sesión con Keycloak o con el token demo de API.

