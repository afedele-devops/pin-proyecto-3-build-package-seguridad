#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

readonly HARBOR_HOST="harbor.test"
readonly IMAGE_REPOSITORY="harbor.test/pin-catalog/pin-catalog-api"
readonly WORKFLOW_IDENTITY="https://github.com/afedele-devops/pin-proyecto-3-build-package-seguridad/.github/workflows/ci.yml@refs/heads/main"
readonly OIDC_ISSUER="https://token.actions.githubusercontent.com"
readonly COSIGN_VERSION="v3.1.6"

usage() {
  echo "Uso: $0 sha256:<64 caracteres hexadecimales>" >&2
}

if [[ $# -ne 1 || ! "$1" =~ ^sha256:[a-f0-9]{64}$ ]]; then
  usage
  exit 2
fi

for command in curl sha256sum awk docker terraform; do
  if ! command -v "$command" >/dev/null 2>&1; then
    echo "Falta un requisito: $command" >&2
    exit 1
  fi
done

if [[ ! -t 0 ]]; then
  echo "Ejecuta este script desde una terminal interactiva." >&2
  exit 1
fi

case "$(uname -m)" in
  x86_64) cosign_arch="amd64" ;;
  aarch64|arm64) cosign_arch="arm64" ;;
  *)
    echo "Arquitectura no soportada para Cosign: $(uname -m)" >&2
    exit 1
    ;;
esac

temp_base="${TMPDIR:-/tmp/terraform}"
mkdir -p "$temp_base"
work_dir="$(mktemp -d "$temp_base/pin-terraform.XXXXXX")"
export DOCKER_CONFIG="$work_dir/docker-config"
mkdir -m 700 "$DOCKER_CONFIG"
plan_file="$work_dir/terraform.tfplan"

cleanup() {
  unset HARBOR_PASSWORD 2>/dev/null || true
  rm -rf -- "$work_dir"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

cosign_asset="cosign-linux-${cosign_arch}"
release_url="https://github.com/sigstore/cosign/releases/download/${COSIGN_VERSION}"
curl --fail --silent --show-error --location \
  "$release_url/$cosign_asset" \
  --output "$work_dir/$cosign_asset"
curl --fail --silent --show-error --location \
  "$release_url/cosign_checksums.txt" \
  --output "$work_dir/cosign_checksums.txt"

expected_checksum="$(
  awk -v asset="$cosign_asset" '$2 == asset { print $1; exit }' \
    "$work_dir/cosign_checksums.txt"
)"
if [[ ! "$expected_checksum" =~ ^[a-f0-9]{64}$ ]]; then
  echo "No se encontró un SHA-256 válido para $cosign_asset." >&2
  exit 1
fi
printf '%s  %s\n' "$expected_checksum" "$work_dir/$cosign_asset" |
  sha256sum --check --status || {
    echo "El checksum de Cosign no coincide; se cancela la ejecución." >&2
    exit 1
  }
chmod 700 "$work_dir/$cosign_asset"
cosign="$work_dir/$cosign_asset"

image="${IMAGE_REPOSITORY}@${1}"
terraform_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/../terraform" && pwd)"

read -r -p "Usuario robot de solo lectura de Harbor: " harbor_username
if [[ -z "$harbor_username" ]]; then
  echo "El usuario de Harbor no puede estar vacío." >&2
  exit 1
fi
read -r -s -p "Contraseña del robot (no se mostrará): " HARBOR_PASSWORD
printf '\n'
if [[ -z "$HARBOR_PASSWORD" ]]; then
  echo "La contraseña de Harbor no puede estar vacía." >&2
  exit 1
fi

printf '%s' "$HARBOR_PASSWORD" |
  docker login "$HARBOR_HOST" \
    --username "$harbor_username" \
    --password-stdin
unset HARBOR_PASSWORD harbor_username

echo "Verificando firma Cosign para $image..."
"$cosign" verify \
  --certificate-identity "$WORKFLOW_IDENTITY" \
  --certificate-oidc-issuer "$OIDC_ISSUER" \
  "$image" >/dev/null

echo "Verificando attestation CycloneDX para $image..."
"$cosign" verify-attestation \
  --timeout 2m \
  --type cyclonedx \
  --certificate-identity "$WORKFLOW_IDENTITY" \
  --certificate-oidc-issuer "$OIDC_ISSUER" \
  "$image" >/dev/null

echo "Inicializando y validando Terraform..."
terraform -chdir="$terraform_dir" init -input=false
terraform -chdir="$terraform_dir" validate

echo "Generando el plan para el digest indicado..."
terraform -chdir="$terraform_dir" plan \
  -input=false \
  -out="$plan_file" \
  -var="docker_config_file=$DOCKER_CONFIG/config.json" \
  -var="image_digest=$1"

echo
echo "El plan anterior es el que se aplicaría. Revisa su impacto antes de continuar."
read -r -p "Escribe APPLY para aplicar exactamente ese plan; cualquier otra respuesta cancela: " approval
if [[ "$approval" != "APPLY" ]]; then
  echo "Aplicación cancelada. No se modificaron los recursos."
  exit 0
fi

terraform -chdir="$terraform_dir" apply -input=false "$plan_file"
echo "Terraform apply terminó correctamente."
