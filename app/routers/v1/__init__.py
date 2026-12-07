from .restaurant import router as restaurant_router
from .menu_route import router as menu_router
from .menu_category_route import router as menu_category_router
from .menu_item_route import router as menu_item_router
from .authentication import router as authentication_router
from .restaurant_table_route import router as restaurant_table_router
from .dinning_session_route import router as dinning_session_router
from .dashboard_route import router as dashboard_router
from .user_route import router as user_router

__all__ = [
    "restaurant_router",
    "menu_router",
    "menu_category_router",
    "menu_item_router",
    "authentication_router",
    "restaurant_table_router",
    "dinning_session_router",
    "dashboard_router",
    "user_router"
]
