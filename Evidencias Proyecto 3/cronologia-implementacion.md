# Cronología de implementación y evidencias - Proyecto 3

Este documento reúne, en orden cronológico, las evidencias del Proyecto 3: creación de la aplicación de prueba, preparación de Harbor, publicación y firma de la imagen, validación del flujo de CI y despliegue de la API. Cada etapa enlaza con el código, las capturas y los registros correspondientes.

## 1. Aplicación de prueba

La aplicación representa el catálogo inicial JSON con 72 productos de ejemplo organizados en ocho categorías, para una empresa dedicada a la importación, distribución y ensamblaje de computadoras, periféricos y mobiliario de oficina. Se eligieron Python y FastAPI para implementar rápidamente una API HTTP pequeña y comprobable; FastAPI aporta además validación de datos y documentación OpenAPI automática. Se organizó en capas inspiradas en Clean Architecture para separar las capas de dominio, casos de uso, API e infraestructura. Incluye endpoints de salud y operaciones CRUD completas para la gestión de los productos.

- [`app/main.py`](../app/main.py): inicialización de FastAPI y conexión con el repositorio JSON.
- [`Dockerfile`](../Dockerfile): definición de la imagen de la aplicación.
- [`tests/api/test_endpoints.py`](../tests/api/test_endpoints.py): pruebas de los endpoints principales.

**Resultado:** quedó definido el artefacto de aplicación que se construiría, inventariaría con un SBOM, firmaría y publicaría en las siguientes etapas.

## 2. Puesta en marcha de Harbor

**Harbor local**

- [`harbor-login.png`](harbor-login.png): acceso a la interfaz de Harbor.
- [`harbor-health.png`](harbor-health.png): respuesta de salud del servicio.
- [`harbor-project-creation.png`](harbor-project-creation.png) y [`harbor-project-created.png`](harbor-project-created.png): creación y confirmación del proyecto `pin-catalog`.

**Resultado:** Harbor quedó operativo y con un proyecto privado donde alojar la imagen.

## 3. Primera publicación y firma local

En esta etapa se trabajó en la VM Linux `harbor-cosign`, accedida por SSH desde el equipo local `antonio-MINI-S`. La VM aloja la instancia local de Harbor (`harbor.test:8080`) y Docker; no es el runner de GitHub Actions. Allí se cargó y publicó la imagen de ejemplo y se generó el par de claves local de Cosign.

- [`harbor-image-pushed.png`](harbor-image-pushed.png): comandos de carga y publicación inicial de la imagen en Harbor.
- [`cosign-keypair-created.png`](cosign-keypair-created.png): generación del par de claves de Cosign.
- [`cosign-signature-verified.png`](cosign-signature-verified.png): firma y verificación local asociadas al digest.
- [`cosign-tree.png`](cosign-tree.png): árbol del artefacto de firma Cosign asociado en Harbor a esta imagen.

**Resultado:** se comprobó el flujo de publicación y firma local con un par de claves de Cosign. La firma keyless mediante identidad OIDC corresponde a una etapa posterior y se ejecuta en el workflow de CI.

**Alcance de `harbor-image-pushed.png`:** documenta la publicación inicial por HTTP (`harbor.test:8080`) con la cuenta `admin`; no representa la configuración final de CI. Para la publicación automatizada se configuraron HTTPS y una cuenta robot con permisos limitados, como se describe en las etapas siguientes.

## 4. Evidencia de firma en Harbor y publicación reproducible

Tras comprobar la firma local, se revisó cómo quedan la imagen y su artefacto de firma asociados a un digest en el proyecto privado de Harbor. Esta etapa también reúne los comandos y el resultado de publicación, para relacionar la acción de push con el contenido que quedó disponible en el registro.

- [`harbor-image-signed.png`](harbor-image-signed.png) y [`harbor-image-digest-signature-artifact.png`](harbor-image-digest-signature-artifact.png): imagen y artefactos de firma visibles en Harbor, asociados al digest.
- [`harbor-artefactos-firmados.png`](harbor-artefactos-firmados.png): vista recortada del proyecto y sus artefactos de firma en Harbor.
- [`harbor-push-commands.png`](harbor-push-commands.png) y [`harbor-push-result.png`](harbor-push-result.png): comandos de publicación y resultado/digest devuelto por el registro.

**Advertencia de alcance:** estas capturas corresponden a la publicación inicial por HTTP y al digest local histórico `sha256:86d03b…`. No son evidencia de la publicación final HTTPS con cuenta robot ni de la firma OIDC de CI. El digest final `sha256:4b5b8d…` y su verificación OIDC se documentan en las secciones posteriores.

**Resultado:** la imagen quedó publicada en el proyecto privado de Harbor y el digest permite identificar el contenido asociado al artefacto de firma. Los comandos y el resultado del push respaldan la publicación reproducible.

## 5. Verificación del acceso y preparación del publicador CI

Esta etapa prepara el acceso seguro a Harbor y el publicador de CI. Harbor se mantiene privado y solo es accesible desde el host a través de la NAT de libvirt, por lo que un runner hospedado por GitHub no puede llegar al registro. El workflow usa ese runner hospedado para validar, construir y generar el SBOM, y reserva la publicación para `pin-host-harbor`, el runner autohospedado en el host. TLS protege la conexión HTTPS entre este runner y Harbor; la huella SSH se obtiene desde la consola de la VM y se compara con la que presenta el servidor al conectar desde el host, para verificar por separado la identidad de la VM administrada.

