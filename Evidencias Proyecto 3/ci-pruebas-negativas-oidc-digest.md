# Evidencia - Rechazo de identidad OIDC y digest alterado

Las pruebas negativas muestran que la verificación requiere la identidad OIDC autorizada y el digest exacto de la imagen firmada.

## Identidad OIDC no autorizada

La verificación con una identidad de workflow no autorizada es rechazada:

![Log del rechazo de la identidad OIDC no autorizada](ci-rechazo-identidad-oidc.png)

## Digest alterado

La verificación de la imagen con un digest distinto del firmado es rechazada:

![Log del rechazo del digest alterado](ci-rechazo-digest-alterado.png)
