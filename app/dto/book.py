"""
图书相关 DTO
"""
from typing import Optional
from pydantic import BaseModel


class BookBase(BaseModel):
    title: str
    author: str
    description: Optional[str] = None
    isbn: Optional[str] = None
    cover_url: Optional[str] = None
    publish_date: Optional[str] = None  # 前端传 YYYY-MM-DD 字符串
    category_id: Optional[int] = None
    stock: int = 0
    price: Optional[float] = None
    status: Optional[str] = "available"  # available / borrowed / maintenance / offline


class BookCreate(BookBase):
    pass


class Book(BookBase):
    id: int
    status: str

    class Config:
        from_attributes = True

