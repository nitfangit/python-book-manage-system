"""
标签相关 DTO
"""
from pydantic import BaseModel


class Tag(BaseModel):
    id: int
    name: str

    class Config:
        from_attributes = True


class TagCreate(BaseModel):
    name: str

