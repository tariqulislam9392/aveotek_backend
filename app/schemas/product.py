from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


ProductCategory = Literal[
    "Electrics",
    "Technology",
    "Gadgets",
    "Electronics",
    "Security",
    "Power",
]

PRODUCT_CATEGORIES = [
    "Electrics",
    "Technology",
    "Gadgets",
    "Electronics",
    "Security",
    "Power",
]


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str | None = None
    price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    image_url: HttpUrl | None = None
    category: ProductCategory


class ProductUpdate(ProductCreate):
    pass


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    price: Decimal
    image_url: str | None
    category: ProductCategory
