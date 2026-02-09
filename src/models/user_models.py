import uuid

import sqlalchemy
import sqlalchemy.orm

import src.core.db
import src.schemas.auth_schemas

class User(src.core.db.Base):
    id: sqlalchemy.orm.Mapped[uuid.UUID] = (
        sqlalchemy.orm.mapped_column(
            primary_key=True,
            default=uuid.uuid4,
        )
    )
    email: sqlalchemy.orm.Mapped[str] = sqlalchemy.orm.mapped_column(
        unique=True,
        nullable=False,
    )
    password: sqlalchemy.orm.Mapped[str] = sqlalchemy.orm.mapped_column(
        nullable=False
    )
    name: sqlalchemy.orm.Mapped[str] = sqlalchemy.orm.mapped_column(
        nullable=False,
    )
    surname: sqlalchemy.orm.Mapped[str] = sqlalchemy.orm.mapped_column(
        nullable=False,
    )
    role: sqlalchemy.orm.Mapped[src.schemas.auth_schemas.Role] = (
        sqlalchemy.orm.mapped_column(
            default=src.schemas.auth_schemas.Role.USER,
            server_default=src.schemas.auth_schemas.Role.USER.value,
        )
    )
    is_active: sqlalchemy.orm.Mapped[bool] = sqlalchemy.orm.mapped_column(
        default=True,
        server_default=sqlalchemy.text('true')
    )
    
    __table_args__ = {'extend_existing': True}
    
    def __repr__(self):
        return f'{self.__class__.__name__}(id={self.id})'