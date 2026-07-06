# Estación de Pedidos - Backend Flask

Proyecto backend desarrollado en **Flask** para la aplicación Estación de Pedidos. La base principal usa **SQL / SQLite** y el registro de auditoría usa un archivo documental **NoSQL JSONL**.

## 1. Tecnologías

- Python 3.10+
- Flask 3
- Flask-CORS
- Requests + PyJWT para OpenID Connect con Keycloak
- SQLite como base de datos SQL
- JSONL como log NoSQL
- Frontend Vue.js 3 servido desde Flask
- Pytest para pruebas
- Postman para registro y prueba de endpoints
- Keycloak (standalone, sin Docker) como Identity Provider OIDC, Authorization Code Flow, PKCE S256 y token local Bearer para API

## 2. Instalación

```bash
cd estacion-pedidos-fixed
python -m venv venv
venv\Scripts\activate       # Windows
# source venv/bin/activate   # Linux/macOS
pip install -r requirements.txt
# opcional para login real: levantar Keycloak (ver docs/keycloak_api.md) y luego:
# copy .env.example .env   # Windows
# cp .env.example .env     # Linux/macOS
python -m app.seed
python run.py
```

## 3. Accesos

- API: http://localhost:8000/api/health
- Frontend/login primero: http://localhost:8000/app
- Base de datos: `data/estacion_pedidos.db`
- Log NoSQL: `data/logs_nosql.jsonl`
- Configuración Keycloak: `GET /api/auth/config`
- Frontend con login Keycloak/demo: `http://localhost:8000/app`

## 4. Endpoints CRUD por tabla

Todas las tablas tienen CRUD con el mismo patrón:

```http
GET    /api/<tabla>
GET    /api/<tabla>/<id>
POST   /api/<tabla>
PUT    /api/<tabla>/<id>
PATCH  /api/<tabla>/<id>
DELETE /api/<tabla>/<id>
```

Tablas disponibles:

- roles
- usuarios
- categorias
- mesas
- productos
- inventario
- pedidos
- pedido_detalles
- transacciones
- inventario_movimientos
- fondos_sociales
- integraciones
- oauth_cuentas
- sesiones_api

## 5. Endpoints funcionales

```http
POST  /api/funcionalidad/pedidos
PATCH /api/funcionalidad/pedidos/<id_pedido>/estado
POST  /api/funcionalidad/pedidos/<id_pedido>/pago
POST  /api/funcionalidad/inventario/ajuste
GET   /api/funcionalidad/pedidos/<id_pedido>/auditoria
```


## 5.1. Endpoints de búsqueda

```http
GET /api/productos/disponibles?limit=100
GET /api/productos/buscar?q=hamburguesa&limit=50
```

El endpoint de búsqueda filtra productos activos con stock disponible por nombre, descripción o categoría.

## 5.2. Autenticación OIDC con Keycloak

La aplicación incluye autenticación con **Keycloak** (OpenID Connect) mediante Authorization Code Flow con PKCE S256, validación de state CSRF, verificación del `id_token` vía JWKS y emisión de token local Bearer para consumir endpoints protegidos. El logout invalida la sesión local y, cuando corresponde, cierra también la sesión SSO en Keycloak.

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

Para probar sin Keycloak configurado durante la presentación:

```http
POST /api/auth/demo-login
GET  /api/auth/protegido
Authorization: Bearer <access_token>
```

Para usar Keycloak real (instalación standalone sin Docker, creación de realm y client detallada en `docs/keycloak_api.md`), copiar `.env.example` como `.env` y configurar:

```env
SECRET_KEY=cambia-esta-clave-por-una-larga-y-segura
KEYCLOAK_SERVER_URL=http://localhost:8080
KEYCLOAK_REALM=estacion-pedidos
KEYCLOAK_CLIENT_ID=estacion-pedidos-api
KEYCLOAK_CLIENT_SECRET=COLOCA_AQUI_TU_CLIENT_SECRET_DE_KEYCLOAK
KEYCLOAK_REDIRECT_URI=http://localhost:8000/api/auth/oidc/callback
KEYCLOAK_SCOPE=openid email profile
OAUTH_DEFAULT_ROLE_ID=2
```

Más detalle: `docs/keycloak_api.md`.

## 6. Reportes

```http
GET /api/reportes/ventas
GET /api/reportes/productos-mas-vendidos
GET /api/reportes/stock-bajo
GET /api/reportes/pedidos-por-estado
GET /api/reportes/fondo-social
```

## 7. Trabajos futuros

