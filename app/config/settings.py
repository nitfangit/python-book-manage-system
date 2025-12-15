"""
应用配置
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
INDEX_FILE = BASE_DIR / "static" / "index.html"

class Settings:
    """应用配置类"""
    
    # 安全配置
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret-key-change-me")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 8
    
    # 数据库配置
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "mysql+pymysql://root:root@localhost:3306/book_db?charset=utf8mb4",
    )
    
    # 应用配置
    BASE_DIR: Path = BASE_DIR
    INDEX_FILE: Path = INDEX_FILE
    
    # 环境配置
    ENV: str = os.getenv("ENV", "development")
    DEBUG: bool = os.getenv("DEBUG", "True").lower() == "true"

