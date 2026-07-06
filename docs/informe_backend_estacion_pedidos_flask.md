# Informe técnico - Backend Flask de Estación de Pedidos

## 1. Descripción breve

Estación de Pedidos es una aplicación orientada a restaurantes pequeños, negocios de comida rápida y emprendimientos gastronómicos que necesitan registrar pedidos, controlar inventario y revisar el historial de ventas de forma digital. El backend fue desarrollado en Flask y expone endpoints REST para administrar las tablas del sistema, procesar pedidos, descontar stock, registrar pagos, generar reportes y simular integraciones futuras.

La base de datos operativa se implementa en SQL mediante SQLite. El log de auditoría se implementa como almacenamiento documental NoSQL en formato JSONL, separando los datos transaccionales del registro de eventos.

## 2. Motivación

La propuesta responde a tres problemas principales: el registro manual de comandas, la falta de control digital de inventario y la ausencia de trazabilidad financiera. La digitalización permite disminuir errores de interpretación, acelerar la atención, controlar el stock en tiempo real y calcular ingresos relacionados con iniciativas sociales como las ollas comunes.

## 3. Requerimientos funcionales

- RF-01: Registrar pedidos seleccionando mesa y productos desde un catálogo visual.
- RF-02: Descontar inventario automáticamente por cada venta registrada.
- RF-03: Consultar historial de pedidos con totales y estados.
- RF-04: Administrar tablas mediante endpoints CRUD.
- RF-05: Registrar pagos y cambiar el estado del pedido.
- RF-06: Generar reportes de ventas, productos más vendidos, stock bajo, pedidos por estado y fondo social.
- RF-07: Registrar logs operativos en un almacenamiento NoSQL.
- RF-08: Exponer endpoints simulados para trabajos futuros: SUNAT, PedidosYa, Rappi y contabilidad.

## 4. Requerimientos no funcionales

- Rendimiento: las consultas principales deben responder de manera rápida en un entorno local o académico.
- Usabilidad: el frontend simple permite demostrar el flujo principal sin depender de herramientas externas.
- Escalabilidad: la arquitectura separa rutas CRUD, funcionalidad, reportes, trabajos futuros y logs.
- Mantenibilidad: las tablas permitidas se gestionan mediante metadatos centralizados.
- Trazabilidad: los eventos relevantes se almacenan en JSONL como documentos independientes.

## 5. Arquitectura

La arquitectura se divide en cuatro capas:

- Capa de presentación: frontend simple en HTML, CSS y JavaScript servido desde Flask en `/app`.
- Capa API: rutas Flask organizadas en Blueprints para CRUD, funcionalidad, reportes, trabajos futuros y logs.
- Capa de lógica de negocio: servicios para registrar pedidos, validar stock, descontar inventario, confirmar pagos y generar auditoría.
- Capa de persistencia: SQLite para datos relacionales y JSONL para log NoSQL.

## 6. Esquema de base de datos SQL

Tablas principales:

- `roles`: perfiles de acceso.
- `usuarios`: usuarios operativos del sistema.
- `categorias`: categorías del catálogo.
- `mesas`: mesas disponibles para atención.
- `productos`: productos o platos ofrecidos.
- `inventario`: stock por producto.
- `pedidos`: cabecera del pedido.
- `pedido_detalles`: productos incluidos en cada pedido.
- `transacciones`: pagos asociados a pedidos.
- `inventario_movimientos`: entradas, salidas y ajustes de stock.
- `fondos_sociales`: cálculo de aportes a ollas comunes.
- `integraciones`: registro de integraciones presentes o futuras.

Relaciones principales:

- Un usuario pertenece a un rol.
- Un producto pertenece a una categoría.
- Cada producto tiene un registro de inventario.
- Un pedido puede estar asociado a una mesa y a un usuario.
- Un pedido tiene múltiples detalles.
- Una transacción pertenece a un pedido.
- Los movimientos de inventario pueden asociarse a pedidos.
- El fondo social se calcula sobre pedidos pagados o registrados con aporte.

## 7. Endpoints CRUD

Todas las tablas cuentan con endpoints CRUD:

- `GET /api/<tabla>`
- `GET /api/<tabla>/<id>`
- `POST /api/<tabla>`
- `PUT /api/<tabla>/<id>`
- `PATCH /api/<tabla>/<id>`
- `DELETE /api/<tabla>/<id>`

## 8. Endpoints funcionales

- `POST /api/funcionalidad/pedidos`: registra un pedido, calcula total, descuenta inventario, registra pago y fondo social si corresponde.
- `PATCH /api/funcionalidad/pedidos/<id>/estado`: actualiza el estado del pedido.
- `POST /api/funcionalidad/pedidos/<id>/pago`: confirma el pago de un pedido.
- `POST /api/funcionalidad/inventario/ajuste`: registra entradas, salidas o ajustes de stock.
- `GET /api/funcionalidad/pedidos/<id>/auditoria`: muestra pedido, detalles, transacción, movimientos y fondo social.

## 9. Reportes

- `GET /api/reportes/ventas`: ventas totales, ticket promedio y aporte a ollas comunes.
- `GET /api/reportes/productos-mas-vendidos`: ranking de productos vendidos.
- `GET /api/reportes/stock-bajo`: productos con stock bajo o agotado.
- `GET /api/reportes/pedidos-por-estado`: pedidos agrupados por estado.
- `GET /api/reportes/fondo-social`: resumen de aportes destinados a ollas comunes.

