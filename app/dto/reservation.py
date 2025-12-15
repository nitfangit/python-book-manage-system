"""
预约相关 DTO
"""
from pydantic import BaseModel


class ReservationCreate(BaseModel):
    book_id: int

