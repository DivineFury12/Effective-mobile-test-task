import datetime
import enum
import re

import pydantic
from pydantic import ConfigDict, Field, field_validator, model_validator, EmailStr


class Role(str, enum.Enum):
    ADMIN = 'ADMIN'
    MANAGER = 'MANAGER'
    USER = 'USER'


class RegistrationSchema(pydantic.BaseModel):
    name: str = Field(
        ...,
        min_length=2,
        max_length=50,
        description='Имя (от 2 до 50 символов)',
    )
    surname: str = Field(
        ...,
        min_length=2,
        max_length=50,
        description='Фамилия (от 2 до 50 символов)',
    )
    email: EmailStr = Field(
        ...,
        description='Электронная почта',
        max_length=254,
    )
    password: str = Field(
        ...,
        min_length=5,
        max_length=50,
        description='Пароль (от 5 до 50 символов)',
    )
    password_again: str = Field(
        ...,
        min_length=5,
        max_length=50,
        description='Пароль (от 5 до 50 символов)',
    )
    
    @classmethod
    @field_validator('password')
    def check_password_strength(cls, password: str) -> str:
        if not re.search(r'\w', password):
            raise ValueError(
                'Пароль должен содержать хотя бы 1 букву'
            )
        if not re.search(r'\d', password):
            raise ValueError(
                'Пароль должен содержать хотя бы 1 цифру'
            )
        return password
    
    @model_validator(mode='after')
    def check_passwords_match(self):
        if self.password != self.password_again:
            raise ValueError(
                'Пароли не совпадают',
            )
        return self
    
    model_config = ConfigDict(from_attributes=True)


class RegistrationResponse(pydantic.BaseModel):
    name: str
    surname: str
    email: EmailStr
    created_at: datetime.datetime = Field(
        default_factory=lambda: datetime.datetime.now(datetime.timezone.utc)
    )
    updated_at: datetime.datetime = Field(
        default_factory=lambda: datetime.datetime.now(datetime.timezone.utc)
    )
    
    model_config = ConfigDict(from_attributes=True)


class UserLogin(pydantic.BaseModel):
    email: EmailStr = Field(
        ...,
        description='Электронная почта',
    )
    password: str = Field(
        ...,
        min_length=5,
        max_length=50,
        description='Пароль (от 5 до 50 символов)',
    )