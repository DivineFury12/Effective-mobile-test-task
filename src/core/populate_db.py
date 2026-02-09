import uuid
import sqlalchemy

import src.services.auth_service
import src.core.db
import src.dao.users_dao
import src.schemas.auth_schemas
import src.models.permission_models
import src.dao.mock_data as mock_data


async def init_admin_and_test_data():
    """Инициализация базы данных тестовыми данными"""
    await src.core.db.SetupDB().setup()
    async with src.core.db.new_session() as session:
        users_dao = src.dao.users_dao.UsersDAO(session)
        
        async with src.core.db.engine.begin() as conn:
            await conn.run_sync(src.core.db.Base.metadata.create_all)
        
        # Словарь для хранения созданных пользователей
        created_users = {}
        
        # Администратор
        admin_data = {
            'email': 'admin@admin.com',
            'password': src.services.auth_service.get_password_hash('admin'),
            'name': 'Admin',
            'surname': 'Adminov',
            'role': src.schemas.auth_schemas.Role.ADMIN,
            'is_active': True,
        }
        
        admin = await users_dao.get_by_email(admin_data['email'])
        if not admin:
            admin = await users_dao.create(**admin_data)
        created_users['admin@admin.com'] = admin.id
        
        # Тестовые пользователи
        test_users = [
            {
                'email': 'user1@test.com',
                'password': src.services.auth_service.get_password_hash('user123'),
                'name': 'Иван',
                'surname': 'Иванов',
                'role': src.schemas.auth_schemas.Role.USER,
                'is_active': True,
            },
            {
                'email': 'user2@test.com',
                'password': src.services.auth_service.get_password_hash('user456'),
                'name': 'Петр',
                'surname': 'Петров',
                'role': src.schemas.auth_schemas.Role.USER,
                'is_active': True,
            },
            {
                'email': 'manager@test.com',
                'password': src.services.auth_service.get_password_hash('manager123'),
                'name': 'Алексей',
                'surname': 'Менеджеров',
                'role': src.schemas.auth_schemas.Role.MANAGER,
                'is_active': True,
            },
            {
                'email': 'inactive@test.com',
                'password': src.services.auth_service.get_password_hash('inactive123'),
                'name': 'Неактивный',
                'surname': 'Пользователь',
                'role': src.schemas.auth_schemas.Role.USER,
                'is_active': False,
            },
        ]
        
        for user_data in test_users:
            existing_user = await users_dao.get_by_email(user_data['email'])
            if not existing_user:
                user = await users_dao.create(**user_data)
                created_users[user.email] = user.id
            else:
                created_users[existing_user.email] = existing_user.id
        
        await _seed_permission_data(session)
        await _create_mock_objects(created_users)
        
        await session.commit()
        
        return admin


