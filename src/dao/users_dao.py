from typing import Optional

import pydantic
import sqlalchemy.future

import src.core.db
import src.dao.base_dao
import src.models.user_models

 
class UsersDAO(src.dao.base_dao.BaseDAO): 
    model = src.models.user_models.Users
    
    async def get_by_email(self, email: pydantic.EmailStr) -> Optional[src.models.user_models.Users]:
        stmt = sqlalchemy.future.select(self.model).where(self.model.email == email)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

async def get_users_dao(session: src.core.db.SessionDepends) -> UsersDAO:
    return UsersDAO(session)
