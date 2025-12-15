"""
借阅记录 Repository
"""
from typing import List, Optional
from datetime import datetime, date
from sqlalchemy.orm import Session
from sqlalchemy import func, and_

from .base import BaseRepository
from ..models import BorrowRecord as BorrowRecordModel


class BorrowRepository(BaseRepository[BorrowRecordModel]):
    """借阅记录数据访问层"""
    
    def __init__(self, db: Session):
        super().__init__(BorrowRecordModel, db)
    
    def get_by_user(self, user_id: int) -> List[BorrowRecordModel]:
        """获取用户的借阅记录"""
        return self.db.query(BorrowRecordModel).filter(BorrowRecordModel.user_id == user_id).all()
    
    def get_by_book(self, book_id: int) -> List[BorrowRecordModel]:
        """获取图书的借阅记录"""
        return self.db.query(BorrowRecordModel).filter(BorrowRecordModel.book_id == book_id).all()
    
    def get_active_by_user(self, user_id: int) -> List[BorrowRecordModel]:
        """获取用户当前借阅中的记录"""
        return (
            self.db.query(BorrowRecordModel)
            .filter(
                and_(
                    BorrowRecordModel.user_id == user_id,
                    BorrowRecordModel.status.in_(["borrowed", "overdue"])
                )
            )
            .all()
        )
    
    def get_active_by_user_and_book(self, user_id: int, book_id: int) -> Optional[BorrowRecordModel]:
        """获取用户对特定图书的当前借阅记录"""
        return (
            self.db.query(BorrowRecordModel)
            .filter(
                and_(
                    BorrowRecordModel.user_id == user_id,
                    BorrowRecordModel.book_id == book_id,
                    BorrowRecordModel.status.in_(["borrowed", "overdue"])
                )
            )
            .first()
        )
    
    def get_overdue_records(self) -> List[BorrowRecordModel]:
        """获取所有逾期记录"""
        today = datetime.utcnow().date()
        return (
            self.db.query(BorrowRecordModel)
            .filter(
                and_(
                    func.date(BorrowRecordModel.due_date) < today,
                    BorrowRecordModel.status == "borrowed"
                )
            )
            .all()
        )

