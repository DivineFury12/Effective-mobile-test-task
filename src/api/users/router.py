import typing
import uuid

import fastapi

import src.services.auth_service
import src.models.user_models
import src.schemas.user_schemas
import src.schemas.auth_schemas


router = fastapi.APIRouter(prefix='/users', tags=['Users'])

@router.get('/')
async def get_all_users(
    page: int = 0,
    size: int = 20,
    admin = fastapi.Depends(src.services.auth_service.get_current_if_admin),
    users_dao = (
        fastapi.Depends(src.dao.users_dao.get_users_dao)
        ),
) -> src.schemas.user_schemas.PaginatedResponse:
    users = await users_dao.read_all(page * size, size)
    count = len(users)
    
    user_schemas = [src.schemas.user_schemas.UserProfileSchema.model_validate(user) for user in users]
    
    return src.schemas.user_schemas.PaginatedResponse(
        items=user_schemas,
        total=count,
        page=page,
        size=size,
    )

@router.get('/{id}')
async def get_user_by_id(
    id: uuid.UUID,
    user: src.models.user_models.User = (
        fastapi.Depends(src.services.auth_service.get_current_user)),
    users_dao = fastapi.Depends(src.dao.users_dao.get_users_dao),
    ) -> src.schemas.user_schemas.UserProfileSchema:
    access_provided = (
        user.role == src.schemas.auth_schemas.Role.ADMIN.value
        or str(user.id) == str(id))
    if not access_provided:
        raise fastapi.HTTPException(
            status_code=fastapi.status.HTTP_403_FORBIDDEN,
            detail='У вас недостаточно прав на просмотр этого пользователя',
        )
    requested_user = await users_dao.read(id)
    if not requested_user:
        raise fastapi.HTTPException(
            status_code=fastapi.status.HTTP_404_NOT_FOUND,
            detail='Пользователь не найден',
        )
    
    return src.schemas.user_schemas.UserProfileSchema.model_validate(requested_user)


@router.post('/me')
async def get_me(user_data = fastapi.Depends(src.services.auth_service.get_current_user)):
    return user_data
    
@router.put('/me')
async def update_me(
    user_data: typing.Union[src.schemas.user_schemas.UserUpdateProfile, src.schemas.user_schemas.AdminUpdateProfile],
    user = fastapi.Depends(src.services.auth_service.get_current_user),
    users_dao = fastapi.Depends(src.dao.users_dao.get_users_dao),
    ):
    try:
        user = await users_dao.update(user.id, **user_data.model_dump())
        return user
    except Exception as e:
        return {'error': str(e)}


@router.put('/{id}')
async def update_user_by_id(
    id: uuid.UUID,
    user_data: src.schemas.user_schemas.UserUpdateProfile,
    user = fastapi.Depends(src.services.auth_service.get_current_user),
    users_dao = fastapi.Depends(src.dao.users_dao.get_users_dao),
) -> src.schemas.user_schemas.UserProfileSchema:
    access_provided = (
        user.role == src.schemas.user_schemas.Role.ADMIN.value
        or str(user.id) == str(id))
    if not access_provided:
        raise fastapi.HTTPException(
            status_code=fastapi.status.HTTP_403_FORBIDDEN,
            detail='У вас недостаточно прав на изменение этого пользователя',
        )
    
    updated_user = await users_dao.update(id, **user_data.model_dump())
    return src.schemas.user_schemas.UserProfileSchema.model_validate(updated_user)

@router.delete('/{id}')
async def delete_user_by_id(
    id: uuid.UUID,
    admin = fastapi.Depends(src.services.auth_service.get_current_if_admin),
    users_dao = fastapi.Depends(src.dao.users_dao.get_users_dao),
):
    if not admin:
        raise fastapi.HTTPException(
            status_code=fastapi.status.HTTP_403_FORBIDDEN,
            detail='У вас недостаточно прав на удаление этого пользователя',
        )
    
    deleted_user = await users_dao.update(id, is_active=False)
    if deleted_user:
        return 'Пользователь деактивирован', fastapi.status.HTTP_204_NO_CONTENT
    
    raise fastapi.HTTPException(
        status_code=fastapi.status.HTTP_404_NOT_FOUND,
        detail='Пользователь не найден',
    )
    

@router.post('/', status_code=fastapi.status.HTTP_201_CREATED)
async def create_user_by_admin(
    user_data: src.schemas.auth_schemas.RegistrationSchema,
    admin = fastapi.Depends(src.services.auth_service.get_current_if_admin),
    users_dao = fastapi.Depends(src.dao.users_dao.get_users_dao),
):
    user = await users_dao.get_by_email(email=user_data.email)
    
    if user:
        raise fastapi.HTTPException(
            status_code=fastapi.status.HTTP_409_CONFLICT,
            detail='Пользователь уже существует'
        )
    
    user_profile = user_data.model_dump()
    user_profile['password'] = src.services.auth_service.get_password_hash(user_data.password)
    

    new_user = await users_dao.create(**user_profile)
    return src.schemas.auth_schemas.UserProfileSchema.model_validate(new_user)
    


