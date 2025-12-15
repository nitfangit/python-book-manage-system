"""
预约业务逻辑服务
"""
from typing import List
from sqlalchemy.orm import Session

from ..repositories import ReservationRepository, BookRepository
from ..dto import ReservationCreate
from ..exceptions import NotFoundException, BusinessException
import logging

logger = logging.getLogger("library_api")


class ReservationService:
    """预约业务逻辑层"""
    
    def __init__(self, db: Session):
        self.reservation_repo = ReservationRepository(db)
        self.book_repo = BookRepository(db)
        self.db = db
    
    def create(self, user_id: int, reservation_data: ReservationCreate) -> dict:
        """创建预约"""
        book = self.book_repo.get(reservation_data.book_id)
        if not book:
            raise NotFoundException("图书不存在")
        
        from ..models import Reservation as ReservationModel
        db_reservation = ReservationModel(
            book_id=reservation_data.book_id,
            user_id=user_id,
            status="pending",
        )
        self.reservation_repo.create(db_reservation)
        
        logger.info(f"创建预约成功: reservation_id={db_reservation.id}")
        return {"id": db_reservation.id, "status": "success"}

