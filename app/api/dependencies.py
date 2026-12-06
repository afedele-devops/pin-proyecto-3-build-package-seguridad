from fastapi import Request

from app.domain.repositories.product_repository import ProductRepository


def get_product_repository(request: Request) -> ProductRepository:
    return request.app.state.product_repository
