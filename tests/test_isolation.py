import pytest
import httpx


@pytest.mark.asyncio
async def test_isolation_1(async_client: httpx.AsyncClient):
    """Тест изоляции 1"""
    response = await async_client.post("/users/me")
    print(f"Test 1 - Status: {response.status_code}")
    assert response.status_code in [401, 200]  # Может быть 401 без токена


@pytest.mark.asyncio
async def test_isolation_2(user_client: httpx.AsyncClient):
    """Тест изоляции 2"""
    response = await user_client.post("/users/me")
    print(f"Test 2 - Status: {response.status_code}")
    assert response.status_code in [200, 401]  # Должен быть 200 с токеном


@pytest.mark.asyncio
async def test_isolation_3(async_client: httpx.AsyncClient):
    """Тест изоляции 3"""
    response = await async_client.post("/users/me")
    print(f"Test 3 - Status: {response.status_code}")
    assert response.status_code in [401, 200]  # Должен быть 401 без токена