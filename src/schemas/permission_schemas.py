import uuid
import datetime
import pydantic
from pydantic import ConfigDict, Field
import src.schemas.auth_schemas


class BusinessElementBase(pydantic.BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: str | None = None


class BusinessElementCreate(BusinessElementBase):
    pass


class BusinessElementResponse(BusinessElementBase):
    id: uuid.UUID
    created_at: datetime.datetime
    updated_at: datetime.datetime
    
    model_config = ConfigDict(from_attributes=True)


class EndpointMappingBase(pydantic.BaseModel):
    business_element_id: uuid.UUID
    http_method: str = Field(..., pattern='^(GET|POST|PUT|DELETE|PATCH)$')
    path_pattern: str = Field(..., max_length=500)
    required_action: str = Field(..., pattern='^(read|read_all|create|update|update_all|delete|delete_all)$')
    requires_ownership: bool = False
    description: str | None = None


class EndpointMappingCreate(EndpointMappingBase):
    pass


class EndpointMappingResponse(EndpointMappingBase):
    id: uuid.UUID
    business_element_name: str
    created_at: datetime.datetime
    updated_at: datetime.datetime
    
    model_config = ConfigDict(from_attributes=True)


class RolePermissionBase(pydantic.BaseModel):
    role: src.schemas.auth_schemas.Role
    business_element_id: uuid.UUID
    read_permission: bool = False
    read_all_permission: bool = False
    create_permission: bool = False
    update_permission: bool = False
    update_all_permission: bool = False
    delete_permission: bool = False
    delete_all_permission: bool = False


class RolePermissionCreate(RolePermissionBase):
    pass


class RolePermissionUpdate(pydantic.BaseModel):
    read_permission: bool | None = None
    read_all_permission: bool | None = None
    create_permission: bool | None = None
    update_permission: bool | None = None
    update_all_permission: bool | None = None
    delete_permission: bool | None = None
    delete_all_permission: bool | None = None


class RolePermissionResponse(RolePermissionBase):
    id: uuid.UUID
    business_element_name: str
    created_at: datetime.datetime
    updated_at: datetime.datetime
    
    model_config = ConfigDict(from_attributes=True)


class PermissionSummaryResponse(pydantic.BaseModel):
    role: src.schemas.auth_schemas.Role
    business_element: str
    permissions: dict
    
    model_config = ConfigDict(from_attributes=True)