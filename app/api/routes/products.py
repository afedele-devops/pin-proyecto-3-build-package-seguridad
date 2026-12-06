from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.api.dependencies import get_product_repository
from app.api.schemas.product import ProductCreate, ProductResponse, ProductUpdate
from app.application.use_cases.create_product import CreateProductUseCase
from app.application.use_cases.delete_product import DeleteProductUseCase
from app.application.use_cases.get_product import GetProductUseCase
from app.application.use_cases.list_products import ListProductsUseCase
from app.application.use_cases.update_product import UpdateProductUseCase
from app.domain.entities.product import Product
from app.domain.repositories.product_repository import (
    ProductAlreadyExistsError,
    ProductRepository,
)

router = APIRouter(prefix="/products", tags=["products"])


@router.post(
    "",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_product(
    request: ProductCreate,
    repository: Annotated[ProductRepository, Depends(get_product_repository)],
) -> ProductResponse:
    product = Product(**request.model_dump())
    try:
        created_product = CreateProductUseCase(repository).execute(product)
    except ProductAlreadyExistsError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error
    return ProductResponse.model_validate(created_product)


@router.get("", response_model=list[ProductResponse])
def list_products(
    repository: Annotated[ProductRepository, Depends(get_product_repository)],
) -> list[ProductResponse]:
    products = ListProductsUseCase(repository).execute()
    return [ProductResponse.model_validate(product) for product in products]


@router.get("/{sku}", response_model=ProductResponse)
def get_product(
    sku: str,
    repository: Annotated[ProductRepository, Depends(get_product_repository)],
) -> ProductResponse:
    product = GetProductUseCase(repository).execute(sku)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe un producto con SKU '{sku}'.",
        )
    return ProductResponse.model_validate(product)


@router.put("/{sku}", response_model=ProductResponse)
def update_product(
    sku: str,
    request: ProductUpdate,
    repository: Annotated[ProductRepository, Depends(get_product_repository)],
) -> ProductResponse:
    product = Product(sku=sku, **request.model_dump())
    updated_product = UpdateProductUseCase(repository).execute(product)
    if updated_product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe un producto con SKU '{sku}'.",
        )
    return ProductResponse.model_validate(updated_product)


@router.delete("/{sku}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    sku: str,
    repository: Annotated[ProductRepository, Depends(get_product_repository)],
) -> Response:
    if not DeleteProductUseCase(repository).execute(sku):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe un producto con SKU '{sku}'.",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
