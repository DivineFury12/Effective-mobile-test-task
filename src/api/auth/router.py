import fastapi

import src.services.auth_service
import src.dao.users_dao
import src.schemas.auth_schemas

router = fastapi.APIRouter(prefix='/auth', tags=['Auth'])

@router.post('/register', status_code=fastapi.status.HTTP_201_CREATED)
async def register_user(
    response: fastapi.Response,
    user_data: src.schemas.auth_schemas.RegistrationSchema,
    users_dao = (
        fastapi.Depends(src.dao.users_dao.get_users_dao)),
) -> src.schemas.auth_schemas.RegistrationResponse:
    user = await users_dao.get_by_email(email=user_data.email)
    
    if user:
        raise fastapi.HTTPException(
            status_code=fastapi.status.HTTP_409_CONFLICT,
            detail='Пользователь уже существует'
        )
    
    user_profile = user_data.model_dump(exclude='password_again')
    user_profile['password'] = src.services.auth_service.get_password_hash(user_data.password)
    
    

    new_user = await users_dao.create(**user_profile)
    access_token = src.services.auth_service.create_token(
        data={'sub': str(new_user.id)},
        role=new_user.role,
        )
    response.set_cookie(key='access_token', value=access_token, httponly=True)
    return src.schemas.auth_schemas.RegistrationResponse(
        **user_data.model_dump(exclude={'password', 'password_again'}),
    )

@router.post('/login')
async def login_user(
    response: fastapi.Response, 
    user_data: src.schemas.auth_schemas.UserLogin,
    users_dao = (
        fastapi.Depends(src.dao.users_dao.get_users_dao)),
):
    check = await src.services.auth_service.authenticate_user(user_data.email, user_data.password, users_dao)
    if check is None:
        raise fastapi.HTTPException(
            status_code=fastapi.status.HTTP_423_LOCKED,
            detail='Неверная почта или пароль')
    
    if not check.is_active:
        raise fastapi.HTTPException(
            status_code=fastapi.status.HTTP_401_UNAUTHORIZED,
            detail='Аккаунт не активирован')

    access_token = src.services.auth_service.create_token(
        data={'sub': str(check.id)},
        role=check.role,
        )
    response.set_cookie(key='access_token', value=access_token, httponly=True)
    return {
        'access_token': access_token,
        'refresh_token': None,
    }

@router.post('/logout')
async def logout_user(response: fastapi.Response):
    response.delete_cookie(key='access_token')
    
    return {'message': 'Вы успешно вышли из аккаунта'}