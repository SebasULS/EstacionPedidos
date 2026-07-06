# Integración API SUNAT

## Objetivo

Emitir documentos electrónicos desde el backend Flask de **Estación de Pedidos**, usando una API REST compatible con credenciales `personalId` + `personaToken`. Esta mejora cubre el trabajo futuro de facturación electrónica planteado para el proyecto.

## Arquitectura

- **Frontend Vue.js**: pantalla `Facturación SUNAT` para emitir, consultar y anular comprobantes.
- **Backend Flask**: rutas `/api/sunat/*`, validación de payloads y conexión HTTP con proveedor externo.
- **SQL / SQLite**: tabla `comprobantes_electronicos` para persistir documentos.
- **NoSQL JSONL**: eventos de emisión, consulta, anulación y errores.

## Configuración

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

En modo real, la solicitud se envía con estos headers:

```http
personalId: <SUNAT_PERSONAL_ID>
personaToken: <SUNAT_PERSONA_TOKEN>
Authorization: Bearer <SUNAT_PERSONA_TOKEN>
```

## Endpoints

```http
GET  /api/sunat/config
POST /api/sunat/comprobantes
POST /api/sunat/pedidos/<id_pedido>/boleta
POST /api/sunat/pedidos/<id_pedido>/factura
GET  /api/sunat/comprobantes
GET  /api/sunat/comprobantes/<id_comprobante>
POST /api/sunat/comprobantes/<id_comprobante>/consultar
POST /api/sunat/comprobantes/<id_comprobante>/anular
```

## Ejemplo de emisión manual

```http
POST /api/sunat/comprobantes
Content-Type: application/json
```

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

## Ejemplo desde pedido

```http
POST /api/sunat/pedidos/1/boleta
Content-Type: application/json
```

```json
{
  "cliente": {
    "tipo_documento": "1",
    "numero_documento": "00000000",
    "nombre": "Cliente varios",
    "direccion": "Arequipa - Perú"
  }
}
```

## Nota de exposición

Para la presentación se recomienda usar `SUNAT_API_REAL=false`, porque demuestra el flujo completo sin depender de credenciales reales. Para producción, se reemplaza la URL base, rutas y tokens por los entregados por el proveedor de facturación electrónica.
