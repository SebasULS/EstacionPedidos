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

- En producción, Keycloak debe correr detrás de HTTPS (ya sea con un proxy inverso como Nginx o con una configuración más formal del servidor) y `KEYCLOAK_SERVER_URL`/`KEYCLOAK_REDIRECT_URI` deben apuntar a esas URLs HTTPS.
- El entorno Docker de este proyecto es solo para desarrollo y demo; en producción conviene usar una base persistente externa y un despliegue con HTTPS.
- Considera restringir el `Client authentication` y usar roles/scopes de Keycloak para mapear a los roles internos del sistema (`roles`, `id_rol`) en vez de asignar siempre el rol por defecto.
