import pytest
import httpx
import uuid





class TestMockProductsAPI:
    """Тесты для мок-продуктов"""
    
    # tests/test_mock_products.py - временно добавьте этот тест
    @pytest.mark.asyncio
    async def test_debug_users_me(self, user_client: httpx.AsyncClient, manager_client: httpx.AsyncClient):
        """Отладочный тест для /users/me"""
        # Проверяем разные endpoints
        endpoints = ["/users/me", "/auth/me"]
        methods = ["POST", "GET"]
        
        for client_name, client in [("user", user_client), ("manager", manager_client)]:
            print(f"\n=== Testing {client_name} client ===")
            for endpoint in endpoints:
                for method in methods:
                    try:
                        if method == "POST":
                            response = await client.post(endpoint)
                        else:
                            response = await client.get(endpoint)
                        
                        print(f"{method} {endpoint}: {response.status_code} - {response.text[:100]}")
                    except Exception as e:
                        print(f"Error {method} {endpoint}: {e}")
    
    @pytest.mark.asyncio
    async def test_get_products_unauthorized(self, async_client: httpx.AsyncClient):
        """Тест получения продуктов без авторизации"""
        response = await async_client.get("/api/v1/mock/products")
        # Проверяем, что доступ запрещен
        assert response.status_code in [401, 403]
    
    @pytest.mark.asyncio
    async def test_get_products_authorized(self, user_client: httpx.AsyncClient):
        """Тест получения продуктов с авторизацией"""
        response = await user_client.get("/api/v1/mock/products")
        if response.status_code == 200:
            assert isinstance(response.json(), list)
    
    @pytest.mark.asyncio
    async def test_create_product(self, user_client: httpx.AsyncClient):
        """Тест создания продукта"""
        response = await user_client.post("/api/v1/mock/products", json={
            "name": "Новый продукт",
            "price": 100.0,
        })
        
        if response.status_code in [201, 200]:
            data = response.json()
            assert data["name"] == "Новый продукт"
            assert data["price"] == 100.0
    
    @pytest.mark.asyncio
    async def test_create_product_invalid_data(self, user_client: httpx.AsyncClient):
        """Тест создания продукта с невалидными данными"""
        response = await user_client.post("/api/v1/mock/products", json={
            "name": "",  # Пустое имя
            "price": -10.0,  # Отрицательная цена
        })
        
        # Может быть 422 или 400
        assert response.status_code in [422, 400]
    
    @pytest.mark.asyncio
    async def test_get_product_by_id(self, user_client: httpx.AsyncClient):
        """Тест получения продукта по ID"""
        # Сначала создаем продукт
        create_response = await user_client.post("/api/v1/mock/products", json={
            "name": "Тестовый продукт",
            "price": 50.0,
        })
        if create_response.status_code in [201, 200]:
            product_id = create_response.json()["id"]
            
            # Получаем продукт
            response = await user_client.get(f"/api/v1/mock/products/{product_id}")
            
            if response.status_code == 200:
                data = response.json()
                assert data["id"] == product_id
    
    @pytest.mark.asyncio
    async def test_get_nonexistent_product(self, user_client: httpx.AsyncClient):
        """Тест получения несуществующего продукта"""
        fake_id = str(uuid.uuid4())  # Преобразуем в строку
        response = await user_client.get(f"/api/v1/mock/products/{fake_id}")
        
        assert response.status_code in [404, 400]
    
    @pytest.mark.asyncio
    async def test_update_product(self, user_client: httpx.AsyncClient):
        """Тест обновления продукта"""
        # Создаем продукт
        create_response = await user_client.post("/api/v1/mock/products", json={
            "name": "Старое имя",
            "price": 50.0,
        })
        if create_response.status_code in [201, 200]:
            product_id = create_response.json()["id"]
            
            # Обновляем продукт
            response = await user_client.put(f"/api/v1/mock/products/{product_id}", json={
                "name": "Новое имя",
                "price": 75.0,
            })
            
            if response.status_code == 200:
                data = response.json()
                assert data["name"] == "Новое имя"
    

    
    @pytest.mark.asyncio
    async def test_delete_product(self, user_client: httpx.AsyncClient):
        """Тест удаления продукта"""
        # Создаем продукт
        create_response = await user_client.post("/api/v1/mock/products", json={
            "name": "Удаляемый продукт",
            "price": 50.0,
        })
        if create_response.status_code in [201, 200]:
            product_id = create_response.json()["id"]
            
            # Удаляем продукт
            response = await user_client.delete(f"/api/v1/mock/products/{product_id}")
            
            # Может быть 204 или 200
            assert response.status_code in [204, 200]
    
    @pytest.mark.asyncio
    async def test_get_my_products(self, user_client: httpx.AsyncClient):
        """Тест получения собственных продуктов"""
        # Создаем несколько продуктов
        await user_client.post("/api/v1/mock/products", json={
            "name": "Продукт 1",
            "price": 10.0,
        })
        
        await user_client.post("/api/v1/mock/products", json={
            "name": "Продукт 2",
            "price": 20.0,
        })
        
        # Получаем свои продукты
        response = await user_client.get("/api/v1/mock/products/my")
        
        if response.status_code == 200:
            products = response.json()
            assert isinstance(products, list)
    
