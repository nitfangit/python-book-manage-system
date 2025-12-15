"""
统计相关 DTO
"""
from typing import Optional
from datetime import date, datetime
from pydantic import BaseModel


class StatsOverview(BaseModel):
    total_books: int
    available_books: int
    borrowed_books: int
    overdue_records: int
    total_users: int
    total_borrow_records: int
    active_borrow_records: int


class BorrowDailyStatsItem(BaseModel):
    date: date
    borrow_count: int
    return_count: int


class MemberActivityItem(BaseModel):
    user_id: int
    username: str
    level: str
    status: str
    total_borrow_count: int
    recent_30d_borrow_count: int
    last_borrow_at: Optional[datetime]


class MemberPreferenceItem(BaseModel):
    user_id: Optional[int] = None
    username: Optional[str] = None
    category_id: Optional[int] = None
    category_name: Optional[str] = None
    borrow_count: int

