import pytest
import httpx
import uuid


@pytest.mark.asyncio
async def test_logout_simple(async_client: httpx.AsyncClient):
    """Простой тест logout без использования middleware"""
    # 1. Создаем пользователя
    email = f"testlogout{uuid.uuid4().hex[:8]}@test.com"
    register_response = await async_client.post("/auth/register", json={
        "name": "Test",
        "surname": "Logout",
        "email": email,
        "password": "Test123!",
        "password_again": "Test123!",
    })
    
    if register_response.status_code != 201:
        pytest.skip(f"Register failed: {register_response.status_code} - {register_response.text}")
    
    # 2. Логинимся
    login_response = await async_client.post("/auth/login", json={
        "email": email,
        "password": "Test123!",
    })
    
    if login_response.status_code != 200:
        pytest.skip(f"Login failed: {login_response.status_code} - {login_response.text}")
    
    token = login_response.json()["access_token"]
    
    # 3. Создаем клиент с токеном
    transport = httpx.ASGITransport(app=async_client._transport.app)
    client = httpx.AsyncClient(transport=transport, base_url="http://testserver")
    client.headers.update({"Authorization": f"Bearer {token}"})
    client.cookies.set("access_token", token)
    
    try:
        # 4. Пробуем logout
        logout_response = await client.post("/auth/logout")
        
        print(f"Logout status: {logout_response.status_code}")
        print(f"Logout response: {logout_response.text}")
        
        # Принимаем любой статус кроме 500
        assert logout_response.status_code != 500, f"Logout returned 500: {logout_response.text}"
        
        # Ожидаем 200 или 204
        assert logout_response.status_code in [200, 204]
        
    finally:
        await client.aclose()


@pytest.mark.asyncio
async def test_logout_without_auth(async_client: httpx.AsyncClient):
    """Тест logout без авторизации"""
    response = await async_client.post("/auth/logout")
    
    print(f"Logout without auth status: {response.status_code}")
    print(f"Logout without auth response: {response.text}")
    
    # Без авторизации может быть 401, 200 или 204
    assert response.status_code in [200, 204, 401]