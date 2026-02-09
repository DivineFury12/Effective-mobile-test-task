import uuid

import fastapi

import src.services.auth_service
import src.dao.permission_dao
import src.schemas.permission_schemas
import src.models.permission_models


router = fastapi.APIRouter()


async def require_admin(
    current_user = fastapi.Depends(src.services.auth_service.get_current_if_admin)
):
    return current_user


@router.get(
    "/business-elements",
    response_model=list[src.schemas.permission_schemas.BusinessElementResponse],
    dependencies=[fastapi.Depends(require_admin)]
)
async def get_business_elements(
    permissions_dao: src.dao.permission_dao.PermissionsDAO = fastapi.Depends(
        src.dao.permission_dao.get_permissions_dao
    )
):
    """Получить все бизнес-элементы (только для админов)"""
    elements = await permissions_dao.get_all_business_elements()
    return elements


@router.post(
    "/business-elements",
    response_model=src.schemas.permission_schemas.BusinessElementResponse,
    status_code=201,
    dependencies=[fastapi.Depends(require_admin)]
)
async def create_business_element(
    element_data: src.schemas.permission_schemas.BusinessElementCreate,
    permissions_dao: src.dao.permission_dao.PermissionsDAO = fastapi.Depends(
        src.dao.permission_dao.get_permissions_dao
    )
):
    """Создать новый бизнес-элемент (только для админов)"""
    # Проверяем, нет ли уже элемента с таким именем
    existing = await permissions_dao.get_business_element_by_name(
        element_data.name
    )
    if existing:
        raise fastapi.HTTPException(
            status_code=400,
            detail="Business element with this name already exists"
        )
    
    element = await permissions_dao.create_business_element(
        element_data.dict()
    )
    await permissions_dao.session.commit()
    return element


# Эндпоинты для Endpoint Mappings
@router.get(
    "/endpoint-mappings",
    response_model=list[src.schemas.permission_schemas.EndpointMappingResponse],
    dependencies=[fastapi.Depends(require_admin)]
)
async def get_endpoint_mappings(
    permissions_dao: src.dao.permission_dao.PermissionsDAO = fastapi.Depends(
        src.dao.permission_dao.get_permissions_dao
    )
):
    """Получить все маппинги эндпоинтов (только для админов)"""
    mappings = await permissions_dao.get_all_endpoint_mappings()
    
    # Преобразуем для ответа
    response = []
    for mapping in mappings:
        mapping_dict = {
            "id": mapping.id,
            "business_element_id": mapping.business_element_id,
            "business_element_name": mapping.business_element.name,
            "http_method": mapping.http_method,
            "path_pattern": mapping.path_pattern,
            "required_action": mapping.required_action,
            "requires_ownership": mapping.requires_ownership,
            "description": mapping.description,
        }
        response.append(mapping_dict)
    
    return response


@router.post(
    "/endpoint-mappings",
    response_model=src.schemas.permission_schemas.EndpointMappingResponse,
    status_code=201,
    dependencies=[fastapi.Depends(require_admin)]
)
async def create_endpoint_mapping(
    mapping_data: src.schemas.permission_schemas.EndpointMappingCreate,
    permissions_dao: src.dao.permission_dao.PermissionsDAO = fastapi.Depends(
        src.dao.permission_dao.get_permissions_dao
    )
):
    element = await permissions_dao.get_business_element_by_id(
        mapping_data.business_element_id
    )
    if not element:
        raise fastapi.HTTPException(
            status_code=404,
            detail="Business element not found"
        )
    
    # Проверяем, нет ли уже маппинга с таким методом и путем
    existing = await permissions_dao.get_endpoint_mapping_by_method_and_path(
        mapping_data.http_method, mapping_data.path_pattern
    )
    if existing:
        raise fastapi.HTTPException(
            status_code=400,
            detail="Endpoint mapping with this method and path already exists"
        )
    
    mapping = await permissions_dao.create_endpoint_mapping(
        mapping_data.dict()
    )
    await permissions_dao.session.commit()
    
    # Возвращаем с именем бизнес-элемента
    return {
        **mapping_data.dict(),
        "id": mapping.id,
        "business_element_name": element.name
    }


