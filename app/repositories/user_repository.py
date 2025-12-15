"""
用户 Repository
"""
from typing import Optional
from sqlalchemy.orm import Session

from .base import BaseRepository
from ..models import User as UserModel


class UserRepository(BaseRepository[UserModel]):
    """用户数据访问层"""
    
    def __init__(self, db: Session):
        super().__init__(UserModel, db)
    
    def get_by_username(self, username: str) -> Optional[UserModel]:
        """根据用户名获取用户"""
        return self.db.query(UserModel).filter(UserModel.username == username).first()
    
    def get_by_email(self, email: str) -> Optional[UserModel]:
        """根据邮箱获取用户"""
        return self.db.query(UserModel).filter(UserModel.email == email).first()
    
    def get_by_card_no(self, card_no: str) -> Optional[UserModel]:
        """根据会员证号获取用户"""
        return self.db.query(UserModel).filter(UserModel.card_no == card_no).first()

