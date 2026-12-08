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

Pruebas y build del artefacto → generación y validación del SBOM → publicación de la imagen en Harbor → firma Cosign ligada al digest publicado → verificación de la firma y la attestation en GitHub Actions.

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

Como demostración complementaria, se ejecutó el ciclo CRUD contra la API en `127.0.0.1:8001`: creación (`201`), lectura (`200`), actualización (`200`), lectura actualizada (`200`), eliminación (`204`) y consulta final (`404`). El SKU de prueba se retiró del catálogo; las capturas secuenciales se incluyen con las evidencias del paquete final.

La aplicación utiliza capas de dominio, aplicación, API e infraestructura. El JSON se inicializa con los productos de ejemplo solo si todavía no existe; las altas posteriores se guardan en el archivo. No se usa una base de datos.

### GitHub Actions, Harbor y Cosign

El workflow separa la validación general (runner hospedado por GitHub) de la publicación (runner autohospedado etiquetado `harbor`). El job que accede a Harbor nunca se ejecuta directamente para eventos `pull_request`; esos cambios se validan en runners hospedados por GitHub. Sin embargo, el contenido que llegue a `main` mediante un `push` sí se ejecuta en el runner autohospedado y puede usar las credenciales del registro. Como el plan actual no permite proteger `main` en este repositorio privado, limitar los permisos de escritura a mantenedores de confianza y revisar los cambios antes de llevarlos a esa rama.

El job de publicación construye la imagen, genera y valida su SBOM CycloneDX, la publica en Harbor por HTTPS, la firma por digest con la identidad OIDC del workflow y adjunta una attestation del SBOM. Cosign verifica tanto la firma como la attestation. La firma keyless usa Sigstore/Rekor; no requiere almacenar una clave privada de firma en GitHub. El runner necesita salida de red hacia GitHub y Rekor, acceso al daemon Docker local y confianza en la CA de Harbor.

Antes de habilitar el job:

1. Configurar un runner autohospedado en el host con las etiquetas `self-hosted`, `linux`, `x64` y `harbor`. No instalarlo en la VM de Harbor.
2. Crear una cuenta robot de Harbor con permisos mínimos de lectura/escritura en `pin-catalog`.
3. Añadir en GitHub los secretos de repositorio `HARBOR_USERNAME` y `HARBOR_PASSWORD`. No poner credenciales en el YAML, el repositorio ni los logs.
4. Restringir el permiso de escritura del repositorio a mantenedores de confianza. El plan actual de GitHub no permite proteger `main` en este repositorio privado; por eso el job privilegiado se limita a eventos `push` en `main` y `workflow_dispatch` en `main`, y nunca corre para `pull_request`.

La ejecución remota [48000232463](https://github.com/afedele-devops/pin-proyecto-3-build-package-seguridad/actions/runs/48000232463) validó el flujo de extremo a extremo. La ejecución posterior [48057706801](https://github.com/afedele-devops/pin-proyecto-3-build-package-seguridad/actions/runs/48057706801) volvió a pasar e incluyó pruebas negativas: Cosign rechazó una identidad OIDC no autorizada y un digest alterado. El run publicó la imagen por digest, verificó firma y attestation CycloneDX y publicó el SBOM. El acceso a Rekor es público; la imagen sigue alojada en Harbor privado.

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

`make sbom` genera el SBOM CycloneDX de la imagen local en `artifacts/sbom/pin-catalog-api.cdx.json`. GitHub Actions genera SBOM para sus builds y los publica como artefactos de las ejecuciones.

### Entorno local con Terraform

Terraform administra el contenedor de la API y el volumen persistente `pin-catalog-data`; Harbor permanece gestionado por Docker Compose. El contenedor usa la imagen local `pin-catalog-api:local` y publica el puerto 8001 solo en `127.0.0.1` para evitar el conflicto con `penpot-mcp`, que ya usa el puerto 8000.

Terraform se aplicó con autorización. `GET http://127.0.0.1:8001/health` respondió `{"status":"ok"}`; un registro temporal sobrevivió al reinicio del contenedor y fue eliminado después. Un `terraform plan` posterior no mostró cambios. Harbor y la VM no se modificaron durante esta aplicación.

```bash
make docker-build
terraform -chdir=terraform init
terraform -chdir=terraform validate
terraform -chdir=terraform plan
```

Revisar el plan antes de aplicar. `terraform apply` crea el contenedor y el volumen en el daemon Docker local configurado en `unix:///var/run/docker.sock`; no despliega ni modifica Harbor. No aplicar cambios sin autorización. El estado local de Terraform no debe compartirse: está excluido por `.gitignore`. `terraform init` genera `.terraform.lock.hcl`; revisar y versionar ese archivo para fijar la versión del provider. Incluir en Git los archivos fuente de `terraform/` y el lockfile, pero nunca el directorio `.terraform/` ni el estado local.

## Entregables

- `Dockerfile` y artefacto construido.
- SBOM generado.
- Firma digital con Cosign.
- Publicación en Harbor/Nexus.
- Workflow `.yml` que valide firmas.
- Archivos Terraform para preparar el entorno básico.
- Documentación y evidencias de ejecución.
