# Guía breve para presentación

## Funcionamiento a mostrar

1. Abrir `http://localhost:8000/app`.
2. Mostrar catálogo visual de productos.
3. Seleccionar una mesa y añadir productos al pedido.
4. Registrar el pedido y verificar que el inventario disminuye.
5. Revisar historial de pedidos.
6. Mostrar reportes: ventas, ticket promedio, fondo social y productos más vendidos.
7. Mostrar trabajos futuros: SUNAT, PedidosYa, Rappi y contabilidad.
8. Abrir Postman y ejecutar algunos endpoints CRUD y funcionales.

## Aportes sugeridos por integrante

- Abimael Frontado: arquitectura backend Flask, estructura de rutas y conexión SQL.
- Piero Delgado: modelo de base de datos, endpoints CRUD y seed de datos.
- Hugo Diaz: lógica funcional de pedidos, inventario, pagos y reportes.
- Sebastian Castro: frontend simple, colección Postman, pruebas y documentación.

## Porcentaje de código desarrollado con IA

Sugerencia para declarar en clase:

- Código desarrollado con apoyo de IA: 20%.
- Código revisado, adaptado, probado y explicado por el equipo: 80%.

## Actualización OIDC (Keycloak) para mostrar

1. En el frontend, presionar **Token demo API** para generar un Bearer token sin depender de un servidor Keycloak real.
2. En Postman, ejecutar `POST /api/auth/demo-login`; el test guarda automáticamente `access_token` en el ambiente.
3. Ejecutar `GET /api/auth/me` y `GET /api/auth/protegido` usando `Authorization: Bearer {{access_token}}`.
4. Explicar que el flujo real con Keycloak se configura con `KEYCLOAK_SERVER_URL`, `KEYCLOAK_REALM`, `KEYCLOAK_CLIENT_ID` y `KEYCLOAK_CLIENT_SECRET` en `.env`, y que Keycloak corre standalone (`bin/kc.sh start-dev`) sin necesidad de Docker.
5. Mostrar que la tabla `oauth_cuentas` queda en SQL y los eventos de login se registran en el log NoSQL JSONL.


## Punto adicional para exposición: Frontend Vue.js

Durante la demostración se debe abrir:

```txt
http://localhost:8000/app
```

Indicar que la interfaz fue mejorada con Vue.js para evitar recargas completas de página y facilitar la interacción con los módulos de pedidos, inventario, pagos, reportes, Keycloak, CRUD API y trabajos futuros.
