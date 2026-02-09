import datetime
import typing

import sqlalchemy
import sqlalchemy.ext.asyncio
import sqlalchemy.orm
import fastapi


import src.core.config

DB_URL = src.core.config.get_db_url()

engine = sqlalchemy.ext.asyncio.create_async_engine(DB_URL)
new_session = sqlalchemy.ext.asyncio.async_sessionmaker(
    engine,
    expire_on_commit=False
)

async def get_session() -> typing.AsyncGenerator[sqlalchemy.ext.asyncio.AsyncSession, None]:
    async with new_session() as session:
        yield session

SessionDepends = typing.Annotated[sqlalchemy.ext.asyncio.AsyncSession, fastapi.Depends(get_session)]

class Base(sqlalchemy.orm.DeclarativeBase,
           sqlalchemy.ext.asyncio.AsyncAttrs):
    __abstract__ = True
    
    @sqlalchemy.orm.declared_attr.directive
    def __tablename__(cls):
        return f'{cls.__name__.lower()}s'
    
    created_at: sqlalchemy.orm.Mapped[datetime.datetime] = sqlalchemy.orm.mapped_column(
        server_default=sqlalchemy.text('CURRENT_TIMESTAMP')
    )
    updated_at: sqlalchemy.orm.Mapped[datetime.datetime] = sqlalchemy.orm.mapped_column(
        server_default=sqlalchemy.text('CURRENT_TIMESTAMP'),
        onupdate=datetime.datetime.now
    )


class SetupDB:
    async def setup(self):
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            await conn.run_sync(Base.metadata.create_all)
            return True