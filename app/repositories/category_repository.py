"""
分类 Repository
"""
from typing import List, Optional
from sqlalchemy.orm import Session

from .base import BaseRepository
from ..models import Category as CategoryModel


class CategoryRepository(BaseRepository[CategoryModel]):
    """分类数据访问层"""
    
    def __init__(self, db: Session):
        super().__init__(CategoryModel, db)
    
    def get_by_name(self, name: str) -> Optional[CategoryModel]:
        """根据名称获取分类"""
        return self.db.query(CategoryModel).filter(CategoryModel.name == name).first()
    
    def get_children(self, parent_id: int) -> List[CategoryModel]:
        """获取子分类"""
        return self.db.query(CategoryModel).filter(CategoryModel.parent_id == parent_id).all()
    
    def get_root_categories(self) -> List[CategoryModel]:
        """获取根分类"""
        return self.db.query(CategoryModel).filter(CategoryModel.parent_id.is_(None)).all()

