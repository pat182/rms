from datetime import datetime

from ..core.dependencies import get_db
from ..core.websocket import manager
from ..dependencies import require_role
from ..dependencies.customer_interface import get_customer_order_service
from ..model.repositories import CustomerOrderRepo, RoleRepo
from ..schemas.customer_interface import GetOrdersResponse,OrderStatusRequest


from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import APIRouter, Depends, HTTPException, Query, Header
from fastapi.encoders import jsonable_encoder



router = APIRouter(
    prefix="/kitchen",
    tags=["KITCHEN"],
)

# response_model=GetOrdersResponse
@router.get("",response_model=GetOrdersResponse)
async def get_orders(
    start_date: datetime | None = Query(default=None),
    end_date: datetime | None = Query(default=None),
    auth_data=Depends(require_role(*RoleRepo.OWNER_STAFF)),
    db: AsyncSession = Depends(get_db)
):
    resto,_ = auth_data
    order_repo = CustomerOrderRepo(db)

    orders = await order_repo.get_orders_kitchen(
        resto.id,
        start_date,
        end_date
    )

    return {
        "success": True,
        "data": orders
    }

@router.patch("/{order_id}")
async def update_order_status(
    order_id: int,
    payload : OrderStatusRequest,
    dining_session_token: str = Header(..., alias="X-DINING-SESSION-TOKEN"),
    db: AsyncSession = Depends(get_db),
    auth_data=Depends( require_role(*RoleRepo.OWNER_STAFF) ),
    order_service = Depends(get_customer_order_service),
):
    # resto, _ = auth_data

    try:
        order = await order_service.update_customer_order_status(order_id, payload,dining_session_token)

        await db.commit()

        await manager.broadcast(
            f"customer_session:{order.dining_session_token}",
            jsonable_encoder({
                "event": "order_status_updated",
                "data": {
                    "order_id": order.id,
                    "status": order.status,
                    "cancel_reason": order.cancel_reason,
                }
            })
        )

        await manager.broadcast(
            f"restaurant:{order.restaurant_id}",
            order_service.build_socket_order_payload(
                order,
                order.dining_session,
                "order_updated",
            )
        )
        return {
            "success": True,
            "data": order
        }
    except HTTPException:
        await db.rollback()
        raise
    except Exception:
        await db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to update status",
        )
