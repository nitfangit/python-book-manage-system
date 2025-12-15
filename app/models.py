from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Date,
    DateTime,
    ForeignKey,
    Float,
)
from sqlalchemy.orm import relationship
from datetime import datetime

from .database import Base


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), unique=True, nullable=False)
    parent_id = Column(Integer, ForeignKey("categories.id"), nullable=True)

    parent = relationship("Category", remote_side=[id], backref="children")
    books = relationship("Book", back_populates="category")


class Book(Base):
    __tablename__ = "books"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String(200), nullable=False)
    author = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    isbn = Column(String(32), unique=True, nullable=True)
    cover_url = Column(String(255), nullable=True)
    publish_date = Column(Date, nullable=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    stock = Column(Integer, nullable=False, default=0)
    price = Column(Float, nullable=True)
    status = Column(String(20), nullable=False, default="available")  # available/borrowed

    category = relationship("Category", back_populates="books")
    tags = relationship("BookTag", back_populates="book", cascade="all, delete-orphan")
    borrow_records = relationship("BorrowRecord", back_populates="book")


class Tag(Base):
    __tablename__ = "tags"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(50), unique=True, nullable=False)

    books = relationship("BookTag", back_populates="tag", cascade="all, delete-orphan")


class BookTag(Base):
    __tablename__ = "book_tags"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    book_id = Column(Integer, ForeignKey("books.id"), nullable=False)
    tag_id = Column(Integer, ForeignKey("tags.id"), nullable=False)

    book = relationship("Book", back_populates="tags")
    tag = relationship("Tag", back_populates="books")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="user")  # user / admin
    # 会员扩展字段
    full_name = Column(String(100), nullable=True)
    email = Column(String(100), nullable=True)
    phone = Column(String(32), nullable=True)
    level = Column(String(20), nullable=False, default="normal")  # normal / vip / svip ...
    status = Column(
        String(20),
        nullable=False,
        default="active",
    )  # active / lost / frozen / cancelled
    card_no = Column(String(64), unique=True, nullable=True)  # 会员证号（虚拟/实体通用）

    borrow_records = relationship("BorrowRecord", back_populates="user")
    operation_logs = relationship("OperationLog", back_populates="user")


class BorrowRecord(Base):
    __tablename__ = "borrow_records"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    book_id = Column(Integer, ForeignKey("books.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    borrow_date = Column(DateTime, nullable=False, default=datetime.utcnow)
    due_date = Column(DateTime, nullable=False)
    return_date = Column(DateTime, nullable=True)
    status = Column(String(20), nullable=False, default="borrowed")  # borrowed / returned / overdue
    renew_count = Column(Integer, nullable=False, default=0)

    book = relationship("Book", back_populates="borrow_records")
    user = relationship("User", back_populates="borrow_records")


class Reservation(Base):
    __tablename__ = "reservations"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    book_id = Column(Integer, ForeignKey("books.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    status = Column(
        String(20),
        nullable=False,
        default="pending",
    )  # pending / notified / cancelled / completed
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    book = relationship("Book")
    user = relationship("User")


class OperationLog(Base):
    __tablename__ = "operation_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    action = Column(String(50), nullable=False)
    target_type = Column(String(50), nullable=False)
    target_id = Column(Integer, nullable=True)
    detail = Column(Text, nullable=True)
    ip = Column(String(64), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    user = relationship("User", back_populates="operation_logs")

