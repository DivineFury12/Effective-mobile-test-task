import src.services.auth_service
import src.core.db
import src.dao.users_dao
import src.schemas.auth_schemas

async def init_admin():
    await src.core.db.SetupDB().setup()
    admin_data = {
        'email': 'admin@admin.com',
        'password': f'{src.services.auth_service.get_password_hash('admin')}',
        'name': 'Admin',
        'surname': '',
        'role': src.schemas.auth_schemas.Role.ADMIN.value,
        
    }
    
    async with src.core.db.new_session() as session:
        users_dao = src.dao.users_dao.UsersDAO(session)
    
        admin = await users_dao.get_by_email(admin_data['email'])
    if admin:
        return admin
    
    admin = await users_dao.create(**admin_data)
    
    return admin