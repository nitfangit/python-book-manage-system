"""
用户业务逻辑服务
"""
from typing import List
from sqlalchemy.orm import Session
import uuid

from ..repositories import UserRepository
from ..dto import UserOut, UserCreate, UserUpdate
from ..models import User as UserModel
from ..utils.auth import get_password_hash
from ..exceptions import BusinessException, NotFoundException
import logging

logger = logging.getLogger("library_api")


class UserService:
    """用户业务逻辑层"""
    
    def __init__(self, db: Session):
        self.user_repo = UserRepository(db)
        self.db = db
    
    def create(self, user_data: UserCreate) -> UserOut:
        """创建用户"""
        # 检查用户名是否已存在
        existing = self.user_repo.get_by_username(user_data.username)
        if existing:
            raise BusinessException("用户名已存在", error_code="USERNAME_EXISTS")
        
        # 判断是否是第一个用户
        has_user = self.user_repo.count() > 0
        role = user_data.role if has_user else "admin"
        level = user_data.level or ("svip" if not has_user else "normal")
        
        # 创建用户
        db_user = UserModel(
            username=user_data.username,
            hashed_password=get_password_hash(user_data.password),
            role=role,
            full_name=user_data.full_name,
            email=user_data.email,
            phone=user_data.phone,
            level=level,
            status="active",
        )
        self.user_repo.create(db_user)
        
        logger.info(f"创建用户成功: user_id={db_user.id} role={db_user.role}")
        return UserOut.model_validate(db_user)
    
    def get_by_id(self, user_id: int) -> UserOut:
        """根据 ID 获取用户"""
        user = self.user_repo.get(user_id)
        if not user:
            raise NotFoundException("用户不存在")
        return UserOut.model_validate(user)
    
    def get_all(self) -> List[UserOut]:
        """获取所有用户"""
        users = self.user_repo.get_all()
        return [UserOut.model_validate(user) for user in users]
    
    def update(self, user_id: int, user_data: UserUpdate) -> UserOut:
        """更新用户"""
        user = self.user_repo.get(user_id)
        if not user:
            raise NotFoundException("用户不存在")
        
        # 更新字段
        if user_data.full_name is not None:
            user.full_name = user_data.full_name
        if user_data.email is not None:
            user.email = user_data.email
        if user_data.phone is not None:
            user.phone = user_data.phone
        if user_data.role is not None:
            user.role = user_data.role
        if user_data.level is not None:
            user.level = user_data.level
        if user_data.status is not None:
            user.status = user_data.status
        
        if user_data.password is not None:
            user.hashed_password = get_password_hash(user_data.password)
        
        self.user_repo.update(user)
        logger.info(f"更新用户成功: user_id={user_id}")
        return UserOut.model_validate(user)
    
    def generate_card_no(self, user_id: int) -> UserOut:
        """生成会员证号"""
        user = self.user_repo.get(user_id)
        if not user:
            raise NotFoundException("用户不存在")
        
        # 生成会员证号
        card_no = f"LIB{user.id:06d}{uuid.uuid4().hex[:6].upper()}"
        user.card_no = card_no
        self.user_repo.update(user)
        
        logger.info(f"生成会员证号成功: user_id={user_id} card_no={card_no}")
        return UserOut.model_validate(user)

