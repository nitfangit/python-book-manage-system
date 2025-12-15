"""
标签 Controller
"""
from typing import List
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from ..dto import Tag, TagCreate
from ..services import TagService
from ..utils import get_db, get_current_admin, log_operation
from ..models import User as UserModel
import logging

logger = logging.getLogger("library_api")

router = APIRouter(prefix="/tags", tags=["tags"])


@router.get("", response_model=List[Tag])
def list_tags(db: Session = Depends(get_db)):
    """获取所有标签"""
    service = TagService(db)
    return service.get_all()


@router.post("", response_model=Tag)
def create_tag(
    tag: TagCreate,
    request: Request,
    current_admin: UserModel = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """创建标签（管理员）"""
    logger.info(f"POST /tags | create_tag called | name={tag.name} user_id={current_admin.id}")
    service = TagService(db)
    result = service.create(tag)
    log_operation(db, current_admin, "create_tag", "tag", result.id, tag.name, request)
    return result


@router.delete("/{tag_id}")
def delete_tag(
    tag_id: int,
    request: Request,
    current_admin: UserModel = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """删除标签（管理员）"""
    logger.info(f"DELETE /tags/{tag_id} | delete_tag called | user_id={current_admin.id}")
    service = TagService(db)
    service.delete(tag_id)
    log_operation(db, current_admin, "delete_tag", "tag", tag_id, None, request)
    return {"message": "标签删除成功"}

