from app.domain.entities.product import Product
from app.domain.repositories.product_repository import ProductRepository


class UpdateProductUseCase:
    def __init__(self, repository: ProductRepository) -> None:
        self._repository = repository

    def execute(self, product: Product) -> Product | None:
        return self._repository.update(product)
