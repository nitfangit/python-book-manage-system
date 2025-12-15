"""
日志工具函数
"""
from typing import Optional
from fastapi import Request
from sqlalchemy.orm import Session

from ..models import OperationLog as OperationLogModel
from ..database import SessionLocal
import logging

logger = logging.getLogger("library_api")


def log_operation(
    db: Session,
    user: Optional[object],
    action: str,
    target_type: str,
    target_id: Optional[int] = None,
    detail: Optional[str] = None,
    request: Optional[Request] = None,
):
    """记录操作日志"""
    try:
        ip = request.client.host if request and request.client else None
        logger.info(
            "DB Operation | user_id=%s action=%s target_type=%s target_id=%s detail=%s ip=%s",
            user.id if user else None,
            action,
            target_type,
            target_id,
            detail,
            ip,
        )
        log_entry = OperationLogModel(
            user_id=user.id if user else None,
            action=action,
            target_type=target_type,
            target_id=target_id,
            detail=detail,
            ip=ip,
        )
        db.add(log_entry)
        db.commit()
    except Exception as e:
        logger.error(f"Failed to log operation: {e}")

