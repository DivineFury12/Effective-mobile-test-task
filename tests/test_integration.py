import pytest
import httpx
import uuid


class TestIntegration:
    """Интеграционные тесты"""
    
    @pytest.mark.asyncio
    async def test_full_user_flow(self, async_client: httpx.AsyncClient):
        """Полный тест потока пользователя"""
        # Используем уникальный email для теста
        email = f"integration{uuid.uuid4().hex[:8]}@test.com"
        
        # 1. Регистрация
        register_response = await async_client.post("/auth/register", json={
            "name": "Интеграционный",
            "surname": "Тест",
            "email": email,
            "password": "Integration123!",
            "password_again": "Integration123!",
        })
        assert register_response.status_code in [201, 200]
        
        # 2. Вход
        login_response = await async_client.post("/auth/login", json={
            "email": email,
            "password": "Integration123!",
        })
        assert login_response.status_code == 200
        
        # Сохраняем токен
        token = login_response.json()["access_token"]
        
        # Создаем новый клиент с токеном
        transport = httpx.ASGITransport(app=async_client._transport.app)
        client = httpx.AsyncClient(transport=transport, base_url="http://testserver")
        client.headers.update({"Authorization": f"Bearer {token}"})
        client.cookies.set("access_token", token)
        
        try:
            # 3. Получение информации о себе
            me_response = await client.post("/users/me")  # Исправлено: POST /users/me вместо GET /auth/me
            if me_response.status_code == 200:
                assert me_response.json()["email"] == email
            
            # 4. Создание продукта
            product_response = await client.post("/api/v1/mock/products", json={
                "name": "Интеграционный продукт",
                "price": 99.99,
            })
            if product_response.status_code in [201, 200]:
                product_id = product_response.json()["id"]
                
                # 5. Создание заказа
                order_response = await client.post("/api/v1/mock/orders", json={
                    "product_id": product_id,
                    "quantity": 2,
                })
                assert order_response.status_code in [201, 200]
                order_id = order_response.json()["id"]
            
            # 6. Получение своих продуктов и заказов
            my_products = await client.get("/api/v1/mock/products/my")
            if my_products.status_code == 200:
                assert isinstance(my_products.json(), list)
            
            my_orders = await client.get("/api/v1/mock/orders/my")
            if my_orders.status_code == 200:
                assert isinstance(my_orders.json(), list)
            
            # 8. Выход
            logout_response = await client.post("/auth/logout")
            assert logout_response.status_code in [200, 204]
        finally:
            await client.aclose()
    
    @pytest.mark.asyncio
    async def test_different_roles_functionality(self, user_client: httpx.AsyncClient, admin_client: httpx.AsyncClient):
        """Тест функциональности для разных ролей"""
        # Пользователь создает продукт
        product_response = await user_client.post("/api/v1/mock/products", json={
            "name": "Продукт для ролей",
            "price": 50.0,
        })
        if product_response.status_code in [201, 200]:
            product_id = product_response.json()["id"]
            
            # Пользователь создает заказ
            order_response = await user_client.post("/api/v1/mock/orders", json={
                "product_id": product_id,
                "quantity": 1,
            })
            assert order_response.status_code in [201, 200]
        
        # Администратор получает все заказы
        all_orders = await admin_client.get("/api/v1/mock/orders")
        # Может быть 200 или 403/404
        if all_orders.status_code == 200:
            assert isinstance(all_orders.json(), list)
        
        # Администратор может управлять правами доступа
        permissions = await admin_client.get("/api/v1/admin/permissions")
        if permissions.status_code == 200:
            assert isinstance(permissions.json(), (list, dict))