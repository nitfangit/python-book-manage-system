"""
用户 Controller
"""
from typing import List
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from ..dto import UserOut, UserCreate, UserUpdate
from ..services import UserService
from ..utils import get_db, get_current_user, get_current_admin, log_operation
from ..models import User as UserModel
import logging

logger = logging.getLogger("library_api")

router = APIRouter(prefix="/users", tags=["users"])


@router.post("", response_model=UserOut)
async def create_user(
    user: UserCreate,
    db: Session = Depends(get_db),
):
    """创建用户（注册）"""
    logger.info(f"POST /users | create_user called | username={user.username}")
    service = UserService(db)
    return service.create(user)


@router.get("/me", response_model=UserOut)
async def read_users_me(
    current_user: UserModel = Depends(get_current_user),
):
    """获取当前用户信息"""
    logger.info(
        f"GET /users/me | read_users_me called | user_id={current_user.id} username={current_user.username}"
    )
    return UserOut.model_validate(current_user)


@router.get("/admin/users", response_model=List[UserOut])
async def list_users(
    current_admin: UserModel = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """获取所有用户（管理员）"""
    logger.info(
        f"GET /admin/users | list_users called | admin_id={current_admin.id} username={current_admin.username}"
    )
    service = UserService(db)
    return service.get_all()


@router.put("/admin/users/{user_id}", response_model=UserOut)
async def update_user(
    user_id: int,
    payload: UserUpdate,
    request: Request,
    current_admin: UserModel = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """更新用户（管理员）"""
    logger.info(
        f"PUT /admin/users/{user_id} | update_user called | admin_id={current_admin.id} payload={payload}"
    )
    service = UserService(db)
    result = service.update(user_id, payload)
    log_operation(db, current_admin, "update_user", "user", user_id, None, request)
    return result


@router.post("/admin/users/{user_id}/card", response_model=UserOut)
async def generate_member_card(
    user_id: int,
    request: Request,
    current_admin: UserModel = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """生成会员证号（管理员）"""
    logger.info(
        f"POST /admin/users/{user_id}/card | generate_member_card called | admin_id={current_admin.id}"
    )
    service = UserService(db)
    result = service.generate_card_no(user_id)
    log_operation(db, current_admin, "generate_card", "user", user_id, result.card_no, request)
    return result

