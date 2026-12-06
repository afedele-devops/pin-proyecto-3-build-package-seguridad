from app.domain.entities.product import Product
from app.domain.repositories.product_repository import ProductRepository


class GetProductUseCase:
    def __init__(self, repository: ProductRepository) -> None:
        self._repository = repository

    def execute(self, sku: str) -> Product | None:
        return self._repository.get_by_sku(sku)
