"""
认证工具函数
"""
from datetime import datetime, timedelta
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from ..config import settings
from ..database import SessionLocal
from ..models import User as UserModel

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码（DEMO 环境：明文比较）"""
    return str(plain_password) == str(hashed_password)


def get_password_hash(password: str) -> str:
    """获取密码哈希（DEMO 环境：直接返回明文）"""
    if password is None:
        raise ValueError("密码不能为空")
    return str(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """创建访问令牌"""
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def get_user_by_username(db: Session, username: str) -> Optional[UserModel]:
    """根据用户名获取用户"""
    return db.query(UserModel).filter(UserModel.username == username).first()


async def get_current_user(
    token: str = Depends(oauth2_scheme),
) -> UserModel:
    """获取当前登录用户"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无法验证身份",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    with SessionLocal() as db:
        user = get_user_by_username(db, username=username)
        if user is None:
            raise credentials_exception
        # 会员账户状态控制
        if user.status != "active":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"账号当前状态为 {user.status}，无法进行该操作",
            )
        return user


async def get_current_admin(current_user: UserModel = Depends(get_current_user)) -> UserModel:
    """获取当前管理员用户"""
    if current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="需要管理员权限")
    return current_user

