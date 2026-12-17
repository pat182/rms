
from datetime import datetime
from app.core.base_schema import BaseSchema
from app.schemas.restaurant.restaurant_schema import RestaurantDataWithCountry, RestaurantDataComplete
from app.schemas.role_schema import RoleData

from pydantic import ConfigDict


# ==================== DATA SCHEMAS ====================

class UserResponse(BaseSchema):
    id: int
    role_id : int
    email: str
    first_name: str
    last_name: str
    created_at: datetime
    updated_at: datetime
    role : RoleData
    restaurants: list[RestaurantDataComplete] = []
    model_config = ConfigDict(from_attributes=True)

class UserRestaurants(BaseSchema):
    id: int
    restaurant_id : int
    user_id : int
    restaurants : RestaurantDataWithCountry
    created_at : datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class UsersResponseV2(BaseSchema):
    id: int
    role_id: int
    email: str
    first_name: str
    last_name: str
    email: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)
#
class UsersResponseV3(UsersResponseV2):
    is_active : bool
    role: RoleData
    restaurant_users: list[UserRestaurants]

# ==================== RESPONSE SCHEMAS ====================
class UserHttpResponse(BaseSchema):
    success: bool
    data: UsersResponseV2