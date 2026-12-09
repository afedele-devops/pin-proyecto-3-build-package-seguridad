# Evidencia - Demostración CRUD de la API

**Fecha:** 8 de diciembre de 2026

**Destino:** API Terraform en `http://127.0.0.1:8001`; documentación Swagger en `/docs`.
**SKU temporal:** `DEMO-CRUD-EVIDENCE-20261208`.

Se consultó primero el catálogo y luego se ejecutó el ciclo completo contra la API real. Las capturas `16`–`22` muestran Swagger UI junto con el método, ruta y respuesta HTTP de cada solicitud:

Las capturas son tomas directas de Swagger UI, encuadradas para mostrar los parámetros o el cuerpo enviado junto con la respuesta real del servidor; no tienen recuadros ni anotaciones superpuestas.

| Paso | Operación | Resultado |
|---|---|---|
| [`crud-00-list-catalog.png`](crud-00-list-catalog.png) | `GET /products` | `200 OK`; catálogo inicial listado. |
| [`crud-01-create.png`](crud-01-create.png) | `POST /products` | `201 Created`; producto creado. |
| [`crud-02-read.png`](crud-02-read.png) | `GET /products/{sku}` | `200 OK`; datos originales leídos. |
| [`crud-03-update.png`](crud-03-update.png) | `PUT /products/{sku}` | `200 OK`; nombre y categoría actualizados. |
| [`crud-04-read-updated.png`](crud-04-read-updated.png) | `GET /products/{sku}` | `200 OK`; se confirma el contenido actualizado. |
| [`crud-05-delete.png`](crud-05-delete.png) | `DELETE /products/{sku}` | `204 No Content`; producto eliminado. |
| [`crud-06-read-after-delete.png`](crud-06-read-after-delete.png) | `GET /products/{sku}` | `404 Not Found`; confirma que ya no existe. |

`GET /health` respondió `200 OK` con `{"status":"ok"}` antes del ciclo. El SKU se verificó como inexistente antes de crearlo; el ciclo terminó con su eliminación confirmada. No quedó ningún registro de demostración en el catálogo.

Esta demostración es complementaria a la consigna principal del Proyecto 3: evidencia que la imagen de ejemplo publicada y firmada contiene una API operativa con operaciones CRUD, además del flujo de build, SBOM y firma.
