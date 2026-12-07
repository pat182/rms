from ...core.dependencies import get_db
from ...dependencies import (
    get_authenticated_user, get_menu_item_service,
    get_current_restaurant, require_role
)
from ...model import User, Restaurant
from ...schemas import (CreateMenuItemRequest, CreateMenuItemResponse)
from ...schemas.menu.menu_item_schema import MenuItemResponse
from ...services.menu.menu_item_service import MenuItemService
from ...services.storage import get_file_storage_service
from ...model.repositories import MenuItemRepository, RoleRepo

from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import APIRouter, File,Depends, UploadFile,HTTPException,Request

router = APIRouter(
    prefix="/v1/menus/{menu_id}/menu-items",
    tags=["Menu Items"],
    # dependencies=[Depends(get_authenticated_user)]
)

@router.post("",response_model=CreateMenuItemResponse)
async def create_menu_item(
    menu_id: int,
    payload: list[CreateMenuItemRequest],
    db: AsyncSession = Depends(get_db),
    auth_data = Depends(require_role("owner")),
    item_service: MenuItemService = Depends(get_menu_item_service)
):
    resto,_ = auth_data
    try:
        new_item = await item_service.create_menu_items(
            menu_id,
            payload,
            resto.id
        )
        await db.commit()
        return CreateMenuItemResponse(
            success=True,
            data=new_item
        )
    except HTTPException:
        await db.rollback()
        raise
    except Exception:
        await db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to create Menu Item",
        )



@router.post("/{menu_item_id}/menu-item-image")
async def upload_menu_item_image(
        menu_item_id: int,
        auth_data = Depends(require_role(RoleRepo.OWNER)),
        file: UploadFile = File(...),db: AsyncSession = Depends(get_db)
):
    resto,_ = auth_data
    fss = get_file_storage_service()
    menu_item_repo = MenuItemRepository(db)
    menu_item = await menu_item_repo.get_item(menu_item_id,resto.id)

    if menu_item is None:
        raise HTTPException(
            status_code=404,
            detail="Menu item not found.",
        )
    # Preserve the old image URL.
    old_image_url = menu_item.image_url
    # Save the new image first.
    new_image_url = await fss.save_image(
        file=file,
        folder=f"restaurant-{resto.id}-menu-items"
    )
    try:
        menu_item.image_url = new_image_url
        await menu_item_repo.db.commit()

    except Exception:
        await menu_item_repo.db.rollback()

        try:
            await fss.delete_image(new_image_url)
        except Exception:
            #log
            pass

        raise HTTPException(
            status_code=500,
            detail="Failed to upload menu item image",
        )

    if old_image_url and old_image_url != new_image_url:
        try:
            await fss.delete_image(old_image_url)
        except Exception:
            # Log this failure
            pass

    return {
        "success": True,
        "data": {
            "image_url": new_image_url,
        },
    }

@router.delete("/{menu_item_id}/menu-item-image",response_model=MenuItemResponse)
async def delete_menu_item_image(
    menu_item_id: int,
    request: Request,
    auth_data = Depends(require_role(RoleRepo.OWNER)),
    db: AsyncSession = Depends(get_db),
    item_service: MenuItemService = Depends(get_menu_item_service),

):
    resto,_ = auth_data
    try:
        body = await request.json()
        image_url = body.get("image_url")
        menu_item = await item_service.delete_item_image(menu_item_id,resto.id,image_url)
        await db.commit()
        return MenuItemResponse(
            success=True,
            data=menu_item,
        )
    except HTTPException:
        await db.rollback()
        raise
    except Exception:
        await db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to delete menu item image",
        )


