import datetime
import enum
import re

import pydantic

class Role(str, enum.Enum):
    ADMIN = 'ADMIN'
    MANAGER = 'MANAGER'
    USER = 'USER'

class RegistrationSchema(pydantic.BaseModel):
    name: str = pydantic.Field(
        ...,
        min_length=2,
        max_length=50,
        description='Имя (от 2 до 50 символов)',
        )
    surname: str = pydantic.Field(
        ...,
        min_length=2,
        max_length=50,
        description='Фамилия (от 2 до 50 символов)',
    )
    email: pydantic.EmailStr = pydantic.Field(
        ...,
        description='Электронная почта',
        max_length=254,
    )
    password: str = pydantic.Field(
        ...,
        min_length=5,
        max_length=50,
        description='Пароль (от 5 до 50 символов)',
        )
    password_again: str = pydantic.Field(
        ...,
        min_length=5,
        max_length=50,
        description='Пароль (от 5 до 50 символов)',
        )

    
    @classmethod
    @pydantic.field_validator('password')
    def check_password_strength(cls, password: str) -> str:
        if not re.search(r'\w', password):
            raise ValueError(
                'Пароль должен содержать хотя бы 1 букву'
            )
        if not re.search(r'\d', password):
            raise ValueError(
                'Пароль должен содержать хотя бы 1 цифру'
            )
    
    @pydantic.model_validator(mode='after')
    def check_passwords_match(self):
        if self.password != self.password_again:
            raise ValueError(
                'Пароли не совпадают',
            )
        return self
    
    class Config:
        from_attributes = True

class RegistrationResponse(pydantic.BaseModel):
    name: str
    surname: str
    email: pydantic.EmailStr
    created_at: datetime.datetime = pydantic.Field(
        default_factory=lambda: datetime.datetime.now(datetime.timezone.utc)
    )
    updated_at: datetime.datetime = pydantic.Field(
        default_factory=lambda: datetime.datetime.now(datetime.timezone.utc)
    )


class UserLogin(pydantic.BaseModel):
    email: pydantic.EmailStr = pydantic.Field(
        ...,
        description='Электронная почта',
    )
    password: str = pydantic.Field(
        ...,
        min_length=5,
        max_length=50,
        description='Пароль (от 5 до 50 символов)',
        )