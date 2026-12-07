PYTHON ?= python3
VENV := .venv
IMAGE := pin-catalog-api:local
VOLUME := pin-catalog-data
SYFT_IMAGE := anchore/syft:v1.57.2
SBOM_PATH := artifacts/sbom/pin-catalog-api.cdx.json

.PHONY: help setup test run docker-build sbom docker-volume docker-run

help:
	@echo "make setup         Crear el entorno virtual e instalar dependencias de desarrollo"
	@echo "make test          Ejecutar las pruebas"
	@echo "make run           Ejecutar la API localmente con recarga automática"
	@echo "make docker-build  Construir la imagen Docker"
	@echo "make sbom          Generar SBOM CycloneDX de la imagen local"
	@echo "make docker-volume Crear el volumen persistente del catálogo"
	@echo "make docker-run    Construir e iniciar la aplicación en Docker"

setup: $(VENV)/.installed

$(VENV)/.installed: requirements.txt requirements-dev.txt
	$(PYTHON) -m venv $(VENV)
	$(VENV)/bin/python -m pip install --upgrade pip
	$(VENV)/bin/python -m pip install -r requirements-dev.txt
	touch $@

test: setup
	$(VENV)/bin/python -m pytest

run: setup
	$(VENV)/bin/uvicorn app.main:app --reload

docker-build:
	docker build --tag $(IMAGE) .

sbom: docker-build
	mkdir -p artifacts/sbom
	docker run --rm \
		-v /var/run/docker.sock:/var/run/docker.sock \
		-v "$(CURDIR):/work" \
		-w /work \
		$(SYFT_IMAGE) scan docker:$(IMAGE) \
		-o cyclonedx-json=$(SBOM_PATH)

docker-volume:
	docker volume create $(VOLUME)

docker-run: docker-build docker-volume
	docker run --rm --name pin-catalog-api -p 8000:8000 \
		--mount source=$(VOLUME),target=/data \
		$(IMAGE)
