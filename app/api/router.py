from fastapi import APIRouter

from app.api.routes import auth, chat, config, health, profile, register

api_router = APIRouter()

api_router.include_router(
    register.router,
    prefix="/register",
    tags=["Register"],
)
api_router.include_router(
    auth.router,
    prefix="/auth",
    tags=["Authentication"],
)
api_router.include_router(
    profile.router,
    prefix="/my_profile",
    tags=["Profile"],
)
api_router.include_router(
    chat.router,
    prefix="/chat",
    tags=["Chat"],
)
api_router.include_router(
    health.router,
    prefix="/health",
    tags=["Health"],
)
api_router.include_router(
    config.router,
    prefix="/config",
    tags=["Config"],
)
