import uuid
import datetime
import pydantic
from pydantic import ConfigDict, Field
from enum import Enum


class OrderStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ProductBase(pydantic.BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: str | None = None
    price: float = Field(..., gt=0)


class ProductCreate(ProductBase):
    pass


class ProductUpdate(pydantic.BaseModel):
    name: str | None = Field(None, min_length=1, max_length=100)
    description: str | None = None
    price: float | None = Field(None, gt=0)


class ProductResponse(ProductBase):
    id: uuid.UUID
    owner_id: uuid.UUID
    created_at: datetime.datetime = Field(
        default_factory=datetime.datetime.now
    )
    
    model_config = ConfigDict(from_attributes=False)  # Не пытаемся загружать из ORM


class OrderBase(pydantic.BaseModel):
    product_id: uuid.UUID
    quantity: int = Field(1, gt=0)
    status: OrderStatus = OrderStatus.PENDING


class OrderCreate(OrderBase):
    pass


class OrderUpdate(pydantic.BaseModel):
    quantity: int | None = Field(None, gt=0)
    status: OrderStatus | None = None


class OrderResponse(OrderBase):
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime.datetime = Field(
        default_factory=datetime.datetime.now
    )
    
    model_config = ConfigDict(from_attributes=False)