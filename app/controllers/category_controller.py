"""
分类 Controller
"""
from typing import List
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from ..dto import Category, CategoryCreate
from ..services import CategoryService
from ..utils import get_db, get_current_admin, log_operation
from ..models import User as UserModel
import logging

logger = logging.getLogger("library_api")

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=List[Category])
def list_categories(db: Session = Depends(get_db)):
    """获取所有分类"""
    service = CategoryService(db)
    return service.get_all()


@router.post("", response_model=Category)
def create_category(
    category: CategoryCreate,
    request: Request,
    current_admin: UserModel = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """创建分类（管理员）"""
    logger.info(f"POST /categories | create_category called | name={category.name} user_id={current_admin.id}")
    service = CategoryService(db)
    result = service.create(category)
    log_operation(db, current_admin, "create_category", "category", result.id, category.name, request)
    return result


@router.put("/{category_id}", response_model=Category)
def update_category(
    category_id: int,
    category: CategoryCreate,
    request: Request,
    current_admin: UserModel = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """更新分类（管理员）"""
    logger.info(f"PUT /categories/{category_id} | update_category called | name={category.name} user_id={current_admin.id}")
    service = CategoryService(db)
    result = service.update(category_id, category)
    log_operation(db, current_admin, "update_category", "category", category_id, category.name, request)
    return result


@router.delete("/{category_id}")
def delete_category(
    category_id: int,
    request: Request,
    current_admin: UserModel = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """删除分类（管理员）"""
    logger.info(f"DELETE /categories/{category_id} | delete_category called | user_id={current_admin.id}")
    service = CategoryService(db)
    service.delete(category_id)
    log_operation(db, current_admin, "delete_category", "category", category_id, None, request)
    return {"message": "分类删除成功"}

