"""
Controller 层（路由处理层）
类似 Spring Boot 的 Controller 层
"""
from .book_controller import router as book_router
from .user_controller import router as user_router
from .auth_controller import router as auth_router
from .category_controller import router as category_router
from .tag_controller import router as tag_router
from .borrow_controller import router as borrow_router
from .reservation_controller import router as reservation_router
from .stats_controller import router as stats_router

__all__ = [
    "book_router",
    "user_router",
    "auth_router",
    "category_router",
    "tag_router",
    "borrow_router",
    "reservation_router",
    "stats_router",
]

