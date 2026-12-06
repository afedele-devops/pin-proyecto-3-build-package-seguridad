from app.domain.entities.product import Product
from app.domain.repositories.product_repository import ProductRepository


class ListProductsUseCase:
    def __init__(self, repository: ProductRepository) -> None:
        self._repository = repository

    def execute(self) -> list[Product]:
        return self._repository.list_all()
