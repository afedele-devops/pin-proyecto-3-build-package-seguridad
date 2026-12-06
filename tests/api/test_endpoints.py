from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def create_client(tmp_path: Path) -> TestClient:
    return TestClient(create_app(catalog_file=tmp_path / "products.json"))


def test_health_endpoint(tmp_path: Path) -> None:
    response = create_client(tmp_path).get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_list_products_endpoint_returns_varied_catalog(tmp_path: Path) -> None:
    response = create_client(tmp_path).get("/products")

    assert response.status_code == 200
    products = response.json()
    assert len(products) >= 50
    assert len({product["category"] for product in products}) >= 5


def test_get_existing_product_endpoint(tmp_path: Path) -> None:
    response = create_client(tmp_path).get("/products/SKU-001")

    assert response.status_code == 200
    assert response.json()["sku"] == "SKU-001"


def test_get_missing_product_returns_404(tmp_path: Path) -> None:
    response = create_client(tmp_path).get("/products/SKU-999")

    assert response.status_code == 404


def test_create_product_is_persisted(tmp_path: Path) -> None:
    client = create_client(tmp_path)
    payload = {
        "sku": "NEW-001",
        "name": "Insumo de prueba",
        "category": "Insumos",
    }

    response = client.post("/products", json=payload)
    reloaded_client = create_client(tmp_path)
    persisted_response = reloaded_client.get("/products/NEW-001")

    assert response.status_code == 201
    assert persisted_response.status_code == 200
    assert persisted_response.json() == payload


def test_create_product_rejects_duplicate_sku(tmp_path: Path) -> None:
    client = create_client(tmp_path)
    payload = {
        "sku": "SKU-001",
        "name": "Producto duplicado",
        "category": "Insumos",
    }

    response = client.post("/products", json=payload)

    assert response.status_code == 409


def test_update_product_is_persisted(tmp_path: Path) -> None:
    client = create_client(tmp_path)
    payload = {
        "name": "PC de oficina renovada",
        "category": "Computadoras de oficina",
    }

    response = client.put("/products/SKU-001", json=payload)
    persisted_response = create_client(tmp_path).get("/products/SKU-001")

    assert response.status_code == 200
    assert response.json()["name"] == payload["name"]
    assert persisted_response.json()["name"] == payload["name"]


def test_update_missing_product_returns_404(tmp_path: Path) -> None:
    response = create_client(tmp_path).put(
        "/products/SKU-999",
        json={"name": "No existe", "category": "Insumos"},
    )

    assert response.status_code == 404


def test_delete_product_is_persisted(tmp_path: Path) -> None:
    client = create_client(tmp_path)

    response = client.delete("/products/SKU-001")
    persisted_response = create_client(tmp_path).get("/products/SKU-001")

    assert response.status_code == 204
    assert persisted_response.status_code == 404


def test_delete_missing_product_returns_404(tmp_path: Path) -> None:
    response = create_client(tmp_path).delete("/products/SKU-999")

    assert response.status_code == 404