async def _seed_permission_data(session):
    business_elements_data = [
        {"name": "users", "description": "Пользователи системы"},
        {"name": "products", "description": "Товары (пример бизнес-объекта)"},
        {"name": "orders", "description": "Заказы (пример бизнес-объекта)"},
        {"name": "permissions", "description": "Права доступа"},
    ]
    
    business_elements_map = {}
    for elem_data in business_elements_data:
        existing = await session.execute(
            sqlalchemy.select(src.models.permission_models.ProtectedResource).where(
                src.models.permission_models.ProtectedResource.name == elem_data["name"]
            )
        )
        existing_elem = existing.scalar_one_or_none()
        
        if not existing_elem:
            business_element = src.models.permission_models.ProtectedResource(**elem_data)
            session.add(business_element)
            await session.flush()
            business_elements_map[elem_data["name"]] = business_element
        else:
            business_elements_map[elem_data["name"]] = existing_elem
    
    endpoint_mappings_data = [
        # Users endpoints
        {
            "business_element_id": business_elements_map["users"].id,
            "http_method": "GET",
            "path_pattern": "/api/v1/users",
            "required_action": "read_all",
            "requires_ownership": False,
            "description": "Получить всех пользователей"
        },
        {
            "business_element_id": business_elements_map["users"].id,
            "http_method": "GET",
            "path_pattern": "/api/v1/users/{id}",
            "required_action": "read",
            "requires_ownership": True,
            "description": "Получить пользователя по ID"
        },
        {
            "business_element_id": business_elements_map["users"].id,
            "http_method": "PUT",
            "path_pattern": "/api/v1/users/{id}",
            "required_action": "update",
            "requires_ownership": True,
            "description": "Обновить пользователя"
        },
        {
            "business_element_id": business_elements_map["users"].id,
            "http_method": "DELETE",
            "path_pattern": "/api/v1/users/{id}",
            "required_action": "delete",
            "requires_ownership": True,
            "description": "Удалить пользователя (мягкое удаление)"
        },
        
        # Products (mock) endpoints
        {
            "business_element_id": business_elements_map["products"].id,
            "http_method": "GET",
            "path_pattern": "/api/v1/mock/products",
            "required_action": "read_all",
            "requires_ownership": False,
            "description": "Получить все товары"
        },
        {
            "business_element_id": business_elements_map["products"].id,
            "http_method": "POST",
            "path_pattern": "/api/v1/mock/products",
            "required_action": "create",
            "requires_ownership": False,
            "description": "Создать товар"
        },
        {
            "business_element_id": business_elements_map["products"].id,
            "http_method": "GET",
            "path_pattern": "/api/v1/mock/products/{id}",
            "required_action": "read",
            "requires_ownership": True,
            "description": "Получить товар по ID"
        },
        {
            "business_element_id": business_elements_map["products"].id,
            "http_method": "PUT",
            "path_pattern": "/api/v1/mock/products/{id}",
            "required_action": "update",
            "requires_ownership": True,
            "description": "Обновить товар"
        },
        {
            "business_element_id": business_elements_map["products"].id,
            "http_method": "DELETE",
            "path_pattern": "/api/v1/mock/products/{id}",
            "required_action": "delete",
            "requires_ownership": True,
            "description": "Удалить товар"
        },
        {
            "business_element_id": business_elements_map["products"].id,
            "http_method": "GET",
            "path_pattern": "/api/v1/mock/products/my",
            "required_action": "read_all",
            "requires_ownership": False,
            "description": "Получить мои товары"
        },
        
        # Orders (mock) endpoints
        {
            "business_element_id": business_elements_map["orders"].id,
            "http_method": "GET",
            "path_pattern": "/api/v1/mock/orders",
            "required_action": "read_all",
            "requires_ownership": False,
            "description": "Получить все заказы"
        },
        {
            "business_element_id": business_elements_map["orders"].id,
            "http_method": "POST",
            "path_pattern": "/api/v1/mock/orders",
            "required_action": "create",
            "requires_ownership": False,
            "description": "Создать заказ"
        },
        {
            "business_element_id": business_elements_map["orders"].id,
            "http_method": "GET",
            "path_pattern": "/api/v1/mock/orders/{id}",
            "required_action": "read",
            "requires_ownership": True,
            "description": "Получить заказ по ID"
        },
        {
            "business_element_id": business_elements_map["orders"].id,
            "http_method": "PUT",
            "path_pattern": "/api/v1/mock/orders/{id}",
            "required_action": "update",
            "requires_ownership": True,
            "description": "Обновить заказ"
        },
        {
            "business_element_id": business_elements_map["orders"].id,
            "http_method": "DELETE",
            "path_pattern": "/api/v1/mock/orders/{id}",
            "required_action": "delete",
            "requires_ownership": True,
            "description": "Удалить заказ"
        },
        {
            "business_element_id": business_elements_map["orders"].id,
            "http_method": "GET",
            "path_pattern": "/api/v1/mock/orders/my",
            "required_action": "read_all",
            "requires_ownership": False,
            "description": "Получить мои заказы"
        },
        
        # Permissions (admin only) endpoints
        {
            "business_element_id": business_elements_map["permissions"].id,
            "http_method": "GET",
            "path_pattern": "/api/v1/admin/permissions",
            "required_action": "read_all",
            "requires_ownership": False,
            "description": "Получить все правила доступа"
        },
        {
            "business_element_id": business_elements_map["permissions"].id,
            "http_method": "POST",
            "path_pattern": "/api/v1/admin/permissions",
            "required_action": "create",
            "requires_ownership": False,
            "description": "Создать правило доступа"
        },
        {
            "business_element_id": business_elements_map["permissions"].id,
            "http_method": "PUT",
            "path_pattern": "/api/v1/admin/permissions/{id}",
            "required_action": "update_all",
            "requires_ownership": False,
            "description": "Обновить правило доступа"
        },
    ]
    
    for mapping_data in endpoint_mappings_data:
        existing = await session.execute(
            sqlalchemy.select(src.models.permission_models.EndpointMapping).where(
                src.models.permission_models.EndpointMapping.http_method == mapping_data["http_method"],
                src.models.permission_models.EndpointMapping.path_pattern == mapping_data["path_pattern"]
            )
        )
        existing_mapping = existing.scalar_one_or_none()
        
        if not existing_mapping:
            endpoint_mapping = src.models.permission_models.EndpointMapping(**mapping_data)
            session.add(endpoint_mapping)
    
    role_permissions_data = [
        # ADMIN permissions
        {
            "role": src.schemas.auth_schemas.Role.ADMIN,
            "business_element_id": business_elements_map["users"].id,
            "read_permission": True,
            "read_all_permission": True,
            "create_permission": True,
            "update_permission": True,
            "update_all_permission": True,
            "delete_permission": True,
            "delete_all_permission": True,
        },
        {
            "role": src.schemas.auth_schemas.Role.ADMIN,
            "business_element_id": business_elements_map["products"].id,
            "read_permission": True,
            "read_all_permission": True,
            "create_permission": True,
            "update_permission": True,
            "update_all_permission": True,
            "delete_permission": True,
            "delete_all_permission": True,
        },
        {
            "role": src.schemas.auth_schemas.Role.ADMIN,
            "business_element_id": business_elements_map["orders"].id,
            "read_permission": True,
            "read_all_permission": True,
            "create_permission": True,
            "update_permission": True,
            "update_all_permission": True,
            "delete_permission": True,
            "delete_all_permission": True,
        },
        {
            "role": src.schemas.auth_schemas.Role.ADMIN,
            "business_element_id": business_elements_map["permissions"].id,
            "read_permission": True,
            "read_all_permission": True,
            "create_permission": True,
            "update_permission": True,
            "update_all_permission": True,
            "delete_permission": True,
            "delete_all_permission": True,
        },
        
        # MANAGER permissions
        {
            "role": src.schemas.auth_schemas.Role.MANAGER,
            "business_element_id": business_elements_map["users"].id,
            "read_permission": True,
            "read_all_permission": True,
            "create_permission": False,
            "update_permission": True,
            "update_all_permission": True,
            "delete_permission": False,
            "delete_all_permission": False,
        },
        {
            "role": src.schemas.auth_schemas.Role.MANAGER,
            "business_element_id": business_elements_map["products"].id,
            "read_permission": True,
            "read_all_permission": True,
            "create_permission": True,
            "update_permission": True,
            "update_all_permission": True,
            "delete_permission": True,
            "delete_all_permission": False,
        },
        {
            "role": src.schemas.auth_schemas.Role.MANAGER,
            "business_element_id": business_elements_map["orders"].id,
            "read_permission": True,
            "read_all_permission": True,
            "create_permission": True,
            "update_permission": True,
            "update_all_permission": True,
            "delete_permission": True,
            "delete_all_permission": False,
        },
        {
            "role": src.schemas.auth_schemas.Role.MANAGER,
            "business_element_id": business_elements_map["permissions"].id,
            "read_permission": True,
            "read_all_permission": True,
            "create_permission": False,
            "update_permission": False,
            "update_all_permission": False,
            "delete_permission": False,
            "delete_all_permission": False,
        },
        
        # USER permissions
        {
            "role": src.schemas.auth_schemas.Role.USER,
            "business_element_id": business_elements_map["users"].id,
            "read_permission": True,
            "read_all_permission": False,
            "create_permission": False,
            "update_permission": True,
            "update_all_permission": False,
            "delete_permission": True,
            "delete_all_permission": False,
        },
        {
            "role": src.schemas.auth_schemas.Role.USER,
            "business_element_id": business_elements_map["products"].id,
            "read_permission": True,
            "read_all_permission": False,
            "create_permission": True,
            "update_permission": True,
            "update_all_permission": False,
            "delete_permission": True,
            "delete_all_permission": False,
        },
        {
            "role": src.schemas.auth_schemas.Role.USER,
            "business_element_id": business_elements_map["orders"].id,
            "read_permission": True,
            "read_all_permission": False,
            "create_permission": True,
            "update_permission": True,
            "update_all_permission": False,
            "delete_permission": True,
            "delete_all_permission": False,
        },
        {
            "role": src.schemas.auth_schemas.Role.USER,
            "business_element_id": business_elements_map["permissions"].id,
            "read_permission": False,
            "read_all_permission": False,
            "create_permission": False,
            "update_permission": False,
            "update_all_permission": False,
            "delete_permission": False,
            "delete_all_permission": False,
        },
    ]
    
    for perm_data in role_permissions_data:
        existing = await session.execute(
            sqlalchemy.select(src.models.permission_models.RolePermission).where(
                src.models.permission_models.RolePermission.role == perm_data["role"],
                src.models.permission_models.RolePermission.business_element_id == perm_data["business_element_id"]
            )
        )
        existing_perm = existing.scalar_one_or_none()
        
        if not existing_perm:
            role_permission = src.models.permission_models.RolePermission(**perm_data)
            session.add(role_permission)


