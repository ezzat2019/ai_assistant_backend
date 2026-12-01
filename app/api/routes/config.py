import os

from fastapi import APIRouter
from dotenv import load_dotenv

router = APIRouter()

load_dotenv()


@router.get("/")
def get_config():
    return {
        "app_env": os.getenv("APP_ENV", "development"),
        "has_api_key": bool(os.getenv("API_KEY")),
    }
