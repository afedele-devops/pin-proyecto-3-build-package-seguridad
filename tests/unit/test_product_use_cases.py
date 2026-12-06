from pathlib import Path

import pytest

from app.application.use_cases.get_product import GetProductUseCase
from app.application.use_cases.list_products import ListProductsUseCase
from app.application.use_cases.delete_product import DeleteProductUseCase
from app.application.use_cases.update_product import UpdateProductUseCase
from app.domain.entities.product import Product
from app.domain.repositories.product_repository import ProductAlreadyExistsError
from app.infrastructure.repositories.json_product_repository import (
    JsonProductRepository,
)


def test_catalog_initializes_with_at_least_50_varied_products(
    tmp_path: Path,
) -> None:
    repository = JsonProductRepository(tmp_path / "products.json")
    products = ListProductsUseCase(repository).execute()

    assert len(products) >= 50
    assert len({product.sku for product in products}) == len(products)
    assert len({product.category for product in products}) >= 5


def test_get_product_returns_matching_sku(tmp_path: Path) -> None:
    repository = JsonProductRepository(tmp_path / "products.json")
    product = GetProductUseCase(repository).execute("SKU-001")

    assert product is not None
    assert product.sku == "SKU-001"


def test_get_product_returns_none_for_unknown_sku(tmp_path: Path) -> None:
    repository = JsonProductRepository(tmp_path / "products.json")
    product = GetProductUseCase(repository).execute("SKU-999")

    assert product is None


def test_added_product_survives_repository_recreation(tmp_path: Path) -> None:
    catalog_file = tmp_path / "products.json"
    first_repository = JsonProductRepository(catalog_file)
    product = Product(
        sku="NEW-001",
        name="Insumo de prueba",
        category="Insumos",
    )

    first_repository.add(product)
    second_repository = JsonProductRepository(catalog_file)

    assert second_repository.get_by_sku("NEW-001") == product
    assert len(second_repository.list_all()) == 73


def test_duplicate_sku_is_rejected(tmp_path: Path) -> None:
    repository = JsonProductRepository(tmp_path / "products.json")
    duplicate = Product(
        sku="SKU-001",
        name="Producto duplicado",
        category="Insumos",
    )

    with pytest.raises(ProductAlreadyExistsError):
        repository.add(duplicate)


def test_updated_product_survives_repository_recreation(tmp_path: Path) -> None:
    catalog_file = tmp_path / "products.json"
    first_repository = JsonProductRepository(catalog_file)
    updated = Product(
        sku="SKU-001",
        name="PC oficina actualizada",
        category="Computadoras de oficina",
    )

    assert UpdateProductUseCase(first_repository).execute(updated) == updated
    second_repository = JsonProductRepository(catalog_file)

    assert second_repository.get_by_sku("SKU-001") == updated


def test_update_missing_product_returns_none(tmp_path: Path) -> None:
    repository = JsonProductRepository(tmp_path / "products.json")
    missing = Product(sku="SKU-999", name="No existe", category="Insumos")

    assert UpdateProductUseCase(repository).execute(missing) is None


def test_delete_product_survives_repository_recreation(tmp_path: Path) -> None:
    catalog_file = tmp_path / "products.json"
    first_repository = JsonProductRepository(catalog_file)

    assert DeleteProductUseCase(first_repository).execute("SKU-001") is True
    second_repository = JsonProductRepository(catalog_file)

    assert second_repository.get_by_sku("SKU-001") is None
    assert len(second_repository.list_all()) == 71


def test_delete_missing_product_returns_false(tmp_path: Path) -> None:
    repository = JsonProductRepository(tmp_path / "products.json")

    assert DeleteProductUseCase(repository).execute("SKU-999") is False
