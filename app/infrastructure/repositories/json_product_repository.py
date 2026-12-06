import json
import os
import tempfile
from dataclasses import asdict
from pathlib import Path

from app.domain.entities.product import Product
from app.domain.repositories.product_repository import (
    ProductAlreadyExistsError,
    ProductRepository,
)
from app.infrastructure.data.products import load_products


class JsonProductRepository(ProductRepository):
    """Repositorio JSON persistido en un archivo externo al contenedor."""

    def __init__(self, file_path: Path) -> None:
        self._file_path = Path(file_path)
        if self._file_path.exists():
            self._products = self._read_products()
        else:
            self._products = load_products()
            self._write_products()

    def list_all(self) -> list[Product]:
        return list(self._products)

    def get_by_sku(self, sku: str) -> Product | None:
        return next(
            (product for product in self._products if product.sku == sku),
            None,
        )

    def add(self, product: Product) -> Product:
        if self.get_by_sku(product.sku) is not None:
            raise ProductAlreadyExistsError(
                f"Ya existe un producto con SKU '{product.sku}'."
            )
        self._products.append(product)
        self._write_products()
        return product

    def update(self, product: Product) -> Product | None:
        for index, current_product in enumerate(self._products):
            if current_product.sku == product.sku:
                self._products[index] = product
                self._write_products()
                return product
        return None

    def delete(self, sku: str) -> bool:
        for index, product in enumerate(self._products):
            if product.sku == sku:
                del self._products[index]
                self._write_products()
                return True
        return False

    def _read_products(self) -> list[Product]:
        """Lee los productos del archivo JSON."""

        with self._file_path.open(encoding="utf-8") as catalog_file:
            records = json.load(catalog_file)
        if not isinstance(records, list):
            raise ValueError("El archivo del catálogo debe contener una lista JSON.")
        return [Product(**record) for record in records]

    def _write_products(self) -> None:
        """Persiste el catálogo completo en el archivo JSON."""
        self._file_path.parent.mkdir(parents=True, exist_ok=True)
        file_descriptor, temporary_path = tempfile.mkstemp(
            dir=self._file_path.parent,
            prefix=f".{self._file_path.name}.",
            suffix=".tmp",
        )
        try:
            with os.fdopen(file_descriptor, "w", encoding="utf-8") as catalog_file:
                json.dump(
                    [asdict(product) for product in self._products],
                    catalog_file,
                    ensure_ascii=False,
                    indent=2,
                )
                catalog_file.write("\n")
            os.replace(temporary_path, self._file_path)
        finally:
            if os.path.exists(temporary_path):
                os.unlink(temporary_path)