## 10. Trabajos futuros

Se añadieron obligatoriamente los trabajos futuros solicitados:

- Integración con SUNAT para emisión automática de boletas y facturas electrónicas.
- Integración con PedidosYa para recibir pedidos externos de delivery.
- Integración con Rappi para automatizar pedidos externos.
- Integración contable para exportar ventas, impuestos y aportes sociales.

Estos endpoints están implementados como simulaciones funcionales para demostrar la arquitectura preparada para integraciones reales.

## 11. Pruebas y Postman

El proyecto incluye una colección Postman con endpoints CRUD, funcionales, reportes, logs y trabajos futuros. También incluye pruebas automatizadas con Pytest para validar salud de API, CRUD, creación de pedidos, reportes e integraciones futuras.

## 12. Repositorio

El repositorio debe subirse a GitHub con los comandos indicados en el README. Una vez creado, el enlace debe colocarse en este apartado:

Repositorio: `https://github.com/SebasULS/estacion-pedidos.git`

## Actualización: Autenticación OpenID Connect con Keycloak

Se agregó un módulo de autenticación basado en **OpenID Connect con Keycloak** (Identity Provider autoalojado, sin Docker). El objetivo es que el sistema no dependa únicamente de usuarios locales, sino que pueda autenticar usuarios mediante un realm de Keycloak y, luego, emitir un token local tipo **Bearer** para el consumo de endpoints API.

### Componentes agregados

- `app/auth.py`: utilidades OIDC, flujo PKCE, validación de `id_token` vía JWKS, generación, lectura e invalidación de tokens Bearer.
- `app/routes/auth.py`: endpoints REST para iniciar el login OIDC, recibir callback, intercambiar `code`, validar `id_token`, consultar usuario autenticado y probar endpoint protegido.
- `oauth_cuentas`: tabla SQL para vincular usuarios locales con cuentas Keycloak.
- `sesiones_api`: tabla SQL para registrar sesiones Bearer activas/cerradas y permitir logout real (incluye tokens de Keycloak para el cierre de sesión SSO).
- `docs/keycloak_api.md`: guía de instalación de Keycloak standalone y configuración de realm/client.
- `.env.example`: variables requeridas para Keycloak.

### Endpoints OIDC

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

### Arquitectura de seguridad

El flujo utiliza Keycloak como proveedor de identidad externo mediante Authorization Code Flow con PKCE S256. Después de validar el `id_token` contra el JWKS del realm (firma RS256, issuer, audience y expiración), el backend registra o actualiza el usuario en la base SQL y genera un token local firmado. El frontend o cliente API debe enviar dicho token en la cabecera:

```http
Authorization: Bearer <access_token>
```

El log de eventos de autenticación se mantiene en el archivo NoSQL JSONL, cumpliendo la condición de usar SQL para datos principales y NoSQL solo para registros operativos.

### Pruebas

Se agregaron pruebas para:

- Login demo API.
- Endpoint protegido con Bearer token.
- Rechazo de solicitudes sin token.
- Configuración OIDC sin exponer secretos.
- Cierre de sesión con invalidación del Bearer token.
- Generación de URL OIDC con PKCE S256.
- Búsqueda de productos por categoría.

Resultado validado:

```txt
12 passed
```


## Mejora del frontend con Vue.js

Como mejora de presentación y usabilidad, el frontend fue actualizado a **Vue.js 3**. La interfaz se mantiene servida desde Flask en `/app`, pero ahora opera como una SPA sencilla que consume la API REST del backend. Esta mejora permite manejar estados de pantalla, carrito de pedidos, filtros, reportes, autenticación con Keycloak y pruebas CRUD sin recargar la página.

La capa de presentación queda organizada en los siguientes archivos:

- `frontend/index.html`: estructura principal y plantillas Vue.
- `frontend/app.js`: estado reactivo, consumo de endpoints y lógica de interacción.
- `frontend/styles.css`: diseño visual responsivo.

El uso de Vue.js no modifica la arquitectura del backend. El sistema conserva la arquitectura por capas: presentación en Vue.js, API REST en Flask, persistencia principal en SQL/SQLite y log NoSQL en JSONL.

## Integración API SUNAT

Se añadió un módulo de facturación electrónica mediante API REST compatible con credenciales `personalId` + `personaToken`. Esta mejora desarrolla el trabajo futuro de integración con SUNAT, permitiendo emitir boletas y facturas electrónicas desde pedidos registrados o desde un payload manual. Los comprobantes se almacenan en SQL mediante la tabla `comprobantes_electronicos`, mientras que los eventos de emisión, consulta, anulación y errores se registran en el log NoSQL JSONL.

Endpoints principales:

- `GET /api/sunat/config`
- `POST /api/sunat/comprobantes`
- `POST /api/sunat/pedidos/<id_pedido>/boleta`
- `POST /api/sunat/pedidos/<id_pedido>/factura`
- `POST /api/sunat/comprobantes/<id_comprobante>/consultar`
- `POST /api/sunat/comprobantes/<id_comprobante>/anular`

El modo desarrollo se activa con `SUNAT_API_REAL=false`, lo que permite demostrar el flujo sin consumir credenciales reales. El modo real se activa con `SUNAT_API_REAL=true` y usa las variables `SUNAT_API_BASE_URL`, `SUNAT_PERSONAL_ID` y `SUNAT_PERSONA_TOKEN`.