async def _create_mock_objects(created_users):
    """Создать мок-объекты (продукты и заказы)"""
    # Очищаем существующие мок-данные
    mock_data.mock_products.clear()
    mock_data.mock_orders.clear()
    
    # Проверяем, что все необходимые пользователи существуют
    required_emails = ['admin@admin.com', 'user1@test.com', 'user2@test.com', 'manager@test.com']
    for email in required_emails:
        if email not in created_users:
            raise ValueError(f"Пользователь с email {email} не найден в created_users")
    
    # Создаем продукты
    products = [
        {
            "id": uuid.uuid4(),
            "name": "Ноутбук Lenovo",
            "description": "Мощный ноутбук для работы",
            "price": 899.99,
            "owner_id": created_users['admin@admin.com'],
        },
        {
            "id": uuid.uuid4(),
            "name": "Смартфон Samsung",
            "description": "Флагманский смартфон",
            "price": 699.99,
            "owner_id": created_users['user1@test.com'],
        },
        {
            "id": uuid.uuid4(),
            "name": "Наушники Sony",
            "description": "Беспроводные наушники",
            "price": 199.99,
            "owner_id": created_users['user1@test.com'],
        },
        {
            "id": uuid.uuid4(),
            "name": "Планшет iPad",
            "description": "Планшет для творчества",
            "price": 499.99,
            "owner_id": created_users['user2@test.com'],
        },
        {
            "id": uuid.uuid4(),
            "name": "Монитор Dell",
            "description": "Игровой монитор 27 дюймов",
            "price": 399.99,
            "owner_id": created_users['manager@test.com'],
        },
    ]
    
    for product in products:
        mock_data.mock_products.append(product)
    
    # Создаем заказы
    orders = [
        {
            "id": uuid.uuid4(),
            "product_id": products[0]["id"],
            "user_id": created_users['user1@test.com'],
            "quantity": 1,
            "status": "completed",
        },
        {
            "id": uuid.uuid4(),
            "product_id": products[1]["id"],
            "user_id": created_users['user2@test.com'],
            "quantity": 2,
            "status": "pending",
        },
        {
            "id": uuid.uuid4(),
            "product_id": products[4]["id"],
            "user_id": created_users['manager@test.com'],
            "quantity": 1,
            "status": "processing",
        },
    ]
    
    for order in orders:
        mock_data.mock_orders.append(order)