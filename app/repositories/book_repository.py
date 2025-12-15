"""
图书 Repository
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_, func

from .base import BaseRepository
from ..models import Book as BookModel


class BookRepository(BaseRepository[BookModel]):
    """图书数据访问层"""
    
    def __init__(self, db: Session):
        super().__init__(BookModel, db)
    
    def search(self, keyword: str, skip: int = 0, limit: int = 100) -> List[BookModel]:
        """搜索图书"""
        return (
            self.db.query(BookModel)
            .filter(
                or_(
                    BookModel.title.like(f"%{keyword}%"),
                    BookModel.author.like(f"%{keyword}%"),
                    BookModel.isbn.like(f"%{keyword}%"),
                )
            )
            .offset(skip)
            .limit(limit)
            .all()
        )
    
    def get_by_category(self, category_id: int) -> List[BookModel]:
        """根据分类获取图书"""
        return self.db.query(BookModel).filter(BookModel.category_id == category_id).all()
    
    def get_available_books(self) -> List[BookModel]:
        """获取可借阅的图书"""
        return self.db.query(BookModel).filter(BookModel.status == "available").all()
    
    def get_by_status(self, status: str) -> List[BookModel]:
        """根据状态获取图书"""
        return self.db.query(BookModel).filter(BookModel.status == status).all()

