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

## Docker de Keycloak

Keycloak corre en Docker para simplificar la demo y dejar el arranque reproducible.

```bash
docker compose -f docker-compose.keycloak.yml up -d
```

Luego abre:

```txt
http://localhost:8080
```

Usa las credenciales de administrador definidas en el compose, crea el realm y el client, y copia el nuevo `client secret` generado por Keycloak. Ese valor se pega en tu archivo `.env`.

## Variables de entorno OAuth

```env
KEYCLOAK_SERVER_URL=http://localhost:8080
KEYCLOAK_REALM=estacion-pedidos
KEYCLOAK_CLIENT_ID=estacion-pedidos-api
KEYCLOAK_CLIENT_SECRET=PEGAR_AQUI_EL_CLIENT_SECRET_GENERADO_EN_KEYCLOAK
KEYCLOAK_REDIRECT_URI=http://localhost:8000/api/auth/oidc/callback
KEYCLOAK_SCOPE=openid email profile
```

## Instalación y ejecución

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python -m app.seed
python run.py
```

Si ya levantaste Keycloak con Docker, completa en `.env` el `KEYCLOAK_CLIENT_SECRET` nuevo que te genere el client.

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
```## Qué decir en la demo

## Pruebas

```bash
pytest -q
```

## Frontend Vue.js

El frontend se sirve desde Flask sin compilación adicional y la ruta principal es:

```txt
http://localhost:8000/app
```

Al abrir esta ruta, Vue muestra primero la pantalla de login. El dashboard y los módulos operativos se cargan solo después de iniciar sesión con Keycloak o con el token demo de API.

