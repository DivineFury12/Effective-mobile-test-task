# conftest.py - исправленные фикстуры

import asyncio

import fastapi
import pytest
import pytest_asyncio
from typing import AsyncGenerator, Generator
import httpx
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import delete
import sys
from pathlib import Path
import src.core.config
import jose.jwt

# Добавляем корневую директорию в sys.path
sys.path.append(str(Path(__file__).parent.parent))

from src.main import app
from src.core.db import Base, get_session
from src.dao.users_dao import UsersDAO
from src.services.auth_service import create_token, get_password_hash
from src.schemas.auth_schemas import Role

# Импортируем модели для очистки
from src.models.user_models import User
from src.models.permission_models import ProtectedResource, EndpointMapping, RolePermission

# Используем SQLite в памяти для тестов
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

# Создаем движок для тестов
test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestAsyncSession = async_sessionmaker(test_engine, expire_on_commit=False, class_=AsyncSession)


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def test_app(override_dependencies):
    """Создает тестовое приложение с тестовым middleware"""
    from tests.test_middleware import TestAuthMiddleware
    
    # Создаем новое приложение
    test_app = fastapi.FastAPI()
    
    # Импортируем ВСЕ роутеры
    from src.routers.auth_router import router as auth_router
    from src.routers.user_router import router as user_router
    from src.api.businness_logic.router import router as mock_router
    from src.api.admin.router import router as admin_router
    
    # Подключаем все роутеры
    test_app.include_router(auth_router)
    test_app.include_router(user_router)
    test_app.include_router(mock_router)
    test_app.include_router(admin_router)
    
    # Копируем зависимости
    test_app.dependency_overrides = app.dependency_overrides.copy()
    
    # Создаем кастомную зависимость get_current_user для тестов
    from src.services import auth_service
    from src.schemas.user_schemas import UserProfileSchema
    
    async def test_get_current_user(request: fastapi.Request):
        # Используем пользователя из request.state, установленного middleware
        if hasattr(request.state, 'user') and request.state.user:
            print(f"DEBUG test_get_current_user: Found user in request.state: {request.state.user.id}")
            return request.state.user
        print("DEBUG test_get_current_user: No user in request.state")
        raise fastapi.HTTPException(
            status_code=401,
            detail="Not authenticated"
        )
    
    # Переопределяем зависимость
    test_app.dependency_overrides[auth_service.get_current_user] = test_get_current_user
    
    # Также переопределяем get_current_if_admin
    async def test_get_current_if_admin(current_user = fastapi.Depends(test_get_current_user)):
        print(f"DEBUG test_get_current_if_admin: Checking role: {current_user.role}")
        if current_user.role == "ADMIN":
            return current_user
        raise fastapi.HTTPException(status_code=403, detail="Not enough permissions")
    
    test_app.dependency_overrides[auth_service.get_current_if_admin] = test_get_current_if_admin
    
    # Добавляем явный endpoint /users/me для тестов
    @test_app.post("/users/me")
    async def get_current_user_info(request: fastapi.Request):
        if hasattr(request.state, 'user') and request.state.user:
            user = request.state.user
            return {
                "id": str(user.id),
                "email": user.email,
                "name": user.name,
                "surname": user.surname,
                "role": user.role,
                "is_active": user.is_active
            }
        return None
    
    # Добавляем тестовый middleware
    test_app.add_middleware(TestAuthMiddleware)
    
    return test_app

@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_database():
    """Настройка тестовой базы данных один раз для всех тестов"""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    
    yield
    
    # Очистка после всех тестов
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def override_dependencies():
    """Переопределяем зависимости для использования тестовой базы данных"""
    # Создаем функцию, которая возвращает тестовую сессию
    async def get_test_session():
        async with TestAsyncSession() as session:
            try:
                yield session
            finally:
                await session.close()
    
    # Сохраняем старые зависимости
    old_overrides = app.dependency_overrides.copy()
    
    # Переопределяем зависимость get_session в приложении
    app.dependency_overrides[get_session] = get_test_session
    
    yield
    
    # Восстанавливаем старые зависимости
    app.dependency_overrides.clear()
    app.dependency_overrides.update(old_overrides)


@pytest_asyncio.fixture(scope="function", autouse=True)
async def clean_database():
    """Очистка базы данных перед каждым тестом"""
    async with TestAsyncSession() as session:
        try:
            # Удаляем данные в правильном порядке из-за foreign key constraints
            await session.execute(delete(RolePermission))
            await session.execute(delete(EndpointMapping))
            await session.execute(delete(ProtectedResource))
            await session.execute(delete(User))
            await session.commit()
        except Exception as e:
            await session.rollback()
            # Если таблицы еще не созданы, это нормально
            pass
        finally:
            await session.close()


@pytest_asyncio.fixture(scope="function")
async def setup_test_data(override_dependencies):
    """Создание тестовых данных перед каждым тестом"""
    async with TestAsyncSession() as session:
        User_dao = UsersDAO(session)
        
        # Администратор
        admin = await User_dao.create(
            email="admin@test.com",
            password=get_password_hash("admin123"),
            name="Admin",
            surname="Test",
            role=Role.ADMIN,
            is_active=True,
        )
        
        # Пользователь
        user = await User_dao.create(
            email="user@test.com",
            password=get_password_hash("user123"),
            name="User",
            surname="Test",
            role=Role.USER,
            is_active=True,
        )
        
        # Менеджер
        manager = await User_dao.create(
            email="manager@test.com",
            password=get_password_hash("manager123"),
            name="Manager",
            surname="Test",
            role=Role.MANAGER,
            is_active=True,
        )
        
        # Неактивный пользователь
        inactive_user = await User_dao.create(
            email="inactive@test.com",
            password=get_password_hash("inactive123"),
            name="Inactive",
            surname="User",
            role=Role.USER,
            is_active=False,
        )
        
        await session.commit()
        
        # Сохраняем пользователей
        return {
            "admin": admin,
            "user": user,
            "manager": manager,
            "inactive_user": inactive_user,
        }