@router.put(
    "/endpoint-mappings/{id}",  # mapping_id теперь UUID
    response_model=src.schemas.permission_schemas.EndpointMappingResponse,
    dependencies=[fastapi.Depends(require_admin)]
)
async def update_endpoint_mapping(
    mapping_id: int,
    mapping_data: src.schemas.permission_schemas.EndpointMappingCreate,
    permissions_dao: src.dao.permission_dao.PermissionsDAO = fastapi.Depends(
        src.dao.permission_dao.get_permissions_dao
    )
):
    """Обновить маппинг эндпоинта (только для админов)"""
    mapping = await permissions_dao.get_endpoint_mapping_by_id(mapping_id)
    if not mapping:
        raise fastapi.HTTPException(
            status_code=404,
            detail="Endpoint mapping not found"
        )
    
    # Проверяем существование бизнес-элемента
    element = await permissions_dao.get_business_element_by_id(
        mapping_data.business_element_id
    )
    if not element:
        raise fastapi.HTTPException(
            status_code=404,
            detail="Business element not found"
        )
    
    updated_mapping = await permissions_dao.update_endpoint_mapping(
        mapping_id, mapping_data.dict()
    )
    
    if not updated_mapping:
        raise fastapi.HTTPException(
            status_code=500,
            detail="Failed to update endpoint mapping"
        )
    
    await permissions_dao.session.commit()
    
    return {
        **mapping_data.dict(),
        "id": updated_mapping.id,
        "business_element_name": element.name
    }


@router.delete(
    "/endpoint-mappings/{mapping_id}",
    status_code=204,
    dependencies=[fastapi.Depends(require_admin)]
)
async def delete_endpoint_mapping(
    mapping_id: int,
    permissions_dao: src.dao.permission_dao.PermissionsDAO = fastapi.Depends(
        src.dao.permission_dao.get_permissions_dao
    )
):
    """Удалить маппинг эндпоинта (только для админов)"""
    mapping = await permissions_dao.delete_endpoint_mapping(mapping_id)
    if not mapping:
        raise fastapi.HTTPException(
            status_code=404,
            detail="Endpoint mapping not found"
        )
    
    await permissions_dao.session.commit()


# Эндпоинты для Role Permissions (access_roles_rules) - основные по ТЗ
@router.get(
    "/permissions",
    response_model=list[src.schemas.permission_schemas.RolePermissionResponse],
    dependencies=[fastapi.Depends(require_admin)]
)
async def get_all_permissions(
    role: str | None = None,
    permissions_dao: src.dao.permission_dao.PermissionsDAO = fastapi.Depends(
        src.dao.permission_dao.get_permissions_dao
    )
):
    """Получить все правила доступа (только для админов)"""
    if role:
        permissions = await permissions_dao.get_permissions_by_role(role)
    else:
        permissions = await permissions_dao.get_all_role_permissions()
    
    # Преобразуем для ответа
    response = []
    for perm in permissions:
        perm_dict = {
            "id": perm.id,
            "role": perm.role,
            "business_element_id": perm.business_element_id,
            "business_element_name": perm.business_element.name,
            "read_permission": perm.read_permission,
            "read_all_permission": perm.read_all_permission,
            "create_permission": perm.create_permission,
            "update_permission": perm.update_permission,
            "update_all_permission": perm.update_all_permission,
            "delete_permission": perm.delete_permission,
            "delete_all_permission": perm.delete_all_permission,
        }
        response.append(perm_dict)
    
    return response


@router.get(
    "/permissions/{permission_id}",
    response_model=src.schemas.permission_schemas.RolePermissionResponse,
    dependencies=[fastapi.Depends(require_admin)]
)
async def get_permission(
    permission_id: int,
    permissions_dao: src.dao.permission_dao.PermissionsDAO = fastapi.Depends(
        src.dao.permission_dao.get_permissions_dao
    )
):
    """Получить правило доступа по ID (только для админов)"""
    permission = await permissions_dao.get_role_permission_by_id(permission_id)
    if not permission:
        raise fastapi.HTTPException(
            status_code=404,
            detail="Permission not found"
        )
    
    return {
        "id": permission.id,
        "role": permission.role,
        "business_element_id": permission.business_element_id,
        "business_element_name": permission.business_element.name,
        "read_permission": permission.read_permission,
        "read_all_permission": permission.read_all_permission,
        "create_permission": permission.create_permission,
        "update_permission": permission.update_permission,
        "update_all_permission": permission.update_all_permission,
        "delete_permission": permission.delete_permission,
        "delete_all_permission": permission.delete_all_permission,
    }


