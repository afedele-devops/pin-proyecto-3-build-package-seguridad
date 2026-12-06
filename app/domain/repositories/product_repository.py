from abc import ABC, abstractmethod

from app.domain.entities.product import Product


class ProductRepository(ABC):
    @abstractmethod
    def list_all(self) -> list[Product]:
        """Devuelve todos los productos disponibles."""

    @abstractmethod
    def get_by_sku(self, sku: str) -> Product | None:
        """Busca un producto por su SKU."""

    @abstractmethod
    def add(self, product: Product) -> Product:
        """Agrega un producto, rechazando SKU duplicados."""

    @abstractmethod
    def update(self, product: Product) -> Product | None:
        """Reemplaza un producto existente identificado por su SKU."""

    @abstractmethod
    def delete(self, sku: str) -> bool:
        """Elimina un producto y devuelve si existía."""


class ProductAlreadyExistsError(Exception):
    """Se intenta agregar un producto cuyo SKU ya está registrado."""