@pytest_asyncio.fixture(scope="function")
async def test_app(override_dependencies):
    """Создает тестовое приложение с тестовым middleware"""
    # Импортируем тестовый middleware
    from tests.test_middleware import TestAuthMiddleware
    
    # Создаем новое приложение
    test_app = fastapi.FastAPI()
    
    # Копируем все маршруты из оригинального приложения
    for route in app.routes:
        test_app.routes.append(route)
    
    # Копируем зависимости
    test_app.dependency_overrides = app.dependency_overrides.copy()
    
    # Добавляем тестовый middleware
    test_app.add_middleware(TestAuthMiddleware)
    
    return test_app


@pytest_asyncio.fixture(scope="function")
async def async_client(test_app) -> AsyncGenerator[httpx.AsyncClient, None]:
    """Асинхронный клиент для тестирования API с тестовым middleware"""
    transport = httpx.ASGITransport(app=test_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client

@pytest_asyncio.fixture
async def admin_client(test_app, admin_token: str) -> AsyncGenerator[httpx.AsyncClient, None]:
    """Клиент с авторизацией администратора - создает отдельный клиент"""
    transport = httpx.ASGITransport(app=test_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        client.cookies.set("access_token", admin_token)
        yield client

@pytest_asyncio.fixture
async def user_client(test_app, user_token: str) -> AsyncGenerator[httpx.AsyncClient, None]:
    """Клиент с авторизацией пользователя - создает отдельный клиент"""
    transport = httpx.ASGITransport(app=test_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        client.cookies.set("access_token", user_token)
        yield client

@pytest_asyncio.fixture
async def manager_client(test_app, manager_token: str) -> AsyncGenerator[httpx.AsyncClient, None]:
    """Клиент с авторизацией менеджера - создает отдельный клиент"""
    transport = httpx.ASGITransport(app=test_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        client.cookies.set("access_token", manager_token)
        yield client


@pytest.fixture
def admin_token() -> str:
    """Токен администратора - используем фиксированный ID из тестового middleware"""
    data = {"sub": "00000000-0000-0000-0000-000000000002"}
    return create_token(data, Role.ADMIN)



@pytest.fixture
def user_token() -> str:
    """Токен обычного пользователя"""
    data = {"sub": "00000000-0000-0000-0000-000000000001"}
    token = create_token(data, Role.USER)
    print(f"DEBUG: Created USER token with sub={data['sub']}, role={Role.USER}")
    # Проверяем декодирование
    auth_data = src.core.config.get_auth_data()
    decoded = jose.jwt.decode(token, auth_data.get('secret_key'), algorithms=[auth_data.get('algorithm')])
    print(f"DEBUG: Decoded USER token: {decoded}")
    return token

@pytest.fixture
def manager_token() -> str:
    """Токен менеджера"""
    data = {"sub": "00000000-0000-0000-0000-000000000003"}
    token = create_token(data, Role.MANAGER)
    print(f"DEBUG: Created MANAGER token with sub={data['sub']}, role={Role.MANAGER}")
    auth_data = src.core.config.get_auth_data()
    decoded = jose.jwt.decode(token, auth_data.get('secret_key'), algorithms=[auth_data.get('algorithm')])
    print(f"DEBUG: Decoded MANAGER token: {decoded}")
    return token


# Фикстуры для работы с мок-данными продуктов и заказов
@pytest_asyncio.fixture(scope="function")
async def mock_products_data():
    """Тестовые данные для продуктов"""
    return [
        {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "name": "Тестовый продукт 1",
            "description": "Описание продукта 1",
            "price": 100.0,
            "owner_id": "00000000-0000-0000-0000-000000000001",
        },
        {
            "id": "550e8400-e29b-41d4-a716-446655440001",
            "name": "Тестовый продукт 2",
            "description": "Описание продукта 2",
            "price": 200.0,
            "owner_id": "00000000-0000-0000-0000-000000000002",
        },
    ]


@pytest_asyncio.fixture(scope="function")
async def mock_orders_data(mock_products_data):
    """Тестовые данные для заказов"""
    return [
        {
            "id": "660e8400-e29b-41d4-a716-446655440000",
            "product_id": mock_products_data[0]["id"],
            "user_id": "00000000-0000-0000-0000-000000000001",
            "quantity": 2,
            "status": "pending",
        },
        {
            "id": "660e8400-e29b-41d4-a716-446655440001",
            "product_id": mock_products_data[1]["id"],
            "user_id": "00000000-0000-0000-0000-000000000003",
            "quantity": 1,
            "status": "completed",
        },
    ]


@pytest_asyncio.fixture(scope="function", autouse=True)
async def setup_mock_data(mock_products_data, mock_orders_data):
    """Настройка мок-данных перед каждым тестом"""
    import src.dao.mock_data as mock_data
    
    # Очищаем существующие мок-данные
    mock_data.mock_products.clear()
    mock_data.mock_orders.clear()
    
    # Добавляем тестовые данные
    mock_data.mock_products.extend(mock_products_data)
    mock_data.mock_orders.extend(mock_orders_data)
    
    yield
    
    # Очищаем после теста
    mock_data.mock_products.clear()
    mock_data.mock_orders.clear()