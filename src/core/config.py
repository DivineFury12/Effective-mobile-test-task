import os

import pydantic_settings
from pydantic_settings import SettingsConfigDict


class Config(pydantic_settings.BaseSettings):
    ADMIN_EMAIL: str
    ADMIN_FULLNAME: str
    ADMIN_PASSWORD: str
    
    SECRET_KEY: str
    ALGORITHM: str = 'HS256'
    TOKEN_EXPIRE_MINUTES: int = 60
    
    DB_HOST: str
    DB_PORT: int
    DB_NAME: str
    DB_USER: str
    DB_PASSWORD: str
    
    model_config = SettingsConfigDict(
        env_file='.env.template' if os.path.exists('.env.template') else None,
        env_file_encoding='utf-8'
    )

config = Config()

def get_db_url() -> str:
    return (
        f'postgresql+asyncpg://{config.DB_USER}:{config.DB_PASSWORD}@'
        f'{config.DB_HOST}:{config.DB_PORT}/{config.DB_NAME}'
    )

def get_auth_data() -> dict:
    return {
        'secret_key': config.SECRET_KEY,
        'algorithm': config.ALGORITHM,
    }