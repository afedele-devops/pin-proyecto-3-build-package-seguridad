from app.domain.repositories.product_repository import ProductRepository


class DeleteProductUseCase:
    def __init__(self, repository: ProductRepository) -> None:
        self._repository = repository

    def execute(self, sku: str) -> bool:
        return self._repository.delete(sku)
