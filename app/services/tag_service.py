"""
标签业务逻辑服务
"""
from typing import List
from sqlalchemy.orm import Session

from ..repositories import TagRepository
from ..dto import Tag, TagCreate
from ..exceptions import NotFoundException, BusinessException
import logging

logger = logging.getLogger("library_api")


class TagService:
    """标签业务逻辑层"""
    
    def __init__(self, db: Session):
        self.tag_repo = TagRepository(db)
        self.db = db
    
    def get_all(self) -> List[Tag]:
        """获取所有标签"""
        tags = self.tag_repo.get_all()
        return [Tag.model_validate(tag) for tag in tags]
    
    def create(self, tag_data: TagCreate) -> Tag:
        """创建标签"""
        existing = self.tag_repo.get_by_name(tag_data.name)
        if existing:
            raise BusinessException("标签名称已存在")
        
        from ..models import Tag as TagModel
        db_tag = TagModel(**tag_data.model_dump())
        self.tag_repo.create(db_tag)
        
        logger.info(f"创建标签成功: tag_id={db_tag.id}")
        return Tag.model_validate(db_tag)
    
    def delete(self, tag_id: int) -> bool:
        """删除标签"""
        tag = self.tag_repo.get(tag_id)
        if not tag:
            raise NotFoundException("标签不存在")
        
        result = self.tag_repo.delete(tag_id)
        logger.info(f"删除标签成功: tag_id={tag_id}")
        return result

