"""
借阅 Controller
"""
from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..dto import BorrowRecord, BorrowCreate
from ..services import BorrowService
from ..utils import get_db, get_current_user
from ..models import User as UserModel
import logging

logger = logging.getLogger("library_api")

router = APIRouter(prefix="/borrow", tags=["borrow"])


@router.post("", response_model=BorrowRecord)
def create_borrow(
    borrow: BorrowCreate,
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """创建借阅记录"""
    logger.info(f"POST /borrow | create_borrow called | user_id={current_user.id} book_id={borrow.book_id} level={current_user.level}")
    service = BorrowService(db)
    user_level = getattr(current_user, "level", "normal") or "normal"
    return service.create(current_user.id, borrow, user_level)


@router.get("/my", response_model=List[BorrowRecord])
def get_my_borrows(
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取我的借阅记录"""
    service = BorrowService(db)
    return service.get_by_user(current_user.id)


@router.get("/records", response_model=List[BorrowRecord])
def list_borrow_records(
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取借阅记录（兼容旧接口）"""
    service = BorrowService(db)
    return service.get_by_user(current_user.id)


@router.post("/{record_id}/return", response_model=BorrowRecord)
def return_book(
    record_id: int,
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """归还图书"""
    logger.info(f"POST /borrow/{record_id}/return | return_book called | user_id={current_user.id}")
    service = BorrowService(db)
    is_admin = current_user.role == "admin"
    return service.return_book(record_id, current_user.id, is_admin)


@router.post("/{record_id}/renew", response_model=BorrowRecord)
def renew_borrow(
    record_id: int,
    days: int = 14,
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """续借图书"""
    logger.info(f"POST /borrow/{record_id}/renew | renew_borrow called | user_id={current_user.id} days={days}")
    service = BorrowService(db)
    is_admin = current_user.role == "admin"
    return service.renew(record_id, current_user.id, days, is_admin)