@router.post(
    "/permissions",
    response_model=src.schemas.permission_schemas.RolePermissionResponse,
    status_code=201,
    dependencies=[fastapi.Depends(require_admin)]
)
async def create_permission(
    permission_data: src.schemas.permission_schemas.RolePermissionCreate,
    permissions_dao: src.dao.permission_dao.PermissionsDAO = fastapi.Depends(
        src.dao.permission_dao.get_permissions_dao
    )
):
    """Создать новое правило доступа (только для админов)"""
    # Проверяем существование бизнес-элемента
    element = await permissions_dao.get_business_element_by_id(
        permission_data.business_element_id
    )
    if not element:
        raise fastapi.HTTPException(
            status_code=404,
            detail="Business element not found"
        )
    
    # Проверяем, нет ли уже правила для этой роли и элемента
    existing = await permissions_dao.get_role_permission_by_role_and_element(
        permission_data.role.value,  # Преобразуем enum в строку
        permission_data.business_element_id
    )
    if existing:
        raise fastapi.HTTPException(
            status_code=400,
            detail="Permission rule already exists for this role and business element"
        )
    
    # Создаем правило (преобразуем role из enum в строку)
    permission_dict = permission_data.dict()
    permission_dict["role"] = permission_dict["role"].value
    
    permission = await permissions_dao.create_role_permission(permission_dict)
    await permissions_dao.session.commit()
    
    return {
        **permission_dict,
        "id": permission.id,
        "business_element_name": element.name
    }


@router.put(
    "/permissions/{permission_id}",
    response_model=src.schemas.permission_schemas.RolePermissionResponse,
    dependencies=[fastapi.Depends(require_admin)]
)
async def update_permission(
    permission_id: uuid.UUID,
    permission_data: src.schemas.permission_schemas.RolePermissionUpdate,
    permissions_dao: src.dao.permission_dao.PermissionsDAO = fastapi.Depends(
        src.dao.permission_dao.get_permissions_dao
    )
):
    """Обновить правило доступа (только для админов)"""
    permission = await permissions_dao.get_role_permission_by_id(permission_id)
    if not permission:
        raise fastapi.HTTPException(
            status_code=404,
            detail="Permission not found"
        )
    
    # Обновляем только переданные поля
    update_data = permission_data.dict(exclude_unset=True)
    
    updated_permission = await permissions_dao.update_role_permission(
        permission_id, update_data
    )
    
    if not updated_permission:
        raise fastapi.HTTPException(
            status_code=500,
            detail="Failed to update permission"
        )
    
    await permissions_dao.session.commit()
    
    # Получаем обновленное правило с загруженными связями
    updated_permission = await permissions_dao.get_role_permission_by_id(permission_id)
    
    return {
        "id": updated_permission.id,
        "role": updated_permission.role,
        "business_element_id": updated_permission.business_element_id,
        "business_element_name": updated_permission.business_element.name,
        "read_permission": updated_permission.read_permission,
        "read_all_permission": updated_permission.read_all_permission,
        "create_permission": updated_permission.create_permission,
        "update_permission": updated_permission.update_permission,
        "update_all_permission": updated_permission.update_all_permission,
        "delete_permission": updated_permission.delete_permission,
        "delete_all_permission": updated_permission.delete_all_permission,
    }


@router.delete(
    "/permissions/{permission_id}",
    status_code=204,
    dependencies=[fastapi.Depends(require_admin)]
)
async def delete_permission(
    permission_id: int,
    permissions_dao: src.dao.permission_dao.PermissionsDAO = fastapi.Depends(
        src.dao.permission_dao.get_permissions_dao
    )
):
    """Удалить правило доступа (только для админов)"""
    permission = await permissions_dao.delete_role_permission(permission_id)
    if not permission:
        raise fastapi.HTTPException(
            status_code=404,
            detail="Permission not found"
        )
    
    await permissions_dao.session.commit()


@router.get(
    "/summary/{role}",
    response_model=list[src.schemas.permission_schemas.PermissionSummaryResponse],
    dependencies=[fastapi.Depends(require_admin)]
)
async def get_permissions_summary(
    role: str,
    permissions_dao: src.dao.permission_dao.PermissionsDAO = fastapi.Depends(
        src.dao.permission_dao.get_permissions_dao
    )
):
    """Получить сводную информацию о правах для роли (только для админов)"""
    permissions = await permissions_dao.get_permissions_by_role(role)
    
    response = []
    for perm in permissions:
        permissions_dict = {
            "read": perm.read_permission,
            "read_all": perm.read_all_permission,
            "create": perm.create_permission,
            "update": perm.update_permission,
            "update_all": perm.update_all_permission,
            "delete": perm.delete_permission,
            "delete_all": perm.delete_all_permission,
        }
        
        response.append({
            "role": perm.role,
            "business_element": perm.business_element.name,
            "permissions": permissions_dict
        })
    
    return response