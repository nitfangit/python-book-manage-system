"""
DTO (Data Transfer Object) 模块
包含所有的 Pydantic 模型
"""
from .book import Book, BookCreate, BookBase
from .category import Category, CategoryCreate
from .tag import Tag, TagCreate
from .user import UserOut, UserCreate, UserUpdate, UserBase
from .auth import Token, TokenData
from .borrow import BorrowCreate, BorrowRecord, BorrowRenewRequest
from .reservation import ReservationCreate
from .stats import StatsOverview, BorrowDailyStatsItem, MemberActivityItem, MemberPreferenceItem

__all__ = [
    "Book",
    "BookCreate",
    "BookBase",
    "Category",
    "CategoryCreate",
    "Tag",
    "TagCreate",
    "UserOut",
    "UserCreate",
    "UserUpdate",
    "UserBase",
    "Token",
    "TokenData",
    "BorrowCreate",
    "BorrowRecord",
    "BorrowRenewRequest",
    "ReservationCreate",
    "StatsOverview",
    "BorrowDailyStatsItem",
    "MemberActivityItem",
    "MemberPreferenceItem",
]

