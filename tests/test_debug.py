import pytest
import httpx
import jose.jwt
import src.core.config


@pytest.mark.asyncio
async def test_token_decode(user_token: str):
    """Тест декодирования токена"""
    print(f"Token: {user_token}")
    
    auth_data = src.core.config.get_auth_data()
    print(f"Auth config: secret_key={auth_data.get('secret_key')[:20]}..., algorithm={auth_data.get('algorithm')}")
    
    try:
        payload = jose.jwt.decode(user_token, auth_data.get('secret_key'), algorithms=[auth_data.get('algorithm')])
        print(f"Decoded payload: {payload}")
        print(f"User ID in token: {payload.get('sub')}")
    except Exception as e:
        print(f"Error decoding token: {e}")


@pytest.mark.asyncio
async def test_simple_request(user_client: httpx.AsyncClient):
    """Простой тест запроса"""
    print(f"Cookies: {user_client.cookies}")
    
    # Пробуем получить текущего пользователя
    response = await user_client.post("/users/me")
    
    print(f"Status: {response.status_code}")
    print(f"Headers: {dict(response.headers)}")
    print(f"Body: {response.text}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"Response data: {data}")


# test_debug.py - добавьте этот тест для отладки
@pytest.mark.asyncio
async def test_user_me_debug(user_client: httpx.AsyncClient):
    """Отладочный тест для /users/me"""
    print("=" * 50)
    print("Testing /users/me endpoint")
    print(f"Cookies: {user_client.cookies}")
    print(f"Headers: {dict(user_client.headers)}")
    
    # Пробуем разные варианты
    for endpoint in ["/users/me", "/auth/me"]:
        for method in ["POST", "GET"]:
            try:
                if method == "POST":
                    response = await user_client.post(endpoint)
                else:
                    response = await user_client.get(endpoint)
                
                print(f"\n{method} {endpoint}:")
                print(f"  Status: {response.status_code}")
                print(f"  Body: {response.text}")
                print(f"  Headers: {dict(response.headers)}")
            except Exception as e:
                print(f"\nError with {method} {endpoint}: {e}")
    
    print("=" * 50)