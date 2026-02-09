# src/dao/permissions_dao.py
import sqlalchemy
import sqlalchemy.orm

import src.core.db
import src.models.permission_models


class PermissionsDAO:    
    def __init__(self, session: src.core.db.SessionDepends):
        self.session = session
    
    async def get_business_element_by_id(self, element_id: int):
        stmt = sqlalchemy.select(
            src.models.permission_models.ProtectedResource
        ).where(
            src.models.permission_models.ProtectedResource.id == element_id
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_business_element_by_name(self, name: str):
        stmt = sqlalchemy.select(
            src.models.permission_models.ProtectedResource
        ).where(
            src.models.permission_models.ProtectedResource.name == name
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_all_business_elements(self):
        stmt = sqlalchemy.select(src.models.permission_models.ProtectedResource)
        result = await self.session.execute(stmt)
        return result.scalars().all()
    
    async def create_business_element(self, element_data: dict):
        element = src.models.permission_models.ProtectedResource(**element_data)
        self.session.add(element)
        await self.session.flush()
        return element
    
    async def get_endpoint_mapping_by_id(self, mapping_id: int):
        stmt = sqlalchemy.select(
            src.models.permission_models.EndpointMapping
        ).where(
            src.models.permission_models.EndpointMapping.id == mapping_id
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_endpoint_mapping_by_method_and_path(self, method: str, path: str):
        stmt = sqlalchemy.select(
            src.models.permission_models.EndpointMapping
        ).where(
            src.models.permission_models.EndpointMapping.http_method == method,
            src.models.permission_models.EndpointMapping.path_pattern == path
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_all_endpoint_mappings(self):
        stmt = sqlalchemy.select(
            src.models.permission_models.EndpointMapping
        ).options(
            sqlalchemy.orm.joinedload(
                src.models.permission_models.EndpointMapping.business_element
            )
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
    
    async def create_endpoint_mapping(self, mapping_data: dict):
        mapping = src.models.permission_models.EndpointMapping(**mapping_data)
        self.session.add(mapping)
        await self.session.flush()
        return mapping
    
    async def update_endpoint_mapping(self, mapping_id: int, update_data: dict):
        mapping = await self.get_endpoint_mapping_by_id(mapping_id)
        if not mapping:
            return None
        
        for key, value in update_data.items():
            setattr(mapping, key, value)
        
        await self.session.flush()
        return mapping
    
    async def delete_endpoint_mapping(self, mapping_id: int):
        mapping = await self.get_endpoint_mapping_by_id(mapping_id)
        if mapping:
            await self.session.delete(mapping)
            await self.session.flush()
        return mapping
    
    async def get_role_permission_by_id(self, permission_id: int):
        stmt = sqlalchemy.select(
            src.models.permission_models.RolePermission
        ).where(
            src.models.permission_models.RolePermission.id == permission_id
        ).options(
            sqlalchemy.orm.joinedload(
                src.models.permission_models.RolePermission.business_element
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_role_permission_by_role_and_element(self, role: str, element_id: int):
        stmt = sqlalchemy.select(
            src.models.permission_models.RolePermission
        ).where(
            src.models.permission_models.RolePermission.role == role,
            src.models.permission_models.RolePermission.business_element_id == element_id
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_all_role_permissions(self):
        stmt = sqlalchemy.select(
            src.models.permission_models.RolePermission
        ).options(
            sqlalchemy.orm.joinedload(
                src.models.permission_models.RolePermission.business_element
            )
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
    
    async def get_permissions_by_role(self, role: str):
        stmt = sqlalchemy.select(
            src.models.permission_models.RolePermission
        ).where(
            src.models.permission_models.RolePermission.role == role
        ).options(
            sqlalchemy.orm.joinedload(
                src.models.permission_models.RolePermission.business_element
            )
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
    
    async def create_role_permission(self, permission_data: dict):
        permission = src.models.permission_models.RolePermission(**permission_data)
        self.session.add(permission)
        await self.session.flush()
        return permission
    
    async def update_role_permission(self, permission_id: int, update_data: dict):
        permission = await self.get_role_permission_by_id(permission_id)
        if not permission:
            return None
        
        for key, value in update_data.items():
            setattr(permission, key, value)
        
        await self.session.flush()
        return permission
    
    async def delete_role_permission(self, permission_id: int):
        permission = await self.get_role_permission_by_id(permission_id)
        if permission:
            await self.session.delete(permission)
            await self.session.flush()
        return permission


async def get_permissions_dao(
    session: src.core.db.SessionDepends
) -> PermissionsDAO:
    return PermissionsDAO(session)