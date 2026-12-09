# Evidencia - Preparación del runner autohospedado para publicar

El runner de GitHub Actions se instaló en el host `antonio-MINI-S`, no en la VM que aloja Harbor. Desde el host puede acceder al registro por la red privada y ejecutar el job de publicación del workflow.

## Creación del usuario y preparación del directorio

Se creó el usuario de servicio `ghrunner`, se agregó al grupo Docker y se preparó su directorio de trabajo:

```bash
if ! id -u ghrunner >/dev/null 2>&1; then
  sudo useradd --create-home --shell /bin/bash ghrunner
fi
sudo usermod -aG docker ghrunner
sudo install -d -o ghrunner -g ghrunner -m 0750 /home/ghrunner/actions-runner
```

El usuario del runner necesita acceso al daemon Docker para construir, publicar y verificar imágenes. Pertenecer al grupo `docker` otorga privilegios elevados en el host, por lo que el runner se reserva para trabajos de confianza.

## Instalación y registro en GitHub

Se descargó la versión `2.338.2` del runner de Linux x64 desde GitHub, se extrajo en `/home/ghrunner/actions-runner` y se instalaron sus dependencias del sistema:

```bash
sudo -u ghrunner curl -fL \
  https://github.com/actions/runner/releases/download/v2.338.2/actions-runner-linux-x64-2.338.2.tar.gz \
  -o /home/ghrunner/actions-runner/runner.tar.gz

sudo -u ghrunner tar -xzf /home/ghrunner/actions-runner/runner.tar.gz \
  -C /home/ghrunner/actions-runner
sudo -u ghrunner rm /home/ghrunner/actions-runner/runner.tar.gz
sudo /home/ghrunner/actions-runner/bin/installdependencies.sh
```

El token de registro se obtuvo mediante GitHub CLI, se usó para registrar el runner en el repositorio y se eliminó de la variable de entorno al terminar. No se incluye su valor:

```bash
RUNNER_TOKEN="$(gh api --method POST \
  repos/afedele-devops/pin-proyecto-3-build-package-seguridad/actions/runners/registration-token \
  --jq .token)"

sudo -u ghrunner -- bash -c '
  cd /home/ghrunner/actions-runner &&
  exec ./config.sh \
    --url https://github.com/afedele-devops/pin-proyecto-3-build-package-seguridad \
    --token "$1" \
    --name pin-host-harbor \
    --labels harbor \
    --work _work \
    --unattended
' _ "$RUNNER_TOKEN"

unset RUNNER_TOKEN
```

El runner quedó registrado como `pin-host-harbor`, con la etiqueta `harbor` además de las etiquetas estándar de runner autohospedado.

## Servicio y uso en el workflow

El runner se instaló y arrancó como servicio de systemd:

```bash
sudo bash -c 'cd /home/ghrunner/actions-runner && ./svc.sh install ghrunner'
sudo bash -c 'cd /home/ghrunner/actions-runner && ./svc.sh start'
sudo bash -c 'cd /home/ghrunner/actions-runner && ./svc.sh status'
```

El servicio quedó activo. En el workflow, el job de publicación selecciona este runner mediante las etiquetas `self-hosted`, `linux`, `x64` y `harbor`; la validación general se ejecuta en un runner hospedado por GitHub. El job con acceso a Harbor y permisos OIDC se limita a `push` a `main` o ejecución manual sobre `main`, y no se ejecuta en pull requests.
