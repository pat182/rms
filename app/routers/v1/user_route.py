from typing import Optional, Literal

from sqlalchemy.orm import selectinload

from app.core.dependencies import get_db
from app.dependencies import require_role
from app.model import RestaurantUser
from app.schemas import PaginatedResponse, UsersResponseV3
from app.model.repositories import RoleRepo, UserRepository

from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import APIRouter, Depends, Query, HTTPException



router = APIRouter(
    prefix="/v1/users",
    tags=["Users"],
)
# response_model=PaginatedResponse[UsersResponseV3]
@router.get("",response_model=PaginatedResponse[UsersResponseV3])
async def index(
    auth_data=Depends(require_role(RoleRepo.OWNER)),
    db: AsyncSession = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1),
    sort_by: Optional[Literal["created_at", "updated_at"]] = Query(None),
    sort_order: Optional[Literal["asc", "desc"]] = Query(None),
    search: Optional[str] = Query(None)
):
    resto, auth_user = auth_data
    user_repo = UserRepository(db)

    user, total = await user_repo.filter(
        page,
        page_size,
        sort_by,
        sort_order,
        search,
        1,
        relationships=[
            selectinload(
                user_repo.model.role
            ),
            selectinload(user_repo.model.restaurant_users)
            .selectinload(RestaurantUser.restaurants)
        ],
        filters=[
            user_repo.model.id != auth_user.id
        ]
    )

    return PaginatedResponse(
        page=page,
        page_size=page_size,
        total_items=total,
        data=user,
    )