"""
预约 Repository
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_

from .base import BaseRepository
from ..models import Reservation as ReservationModel


class ReservationRepository(BaseRepository[ReservationModel]):
    """预约数据访问层"""
    
    def __init__(self, db: Session):
        super().__init__(ReservationModel, db)
    
    def get_by_user(self, user_id: int) -> List[ReservationModel]:
        """获取用户的预约记录"""
        return self.db.query(ReservationModel).filter(ReservationModel.user_id == user_id).all()
    
    def get_by_book(self, book_id: int) -> List[ReservationModel]:
        """获取图书的预约记录"""
        return self.db.query(ReservationModel).filter(ReservationModel.book_id == book_id).all()
    
    def get_pending_by_book(self, book_id: int) -> List[ReservationModel]:
        """获取图书的待处理预约"""
        return (
            self.db.query(ReservationModel)
            .filter(
                and_(
                    ReservationModel.book_id == book_id,
                    ReservationModel.status == "pending"
                )
            )
            .all()
        )

