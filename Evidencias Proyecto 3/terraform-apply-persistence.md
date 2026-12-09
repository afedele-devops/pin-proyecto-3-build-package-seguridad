# Evidencia - Despliegue de la API y persistencia con Terraform

Terraform descarga de Harbor la imagen fijada por el digest obligatorio `image_digest` y administra el contenedor `pin-catalog-api` y el volumen persistente `pin-catalog-data`. La API se publica únicamente en `127.0.0.1:8001`; dentro del contenedor escucha en el puerto `8000`.

## Verificación de firma y plan

Se verificaron la firma Cosign y la attestation CycloneDX para el digest `sha256:4b5b8d176e90d699c5a2a61bd9aa2a891584f17392dc23c6b21bc002d46d14b2`, y luego se generó el plan mediante `make terraform-deploy`. El plan propuso reemplazar la imagen y el contenedor; no propuso cambios al volumen:

```text
Plan: 2 to add, 0 to change, 2 to destroy.
```

Los dos recursos marcados para destrucción eran los recursos anteriores de contenedor e imagen que Terraform reemplaza. El plan se revisó antes de aplicarlo.

## Aplicación y comprobaciones

Terraform aplicó el plan aprobado:

```text
Apply complete! Resources: 2 added, 0 changed, 2 destroyed.
api_url = "http://127.0.0.1:8001"
catalog_volume = "pin-catalog-data"
```

Comprobaciones posteriores:

- `GET /health` respondió HTTP 200 con `{"status":"ok"}`.
- `GET /products` respondió HTTP 200 y devolvió 73 productos.
- El contenedor quedó en ejecución usando la imagen cuyo ID es `sha256:4b5b8d176e90d699c5a2a61bd9aa2a891584f17392dc23c6b21bc002d46d14b2`.
- Docker informó el digest de repositorio `harbor.test/pin-catalog/pin-catalog-api@sha256:4b5b8d176e90d699c5a2a61bd9aa2a891584f17392dc23c6b21bc002d46d14b2`.
- El volumen existente `pin-catalog-data` permaneció montado en `/data` tras el reemplazo del contenedor.
- Las credenciales, Cosign y el plan temporal se eliminaron al finalizar el script. El estado de Terraform y la imagen descargada se conservaron.

La [captura de Swagger UI](terraform-api-swagger.png) muestra visualmente la API disponible en `http://127.0.0.1:8001/docs`.
