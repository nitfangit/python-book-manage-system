"""
数据库迁移脚本：为表添加缺失的字段
"""
from sqlalchemy import create_engine, text
import os

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "mysql+pymysql://root:root@localhost:3306/book_db?charset=utf8mb4",
)

engine = create_engine(DATABASE_URL)

def check_column_exists(conn, table_name, column_name):
    """检查字段是否存在"""
    check_sql = f"""
        SELECT COUNT(*) as cnt 
        FROM information_schema.COLUMNS 
        WHERE TABLE_SCHEMA = 'book_db' 
        AND TABLE_NAME = '{table_name}' 
        AND COLUMN_NAME = '{column_name}'
    """
    result = conn.execute(text(check_sql))
    return result.fetchone()[0] > 0

def add_column_if_not_exists(conn, table_name, column_name, column_def):
    """如果字段不存在则添加"""
    if not check_column_exists(conn, table_name, column_name):
        alter_sql = f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_def}"
        print(f"添加字段 {table_name}.{column_name}")
        conn.execute(text(alter_sql))
        conn.commit()
        return True
    else:
        print(f"字段已存在 {table_name}.{column_name}")
        return False

def migrate_all_tables():
    """迁移所有表"""
    with engine.connect() as conn:
        try:
            print("开始迁移数据库...\n")
            
            # 迁移 users 表
            print("=== 迁移 users 表 ===")
            users_migrations = [
                ("full_name", "VARCHAR(100) NULL"),
                ("email", "VARCHAR(100) NULL"),
                ("phone", "VARCHAR(32) NULL"),
                ("level", "VARCHAR(20) NOT NULL DEFAULT 'normal'"),
                ("status", "VARCHAR(20) NOT NULL DEFAULT 'active'"),
                ("card_no", "VARCHAR(64) NULL"),
            ]
            
            for column_name, column_def in users_migrations:
                add_column_if_not_exists(conn, "users", column_name, column_def)
            
            # 迁移 borrow_records 表
            print("\n=== 迁移 borrow_records 表 ===")
            borrow_records_migrations = [
                ("renew_count", "INT NOT NULL DEFAULT 0"),
            ]
            
            for column_name, column_def in borrow_records_migrations:
                add_column_if_not_exists(conn, "borrow_records", column_name, column_def)
            
            print("\n数据库迁移完成！")
            
        except Exception as e:
            print(f"\n迁移失败: {e}")
            conn.rollback()
            raise

if __name__ == "__main__":
    migrate_all_tables()