El certificado de `harbor.test`, firmado por la CA local confiada por el host, autentica el servicio y cifra las credenciales y los datos durante la publicación. La huella SSH es independiente: no sustituye ni verifica el certificado TLS de Harbor.

El detalle de la emisión del certificado, la instalación de la CA en el host y las pruebas HTTPS está en [`tls-harbor-ca-certificado.md`](tls-harbor-ca-certificado.md).

- [`vm-ssh-host-key-fingerprint.png`](vm-ssh-host-key-fingerprint.png): la huella SSH del host coincide con la registrada para la VM.
- [`harbor-robot-habilitado.png`](harbor-robot-habilitado.png): robot del proyecto habilitado.
- [`harbor-robot-permisos-pull-push.png`](harbor-robot-permisos-pull-push.png): permisos limitados a lectura y publicación (`Pull`/`Push`) del repositorio.
- [`github-actions-secretos-configurados.png`](github-actions-secretos-configurados.png): nombres de secretos de GitHub Actions configurados para las credenciales del registro.

La preparación del runner autohospedado `pin-host-harbor` y su configuración como publicador se documenta en [`runner-autohospedado-publicador-ci.md`](runner-autohospedado-publicador-ci.md). El runner aporta el entorno de ejecución y el acceso de red a Harbor; la cuenta robot aporta las credenciales de máquina con permisos limitados que CI usa para autenticarse al publicar.

**Resultado:** se verificó la identidad SSH de la VM, se habilitó la confianza TLS del host hacia Harbor y quedaron preparados el runner autohospedado y la identidad robot de permisos acotados para la publicación desde CI.

## 6. Integración y validación remota de CI

El workflow distribuye las tareas entre dos runners según el acceso requerido. El runner hospedado ejecuta las pruebas, construye la imagen y genera y valida el SBOM CycloneDX. El runner autohospedado, que puede acceder al Harbor privado desde el host, publica la imagen por HTTPS, la firma mediante OIDC y verifica la firma y la attestation asociada al SBOM. Las capturas documentan una ejecución completa del flujo.

**Evidencias de la ejecución**

1. [`ci-run-resumen-exitoso.png`](ci-run-resumen-exitoso.png): resumen del workflow en estado *Success*, con los dos jobs exitosos y dos artefactos producidos.
2. [`ci-run-validacion-hosted.png`](ci-run-validacion-hosted.png): registro de pasos completados del job hospedado, incluidas las pruebas, la construcción de la imagen y la generación, validación y publicación del SBOM.
3. [`ci-run-publicacion-firma-verificacion.png`](ci-run-publicacion-firma-verificacion.png): registro de pasos completados del job de publicación: autenticación HTTPS en Harbor, publicación de la imagen, firma OIDC, asociación del SBOM y verificaciones de firma y attestation.

**Resultado:** las capturas muestran que ambos jobs finalizaron correctamente y que el workflow produjo dos artefactos. El registro de pasos documenta la secuencia de validación y generación del SBOM, seguida por la autenticación en Harbor, la publicación y firma de la imagen y las verificaciones configuradas.

## 7. Pruebas negativas de seguridad y despliegue de la API

Las pruebas negativas de CI confirmaron que Cosign rechaza una firma válida cuando se presenta una identidad OIDC distinta de la esperada y que también rechaza un digest alterado. La verificación exige, por tanto, tanto la identidad autorizada como la correspondencia exacta con el contenido firmado. Los extractos de los logs están en [`ci-pruebas-negativas-oidc-digest.md`](ci-pruebas-negativas-oidc-digest.md).

Terraform recibió el digest `sha256:4b5b8d176e90d699c5a2a61bd9aa2a891584f17392dc23c6b21bc002d46d14b2`, verificó la imagen publicada en Harbor y reemplazó el contenedor. El volumen persistente se conservó; después del despliegue, la API respondió correctamente en `/health` y el catálogo devolvió 73 productos. El plan y las comprobaciones están documentados en [`terraform-apply-persistence.md`](terraform-apply-persistence.md).

## 8. Demostración funcional CRUD

Como evidencia complementaria de que la imagen es una aplicación mínima pero funcional, se consultó el catálogo (`GET /products`, `200`) y luego se ejecutó el ciclo `POST → GET → PUT → GET → DELETE → GET` contra la API Terraform en `127.0.0.1:8001`. Las respuestas del ciclo fueron `201`, `200`, `200`, `200`, `204` y `404`, respectivamente; se utilizó un SKU temporal y se confirmó que quedó eliminado. [`demo-crud-api.md`](demo-crud-api.md) documenta la consulta y el ciclo completo. Esta demostración amplía la funcionalidad visible, sin sustituir ni alterar el propósito de build, SBOM, firma y publicación del Proyecto 3.

## Resultado respaldado por la secuencia

La evidencia muestra la progresión desde la aplicación de prueba y Harbor operativo hasta la publicación y firma de la imagen, la generación y validación del SBOM, la automatización de CI y el despliegue con Terraform por digest. Las pruebas negativas comprobaron el rechazo de identidades y digests no autorizados. La API desplegada responde correctamente y conserva el volumen persistente; también cuenta con una demostración CRUD funcional.
