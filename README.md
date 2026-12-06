# PIN - Proyecto 3: Build & Package y seguridad en GitHub

Repositorio del Proyecto Integrador Final de la Diplomatura en DevOps.

## Objetivo

Construir un artefacto reproducible, generar su SBOM, firmarlo con Cosign, publicarlo en Harbor o Nexus y validar la firma desde un workflow de GitHub Actions.

## Herramientas

- GitHub Actions
- Docker
- Terraform
- Cosign
- CycloneDX o SPDX para el SBOM
- Harbor (opción local con Docker Compose) o Nexus

## Flujo previsto

Build del artefacto → generación del SBOM → firma con Cosign → publicación en el repositorio de artefactos → validación en GitHub Actions.

El workflow inicial está en `.github/workflows/ci.yml`. Es una plantilla en progreso: sus pasos de build, SBOM y verificación de firma se completarán al definir e incorporar esos componentes.

## Entregables

- `Dockerfile` y artefacto construido.
- SBOM generado.
- Firma digital con Cosign.
- Publicación en Harbor/Nexus.
- Workflow `.yml` que valide firmas.
- Archivos Terraform para preparar el entorno básico.
- Documentación y evidencias de ejecución.

> Estado inicial: estructura y alcance del proyecto documentados. Los componentes se incorporarán y validarán durante el desarrollo.
