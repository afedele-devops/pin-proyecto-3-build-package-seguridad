import os
from pathlib import Path

from fastapi import FastAPI

from app.api.routes import health, products
from app.domain.repositories.product_repository import ProductRepository
from app.infrastructure.repositories.json_product_repository import (
    JsonProductRepository,
)


def create_app(
    catalog_file: Path | None = None,
    repository: ProductRepository | None = None,
) -> FastAPI:
    application = FastAPI(
        title="Catálogo de Insumos y Equipamiento",
        description=(
            "API de ejemplo para una empresa importadora, distribuidora y "
            "ensambladora de tecnología y mobiliario de oficina."
        ),
        version="0.1.0",
    )
    if repository is None:
        catalog_path = catalog_file or Path(
            os.getenv("CATALOG_FILE", "data/products.json")
        )
        repository = JsonProductRepository(catalog_path)
    application.state.product_repository = repository
    application.include_router(health.router)
    application.include_router(products.router)
    return application


app = create_app()
