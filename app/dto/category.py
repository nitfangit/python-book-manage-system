"""
分类相关 DTO
"""
from typing import Optional
from pydantic import BaseModel


class Category(BaseModel):
    id: int
    name: str
    parent_id: Optional[int] = None

    class Config:
        from_attributes = True


class CategoryCreate(BaseModel):
    name: str
    parent_id: Optional[int] = None

