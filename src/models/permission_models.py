import enum
import uuid

import sqlalchemy
import sqlalchemy.orm

import src.core.db
import src.schemas.auth_schemas


class HTTPMethodEnum(str, enum.Enum):
    GET = 'GET'
    POST = 'POST'
    PUT = 'PUT'
    DELETE = 'DELETE'
    PATCH = 'PATCH'


class PermissionActionEnum(str, enum.Enum):
    READ = 'read'
    READ_ALL = 'read_all'
    CREATE = 'create'
    UPDATE = 'update'
    UPDATE_ALL = 'update_all'
    DELETE = 'delete'
    DELETE_ALL = 'delete_all'


class ProtectedResource(src.core.db.Base):
    __tablename__ = 'business_elements'
    
    id: sqlalchemy.orm.Mapped[uuid.UUID] = sqlalchemy.orm.mapped_column(
        sqlalchemy.UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    name: sqlalchemy.orm.Mapped[str] = sqlalchemy.orm.mapped_column(
        sqlalchemy.String(100), 
        unique=True, 
        nullable=False, 
        index=True
    )
    description: sqlalchemy.orm.Mapped[str | None] = sqlalchemy.orm.mapped_column(
        sqlalchemy.Text, 
        nullable=True
    )
    
    endpoint_mappings: sqlalchemy.orm.Mapped[list['EndpointMapping']] = sqlalchemy.orm.relationship(
        back_populates='business_element', 
        cascade='all, delete-orphan'
    )
    role_permissions: sqlalchemy.orm.Mapped[list['RolePermission']] = sqlalchemy.orm.relationship(
        back_populates='business_element',
        cascade='all, delete-orphan'
    )


class EndpointMapping(src.core.db.Base):
    
    id: sqlalchemy.orm.Mapped[uuid.UUID] = sqlalchemy.orm.mapped_column(
        sqlalchemy.UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    
    business_element_id: sqlalchemy.orm.Mapped[uuid.UUID] = sqlalchemy.orm.mapped_column(
        sqlalchemy.ForeignKey('business_elements.id', ondelete='CASCADE'),
        nullable=False
    )
    
    http_method: sqlalchemy.orm.Mapped[HTTPMethodEnum] = sqlalchemy.orm.mapped_column(
        sqlalchemy.Enum(HTTPMethodEnum, name='http_method_enum'),
        nullable=False
    )
    
    path_pattern: sqlalchemy.orm.Mapped[str] = sqlalchemy.orm.mapped_column(
        sqlalchemy.String(500), 
        nullable=False
    )
    
    required_action: sqlalchemy.orm.Mapped[PermissionActionEnum] = sqlalchemy.orm.mapped_column(
        sqlalchemy.Enum(PermissionActionEnum, name='permission_action_enum'),
        nullable=False
    )
    
    requires_ownership: sqlalchemy.orm.Mapped[bool] = sqlalchemy.orm.mapped_column(
        sqlalchemy.Boolean, 
        default=False
    )
    
    description: sqlalchemy.orm.Mapped[str | None] = sqlalchemy.orm.mapped_column(
        sqlalchemy.Text, 
        nullable=True
    )
    
    business_element: sqlalchemy.orm.Mapped['ProtectedResource'] = sqlalchemy.orm.relationship(
        back_populates='endpoint_mappings'
    )
    
    __table_args__ = (
        sqlalchemy.UniqueConstraint('http_method', 'path_pattern', name='uq_method_path'),
    )


class RolePermission(src.core.db.Base):
    
    id: sqlalchemy.orm.Mapped[uuid.UUID] = sqlalchemy.orm.mapped_column(
        sqlalchemy.UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    
    role: sqlalchemy.orm.Mapped[src.schemas.auth_schemas.Role] = sqlalchemy.orm.mapped_column(
        sqlalchemy.Enum(src.schemas.auth_schemas.Role, name='role_enum'),
        nullable=False,
    )
    
    business_element_id: sqlalchemy.orm.Mapped[uuid.UUID] = sqlalchemy.orm.mapped_column(
        sqlalchemy.ForeignKey('business_elements.id', ondelete='CASCADE'),
        nullable=False
    )
    
    read_permission: sqlalchemy.orm.Mapped[bool] = sqlalchemy.orm.mapped_column(
        sqlalchemy.Boolean, 
        default=False
    )
    read_all_permission: sqlalchemy.orm.Mapped[bool] = sqlalchemy.orm.mapped_column(
        sqlalchemy.Boolean, 
        default=False
    )
    create_permission: sqlalchemy.orm.Mapped[bool] = sqlalchemy.orm.mapped_column(
        sqlalchemy.Boolean, 
        default=False
    )
    update_permission: sqlalchemy.orm.Mapped[bool] = sqlalchemy.orm.mapped_column(
        sqlalchemy.Boolean, 
        default=False
    )
    update_all_permission: sqlalchemy.orm.Mapped[bool] = sqlalchemy.orm.mapped_column(
        sqlalchemy.Boolean, 
        default=False
    )
    delete_permission: sqlalchemy.orm.Mapped[bool] = sqlalchemy.orm.mapped_column(
        sqlalchemy.Boolean, 
        default=False
    )
    delete_all_permission: sqlalchemy.orm.Mapped[bool] = sqlalchemy.orm.mapped_column(
        sqlalchemy.Boolean, 
        default=False
    )

    business_element: sqlalchemy.orm.Mapped['ProtectedResource'] = sqlalchemy.orm.relationship(
        back_populates='role_permissions'
    )
    
    __table_args__ = (
        sqlalchemy.UniqueConstraint('role', 'business_element_id', name='uq_role_element'),
    )
