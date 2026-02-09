import datetime
import uuid

import fastapi
import jose.jwt
import passlib.context
import pydantic

import src.models.user_models
import src.core.config
import src.dao.users_dao
import src.schemas.auth_schemas

password_context = passlib.context.CryptContext(schemes=['bcrypt'], deprecated='auto')

def get_password_hash(password: str) -> str:
    return password_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_context.verify(plain_password, hashed_password)

async def authenticate_user(
    email: pydantic.EmailStr,
    password: str,
    users_dao: src.dao.users_dao.UsersDAO,
    ):
    user = await users_dao.get_by_email(email)
    if not user or not verify_password(password, user.password):
        return None
    
    return user

def create_token(
    data: dict[str, str],
    role: src.schemas.auth_schemas.Role) -> str:
    to_encode = data.copy()
    expiration_time = (datetime.datetime.now(datetime.timezone.utc) + 
                       datetime.timedelta(minutes=src.core.config.config.TOKEN_EXPIRE_MINUTES))
    to_encode.update(
        {'exp': expiration_time,
         'iat': datetime.datetime.now(datetime.timezone.utc),
         'role': role.value,
         }
        )
    
    auth_data = src.core.config.get_auth_data()
    encode_jwt = jose.jwt.encode(to_encode,
                                 auth_data.get('secret_key'),
                                 algorithm=auth_data.get('algorithm'),
                    )
    return encode_jwt

def get_token(request: fastapi.Request) -> str:
    token: str = request.cookies.get('access_token')
    if not token:
        raise fastapi.HTTPException(
            status_code=fastapi.status.HTTP_401_UNAUTHORIZED,
            detail='Not authenticated',
            )
    
    return token

async def get_current_user(
    token: str = fastapi.Depends(get_token),
    users_dao: src.dao.users_dao.UsersDAO = (
        fastapi.Depends(src.dao.users_dao.get_users_dao)
        ),
    ):
    try:
        auth_data = src.core.config.get_auth_data()
        payload = jose.jwt.decode(token, auth_data.get('secret_key'), algorithms=[auth_data.get('algorithm')])
    except jose.jwt.JWTError:
        raise fastapi.HTTPException(
            status_code=fastapi.status.HTTP_401_UNAUTHORIZED,
            detail='Токен не валиден',
            )
    
    expire = payload.get('exp')
    expire_time = datetime.datetime.fromtimestamp(expire, tz=datetime.timezone.utc)
    if (not expire) or expire_time < datetime.datetime.now(datetime.timezone.utc):
        raise fastapi.HTTPException(
            status_code=fastapi.status.HTTP_401_UNAUTHORIZED,
            detail='Токен истек',
        )
    
    user_id = payload.get('sub')
    if not user_id:
        raise fastapi.HTTPException(
            status_code=fastapi.status.HTTP_401_UNAUTHORIZED,
            detail='Нет информации об ID пользователя в токене',
        )
    
    # ВАЖНО: Преобразуем строку в UUID для использования в DAO
    try:
        user_uuid = uuid.UUID(user_id)
    except ValueError:
        raise fastapi.HTTPException(
            status_code=fastapi.status.HTTP_400_BAD_REQUEST,
            detail='Неверный формат ID пользователя в токене',
        )
    
    user = await users_dao.read(user_uuid)
    
    return user

async def get_current_if_admin(current_user: src.models.user_models = (
    fastapi.Depends(get_current_user)),
    ):
    if current_user is None:
        raise fastapi.HTTPException(
            status_code=fastapi.status.HTTP_401_UNAUTHORIZED,
            )
    
    if current_user.role == src.schemas.auth_schemas.Role.ADMIN.value:
        return current_user
    
    raise fastapi.HTTPException(
        status_code=fastapi.status.HTTP_403_FORBIDDEN,
        detail='У вас нет прав администратора',
    )