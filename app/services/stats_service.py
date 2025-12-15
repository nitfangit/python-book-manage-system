"""
统计业务逻辑服务
"""
from typing import List
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta, date

from ..dto import StatsOverview, BorrowDailyStatsItem, MemberActivityItem, MemberPreferenceItem
from ..models import (
    Book as BookModel,
    User as UserModel,
    BorrowRecord as BorrowRecordModel,
)
import logging

logger = logging.getLogger("library_api")


class StatsService:
    """统计业务逻辑层"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_overview(self) -> StatsOverview:
        """获取概览统计"""
        total_books = self.db.query(func.count(BookModel.id)).scalar() or 0
        available_books = (
            self.db.query(func.count(BookModel.id))
            .filter(BookModel.status == "available")
            .scalar() or 0
        )
        borrowed_books = (
            self.db.query(func.count(BookModel.id))
            .filter(BookModel.status == "borrowed")
            .scalar() or 0
        )
        overdue_records = (
            self.db.query(func.count(BorrowRecordModel.id))
            .filter(BorrowRecordModel.status == "overdue")
            .scalar() or 0
        )
        total_users = self.db.query(func.count(UserModel.id)).scalar() or 0
        total_borrow_records = (
            self.db.query(func.count(BorrowRecordModel.id)).scalar() or 0
        )
        active_borrow_records = (
            self.db.query(func.count(BorrowRecordModel.id))
            .filter(BorrowRecordModel.status.in_(["borrowed", "overdue"]))
            .scalar() or 0
        )
        
        return StatsOverview(
            total_books=total_books,
            available_books=available_books,
            borrowed_books=borrowed_books,
            overdue_records=overdue_records,
            total_users=total_users,
            total_borrow_records=total_borrow_records,
            active_borrow_records=active_borrow_records,
        )
    
    def get_borrow_daily_stats(self, days: int = 7) -> List[BorrowDailyStatsItem]:
        """获取每日借阅统计"""
        today = datetime.utcnow().date()
        start_date = today - timedelta(days=days - 1)
        start_dt = datetime.combine(start_date, datetime.min.time())
        
        # 借阅按天统计
        borrow_rows = (
            self.db.query(
                func.date(BorrowRecordModel.borrow_date).label("d"),
                func.count(BorrowRecordModel.id),
            )
            .filter(BorrowRecordModel.borrow_date >= start_dt)
            .group_by("d")
            .all()
        )
        borrow_map = {row[0]: row[1] for row in borrow_rows}
        
        # 归还按天统计
        return_rows = (
            self.db.query(
                func.date(BorrowRecordModel.return_date).label("d"),
                func.count(BorrowRecordModel.id),
            )
            .filter(
                BorrowRecordModel.return_date.isnot(None),
                BorrowRecordModel.return_date >= start_dt,
            )
            .group_by("d")
            .all()
        )
        return_map = {row[0]: row[1] for row in return_rows}
        
        items = []
        cur = start_date
        while cur <= today:
            items.append(
                BorrowDailyStatsItem(
                    date=cur,
                    borrow_count=int(borrow_map.get(cur, 0) or 0),
                    return_count=int(return_map.get(cur, 0) or 0),
                )
            )
            cur += timedelta(days=1)
        
        return items

