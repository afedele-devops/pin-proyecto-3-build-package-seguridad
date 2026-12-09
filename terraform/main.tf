terraform {
  required_version = ">= 1.5.0"

  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
  }
}

provider "docker" {
  host = "unix:///var/run/docker.sock"

  registry_auth {
    address     = "harbor.test"
    config_file = local.docker_config_file
  }
}

variable "docker_config_file" {
  description = "Ruta al config.json de Docker que contiene la autenticación del registro."
  type        = string
  default     = null
  nullable    = true
}

variable "image_digest" {
  description = "Digest sha256 de la imagen publicada y verificada por CI."
  type        = string

  validation {
    condition     = can(regex("^sha256:[a-f0-9]{64}$", var.image_digest))
    error_message = "image_digest debe tener el formato sha256 seguido de 64 caracteres hexadecimales."
  }
}

locals {
  api_image          = "harbor.test/pin-catalog/pin-catalog-api@${var.image_digest}"
  docker_config_file = var.docker_config_file != null ? var.docker_config_file : pathexpand("~/.docker/config.json")
}

resource "docker_image" "api" {
  name         = local.api_image
  keep_locally = true
}

resource "docker_volume" "catalog" {
  name = "pin-catalog-data"
}

resource "docker_container" "api" {
  name           = "pin-catalog-api"
  image          = docker_image.api.image_id
  remove_volumes = false

  ports {
    internal = 8000
    external = 8001
    ip       = "127.0.0.1"
  }

  volumes {
    volume_name    = docker_volume.catalog.name
    container_path = "/data"
  }
}

output "api_url" {
  description = "URL local de la API."
  value       = "http://127.0.0.1:8001"
}

output "catalog_volume" {
  description = "Volumen Docker persistente administrado por Terraform."
  value       = docker_volume.catalog.name
}
