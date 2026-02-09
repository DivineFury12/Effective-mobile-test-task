# src/api/admin/router.py
import fastapi
import src.services.auth_service

router = fastapi.APIRouter(prefix="/api/v1/admin", tags=["admin"])

@router.get("/permissions")
async def get_permissions(
    current_user = fastapi.Depends(src.services.auth_service.get_current_if_admin)
):
    """Получить права доступа"""
    return []

@router.get("/business-elements")
async def get_business_elements(
    current_user = fastapi.Depends(src.services.auth_service.get_current_if_admin)
):
    """Получить бизнес-элементы"""
    return []

@router.post("/business-elements")
async def create_business_element(
    data: dict,
    current_user = fastapi.Depends(src.services.auth_service.get_current_if_admin)
):
    """Создать бизнес-элемент"""
    return {"name": data.get("name"), "id": 1, "description": data.get("description")}

@router.get("/endpoint-mappings")
async def get_endpoint_mappings(
    current_user = fastapi.Depends(src.services.auth_service.get_current_if_admin)
):
    """Получить маппинги эндпоинтов"""
    return []