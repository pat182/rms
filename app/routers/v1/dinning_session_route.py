from typing import Optional, Literal
from redis.asyncio import Redis

from ...core.config import settings
from ...core.websocket import manager
from ...dependencies.restaurant_dependencies import (get_restaurant_table_service,get_dining_session_service)
from ...core.dependencies import get_db
from ...dependencies import (require_role, get_redis)
from ...model.repositories import DiningSessionRepo, RoleRepo
from ...schemas import PaginatedResponse
from ...schemas.customer_interface import GetOrdersWithItemData
from ...schemas.restaurant import CreateSeshStatusRequest, DiningSessionWithTableData
from ...services.restaurant import RestaurantTableService, DiningSessionService

from fastapi.encoders import jsonable_encoder
from fastapi import APIRouter, Depends, Query, HTTPException,Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload


router = APIRouter(
    prefix="/v1/dining-session",
    tags=["Dinning Sessions"],
    # dependencies=[
        # Depends(get_authenticated_user),
        # Depends(get_current_restaurant)],
)

@router.get("",response_model=PaginatedResponse[DiningSessionWithTableData])
async def dining_sesh_index(
    request : Request,
    auth_data = Depends(require_role(*RoleRepo.OWNER_MANAGER)),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1),
    sort_by: Optional[
        Literal["started_at", "closed_at", "status"]
    ] = Query(None),
    sort_order: Optional[Literal["asc", "desc"]] = Query(None),
    search: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    sesh_service: DiningSessionService = Depends(get_dining_session_service)
):
    resto,_ = auth_data
    filters = await sesh_service.generate_filter(request,resto.id)
    dining_sesh_repo = DiningSessionRepo(db)

    dining_sesh, total = await dining_sesh_repo.filter(
        page,
        page_size,
        sort_by,
        sort_order,
        search,
        relationships=[
            selectinload(
                dining_sesh_repo.model.restaurant_table
            )
        ],
        filters=filters,
    )

    return PaginatedResponse(page=page, page_size=page_size, total_items=total, data=dining_sesh)

@router.patch("/{session_token}/status",)
async def update_dinning_sesh_status(
        session_token: str,
        payload : CreateSeshStatusRequest,
        table_service: RestaurantTableService = Depends(get_restaurant_table_service),
        db: AsyncSession = Depends(get_db),
        auth_data = Depends(require_role(*RoleRepo.OWNER_MANAGER)),
        redis: Redis = Depends(get_redis),
):
    resto,_ = auth_data
    try:
        dining_sesh = await table_service.update_table_sesh_status(
            session_token,
            payload,
        )
        await db.commit()

        await manager.broadcast(
            f"kitchen_orders:{resto.id}",
            jsonable_encoder({
                "event": "dining_session_status_updated",
                "data": {
                    "session_token": dining_sesh.session_token,
                    "status": dining_sesh.status,
                },
            }),
        )
        if dining_sesh.status not in ("verified", "pending"):

            session_keys = await redis.keys(
                f"rms:dining_session:{session_token}:*"
            )

            if session_keys:
                await redis.delete(*session_keys)

            await redis.delete(f"rms:cart:{session_token}")

        return {
            "success": True,
            "data": dining_sesh,
        }
    except HTTPException:
        await db.rollback()
        raise
    except Exception:
        await db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to update dining session status",
        )


@router.get("/{session_token}/modal-order",response_model=GetOrdersWithItemData)
async def get_sesh_order(
    session_token: str,
    auth_data=Depends(require_role(*RoleRepo.OWNER_MANAGER)),
    sesh_service: DiningSessionService = Depends(get_dining_session_service)
):
    try:
        sesh_order = await sesh_service.get_dining_session_order(session_token)

        return {
            "success": True,
            "data": sesh_order,
        }
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Failed to fetch orders",
        )


@router.put("/{session_token}/extend")
async def extend_dining_session(
    session_token: str,
    auth_data=Depends(require_role(*RoleRepo.OWNER_MANAGER)),
    redis: Redis = Depends(get_redis),
):
    try:
        owner_key = f"rms:dining_session:{session_token}:owner"

        extended = await redis.expire(owner_key, settings.REDIS_SESSION_TTL)

        if not extended:
            raise HTTPException(
                status_code=404,
                detail="Dining session not found or expired.",
            )

        return {
            "success": True,
            "message": "Dining session extended.",
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Internal server error",
        )