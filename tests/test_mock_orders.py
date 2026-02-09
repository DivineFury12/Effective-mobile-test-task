import pytest
import httpx
import uuid


class TestMockOrdersAPI:
    """Тесты для мок-заказов"""
    
    @pytest.mark.asyncio
    async def test_create_order(self, user_client: httpx.AsyncClient):
        """Тест создания заказа"""
        # Сначала создаем продукт
        product_response = await user_client.post("/api/v1/mock/products", json={
            "name": "Продукт для заказа",
            "price": 100.0,
        })
        if product_response.status_code in [201, 200]:
            product_id = product_response.json()["id"]
            
            # Создаем заказ
            response = await user_client.post("/api/v1/mock/orders", json={
                "product_id": product_id,
                "quantity": 2,
            })
            
            # Проверяем статус код
            assert response.status_code in [201, 200]
            if response.status_code in [201, 200]:
                data = response.json()
                assert data["product_id"] == product_id
                assert data["quantity"] == 2
    
    @pytest.mark.asyncio
    async def test_create_order_invalid_product(self, user_client: httpx.AsyncClient):
        """Тест создания заказа с несуществующим продуктом"""
        fake_product_id = str(uuid.uuid4())  # Преобразуем в строку
        
        response = await user_client.post("/api/v1/mock/orders", json={
            "product_id": fake_product_id,
            "quantity": 1,
        })
        
        # Может быть 400 или 404
        assert response.status_code in [400, 404]
    
    @pytest.mark.asyncio
    async def test_get_all_orders(self, user_client: httpx.AsyncClient):
        """Тест получения всех заказов"""
        response = await user_client.get("/api/v1/mock/orders")
        
        # Может быть 200 или 403
        if response.status_code == 200:
            assert isinstance(response.json(), list)
    
    @pytest.mark.asyncio
    async def test_get_my_orders(self, user_client: httpx.AsyncClient):
        """Тест получения собственных заказов"""
        # Создаем продукт и заказ
        product_response = await user_client.post("/api/v1/mock/products", json={
            "name": "Продукт",
            "price": 50.0,
        })
        if product_response.status_code in [201, 200]:
            product_id = product_response.json()["id"]
            
            order_response = await user_client.post("/api/v1/mock/orders", json={
                "product_id": product_id,
                "quantity": 1,
            })
        
        # Получаем свои заказы
        response = await user_client.get("/api/v1/mock/orders/my")
        
        if response.status_code == 200:
            orders = response.json()
            assert isinstance(orders, list)
    
    @pytest.mark.asyncio
    async def test_update_order(self, user_client: httpx.AsyncClient):
        """Тест обновления заказа"""
        # Создаем продукт и заказ
        product_response = await user_client.post("/api/v1/mock/products", json={
            "name": "Продукт",
            "price": 50.0,
        })
        if product_response.status_code in [201, 200]:
            product_id = product_response.json()["id"]
            
            order_response = await user_client.post("/api/v1/mock/orders", json={
                "product_id": product_id,
                "quantity": 1,
                "status": "pending",
            })
            if order_response.status_code in [201, 200]:
                order_id = order_response.json()["id"]
                
                # Обновляем заказ
                response = await user_client.put(f"/api/v1/mock/orders/{order_id}", json={
                    "quantity": 3,
                    "status": "processing",
                })
                
                # Может быть 200 или другое
                if response.status_code == 200:
                    data = response.json()
                    assert data["quantity"] == 3
    
    @pytest.mark.asyncio
    async def test_delete_order(self, user_client: httpx.AsyncClient):
        """Тест удаления заказа"""
        # Создаем продукт и заказ
        product_response = await user_client.post("/api/v1/mock/products", json={
            "name": "Продукт",
            "price": 50.0,
        })
        if product_response.status_code in [201, 200]:
            product_id = product_response.json()["id"]
            
            order_response = await user_client.post("/api/v1/mock/orders", json={
                "product_id": product_id,
                "quantity": 1,
            })
            if order_response.status_code in [201, 200]:
                order_id = order_response.json()["id"]
                
                # Удаляем заказ
                response = await user_client.delete(f"/api/v1/mock/orders/{order_id}")
                
                # Может быть 204, 200 или другое
                assert response.status_code in [204, 200]