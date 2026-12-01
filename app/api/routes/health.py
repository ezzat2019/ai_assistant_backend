from fastapi import APIRouter, Depends

from app.api.deps.current_user import get_current_user

router = APIRouter(dependencies=[Depends(get_current_user)])


@router.get("/")
def health_check():
    return {
        "status": "healthy"
    }
