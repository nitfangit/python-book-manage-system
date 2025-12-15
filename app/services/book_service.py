"""
图书业务逻辑服务
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from datetime import datetime

from ..repositories import BookRepository, CategoryRepository, TagRepository, BorrowRepository
from ..models import Book as BookModel, BookTag as BookTagModel
from ..dto import Book, BookCreate
from ..exceptions import NotFoundException, BusinessException
import logging

logger = logging.getLogger("library_api")


class BookService:
    """图书业务逻辑层"""
    
    def __init__(self, db: Session):
        self.book_repo = BookRepository(db)
        self.category_repo = CategoryRepository(db)
        self.tag_repo = TagRepository(db)
        self.db = db
    
    def get_all(self, skip: int = 0, limit: int = 100) -> List[Book]:
        """获取所有图书"""
        books = self.book_repo.get_all(skip=skip, limit=limit)
        return [Book.model_validate(book) for book in books]
    
    def get_by_id(self, book_id: int) -> Book:
        """根据 ID 获取图书"""
        book = self.book_repo.get(book_id)
        if not book:
            raise NotFoundException("图书不存在")
        return Book.model_validate(book)
    
    def search(self, keyword: str, skip: int = 0, limit: int = 100) -> List[Book]:
        """搜索图书"""
        books = self.book_repo.search(keyword, skip=skip, limit=limit)
        return [Book.model_validate(book) for book in books]
    
    def create(self, book_data: BookCreate) -> Book:
        """创建图书"""
        # 验证分类是否存在
        if book_data.category_id:
            category = self.category_repo.get(book_data.category_id)
            if not category:
                raise NotFoundException("分类不存在")
        
        # 创建图书
        db_book = BookModel(**book_data.model_dump())
        self.book_repo.create(db_book)
        
        logger.info(f"创建图书成功: book_id={db_book.id}")
        return Book.model_validate(db_book)
    
    def update(self, book_id: int, book_data: BookCreate) -> Book:
        """更新图书"""
        book = self.book_repo.get(book_id)
        if not book:
            raise NotFoundException("图书不存在")
        
        # 验证分类是否存在
        if book_data.category_id:
            category = self.category_repo.get(book_data.category_id)
            if not category:
                raise NotFoundException("分类不存在")
        
        # 更新字段
        for key, value in book_data.model_dump().items():
            setattr(book, key, value)
        
        self.book_repo.update(book)
        logger.info(f"更新图书成功: book_id={book_id}")
        return Book.model_validate(book)
    
    def delete(self, book_id: int) -> bool:
        """删除图书"""
        book = self.book_repo.get(book_id)
        if not book:
            raise NotFoundException("图书不存在")
        
        # 检查是否有借阅记录
        borrow_repo = BorrowRepository(self.db)
        active_borrows = borrow_repo.get_by_book(book_id)
        if active_borrows:
            raise BusinessException("该图书存在借阅记录，无法删除")
        
        result = self.book_repo.delete(book_id)
        logger.info(f"删除图书成功: book_id={book_id}")
        return result

