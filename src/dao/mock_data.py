import uuid
from typing import Dict, List, Optional

# Мок-данные продуктов (хранятся в памяти)
mock_products: List[Dict] = []
# Мок-данные заказов (хранятся в памяти)
mock_orders: List[Dict] = []


def get_all_products() -> List[Dict]:
    """Получить все продукты"""
    return mock_products


def get_product_by_id(product_id: uuid.UUID) -> Optional[Dict]:
    """Найти продукт по ID"""
    for product in mock_products:
        if product["id"] == product_id:
            return product
    return None


def create_product(product_data: Dict, owner_id: uuid.UUID) -> Dict:
    """Создать новый продукт"""
    product = {
        "id": uuid.uuid4(),
        **product_data,
        "owner_id": owner_id,
    }
    mock_products.append(product)
    return product


def update_product(product_id: uuid.UUID, update_data: Dict) -> Optional[Dict]:
    """Обновить продукт"""
    for i, product in enumerate(mock_products):
        if product["id"] == product_id:
            # Защищаем критические поля
            protected_fields = ["owner_id", "id"]
            
            # Создаем копию для обновления без защищенных полей
            safe_update = {k: v for k, v in update_data.items() if k not in protected_fields}
            
            # Обновляем продукт
            mock_products[i].update(safe_update)
            return mock_products[i]
    return None


def delete_product(product_id: uuid.UUID) -> bool:
    """Удалить продукт"""
    global mock_products
    for i, product in enumerate(mock_products):
        if product["id"] == product_id:
            del mock_products[i]
            return True
    return False


def get_products_by_owner(owner_id: uuid.UUID) -> List[Dict]:
    """Получить продукты владельца"""
    return [p for p in mock_products if p["owner_id"] == owner_id]


def get_all_orders() -> List[Dict]:
    """Получить все заказы"""
    return mock_orders


def get_order_by_id(order_id: uuid.UUID) -> Optional[Dict]:
    """Найти заказ по ID"""
    for order in mock_orders:
        if order["id"] == order_id:
            return order
    return None


def create_order(order_data: Dict, user_id: uuid.UUID) -> Dict:
    """Создать новый заказ"""
    order = {
        "id": uuid.uuid4(),
        **order_data,
        "user_id": user_id,
    }
    mock_orders.append(order)
    return order


def update_order(order_id: uuid.UUID, update_data: Dict) -> Optional[Dict]:
    """Обновить заказ"""
    for i, order in enumerate(mock_orders):
        if order["id"] == order_id:
            mock_orders[i].update(update_data)
            return mock_orders[i]
    return None


def delete_order(order_id: uuid.UUID) -> bool:
    """Удалить заказ"""
    global mock_orders
    for i, order in enumerate(mock_orders):
        if order["id"] == order_id:
            del mock_orders[i]
            return True
    return False


def get_orders_by_user(user_id: uuid.UUID) -> List[Dict]:
    """Получить заказы пользователя"""
    return [o for o in mock_orders if o["user_id"] == user_id]


def check_product_ownership(product_id: uuid.UUID, user_id: uuid.UUID) -> bool:
    """Проверить владение продуктом"""
    product = get_product_by_id(product_id)
    if not product:
        return False
    return product["owner_id"] == user_id


def check_order_ownership(order_id: uuid.UUID, user_id: uuid.UUID) -> bool:
    """Проверить владение заказом"""
    order = get_order_by_id(order_id)
    if not order:
        return False
    return order["user_id"] == user_id