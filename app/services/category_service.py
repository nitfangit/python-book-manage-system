"""
分类业务逻辑服务
"""
from typing import List
from sqlalchemy.orm import Session

from ..repositories import CategoryRepository
from ..dto import Category, CategoryCreate
from ..exceptions import NotFoundException, BusinessException
import logging

logger = logging.getLogger("library_api")


class CategoryService:
    """分类业务逻辑层"""
    
    def __init__(self, db: Session):
        self.category_repo = CategoryRepository(db)
        self.db = db
    
    def get_all(self) -> List[Category]:
        """获取所有分类"""
        categories = self.category_repo.get_all()
        return [Category.model_validate(cat) for cat in categories]
    
    def get_by_id(self, category_id: int) -> Category:
        """根据 ID 获取分类"""
        category = self.category_repo.get(category_id)
        if not category:
            raise NotFoundException("分类不存在")
        return Category.model_validate(category)
    
    def create(self, category_data: CategoryCreate) -> Category:
        """创建分类"""
        # 检查名称是否已存在
        existing = self.category_repo.get_by_name(category_data.name)
        if existing:
            raise BusinessException("分类名称已存在")
        
        from ..models import Category as CategoryModel
        db_category = CategoryModel(**category_data.model_dump())
        self.category_repo.create(db_category)
        
        logger.info(f"创建分类成功: category_id={db_category.id}")
        return Category.model_validate(db_category)
    
    def update(self, category_id: int, category_data: CategoryCreate) -> Category:
        """更新分类"""
        category = self.category_repo.get(category_id)
        if not category:
            raise NotFoundException("分类不存在")
        
        # 检查名称是否冲突
        existing = self.category_repo.get_by_name(category_data.name)
        if existing and existing.id != category_id:
            raise BusinessException("分类名称已存在")
        
        category.name = category_data.name
        category.parent_id = category_data.parent_id
        self.category_repo.update(category)
        
        logger.info(f"更新分类成功: category_id={category_id}")
        return Category.model_validate(category)
    
    def delete(self, category_id: int) -> bool:
        """删除分类"""
        category = self.category_repo.get(category_id)
        if not category:
            raise NotFoundException("分类不存在")
        
        # 检查是否有子分类
        children = self.category_repo.get_children(category_id)
        if children:
            raise BusinessException("该分类下存在子分类，无法删除")
        
        result = self.category_repo.delete(category_id)
        logger.info(f"删除分类成功: category_id={category_id}")
        return result

