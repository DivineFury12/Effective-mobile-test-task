import uuid
import re

import fastapi
import starlette.middleware.base
import sqlalchemy

import src.core.populate_db
import src.services.auth_service
import src.dao.mock_data as mock_data
import jose.jwt
import src.core.config


class DBAuthMiddleware(starlette.middleware.base.BaseHTTPMiddleware):
    
    def __init__(self, app):
        super().__init__(app)
        
        self._endpoint_cache = None
        self._cache_timestamp = 0
        
        self.public_endpoints = {
            ('POST', '/auth/login'),
            ('POST', '/auth/register'),
            ('POST', '/auth/logout'),
            ('GET', '/docs'),
            ('GET', '/docs/'),
            ('GET', '/redoc'),
            ('GET', '/redoc/'),
            ('GET', '/openapi.json'),
            ('GET', '/static/swagger-ui.css'),
            ('GET', '/static/swagger-ui-bundle.js'),
            ('GET', '/static/swagger-ui-standalone-preset.js'),
            ('GET', '/static/favicon-32x32.png'),
            ('GET', '/static/favicon-16x16.png'),
        }

    async def dispatch(self, request: fastapi.Request, call_next):
        if self._is_public_endpoint(request):
            return await call_next(request)
        
        token = self._get_token_from_request(request)
        if not token:
            return fastapi.responses.JSONResponse(
                status_code=401,
                content={"detail": "Not authenticated"}
            )
        
        try:
            # Декодируем токен
            auth_data = src.core.config.get_auth_data()
            payload = jose.jwt.decode(token, auth_data.get('secret_key'), algorithms=[auth_data.get('algorithm')])
            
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
            if not user_id:
                return fastapi.responses.JSONResponse(
                    status_code=401,
                    content={"detail": "Invalid token"}
                )
            
            # Получаем пользователя из базы данных
            from src.core.db import get_session
            from src.dao.users_dao import UsersDAO
            
            session_generator = get_session()
            session = await session_generator.__anext__()
            
            try:
                users_dao = UsersDAO(session)
                
                # Преобразуем строку в UUID
                try:
                    user_uuid = uuid.UUID(user_id)
                except ValueError:
                    return fastapi.responses.JSONResponse(
                        status_code=401,
                        content={"detail": "Invalid user ID format"}
                    )
                
                user = await users_dao.read(user_uuid)
                
                if not user:
                    return fastapi.responses.JSONResponse(
                        status_code=401,
                        content={"detail": "User not found"}
                    )
                
                if not user.is_active:
                    return fastapi.responses.JSONResponse(
                        status_code=401,
                        content={"detail": "User is inactive"}
                    )
                
                # Сохраняем пользователя в request.state
                request.state.user = user
                
                # Продолжаем выполнение запроса
                response = await call_next(request)
                return response
                
            finally:
                await session.close()
                
        except jose.jwt.JWTError:
            return fastapi.responses.JSONResponse(
                status_code=401,
                content={"detail": "Invalid token"}
            )
        except Exception as e:
            print(f'Middleware error: {e}')
            import traceback
            traceback.print_exc()
            return fastapi.responses.JSONResponse(
                status_code=500,
                content={"detail": "Internal server error"}
            )
    
    def _is_public_endpoint(self, request: fastapi.Request) -> bool:
        path = request.url.path.rstrip('/')
        
        # Базовые проверки
        if (request.method, path) in self.public_endpoints:
            return True
        
        return False
    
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