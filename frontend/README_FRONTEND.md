# Frontend Vue.js - Estación de Pedidos

Este frontend fue mejorado usando **Vue.js 3** mediante CDN y se sirve directamente desde Flask. Ahora la pantalla OAuth aparece antes del panel principal:

```txt
http://localhost:8000/app
```

## Flujo de acceso

1. El usuario ingresa a `http://localhost:8000/app`.
2. La interfaz muestra primero la pantalla de autenticación OAuth.
3. El usuario puede iniciar con Google OAuth o usar el token demo para exposición.
4. Recién después de tener token Bearer válido se habilita el panel principal.

## Módulos incluidos

- Pantalla inicial de OAuth antes del dashboard.
- Dashboard operativo con KPIs rápidos.
- Mozo: catálogo visual, búsqueda de productos, carrito y registro de pedidos.
- Pedidos: historial, cambio de estado y auditoría del pedido.
- Inventario: stock actual, ajustes y movimientos.
- Pagos: confirmación de pago por efectivo, Yape, Plin, tarjeta o transferencia.
- Reportes: ventas, ticket promedio, fondo social, productos más vendidos, pedidos por estado y stock bajo.
- Integraciones: trabajos futuros con SUNAT, PedidosYa, Rappi y contabilidad.
- CRUD API: panel genérico para probar CRUD de todas las tablas.
- Logs NoSQL: visualización del log JSONL.
- OAuth: botón de Google OAuth, token demo para exposición y cierre de sesión.

## Archivos principales

```txt
frontend/index.html
frontend/app.js
frontend/styles.css
```

## Nota técnica

Se usa Vue.js por CDN para evitar instalar Node.js o compilar el frontend. La aplicación mantiene una arquitectura cliente-servidor: Vue.js consume la API REST desarrollada en Flask.

## Módulo Facturación SUNAT

Se agregó una vista Vue llamada **Facturación SUNAT**. Permite:

- Consultar la configuración de API SUNAT sin exponer tokens.
- Emitir boletas desde pedidos existentes.
- Emitir facturas desde pedidos existentes.
- Emitir comprobantes manuales con JSON.
- Consultar estado de comprobantes.
- Anular comprobantes.
- Visualizar documentos registrados en SQL.

El frontend llama a:

```txt
GET  /api/sunat/config
POST /api/sunat/comprobantes
POST /api/sunat/pedidos/<id_pedido>/boleta
POST /api/sunat/pedidos/<id_pedido>/factura
POST /api/sunat/comprobantes/<id_comprobante>/consultar
POST /api/sunat/comprobantes/<id_comprobante>/anular
```
