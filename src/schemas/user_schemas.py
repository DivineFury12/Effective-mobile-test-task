import datetime
import typing
import uuid

import pydantic

import src.schemas.auth_schemas

class UserUpdateProfile(pydantic.BaseModel):
    name: str = pydantic.Field(
        min_length=2,
        max_length=50,
        description='Имя (от 2 до 50 символов)',
        )
    surname: str = pydantic.Field(
        min_length=2,
        max_length=50,
        description='Фамилия (от 2 до 50 символов)',
    )

class AdminUpdateProfile(pydantic.BaseModel):
    name: str = pydantic.Field(
        min_length=2,
        max_length=50,
        description='Имя (от 2 до 50 символов)',
        )
    surname: str = pydantic.Field(
        min_length=2,
        max_length=50,
        description='Фамилия (от 2 до 50 символов)',
    )
    is_active: bool


class UserProfileSchema(pydantic.BaseModel):
    id: uuid.UUID
    email: str
    name: str
    surname: str
    role: src.schemas.auth_schemas.Role
    is_active: bool
    created_at: datetime.datetime    
    updated_at: datetime.datetime
    
    model_config = pydantic.ConfigDict(from_attributes=True)


class UserCreateSchema(pydantic.BaseModel):
    access_token: str
    expires_in: int = pydantic.Field(
        3600,
        description='Время жизни токена в секундах')
    id: uuid.UUID
    email: str
    name: str
    surname: str
    role: src.schemas.auth_schemas.Role
    is_active: bool
    created_at: datetime.datetime
    updated_at: datetime.datetime
    
    
    class Config:
        populate_by_name = True

class PaginatedResponse(pydantic.BaseModel):
    items: typing.List[UserProfileSchema]
    total: int
    page: int
    size: int
