import uuid
import fastapi
import starlette.middleware.base
import jose.jwt
import src.core.config
from unittest.mock import AsyncMock


class TestAuthMiddleware(starlette.middleware.base.BaseHTTPMiddleware):
    """Тестовый middleware для тестов"""
    
    def __init__(self, app):
        super().__init__(app)
        
        self.public_endpoints = {
            ('POST', '/auth/login'),
            ('POST', '/auth/register'),
            ('POST', '/auth/logout'),
            ('GET', '/docs'),
            ('GET', '/docs/'),
            ('GET', '/redoc'),
            ('GET', '/redoc/'),
            ('GET', '/openapi.json'),
        }
        
        # Тестовые пользователи
        self.test_users = {
            "00000000-0000-0000-0000-000000000001": {
                "id": uuid.UUID("00000000-0000-0000-0000-000000000001"),
                "email": "user@test.com",
                "name": "User",
                "surname": "Test",
                "role": "USER",
                "is_active": True,
            },
            "00000000-0000-0000-0000-000000000002": {
                "id": uuid.UUID("00000000-0000-0000-0000-000000000002"),
                "email": "admin@test.com",
                "name": "Admin",
                "surname": "Test",
                "role": "ADMIN",
                "is_active": True,
            },
            "00000000-0000-0000-0000-000000000003": {
                "id": uuid.UUID("00000000-0000-0000-0000-000000000003"),
                "email": "manager@test.com",
                "name": "Manager",
                "surname": "Test",
                "role": "MANAGER",
                "is_active": True,
            },
        }

    async def dispatch(self, request: fastapi.Request, call_next):
        if self._is_public_endpoint(request):
            return await call_next(request)
        
        token = self._get_token_from_request(request)
        # test_middleware.py - в методе dispatch после декодирования токена
        if not token:
            return fastapi.responses.JSONResponse(
                status_code=401,
                content={"detail": "Not authenticated"}
            )
        
        try:
            # Декодируем токен
            auth_data = src.core.config.get_auth_data()
            payload = jose.jwt.decode(token, auth_data.get('secret_key'), algorithms=[auth_data.get('algorithm')])
            
            print(f"DEBUG middleware: Decoded token payload: {payload}")
            
            
            # Проверяем срок действия токена
            import datetime
            expire = payload.get('exp')
            if expire:
                expire_time = datetime.datetime.fromtimestamp(expire, tz=datetime.timezone.utc)
                if expire_time < datetime.datetime.now(datetime.timezone.utc):
                    return fastapi.responses.JSONResponse(
                        status_code=401,
                        content={"detail": "Token expired"}
                    )
            
            user_id = payload.get('sub')
            print(f"DEBUG middleware: user_id from token: {user_id}")
            if not user_id:
                return fastapi.responses.JSONResponse(
                    status_code=401,
                    content={"detail": "Invalid token"}
                )
            
            # Ищем пользователя по ID в тестовых данных
            user = self.test_users.get(user_id)
            
            if not user:
                return fastapi.responses.JSONResponse(
                    status_code=401,
                    content={"detail": "User not found"}
                )
            
            if not user["is_active"]:
                return fastapi.responses.JSONResponse(
                    status_code=401,
                    content={"detail": "User is inactive"}
                )
            
            # Создаем объект пользователя для request.state
            # В методе dispatch после установки request.state.user добавьте отладочную печать:
            print(f"DEBUG: Setting request.state.user: id={user['id']}, email={user['email']}, role={user['role']}")

            # Создаем объект пользователя для request.state
            class UserObject:
                def __init__(self, user_data):
                    self.id = user_data["id"]
                    self.email = user_data["email"]
                    self.name = user_data["name"]
                    self.surname = user_data["surname"]
                    self.role = user_data["role"]
                    self.is_active = user_data["is_active"]
                
                # Добавляем метод для сериализации в JSON
                def dict(self):
                    return {
                        "id": str(self.id),
                        "email": self.email,
                        "name": self.name,
                        "surname": self.surname,
                        "role": self.role,
                        "is_active": self.is_active
                    }

            # Устанавливаем пользователя в request.state
            request.state.user = UserObject(user)
            
            # Продолжаем выполнение запроса
            response = await call_next(request)
            return response
            
        except jose.jwt.JWTError:
            return fastapi.responses.JSONResponse(
                status_code=401,
                content={"detail": "Invalid token"}
            )
        except Exception as e:
            print(f'Test middleware error: {e}')
            import traceback
            traceback.print_exc()
            return fastapi.responses.JSONResponse(
                status_code=500,
                content={"detail": "Internal server error"}
            )
    
    def _is_public_endpoint(self, request: fastapi.Request) -> bool:
        path = request.url.path.rstrip('/')
        return (request.method, path) in self.public_endpoints
    
    def _get_token_from_request(self, request: fastapi.Request) -> str | None:
        # Получаем токен из куки
        token = request.cookies.get("access_token")
        if token:
            return token
        
        # Пробуем получить из заголовка Authorization
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            return auth_header.replace("Bearer ", "")
        
        return None