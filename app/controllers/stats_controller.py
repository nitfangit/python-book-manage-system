"""
统计 Controller
"""
from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..dto import StatsOverview, BorrowDailyStatsItem
from ..services import StatsService
from ..utils import get_db, get_current_admin
from ..models import User as UserModel
import logging

logger = logging.getLogger("library_api")

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/overview", response_model=StatsOverview)
def stats_overview(
    current_admin: UserModel = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """获取统计概览（管理员）"""
    logger.info(f"GET /stats/overview | stats_overview called | admin_id={current_admin.id}")
    service = StatsService(db)
    return service.get_overview()


@router.get("/borrow-daily", response_model=List[BorrowDailyStatsItem])
def stats_borrow_daily(
    days: int = 7,
    current_admin: UserModel = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """获取每日借阅统计（管理员）"""
    logger.info(f"GET /stats/borrow-daily | stats_borrow_daily called | admin_id={current_admin.id} days={days}")
    service = StatsService(db)
    return service.get_borrow_daily_stats(days)

