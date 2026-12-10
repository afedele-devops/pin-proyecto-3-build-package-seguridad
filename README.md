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

Versiones comprobadas en el entorno de trabajo: Python 3.14.4 en el host y Python 3.12 en CI; Docker Engine/CLI 29.9.2; Terraform 1.16.2; GNU Make 4.4.1; Syft `v1.57.2`. CI instala Cosign con `sigstore/cosign-installer@v4.1.4`; el script local descarga temporalmente Cosign `v3.1.6` y comprueba su SHA-256.

## Pasos para reproducir el flujo completo

1. **Preparar y probar la aplicación** siguiendo [Ejecutar localmente](#ejecutar-localmente).
2. **Construir la imagen y generar el SBOM** según [Construir y ejecutar con Docker](#construir-y-ejecutar-con-docker).
3. **Publicar, firmar y verificar la imagen en CI**; el flujo y sus requisitos están en [GitHub Actions, Harbor y Cosign](#github-actions-harbor-y-cosign). El workflow se ejecuta para `push` a `main` o `workflow_dispatch` en `main`; los `pull_request` no publican en Harbor.
4. **Desplegar el digest verificado** mediante [Terraform](#entorno-local-con-terraform). El script verifica firma y attestation, presenta el plan y requiere escribir `APPLY` para ejecutarlo.
5. **Comprobar la API y la persistencia** con la [evidencia del despliegue](Evidencias%20Proyecto%203/terraform-apply-persistence.md) y revisar la [demostración CRUD](Evidencias%20Proyecto%203/demo-crud-api.md). El resto de las capturas y registros está en el [índice de evidencias](Evidencias%20Proyecto%203/README.md).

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

Como demostración complementaria, se consultó el catálogo y se ejecutó el ciclo CRUD contra la API en `127.0.0.1:8001`: listado (`200`), creación (`201`), lectura (`200`), actualización (`200`), lectura actualizada (`200`), eliminación (`204`) y consulta final (`404`). El SKU de prueba se retiró del catálogo. El detalle paso a paso y las siete capturas están en [`Evidencias Proyecto 3/demo-crud-api.md`](Evidencias%20Proyecto%203/demo-crud-api.md).

La aplicación utiliza capas de dominio, aplicación, API e infraestructura. El JSON se inicializa con los productos de ejemplo solo si todavía no existe; las altas posteriores se guardan en el archivo. No se usa una base de datos.

### GitHub Actions, Harbor y Cosign

El workflow separa la validación general (runner hospedado por GitHub) de la publicación (runner autohospedado etiquetado `harbor`). El job que accede a Harbor nunca se ejecuta directamente para eventos `pull_request`; esos cambios se validan en runners hospedados por GitHub. Sin embargo, el contenido que llegue a `main` mediante un `push` sí se ejecuta en el runner autohospedado y puede usar las credenciales del registro. Como el plan actual no permite proteger `main` en este repositorio privado, limitar los permisos de escritura a mantenedores de confianza y revisar los cambios antes de llevarlos a esa rama.

El job de publicación construye la imagen, genera y valida su SBOM CycloneDX, la publica en Harbor por HTTPS, la firma por digest con la identidad OIDC del workflow y adjunta una attestation del SBOM. Cosign verifica tanto la firma como la attestation. La firma keyless usa Sigstore/Rekor; no requiere almacenar una clave privada de firma en GitHub. El runner necesita salida de red hacia GitHub y Rekor, acceso al daemon Docker local y confianza en la CA de Harbor.

Antes de habilitar el job:

1. Configurar un runner autohospedado en el host con las etiquetas `self-hosted`, `linux`, `x64` y `harbor`. No instalarlo en la VM de Harbor.
2. Crear una cuenta robot de Harbor con permisos mínimos de lectura/escritura en `pin-catalog`.
3. Añadir en GitHub los secretos de repositorio `HARBOR_USERNAME` y `HARBOR_PASSWORD`. No poner credenciales en el YAML, el repositorio ni los logs.
4. Restringir el permiso de escritura del repositorio a mantenedores de confianza. El plan actual de GitHub no permite proteger `main` en este repositorio privado; por eso el job privilegiado se limita a eventos `push` en `main` y `workflow_dispatch` en `main`, y nunca corre para `pull_request`.

Las ejecuciones exitosas del workflow validaron el flujo de extremo a extremo e incluyeron pruebas negativas: Cosign rechazó una identidad OIDC no autorizada y un digest alterado. CI publicó la imagen por digest, verificó firma y attestation CycloneDX y publicó el SBOM. El acceso a Rekor es público; la imagen sigue alojada en Harbor privado. Las capturas de ambos jobs y de las pruebas negativas están en [`Evidencias Proyecto 3/`](Evidencias%20Proyecto%203/README.md).

#### Red local de Harbor

La VM usa la red NAT `default` de libvirt en `virbr0`, con la IP reservada `192.168.122.50`; el host resuelve `harbor.test` a esa dirección. HTTPS usa el puerto `443`; HTTP `8080` redirige a HTTPS. Las pruebas desde un teléfono conectado a la Wi‑Fi no alcanzaron ninguno de esos puertos y el router no tiene reenvíos para ellos. La red NAT `default` permite comunicación entre sus máquinas virtuales: por eso el alcance probado es que Harbor no está publicado en la LAN/Internet, no un aislamiento absoluto entre huéspedes virtuales. La captura de la publicación inicial por HTTP con `admin` documenta una etapa previa, no el flujo final de CI por HTTPS con cuenta robot.

#### Verificación de la firma local con clave pública

La publicación inicial también se firmó con una clave local protegida. La clave pública [`cosign.pub`](cosign.pub) permite verificar esa firma para el digest original:

```bash
IMAGE='harbor.test:8080/pin-catalog/pin-catalog-api@sha256:86d03b2bc181e563876b37ceed63ab30913d3991d46361b5a6b8086b8adc2875'
cosign verify \
  --key cosign.pub \
  --insecure-ignore-tlog=true \
  --allow-http-registry=true \
  "$IMAGE"
```

Esta verificación corresponde a la firma local del digest `86d03b…`; se omite la verificación de transparencia para esa firma. No es una firma keyless ni la imagen actualmente desplegada. El digest `4b5b8d…` desplegado por Terraform se verificó aparte con la identidad OIDC de CI y su attestation CycloneDX. La clave privada y su frase de paso no forman parte del repositorio.

### Ejecutar localmente

Desde la raíz del proyecto, con Python 3 y GNU Make instalados:

1. Crear el entorno virtual e instalar las dependencias:
   ```bash
   make setup
   ```
2. Ejecutar las pruebas:
   ```bash
   make test
   ```
3. Iniciar la API en modo desarrollo:
   ```bash
   make run
   ```
   El servidor queda en primer plano y se detiene con `Ctrl+C`.

La API queda disponible en `http://127.0.0.1:8000`; la documentación interactiva está en [`http://127.0.0.1:8000/docs`](http://127.0.0.1:8000/docs) y el estado se consulta en [`http://127.0.0.1:8000/health`](http://127.0.0.1:8000/health).

En esta modalidad, el catálogo se guarda por defecto en `data/products.json`. Las operaciones que crean, actualizan o eliminan productos modifican ese archivo local.

Las dependencias de ejecución están en `requirements.txt`; `requirements-dev.txt` añade las dependencias de pruebas.

### Construir y ejecutar con Docker

#### Construir la imagen

```bash
make docker-build
```

Construye la imagen local `pin-catalog-api:local`.

#### Generar el SBOM local

```bash
make sbom
```

Genera el SBOM CycloneDX en `artifacts/sbom/pin-catalog-api.cdx.json`. Este objetivo también ejecuta `make docker-build` antes de analizar la imagen.

#### Ejecutar la aplicación en Docker

```bash
make docker-run
```

Este objetivo construye la imagen, crea el volumen local `pin-catalog-data-local` si hace falta e inicia el contenedor `pin-catalog-api-local` en primer plano, publicado en `http://127.0.0.1:8000`. Detenerlo con `Ctrl+C`. El volumen local conserva el catálogo al eliminar y recrear el contenedor; es independiente del contenedor y volumen `pin-catalog-api`/`pin-catalog-data` que administra Terraform.

El paquete también incluye `artifacts/sbom/pin-catalog-api-4b5b8d.cdx.json`, generado y validado contra el digest desplegado, y la imagen Docker exportada en `artifacts/images/pin-catalog-api-4b5b8d.tar`.

#### Cargar la imagen incluida

```bash
docker load --input artifacts/images/pin-catalog-api-4b5b8d.tar
```

Docker la carga con la etiqueta `pin-catalog-api:release-4b5b8d`. Para comprobar su identidad y sus referencias:

```bash
docker image inspect pin-catalog-api:release-4b5b8d
```

El campo `Id` y el `RepoDigest` de Harbor deben corresponder al digest desplegado: `sha256:4b5b8d176e90d699c5a2a61bd9aa2a891584f17392dc23c6b21bc002d46d14b2`.

GitHub Actions también genera el SBOM de sus builds y lo publica como artefacto de la ejecución.

### Entorno local con Terraform

Terraform descarga desde Harbor y despliega por digest la imagen verificada por CI. El digest se recibe mediante la variable `image_digest`; el provider Docker administra el contenedor y el volumen persistente `pin-catalog-data`. Harbor sigue gestionado por Docker Compose. El puerto 8001 queda publicado solo en `127.0.0.1`. Se aplicó y verificó la imagen `sha256:4b5b8d176e90d699c5a2a61bd9aa2a891584f17392dc23c6b21bc002d46d14b2`; responde el endpoint de salud, el catálogo lista 73 productos y el volumen está montado en `/data`. La evidencia detallada está en [`Evidencias Proyecto 3/terraform-apply-persistence.md`](Evidencias%20Proyecto%203/terraform-apply-persistence.md).

Para ejecutar el flujo local, el host debe resolver `harbor.test` y confiar en la CA de Harbor. El script [`scripts/deploy-harbor-image.sh`](scripts/deploy-harbor-image.sh) crea una configuración temporal de Docker, solicita interactivamente el usuario y la contraseña de una cuenta robot con permiso de descarga, y pasa explícitamente el archivo `config.json` al provider de Terraform. Docker almacena la credencial sin cifrar en ese archivo temporal mientras se ejecuta el script; el directorio tiene permisos restrictivos y se elimina al terminar. El script también descarga Cosign `v3.1.6` en un directorio temporal y comprueba su SHA-256. Luego verifica la firma y la attestation del digest indicado, genera y muestra el plan y solo ejecuta `apply` si se escribe `APPLY`. Utiliza el mismo plan revisado para aplicar y elimina la configuración, Cosign y el archivo de plan temporales al terminar, incluso ante errores. No guarda credenciales en Terraform ni en el repositorio.

```bash
make terraform-deploy \
  IMAGE_DIGEST=sha256:4b5b8d176e90d699c5a2a61bd9aa2a891584f17392dc23c6b21bc002d46d14b2
```

El digest mostrado es el desplegado y comprobado en esta entrega. Para desplegar otra versión, reemplazarlo por el digest verificado que se quiera usar. El script no elimina el estado de Terraform ni la imagen descargada por Docker: ambos son datos persistentes del despliegue. El estado local no debe compartirse y está excluido por `.gitignore`. Incluir en Git los archivos fuente de `terraform/` y `.terraform.lock.hcl`, nunca el directorio `.terraform/` ni el estado local.

## Contenido de la entrega

### Artefactos

- **Imagen:** [`Dockerfile`](Dockerfile) y [exportación Docker del digest desplegado](artifacts/images/pin-catalog-api-4b5b8d.tar).
- **SBOM:** [CycloneDX del digest desplegado](artifacts/sbom/pin-catalog-api-4b5b8d.cdx.json) y [SBOM de la imagen local](artifacts/sbom/pin-catalog-api.cdx.json).

### Seguridad y publicación

- **Firma y attestation:** la firma OIDC y la attestation CycloneDX están asociadas en Harbor a `harbor.test/pin-catalog/pin-catalog-api@sha256:4b5b8d176e90d699c5a2a61bd9aa2a891584f17392dc23c6b21bc002d46d14b2`. 
- Su verificación se documenta en la [cronología](Evidencias%20Proyecto%203/cronologia-implementacion.md).
- La clave pública [`cosign.pub`](cosign.pub) corresponde solo a la firma local histórica.
- **Publicación en Harbor:** los comandos, el resultado y las evidencias del flujo de CI también están en la [cronología](Evidencias%20Proyecto%203/cronologia-implementacion.md).

### Automatización e infraestructura

- **CI:** [workflow de GitHub Actions](.github/workflows/ci.yml), que construye la imagen, genera y valida el SBOM, publica la imagen y verifica la firma y la attestation.
- **Terraform:** [`terraform/main.tf`](terraform/main.tf), [`terraform/.terraform.lock.hcl`](terraform/.terraform.lock.hcl) y el [script de despliegue](scripts/deploy-harbor-image.sh).

### Documentación y evidencias

- [Índice de evidencias](Evidencias%20Proyecto%203/README.md), con la cronología y los documentos de detalle.

Disparar
