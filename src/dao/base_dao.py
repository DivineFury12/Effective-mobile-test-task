import typing

import sqlalchemy.exc
import sqlalchemy.ext.asyncio
import sqlalchemy


class BaseDAO:
    model = None
    
    def __init__(self, session: sqlalchemy.ext.asyncio.AsyncSession):
        self.session = session
    
    async def create(self,
                     **kwargs,
                     ) -> typing.Any:
        """Создает объект"""
        try:
            instance = self.model(**kwargs)

            self.session.add(instance)
            await self.session.commit()
            await self.session.refresh(instance)
            
            return instance
    
        except sqlalchemy.exc.SQLAlchemyError:
            await self.session.rollback()
            raise sqlalchemy.exc.SQLAlchemyError
    
    async def read(self, id: int) -> typing.Optional[typing.Any]:
        """Получает объект по ID"""
        return await self.session.get(self.model, id)
    
    async def update(self, id: int, **kwargs) -> typing.Optional[typing.Any]:
        """Обновляет объект"""
        instance = await self.read(id)
        if instance:
            for key, value in kwargs.items():
                setattr(instance, key, value)
            await self.session.commit()
            await self.session.refresh(instance)
        return instance
    
    async def read_all(self,
                       offset: int = 0,
                       limit: int | None = None,
                       ) -> typing.List[typing.Any]:
                       
        if limit is not None:
            query = sqlalchemy.select(self.model).offset(offset).limit(limit)
            result = await self.session.execute(query)
        else:
            result = await self.session.execute(
                sqlalchemy.select(self.model).offset(offset)
            )
        return result.scalars().all()
    