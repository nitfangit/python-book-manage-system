"""
图书 Controller
"""
from typing import List
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from ..dto import Book, BookCreate
from ..services import BookService
from ..utils import get_db, get_current_admin, log_operation
from ..models import User as UserModel
import logging

logger = logging.getLogger("library_api")

router = APIRouter(prefix="/books", tags=["books"])


@router.get("", response_model=List[Book])
def list_books(
    request: Request,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """获取图书列表"""
    service = BookService(db)
    return service.get_all(skip=skip, limit=limit)


@router.get("/search", response_model=List[Book])
def search_books(
    keyword: str,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """搜索图书"""
    service = BookService(db)
    return service.search(keyword, skip=skip, limit=limit)


@router.get("/{book_id}", response_model=Book)
def get_book(book_id: int, db: Session = Depends(get_db)):
    """获取图书详情"""
    service = BookService(db)
    return service.get_by_id(book_id)


@router.post("", response_model=Book)
def create_book(
    book: BookCreate,
    request: Request,
    current_admin: UserModel = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """创建图书（管理员）"""
    service = BookService(db)
    result = service.create(book)
    log_operation(db, current_admin, "create_book", "book", result.id, book.title, request)
    return result


@router.put("/{book_id}", response_model=Book)
def update_book(
    book_id: int,
    book: BookCreate,
    request: Request,
    current_admin: UserModel = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """更新图书（管理员）"""
    service = BookService(db)
    result = service.update(book_id, book)
    log_operation(db, current_admin, "update_book", "book", book_id, book.title, request)
    return result


@router.delete("/{book_id}")
def delete_book(
    book_id: int,
    request: Request,
    current_admin: UserModel = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """删除图书（管理员）"""
    service = BookService(db)
    service.delete(book_id)
    log_operation(db, current_admin, "delete_book", "book", book_id, None, request)
    return {"message": "图书删除成功"}

