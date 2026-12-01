from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import Depends, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi_babel import BabelMiddleware

from app.api.deps.locale import get_accept_language
from app.api.router import api_router
from app.core.database import engine
from app.core.exception_handlers import request_validation_exception_handler
from babel_conf import configs as babel_configs

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        yield
    finally:
        engine.dispose()


app = FastAPI(
    title="AI Assistant Backend",
    version="1.0.0",
    lifespan=lifespan,
    dependencies=[Depends(get_accept_language)],
)

app.add_middleware(BabelMiddleware, babel_configs=babel_configs)

app.add_exception_handler(
    RequestValidationError,
    request_validation_exception_handler,
)

app.include_router(api_router)
