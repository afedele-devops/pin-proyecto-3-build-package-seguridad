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
}

data "docker_image" "api" {
  name = "pin-catalog-api:local"
}

resource "docker_volume" "catalog" {
  name = "pin-catalog-data"
}

resource "docker_container" "api" {
  name           = "pin-catalog-api"
  image          = data.docker_image.api.id
  remove_volumes = false

  ports {
    internal = 8000
    external = 8000
    ip       = "127.0.0.1"
  }

  volumes {
    volume_name    = docker_volume.catalog.name
    container_path = "/data"
  }
}

output "api_url" {
  description = "URL local de la API."
  value       = "http://127.0.0.1:8000"
}

output "catalog_volume" {
  description = "Volumen Docker persistente administrado por Terraform."
  value       = docker_volume.catalog.name
}
