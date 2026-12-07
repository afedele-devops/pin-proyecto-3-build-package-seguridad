# PIN - Proyecto 3: Build & Package y seguridad en GitHub

Repositorio del Proyecto Integrador Final de la Diplomatura en DevOps.

## Objetivo

Construir un artefacto reproducible, generar su SBOM, firmarlo con Cosign, publicarlo en Harbor o Nexus y validar la firma desde un workflow de GitHub Actions.

## Herramientas

- Python con FastAPI para la aplicación base.
- GitHub Actions
- Docker
- Terraform
- Cosign
- CycloneDX o SPDX para el SBOM
- Harbor (opción local con Docker Compose) o Nexus

## Flujo previsto

Build del artefacto → generación del SBOM → firma con Cosign → publicación en el repositorio de artefactos → validación en GitHub Actions.

El workflow de CI/CD del proyecto se encuentra en `.github/workflows/ci.yml`.

La aplicación es una API pequeña en Python con FastAPI, organizada en capas y diseñada como artefacto de ejemplo para el flujo del proyecto.

## Aplicación de ejemplo

La API representa un catálogo JSON de más de 50 productos e insumos de una empresa importadora, distribuidora y ensambladora de computadoras, periféricos y mobiliario de oficina. En Docker, el archivo se guarda en `/data/products.json`, una ruta pensada para montarse en un volumen persistente.

- `GET /health`: estado básico de la API.
- `GET /products`: lista el catálogo.
- `GET /products/{sku}`: consulta un producto por SKU.
- `POST /products`: agrega un producto; rechaza SKU duplicados con HTTP 409.
- `PUT /products/{sku}`: actualiza el nombre y la categoría de un producto existente.
- `DELETE /products/{sku}`: elimina un producto existente.

La aplicación utiliza capas de dominio, aplicación, API e infraestructura. El JSON se inicializa con los productos de ejemplo solo si todavía no existe; las altas posteriores se guardan en el archivo. No se usa una base de datos.

### Ejecutar localmente

```bash
make setup
make run
```

Ejecutar `make test` para correr las pruebas. La documentación interactiva de FastAPI queda disponible en `/docs`. Las dependencias de ejecución están en `requirements.txt`; `requirements-dev.txt` añade las de pruebas.

### Construir y ejecutar con Docker

```bash
make docker-build
make sbom
make docker-run
```

`make docker-run` construye la imagen, crea el volumen si hace falta e inicia el contenedor en primer plano; detenerlo con `Ctrl+C`. También se puede ejecutar `make docker-build` por separado. El volumen conserva el JSON al eliminar y recrear el contenedor.

`make sbom` genera el SBOM CycloneDX de la imagen en `artifacts/sbom/pin-catalog-api.cdx.json`. El mismo archivo se publica como artefacto de ejecución en GitHub Actions.

## Entregables

- `Dockerfile` y artefacto construido.
- SBOM generado.
- Firma digital con Cosign.
- Publicación en Harbor/Nexus.
- Workflow `.yml` que valide firmas.
- Archivos Terraform para preparar el entorno básico.
- Documentación y evidencias de ejecución.
