"""
认证 Controller
"""
from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from ..dto import Token
from ..services import AuthService
from ..utils import get_db
import logging

logger = logging.getLogger("library_api")

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """用户登录"""
    logger.info(f"POST /auth/login | login called | username={form_data.username}")
    service = AuthService(db)
    result = service.login(form_data)
    return result

