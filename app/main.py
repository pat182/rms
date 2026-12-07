from contextlib import asynccontextmanager
from app.core.redis import connect_redis, close_redis
from pathlib import Path

from app.core.config import settings
from app.routers.v1 import (
    restaurant_router,
    menu_router,menu_category_router,
    menu_item_router,
    authentication_router,
    restaurant_table_router,
    dinning_session_router,
    dashboard_router,
    user_router,
)
from app.routers.customer_interface import (
    customer_menu_router,
)
from app.routers.ws_route import router as websocket_router
from app.routers.kitchen_interface_router import router as kitchen_interface_router

from app.core.logger_config import setup_logging
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI,Request

@asynccontextmanager
async def lifespan(app: FastAPI):
    if not settings.TESTING:
        await connect_redis(app)
    try:
        yield
    finally:
        if not settings.TESTING:
            await close_redis(app)

app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG,
    lifespan=lifespan,
)

setup_logging()
BASE_DIR = Path(__file__).resolve().parent.parent
UPLOADS_DIR = BASE_DIR / "uploads"
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

app.mount(
    "/uploads",
    StaticFiles(directory=UPLOADS_DIR),
    name="uploads",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://localhost:8081",
        "http://127.0.0.1:5173",
        "https://pat-rms.vercel.app",
        "https://rms-customer-interface-test.vercel.app"
    ],
    allow_credentials=True,
    allow_methods=["GET","POST","PUT","PATCH","DELETE","OPTIONS",],
    allow_headers=[
        "Authorization",
        "Accept","Content-Type","X-CSRF-Token","X-Client-Type",
        "X-RESTAURANT-ID","X-DEVICE-TOKEN","X-DINING-SESSION-TOKEN"
    ],
)
#=============WEB SOCKET=============
app.include_router(websocket_router)

#=============ADMIN INTERFACE=============
app.include_router(authentication_router)
app.include_router(restaurant_router)
app.include_router(menu_router)
app.include_router(menu_category_router)
app.include_router(menu_item_router)
app.include_router(restaurant_table_router)
app.include_router(dinning_session_router)
app.include_router(dashboard_router)
app.include_router(user_router)
#=============CUSTOMER INTERFACE=============
app.include_router(customer_menu_router)

#=============KITCHEN INTERFACE=============
app.include_router(kitchen_interface_router)



@app.middleware("http")
async def check_client_type(request: Request, call_next):
    auth_header = request.headers.get("Authorization", "").lower()

    if auth_header.startswith("bearer ") or auth_header.startswith("Bearer "):
        client_type = "app"
    else:
        client_type = "browser"

    request.state.client_type = client_type
    request.state.device_info = request.headers.get("User-Agent",f"Unknown-{client_type}")
    return await call_next(request)
