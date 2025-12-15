"""
Repository 层（数据访问层）
类似 Spring Boot 的 Repository/DAO 层
"""
from .base import BaseRepository
from .book_repository import BookRepository
from .user_repository import UserRepository
from .category_repository import CategoryRepository
from .tag_repository import TagRepository
from .borrow_repository import BorrowRepository
from .reservation_repository import ReservationRepository

__all__ = [
    "BaseRepository",
    "BookRepository",
    "UserRepository",
    "CategoryRepository",
    "TagRepository",
    "BorrowRepository",
    "ReservationRepository",
]

