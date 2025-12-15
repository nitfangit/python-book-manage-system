"""
借阅相关 DTO
"""
from typing import Optional
from datetime import datetime
from pydantic import BaseModel


class BorrowCreate(BaseModel):
    book_id: int
    days: int = 14


class BorrowRecord(BaseModel):
    id: int
    book_id: int
    user_id: int
    borrow_date: datetime
    due_date: datetime
    return_date: Optional[datetime] = None
    status: str
    renew_count: int

    class Config:
        from_attributes = True


class BorrowRenewRequest(BaseModel):
    days: int = 14

