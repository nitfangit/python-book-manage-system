"""
用户相关 DTO
"""
from typing import Optional
from pydantic import BaseModel


class UserBase(BaseModel):
    username: str
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None


class UserCreate(UserBase):
    password: str
    role: Optional[str] = "user"
    level: Optional[str] = "normal"


class UserOut(UserBase):
    id: int
    role: str
    level: str
    status: str
    card_no: Optional[str] = None

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    password: Optional[str] = None
    role: Optional[str] = None
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    level: Optional[str] = None
    status: Optional[str] = None

