"""
标签 Repository
"""
from typing import Optional
from sqlalchemy.orm import Session

from .base import BaseRepository
from ..models import Tag as TagModel


class TagRepository(BaseRepository[TagModel]):
    """标签数据访问层"""
    
    def __init__(self, db: Session):
        super().__init__(TagModel, db)
    
    def get_by_name(self, name: str) -> Optional[TagModel]:
        """根据名称获取标签"""
        return self.db.query(TagModel).filter(TagModel.name == name).first()

