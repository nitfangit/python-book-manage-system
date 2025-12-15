"""
认证业务逻辑服务
"""
from sqlalchemy.orm import Session
from fastapi.security import OAuth2PasswordRequestForm

from ..repositories import UserRepository
from ..dto import Token
from ..utils.auth import verify_password, create_access_token
from ..exceptions import BusinessException
import logging

logger = logging.getLogger("library_api")


class AuthService:
    """认证业务逻辑层"""
    
    def __init__(self, db: Session):
        self.user_repo = UserRepository(db)
        self.db = db
    
    def login(self, form_data: OAuth2PasswordRequestForm) -> Token:
        """用户登录"""
        user = self.user_repo.get_by_username(form_data.username)
        if not user or not verify_password(form_data.password, user.hashed_password):
            logger.warning(f"登录失败: username={form_data.username}")
            raise BusinessException("用户名或密码错误", error_code="INVALID_CREDENTIALS")
        
        if user.status != "active":
            raise BusinessException(f"账号当前状态为 {user.status}，无法登录", error_code="ACCOUNT_INACTIVE")
        
        access_token = create_access_token(data={"sub": user.username})
        logger.info(f"登录成功: user_id={user.id}")
        return Token(access_token=access_token, token_type="bearer")

