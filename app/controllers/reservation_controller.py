"""
预约 Controller
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..dto import ReservationCreate
from ..services import ReservationService
from ..utils import get_db, get_current_user
from ..models import User as UserModel
import logging

logger = logging.getLogger("library_api")

router = APIRouter(prefix="/reservations", tags=["reservations"])


@router.post("")
def create_reservation(
    reservation: ReservationCreate,
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """创建预约"""
    logger.info(f"POST /reservations | create_reservation called | user_id={current_user.id} book_id={reservation.book_id}")
    service = ReservationService(db)
    return service.create(current_user.id, reservation)

