"""
借阅业务逻辑服务
"""
from typing import List
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from ..repositories import BorrowRepository, BookRepository, ReservationRepository
from ..dto import BorrowRecord, BorrowCreate
from ..models import BorrowRecord as BorrowRecordModel
from ..exceptions import NotFoundException, BusinessException
import logging

logger = logging.getLogger("library_api")


class BorrowService:
    """借阅业务逻辑层"""
    
    def __init__(self, db: Session):
        self.borrow_repo = BorrowRepository(db)
        self.book_repo = BookRepository(db)
        self.reservation_repo = ReservationRepository(db)
        self.db = db
    
    def create(self, user_id: int, borrow_data: BorrowCreate, user_level: str = "normal") -> BorrowRecord:
        """创建借阅记录"""
        # 会员等级借阅上限控制
        level_limits = {
            "normal": 5,
            "vip": 10,
            "svip": 20,
        }
        max_borrow = level_limits.get(user_level, 5)
        
        # 统计当前未归还/逾期的借阅数量
        active_borrows = self.borrow_repo.get_active_by_user(user_id)
        active_count = len(active_borrows)
        
        if active_count >= max_borrow:
            raise BusinessException(
                f"当前会员等级最多可同时借阅 {max_borrow} 本图书，如需更多请先归还部分图书或提升等级",
                error_code="BORROW_LIMIT_REACHED"
            )
        
        # 检查图书是否存在
        book = self.book_repo.get(borrow_data.book_id)
        if not book:
            raise NotFoundException("图书不存在")
        
        # 检查图书是否可借：库存必须大于0且状态为available
        if book.stock <= 0 or book.status != "available":
            raise BusinessException("库存不足或图书已借出")
        
        # 检查用户是否已经借阅了同一本书（未归还状态）
        existing_borrow = self.borrow_repo.get_active_by_user_and_book(user_id, borrow_data.book_id)
        if existing_borrow:
            raise BusinessException(
                f"您已经借阅了《{book.title}》，请先归还后再借阅",
                error_code="ALREADY_BORROWED"
            )
        
        # 创建借阅记录
        due_date = datetime.utcnow() + timedelta(days=borrow_data.days)
        db_borrow = BorrowRecordModel(
            book_id=borrow_data.book_id,
            user_id=user_id,
            borrow_date=datetime.utcnow(),
            due_date=due_date,
            status="borrowed",
            renew_count=0,
        )
        
        # 减少库存
        book.stock -= 1
        # 如果库存为0，才改变状态为borrowed
        if book.stock == 0:
            book.status = "borrowed"
        
        self.book_repo.update(book)
        self.borrow_repo.create(db_borrow)
        logger.info(f"创建借阅记录成功: borrow_id={db_borrow.id}, 剩余库存={book.stock}")
        return BorrowRecord.model_validate(db_borrow)
    
    def get_by_user(self, user_id: int) -> List[BorrowRecord]:
        """获取用户的借阅记录"""
        borrows = self.borrow_repo.get_by_user(user_id)
        return [BorrowRecord.model_validate(borrow) for borrow in borrows]
    
    def return_book(self, record_id: int, user_id: int, is_admin: bool = False) -> BorrowRecord:
        """归还图书"""
        # 获取借阅记录
        record = self.borrow_repo.get(record_id)
        if not record:
            raise NotFoundException("借阅记录不存在")
        
        # 权限检查
        if record.user_id != user_id and not is_admin:
            raise BusinessException("无权归还他人的借阅记录", error_code="FORBIDDEN")
        
        # 检查是否已归还
        if record.status == "returned":
            raise BusinessException("该记录已归还")
        
        # 获取图书
        book = self.book_repo.get(record.book_id)
        if not book:
            raise NotFoundException("图书不存在")
        
        # 更新归还信息
        from datetime import datetime
        record.return_date = datetime.utcnow()
        if record.return_date > record.due_date and record.status != "overdue":
            record.status = "overdue"
        else:
            record.status = "returned"
        
        # 增加库存
        book.stock += 1
        # 如果库存大于0，状态改为available
        if book.stock > 0:
            book.status = "available"
        
        self.book_repo.update(book)
        self.borrow_repo.update(record)
        
        # 处理预约通知：如果有等待该书的预约，标记队首为 notified
        notified_user_id = None
        if book.stock > 0:
            pending = self.reservation_repo.get_pending_by_book(book.id)
            if pending:
                # 获取最早的预约
                from ..models import Reservation as ReservationModel
                earliest = (
                    self.db.query(ReservationModel)
                    .filter(
                        ReservationModel.book_id == book.id,
                        ReservationModel.status == "pending"
                    )
                    .order_by(ReservationModel.created_at)
                    .first()
                )
                if earliest:
                    earliest.status = "notified"
                    notified_user_id = earliest.user_id
                    self.db.commit()
                    logger.info(f"通知预约用户: reservation_id={earliest.id}, user_id={earliest.user_id}")
        
        logger.info(f"归还图书成功: record_id={record_id}, 当前库存={book.stock}")
        return BorrowRecord.model_validate(record)
    
    def renew(self, record_id: int, user_id: int, days: int, is_admin: bool = False) -> BorrowRecord:
        """续借图书"""
        MAX_RENEW_TIMES = 3
        
        # 获取借阅记录
        record = self.borrow_repo.get(record_id)
        if not record:
            raise NotFoundException("借阅记录不存在")
        
        # 权限检查
        if record.user_id != user_id and not is_admin:
            raise BusinessException("无权续借他人的借阅记录", error_code="FORBIDDEN")
        
        # 检查状态
        if record.status != "borrowed":
            raise BusinessException("仅借阅中的记录可以续借")
        
        # 检查续借次数
        if record.renew_count >= MAX_RENEW_TIMES:
            raise BusinessException(f"该记录最多可续借 {MAX_RENEW_TIMES} 次")
        
        # 续借
        record.due_date = record.due_date + timedelta(days=days)
        record.renew_count += 1
        
        self.borrow_repo.update(record)
        logger.info(f"续借成功: record_id={record_id}, 续借次数={record.renew_count}")
        return BorrowRecord.model_validate(record)