```http
GET  /api/trabajos-futuros
POST /api/trabajos-futuros/sunat/facturacion/simular
POST /api/trabajos-futuros/delivery/pedidosya/simular
POST /api/trabajos-futuros/delivery/rappi/simular
POST /api/trabajos-futuros/contabilidad/exportar/simular
```

## 8. Pruebas

```bash
pytest -q
# Resultado validado en esta versión: 12 passed
```

## 9. Subir a GitHub

```bash
git init
git add .
git commit -m "Backend Flask Estación de Pedidos con Keycloak OIDC"
git branch -M main
git remote add origin https://github.com/SebasULS/estacion-pedidos.git
git push -u origin main
```

Luego, colocar el enlace del repositorio en el informe.


## Frontend Vue.js

El frontend fue actualizado a **Vue.js 3** y se sirve desde Flask sin proceso de compilación adicional.

Ruta de acceso:

```txt
http://localhost:8000/app
```

Al abrir esta ruta, Vue muestra primero la pantalla de login. El dashboard y los módulos operativos se cargan solo después de iniciar sesión con Keycloak o con el token demo de API.

Módulos disponibles en la interfaz Vue:

- Pantalla inicial de login (Keycloak) antes de acceder a la aplicación.
- Dashboard operativo.
- Mozo: búsqueda de productos, catálogo visual, carrito y registro de pedidos.
- Pedidos: historial, cambio de estado y auditoría.
- Inventario: stock, ajustes y movimientos.
- Pagos: confirmación de pagos.
- Reportes: ventas, productos más vendidos, pedidos por estado, stock bajo y fondo social.
- Integraciones: SUNAT, PedidosYa, Rappi y contabilidad como trabajos futuros.
- CRUD API: panel para probar endpoints de todas las tablas.
- Logs NoSQL JSONL.
- Login con Keycloak (OIDC), PKCE, token demo y cierre de sesión.

Archivos modificados:

```txt
frontend/index.html
frontend/app.js
frontend/styles.css
frontend/README_FRONTEND.md
```


## 10. API SUNAT con `personalId` + `personaToken`

Se agregó un módulo realista de facturación electrónica para emitir boletas y facturas desde pedidos o desde un JSON manual. La base de datos principal sigue siendo SQL y los eventos de emisión, consulta o anulación se registran en el log NoSQL JSONL.

### Variables de entorno

```env
SUNAT_API_REAL=false
SUNAT_API_ENV=DESARROLLO
SUNAT_API_BASE_URL=https://api.tu-proveedor-sunat.com
SUNAT_PERSONAL_ID=tu-personal-id
SUNAT_PERSONA_TOKEN=tu-persona-token
SUNAT_EMITIR_PATH=/api/rest/documentos
SUNAT_CONSULTAR_PATH=/api/rest/documentos/consultar
SUNAT_ANULAR_PATH=/api/rest/documentos/anular
SUNAT_SERIE_BOLETA=B001
SUNAT_SERIE_FACTURA=F001
```

En `SUNAT_API_REAL=false`, el backend responde en modo desarrollo/simulado para exposición. En `SUNAT_API_REAL=true`, Flask envía el payload al proveedor configurado usando estos headers:

```http
personalId: <SUNAT_PERSONAL_ID>
personaToken: <SUNAT_PERSONA_TOKEN>
Authorization: Bearer <SUNAT_PERSONA_TOKEN>
```

### Endpoints SUNAT agregados

```http
GET  /api/sunat/config
GET  /api/sunat/ruc/<ruc>
GET  /api/sunat/dni/<dni>
GET  /api/sunat/comprobantes
GET  /api/sunat/comprobantes/<id_comprobante>
POST /api/sunat/comprobantes
POST /api/sunat/pedidos/<id_pedido>/boleta
POST /api/sunat/pedidos/<id_pedido>/factura
POST /api/sunat/comprobantes/<id_comprobante>/consultar
POST /api/sunat/comprobantes/<id_comprobante>/anular
```

### Ejemplo: emitir boleta manual

```json
{
  "tipo_comprobante": "boleta",
  "cliente": {
    "tipo_documento": "1",
    "numero_documento": "00000000",
    "nombre": "Cliente varios",
    "direccion": "Arequipa - Perú"
  },
  "items": [
    { "descripcion": "Menú demo", "cantidad": 1, "precio_unitario": 12, "subtotal": 12 }
  ],
  "subtotal": 12,
  "igv": 0,
  "total": 12
}
```

### Tabla SQL agregada

- `comprobantes_electronicos`: almacena comprobantes emitidos, serie, número, cliente, totales, estado SUNAT, enlaces PDF/XML/CDR y JSON enviado/respondido.

El frontend Vue ahora incluye el módulo **Facturación SUNAT**, antes de la sección de integraciones.
