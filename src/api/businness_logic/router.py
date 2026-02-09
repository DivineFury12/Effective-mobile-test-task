import uuid
import fastapi
import src.dao.mock_data as mock_data
import src.schemas.mock_schemas as mock_schemas
import src.services.auth_service

router = fastapi.APIRouter(prefix="/api/v1/mock", tags=["mock"])


# ========== Products ==========
@router.post("/products", response_model=mock_schemas.ProductResponse, status_code=201)
async def create_product(
    product_data: mock_schemas.ProductCreate,
    current_user = fastapi.Depends(src.services.auth_service.get_current_user),
):
    """Создать продукт"""
    product = mock_data.create_product(product_data.model_dump(), current_user.id)
    return product


@router.get("/products", response_model=list[mock_schemas.ProductResponse])
async def get_products():
    """Получить все продукты"""
    products = mock_data.get_all_products()
    return products


@router.get("/products/my", response_model=list[mock_schemas.ProductResponse])
async def get_my_products(
    current_user = fastapi.Depends(src.services.auth_service.get_current_user),
):
    """Получить продукты текущего пользователя"""
    products = mock_data.get_products_by_owner(current_user.id)
    return products


@router.get("/products/{product_id}", response_model=mock_schemas.ProductResponse)
async def get_product(product_id: uuid.UUID):
    """Получить продукт по ID"""
    product = mock_data.get_product_by_id(product_id)
    if not product:
        raise fastapi.HTTPException(status_code=404, detail="Product not found")
    return product


@router.put("/products/{product_id}", response_model=mock_schemas.ProductResponse)
async def update_product(
    product_id: uuid.UUID,
    product_data: mock_schemas.ProductUpdate,
    current_user = fastapi.Depends(src.services.auth_service.get_current_user),
):
    """Обновить продукт"""
    product = mock_data.get_product_by_id(product_id)
    if not product:
        raise fastapi.HTTPException(status_code=404, detail="Product not found")
    
    # ВАЖНО: Приводим к строке для сравнения
    is_owner = str(product["owner_id"]) == str(current_user.id)
    is_admin = current_user.role == "ADMIN"
    
    # ТОЛЬКО владелец или администратор может обновлять продукт
    # Менеджер (role == "MANAGER") НЕ должен иметь доступ
    if not (is_owner or is_admin):
        raise fastapi.HTTPException(
            status_code=403, 
            detail="Not enough permissions. Only owner or admin can update product."
        )
    
    # Убедимся, что в данных нет owner_id
    update_data = product_data.model_dump(exclude_unset=True)
    
    # Явно удаляем owner_id, если он случайно есть
    if 'owner_id' in update_data:
        del update_data['owner_id']
    
    # Также удаляем id, если он есть
    if 'id' in update_data:
        del update_data['id']
    
    updated_product = mock_data.update_product(product_id, update_data)
    if not updated_product:
        raise fastapi.HTTPException(status_code=404, detail="Product not found")
    
    return updated_product

@router.delete("/products/{product_id}", status_code=204)
async def delete_product(
    product_id: uuid.UUID,
    current_user = fastapi.Depends(src.services.auth_service.get_current_user),
):
    """Удалить продукт"""
    product = mock_data.get_product_by_id(product_id)
    if not product:
        raise fastapi.HTTPException(status_code=404, detail="Product not found")
    
    if str(product["owner_id"]) != str(current_user.id):
        raise fastapi.HTTPException(status_code=403, detail="Not enough permissions")
    
    success = mock_data.delete_product(product_id)
    if not success:
        raise fastapi.HTTPException(status_code=404, detail="Product not found")


# ========== Orders ==========
@router.post("/orders", response_model=mock_schemas.OrderResponse, status_code=201)
async def create_order(
    order_data: mock_schemas.OrderCreate,
    current_user = fastapi.Depends(src.services.auth_service.get_current_user),
):
    """Создать заказ"""
    # Проверяем существование продукта
    product = mock_data.get_product_by_id(order_data.product_id)
    if not product:
        raise fastapi.HTTPException(status_code=404, detail="Product not found")
    
    order = mock_data.create_order(order_data.model_dump(), current_user.id)
    return order


@router.get("/orders", response_model=list[mock_schemas.OrderResponse])
async def get_orders():
    """Получить все заказы"""
    orders = mock_data.get_all_orders()
    return orders


@router.get("/orders/my", response_model=list[mock_schemas.OrderResponse])
async def get_my_orders(
    current_user = fastapi.Depends(src.services.auth_service.get_current_user),
):
    """Получить заказы текущего пользователя"""
    orders = mock_data.get_orders_by_user(current_user.id)
    return orders


@router.get("/orders/{order_id}", response_model=mock_schemas.OrderResponse)
async def get_order(order_id: uuid.UUID):
    """Получить заказ по ID"""
    order = mock_data.get_order_by_id(order_id)
    if not order:
        raise fastapi.HTTPException(status_code=404, detail="Order not found")
    return order


@router.put("/orders/{order_id}", response_model=mock_schemas.OrderResponse)
async def update_order(
    order_id: uuid.UUID,
    order_data: mock_schemas.OrderUpdate,
    current_user = fastapi.Depends(src.services.auth_service.get_current_user),
):
    """Обновить заказ"""
    order = mock_data.get_order_by_id(order_id)
    if not order:
        raise fastapi.HTTPException(status_code=404, detail="Order not found")
    
    if str(order["user_id"]) != str(current_user.id):
        raise fastapi.HTTPException(status_code=403, detail="Not enough permissions")
    
    updated_order = mock_data.update_order(
        order_id, order_data.model_dump(exclude_unset=True)
    )
    if not updated_order:
        raise fastapi.HTTPException(status_code=404, detail="Order not found")
    
    return updated_order


@router.delete("/orders/{order_id}", status_code=204)
async def delete_order(
    order_id: uuid.UUID,
    current_user = fastapi.Depends(src.services.auth_service.get_current_user),
):
    """Удалить заказ"""
    order = mock_data.get_order_by_id(order_id)
    if not order:
        raise fastapi.HTTPException(status_code=404, detail="Order not found")
    
    if str(order["user_id"]) != str(current_user.id):
        raise fastapi.HTTPException(status_code=403, detail="Not enough permissions")
    
    success = mock_data.delete_order(order_id)
    if not success:
        raise fastapi.HTTPException(status_code=404, detail="Order not found")