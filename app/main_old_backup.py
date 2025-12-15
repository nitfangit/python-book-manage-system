from datetime import datetime, date, timedelta
from pathlib import Path
from typing import List, Optional, Any

from fastapi import (
    FastAPI,
    HTTPException,
    Depends,
    status,
    Request,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import SQLAlchemyError
import logging
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy import func, and_, or_
import requests
import uuid

from .database import Base, engine, SessionLocal
from .exceptions import (
    BaseAPIException,
    BusinessException,
    NotFoundException,
    UnauthorizedException,
    ForbiddenException,
    ValidationException,
    base_api_exception_handler,
    http_exception_handler,
    validation_exception_handler,
    sqlalchemy_exception_handler,
    value_error_handler,
    general_exception_handler,
)
from .models import (
    Book as BookModel,
    Category as CategoryModel,
    Tag as TagModel,
    BookTag as BookTagModel,
    User as UserModel,
    BorrowRecord as BorrowRecordModel,
    OperationLog as OperationLogModel,
    Reservation as ReservationModel,
)


# ==================== 配置 & 工具函数 ====================

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("library_api")

BASE_DIR = Path(__file__).resolve().parent.parent
INDEX_FILE = BASE_DIR / "static" / "index.html"

SECRET_KEY = "dev-secret-key-change-me"  # 实际项目请放到环境变量
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 8

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")
# DEMO 环境：不再使用加密库，直接明文存储和比较密码（正式环境必须换回安全哈希）
pwd_context = None


class Category(BaseModel):
    id: int
    name: str
    parent_id: Optional[int] = None

    class Config:
        from_attributes = True


class CategoryCreate(BaseModel):
    name: str
    parent_id: Optional[int] = None


class Tag(BaseModel):
    id: int
    name: str

    class Config:
        from_attributes = True


class TagCreate(BaseModel):
    name: str


class BookBase(BaseModel):
    title: str
    author: str
    description: Optional[str] = None
    isbn: Optional[str] = None
    cover_url: Optional[str] = None
    publish_date: Optional[str] = None  # 前端传 YYYY-MM-DD 字符串
    category_id: Optional[int] = None
    stock: int = 0
    price: Optional[float] = None
    status: Optional[str] = "available"  # available / borrowed / maintenance / offline


class BookCreate(BookBase):
    pass


class Book(BookBase):
    id: int
    status: str

    class Config:
        from_attributes = True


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


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: Optional[str] = None


class BorrowCreate(BaseModel):
    book_id: int
    days: int = 14


class BorrowRecord(BaseModel):
    id: int
    book_id: int
    user_id: int
    borrow_date: datetime
    due_date: datetime
    return_date: Optional[datetime] = None
    status: str
    renew_count: int

    class Config:
        from_attributes = True


class StatsOverview(BaseModel):
    total_books: int
    available_books: int
    borrowed_books: int
    overdue_records: int
    total_users: int
    total_borrow_records: int
    active_borrow_records: int


class BorrowDailyStatsItem(BaseModel):
    date: date
    borrow_count: int
    return_count: int


class MemberActivityItem(BaseModel):
    user_id: int
    username: str
    level: str
    status: str
    total_borrow_count: int
    recent_30d_borrow_count: int
    last_borrow_at: Optional[datetime]


class MemberPreferenceItem(BaseModel):
    user_id: Optional[int] = None
    username: Optional[str] = None
    category_id: Optional[int] = None
    category_name: Optional[str] = None
    borrow_count: int


class BorrowRenewRequest(BaseModel):
    days: int = 14


class ReservationCreate(BaseModel):
    book_id: int


app = FastAPI(
    title="图书管理系统 API",
    docs_url=None,  # 先关闭默认 /docs，下面自定义一个
)

# 允许前端本地调试跨域
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件目录，让前端通过 FastAPI 同源访问，避免 file:// 跨域
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

# ==================== 全局异常处理 ====================
# 注册异常处理器（类似 Spring Boot 的 @ControllerAdvice）
app.add_exception_handler(BaseAPIException, base_api_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(SQLAlchemyError, sqlalchemy_exception_handler)
app.add_exception_handler(ValueError, value_error_handler)
app.add_exception_handler(Exception, general_exception_handler)

# 创建所有表（生产中建议使用 Alembic 迁移）
try:
    Base.metadata.create_all(bind=engine)
    logger.info("数据库表创建成功或已存在")
except Exception as e:
    logger.error(f"数据库表创建失败: {e}")
    logger.warning("服务将继续启动，但数据库操作可能会失败。请检查 MySQL 是否运行，数据库 book_db 是否存在。")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    # 简化版：直接字符串比较，适合本地 DEMO，正式环境请使用安全哈希
    return str(plain_password) == str(hashed_password)


def get_password_hash(password: str) -> str:
    # 简化版：直接存明文，方便你本地测试；正式环境务必改回安全哈希方案
    if password is None:
        raise ValueError("密码不能为空")
    return str(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def get_user_by_username(db, username: str) -> Optional[UserModel]:
    return db.query(UserModel).filter(UserModel.username == username).first()


async def get_current_user(
    token: str = Depends(oauth2_scheme),
) -> UserModel:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无法验证身份",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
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
            # 挂失、冻结、注销账号不允许继续使用系统
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"账号当前状态为 {user.status}，无法进行该操作",
            )
        return user


async def get_current_admin(current_user: UserModel = Depends(get_current_user)) -> UserModel:
    if current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="需要管理员权限")
    return current_user


def log_operation(
    db,
    user: Optional[UserModel],
    action: str,
    target_type: str,
    target_id: Optional[int],
    detail: Optional[str],
    request: Optional[Request] = None,
) -> None:
    ip = request.client.host if request and request.client else None
    logger.info(
        "DB Operation | user_id=%s action=%s target_type=%s target_id=%s detail=%s ip=%s",
        user.id if user else None,
        action,
        target_type,
        target_id,
        detail,
        ip,
    )
    log = OperationLogModel(
        user_id=user.id if user else None,
        action=action,
        target_type=target_type,
        target_id=target_id,
        detail=detail,
        ip=ip,
    )
    db.add(log)
    db.commit()


@app.get("/books", response_model=List[Book])
def list_books(request: Request):
    """简单列表，给现有前端使用。"""
    client_ip = request.client.host if request and request.client else None
    logger.info("GET /books | list_books called | ip=%s", client_ip)
    with SessionLocal() as db:
        books = db.query(BookModel).all()
        logger.info("GET /books | list_books success | count=%s", len(books))
        return books


@app.get("/books/search")
def search_books(
    q: Optional[str] = None,
    page: int = 1,
    page_size: int = 10,
    category_id: Optional[int] = None,
    status: Optional[str] = None,
    author: Optional[str] = None,
    isbn: Optional[str] = None,
    title: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    request: Request = None,
):
    """带搜索和分页的图书列表，可供以后前端使用。"""
    client_ip = request.client.host if request and request.client else None
    logger.info(
        "GET /books/search | q=%s page=%s page_size=%s category_id=%s status=%s ip=%s",
        q,
        page,
        page_size,
        category_id,
        status,
        client_ip,
    )
    with SessionLocal() as db:
        query = db.query(BookModel)
        # 全文/模糊查询：标题 + 作者 + 描述 + ISBN
        if q:
            pattern = f"%{q}%"
            query = query.filter(
                or_(
                    BookModel.title.ilike(pattern),
                    BookModel.author.ilike(pattern),
                    BookModel.description.ilike(pattern),
                    BookModel.isbn.ilike(pattern),
                )
            )
        # 精确/单字段过滤
        if category_id is not None:
            query = query.filter(BookModel.category_id == category_id)
        if status is not None:
            query = query.filter(BookModel.status == status)
        if author:
            query = query.filter(BookModel.author.ilike(f"%{author}%"))
        if isbn:
            query = query.filter(BookModel.isbn == isbn)
        if title:
            query = query.filter(BookModel.title.ilike(f"%{title}%"))
        if min_price is not None:
            query = query.filter(BookModel.price >= min_price)
        if max_price is not None:
            query = query.filter(BookModel.price <= max_price)
        # 出版日期范围
        if date_from:
            try:
                df = datetime.strptime(date_from, "%Y-%m-%d").date()
                query = query.filter(BookModel.publish_date >= df)
            except ValueError:
                raise HTTPException(status_code=400, detail="date_from 格式应为 YYYY-MM-DD")
        if date_to:
            try:
                dt = datetime.strptime(date_to, "%Y-%m-%d").date()
                query = query.filter(BookModel.publish_date <= dt)
            except ValueError:
                raise HTTPException(status_code=400, detail="date_to 格式应为 YYYY-MM-DD")

        total = query.count()
        items = (
            query.order_by(BookModel.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        result = {
            "items": [Book.model_validate(b).model_dump() for b in items],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
        logger.info(
            "GET /books/search | success | total=%s page=%s page_size=%s returned=%s",
            total,
            page,
            page_size,
            len(items),
        )
        return result


@app.post("/books", response_model=Book)
def create_book(book: BookCreate, request: Request):
    """最简单的创建图书：不做权限校验，也不记操作日志"""
    client_ip = request.client.host if request and request.client else None
    logger.info(
        "POST /books | create_book called | title=%s author=%s ip=%s",
        book.title,
        book.author,
        client_ip,
    )
    with SessionLocal() as db:
        db_book = BookModel(
            title=book.title,
            author=book.author,
            description=book.description,
            isbn=book.isbn,
            cover_url=book.cover_url,
            category_id=book.category_id,
            stock=book.stock,
            price=book.price,
            status=book.status or "available",
        )
        if book.publish_date:
            try:
                db_book.publish_date = datetime.strptime(
                    book.publish_date, "%Y-%m-%d"
                ).date()
            except ValueError:
                logger.warning(
                    "POST /books | invalid publish_date format | value=%s ip=%s",
                    book.publish_date,
                    client_ip,
                )
                raise HTTPException(
                    status_code=400, detail="发布日期格式应为 YYYY-MM-DD"
                )

        db.add(db_book)
        db.commit()
        db.refresh(db_book)
        logger.info("POST /books | create_book success | book_id=%s", db_book.id)
        return db_book


@app.put("/books/{book_id}", response_model=Book)
def update_book(book_id: int, book: BookCreate, request: Request):
    """最简单的更新图书：不做权限校验，也不记操作日志"""
    client_ip = request.client.host if request and request.client else None
    logger.info(
        "PUT /books/%s | update_book called | title=%s author=%s ip=%s",
        book_id,
        book.title,
        book.author,
        client_ip,
    )
    with SessionLocal() as db:
        db_book = db.query(BookModel).filter(BookModel.id == book_id).first()
        if not db_book:
            logger.warning("PUT /books/%s | book not found | ip=%s", book_id, client_ip)
            raise HTTPException(status_code=404, detail="图书不存在")
        db_book.title = book.title
        db_book.author = book.author
        db_book.description = book.description
        db_book.isbn = book.isbn
        db_book.cover_url = book.cover_url
        db_book.category_id = book.category_id
        db_book.stock = book.stock
        db_book.price = book.price
        if book.status:
            db_book.status = book.status
        if book.publish_date:
            try:
                db_book.publish_date = datetime.strptime(
                    book.publish_date, "%Y-%m-%d"
                ).date()
            except ValueError:
                logger.warning(
                    "PUT /books/%s | invalid publish_date format | value=%s ip=%s",
                    book_id,
                    book.publish_date,
                    client_ip,
                )
                raise HTTPException(
                    status_code=400, detail="发布日期格式应为 YYYY-MM-DD"
                )
        db.commit()
        db.refresh(db_book)
        logger.info("PUT /books/%s | update_book success", book_id)
        return db_book


@app.delete("/books/{book_id}")
def delete_book(book_id: int, request: Request):
    """最简单的删除图书：不做权限校验，也不记操作日志"""
    client_ip = request.client.host if request and request.client else None
    logger.info("DELETE /books/%s | delete_book called | ip=%s", book_id, client_ip)
    with SessionLocal() as db:
        db_book = db.query(BookModel).filter(BookModel.id == book_id).first()
        if not db_book:
            logger.warning(
                "DELETE /books/%s | book not found | ip=%s", book_id, client_ip
            )
            raise HTTPException(status_code=404, detail="图书不存在")
        db.delete(db_book)
        db.commit()
        logger.info("DELETE /books/%s | delete_book success", book_id)
        return {"message": "删除成功"}


@app.get("/health")
def health_check(request: Request):
    client_ip = request.client.host if request and request.client else None
    logger.info("GET /health | health_check called | ip=%s", client_ip)
    return {"status": "ok"}


@app.get("/")
def root(request: Request):
    # 更稳妥地返回前端页面：使用绝对路径，避免工作目录变化导致找不到文件
    client_ip = request.client.host if request and request.client else None
    logger.info("GET / | root called | ip=%s", client_ip)
    if not INDEX_FILE.exists():
        # 如果缺少前端文件，就给出明确提示，避免无限 pending
        logger.error("GET / | INDEX_FILE not found | path=%s", INDEX_FILE)
        raise HTTPException(status_code=500, detail="前端文件 static/index.html 不存在")
    return FileResponse(INDEX_FILE)


@app.post("/auth/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    logger.info("POST /auth/login | login called | username=%s", form_data.username)
    with SessionLocal() as db:
        user = get_user_by_username(db, form_data.username)
        if not user or not verify_password(form_data.password, user.hashed_password):
            logger.warning(
                "POST /auth/login | invalid credential | username=%s",
                form_data.username,
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="用户名或密码错误"
            )

        access_token = create_access_token(data={"sub": user.username})
        logger.info("POST /auth/login | login success | user_id=%s", user.id)
        return {"access_token": access_token, "token_type": "bearer"}


@app.post("/users", response_model=UserOut)
async def create_user(user: UserCreate):
    """创建用户。如果目前没有任何用户，则第一个用户自动变为管理员。"""
    logger.info("POST /users | create_user called | username=%s", user.username)
    try:
        with SessionLocal() as db:
            existing = get_user_by_username(db, user.username)
            if existing:
                logger.warning(
                    "POST /users | username exists | username=%s", user.username
                )
                raise HTTPException(status_code=400, detail="用户名已存在")

            # 判断是否是第一个用户
            has_user = db.query(UserModel).first() is not None
            role = user.role if has_user else "admin"
            # 第一个用户默认设为最高等级
            level = user.level or ("svip" if not has_user else "normal")

            db_user = UserModel(
                username=user.username,
                hashed_password=get_password_hash(user.password),
                role=role,
                full_name=user.full_name,
                email=user.email,
                phone=user.phone,
                level=level,
                status="active",
            )
            db.add(db_user)
            db.commit()
            db.refresh(db_user)
            logger.info(
                "POST /users | create_user success | user_id=%s role=%s",
                db_user.id,
                db_user.role,
            )
            return db_user
    except HTTPException:
        # 直接透传业务级错误
        raise
    except Exception as e:
        # 临时把真实错误信息暴露出来，方便你这边排查
        logger.exception("POST /users | create_user error | username=%s", user.username)
        raise HTTPException(status_code=500, detail=f"create_user error: {e}")


@app.get("/users/me", response_model=UserOut)
async def read_users_me(current_user: UserModel = Depends(get_current_user)):
    logger.info(
        "GET /users/me | read_users_me called | user_id=%s username=%s",
        current_user.id,
        current_user.username,
    )
    return current_user


@app.get("/admin/users", response_model=List[UserOut])
async def list_users(current_admin: UserModel = Depends(get_current_admin)):
    """管理员：查看所有用户（会员）基础信息。"""
    logger.info(
        "GET /admin/users | list_users called | admin_id=%s username=%s",
        current_admin.id,
        current_admin.username,
    )
    with SessionLocal() as db:
        users = db.query(UserModel).order_by(UserModel.id).all()
        logger.info(
            "GET /admin/users | list_users success | admin_id=%s count=%s",
            current_admin.id,
            len(users),
        )
        return users


@app.put("/admin/users/{user_id}", response_model=UserOut)
async def update_user(
    user_id: int,
    payload: UserUpdate,
    current_admin: UserModel = Depends(get_current_admin),
):
    """管理员：更新用户角色或重置密码（基础会员管理）。"""
    logger.info(
        "PUT /admin/users/%s | update_user called | admin_id=%s payload=%s",
        user_id,
        current_admin.id,
        payload.model_dump(exclude_none=True),
    )
    with SessionLocal() as db:
        user = db.query(UserModel).filter(UserModel.id == user_id).first()
        if not user:
            logger.warning(
                "PUT /admin/users/%s | user not found | admin_id=%s",
                user_id,
                current_admin.id,
            )
            raise HTTPException(status_code=404, detail="用户不存在")

        # 更新基础资料
        if payload.full_name is not None:
            user.full_name = payload.full_name
        if payload.email is not None:
            user.email = payload.email
        if payload.phone is not None:
            user.phone = payload.phone
        # 更新角色与等级
        if payload.role is not None:
            user.role = payload.role
        if payload.level is not None:
            user.level = payload.level
        # 更新账户状态
        if payload.status is not None:
            user.status = payload.status
        # 重置密码
        if payload.password is not None:
            user.hashed_password = get_password_hash(payload.password)

        db.commit()
        db.refresh(user)
        logger.info(
            "PUT /admin/users/%s | update_user success | admin_id=%s",
            user_id,
            current_admin.id,
        )
        return user


@app.post("/admin/users/{user_id}/card", response_model=UserOut)
async def generate_member_card(
    user_id: int,
    current_admin: UserModel = Depends(get_current_admin),
):
    """
    会员证管理：为会员生成/重置虚拟会员证号（实体卡可使用同一编号印刷）。
    """
    logger.info(
        "POST /admin/users/%s/card | generate_member_card called | admin_id=%s",
        user_id,
        current_admin.id,
    )
    with SessionLocal() as db:
        user = db.query(UserModel).filter(UserModel.id == user_id).first()
        if not user:
            logger.warning(
                "POST /admin/users/%s/card | user not found | admin_id=%s",
                user_id,
                current_admin.id,
            )
            raise HTTPException(status_code=404, detail="用户不存在")

        # 简单生成规则：LIB + user_id + 随机后缀
        card_no = f"LIB{user.id:06d}{uuid.uuid4().hex[:6].upper()}"
        user.card_no = card_no
        db.commit()
        db.refresh(user)
        logger.info(
            "POST /admin/users/%s/card | success | admin_id=%s card_no=%s",
            user_id,
            current_admin.id,
            card_no,
        )
        return user


@app.get("/docs", include_in_schema=False)
def custom_swagger_ui():
    """
    使用自定义 CDN 的 Swagger UI，避免默认 CDN 在国内网络下加载失败。
    这里用 unpkg 作为示例，如果你有本地/内网 CDN，也可以换成自己的地址。
    """
    logger.info("GET /docs | custom_swagger_ui called")
    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title="API 文档",
        swagger_js_url="https://unpkg.com/swagger-ui-dist@5.17.14/swagger-ui-bundle.js",
        swagger_css_url="https://unpkg.com/swagger-ui-dist@5.17.14/swagger-ui.css",
    )


# ==================== 分类与标签 ====================


@app.get("/categories", response_model=List[Category])
def list_categories():
    logger.info("GET /categories | list_categories called")
    with SessionLocal() as db:
        cats = db.query(CategoryModel).order_by(CategoryModel.id).all()
        logger.info("GET /categories | list_categories success | count=%s", len(cats))
        return cats


@app.get("/categories/stats")
def category_stats(current_admin: UserModel = Depends(get_current_admin)):
    """分类统计：每个分类下图书数量，仅管理员可见。"""
    logger.info(
        "GET /categories/stats | category_stats called | admin_id=%s",
        current_admin.id,
    )
    with SessionLocal() as db:
        rows = (
            db.query(
                CategoryModel.id,
                CategoryModel.name,
                CategoryModel.parent_id,
                func.count(BookModel.id).label("books_count"),
            )
            .outerjoin(BookModel, BookModel.category_id == CategoryModel.id)
            .group_by(CategoryModel.id, CategoryModel.name, CategoryModel.parent_id)
            .order_by(CategoryModel.id)
            .all()
        )
        result = [
            {
                "id": r.id,
                "name": r.name,
                "parent_id": r.parent_id,
                "books_count": int(r.books_count or 0),
            }
            for r in rows
        ]
        logger.info(
            "GET /categories/stats | category_stats success | admin_id=%s count=%s",
            current_admin.id,
            len(result),
        )
        return result


@app.post("/categories", response_model=Category)
async def create_category(
    category: CategoryCreate,
    request: Request,
    current_admin: UserModel = Depends(get_current_admin),
):
    logger.info(
        "POST /categories | create_category called | name=%s user_id=%s",
        category.name,
        current_admin.id,
    )
    with SessionLocal() as db:
        existing = db.query(CategoryModel).filter(CategoryModel.name == category.name).first()
        if existing:
            logger.warning(
                "POST /categories | category exists | name=%s user_id=%s",
                category.name,
                current_admin.id,
            )
            raise HTTPException(status_code=400, detail="分类名称已存在")
        db_cat = CategoryModel(name=category.name, parent_id=category.parent_id)
        db.add(db_cat)
        db.commit()
        db.refresh(db_cat)
        log_operation(db, current_admin, "create_category", "category", db_cat.id, db_cat.name, request)
        logger.info(
            "POST /categories | create_category success | category_id=%s user_id=%s",
            db_cat.id,
            current_admin.id,
        )
        return db_cat


@app.put("/categories/{category_id}", response_model=Category)
async def update_category(
    category_id: int,
    category: CategoryCreate,
    request: Request,
    current_admin: UserModel = Depends(get_current_admin),
):
    logger.info(
        "PUT /categories/%s | update_category called | name=%s user_id=%s",
        category_id,
        category.name,
        current_admin.id,
    )
    with SessionLocal() as db:
        db_cat = db.query(CategoryModel).filter(CategoryModel.id == category_id).first()
        if not db_cat:
            logger.warning(
                "PUT /categories/%s | category not found | user_id=%s",
                category_id,
                current_admin.id,
            )
            raise HTTPException(status_code=404, detail="分类不存在")
        db_cat.name = category.name
        db_cat.parent_id = category.parent_id
        db.commit()
        db.refresh(db_cat)
        log_operation(db, current_admin, "update_category", "category", db_cat.id, db_cat.name, request)
        logger.info(
            "PUT /categories/%s | update_category success | user_id=%s",
            category_id,
            current_admin.id,
        )
        return db_cat


@app.delete("/categories/{category_id}")
async def delete_category(
    category_id: int,
    request: Request,
    current_admin: UserModel = Depends(get_current_admin),
):
    logger.info(
        "DELETE /categories/%s | delete_category called | user_id=%s",
        category_id,
        current_admin.id,
    )
    with SessionLocal() as db:
        db_cat = db.query(CategoryModel).filter(CategoryModel.id == category_id).first()
        if not db_cat:
            logger.warning(
                "DELETE /categories/%s | category not found | user_id=%s",
                category_id,
                current_admin.id,
            )
            raise HTTPException(status_code=404, detail="分类不存在")
        db.delete(db_cat)
        db.commit()
        log_operation(db, current_admin, "delete_category", "category", category_id, None, request)
        logger.info(
            "DELETE /categories/%s | delete_category success | user_id=%s",
            category_id,
            current_admin.id,
        )
        return {"message": "删除成功"}


@app.get("/tags", response_model=List[Tag])
def list_tags():
    logger.info("GET /tags | list_tags called")
    with SessionLocal() as db:
        tags = db.query(TagModel).order_by(TagModel.id).all()
        logger.info("GET /tags | list_tags success | count=%s", len(tags))
        return tags


@app.post("/tags", response_model=Tag)
async def create_tag(
    tag: TagCreate,
    request: Request,
    current_admin: UserModel = Depends(get_current_admin),
):
    logger.info(
        "POST /tags | create_tag called | name=%s user_id=%s",
        tag.name,
        current_admin.id,
    )
    with SessionLocal() as db:
        existing = db.query(TagModel).filter(TagModel.name == tag.name).first()
        if existing:
            logger.warning(
                "POST /tags | tag exists | name=%s user_id=%s",
                tag.name,
                current_admin.id,
            )
            raise HTTPException(status_code=400, detail="标签已存在")
        db_tag = TagModel(name=tag.name)
        db.add(db_tag)
        db.commit()
        db.refresh(db_tag)
        log_operation(db, current_admin, "create_tag", "tag", db_tag.id, db_tag.name, request)
        logger.info(
            "POST /tags | create_tag success | tag_id=%s user_id=%s",
            db_tag.id,
            current_admin.id,
        )
        return db_tag


@app.get("/books/isbn/{isbn}")
def fetch_book_metadata_by_isbn(isbn: str, request: Request):
    """
    ISBN 自动识别：通过第三方开放接口获取图书元数据。
    这里示例使用 Open Library，实际项目可替换为你自己的 ISBN 服务。
    """
    client_ip = request.client.host if request and request.client else None
    logger.info("GET /books/isbn/%s | fetch_book_metadata_by_isbn called | ip=%s", isbn, client_ip)

    # 简单清洗 ISBN：去掉中划线
    clean_isbn = isbn.replace("-", "").strip()
    if not clean_isbn:
        raise HTTPException(status_code=400, detail="ISBN 不能为空")

    url = f"https://openlibrary.org/isbn/{clean_isbn}.json"
    try:
        resp = requests.get(url, timeout=5)
        if resp.status_code == 404:
            logger.warning("GET /books/isbn/%s | metadata not found", clean_isbn)
            raise HTTPException(status_code=404, detail="未找到该 ISBN 对应的图书信息")
        resp.raise_for_status()
        data = resp.json()
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("GET /books/isbn/%s | fetch error", clean_isbn)
        raise HTTPException(status_code=502, detail=f"获取 ISBN 元数据失败: {e}")

    # 简单映射部分常用字段
    title = data.get("title")
    publish_date_raw = data.get("publish_date")
    # Open Library 的 publish_date 可能是 '2003' 或 'March 1999'，这里不强制转换格式
    result = {
        "title": title,
        "author": None,
        "description": None,
        "isbn": clean_isbn,
        "cover_url": None,
        "publish_date_raw": publish_date_raw,
        "raw": data,
    }
    logger.info("GET /books/isbn/%s | fetch success | title=%s", clean_isbn, title)
    return result


@app.post("/books/batch/import", response_model=List[Book])
def batch_import_books(books: List[BookCreate], request: Request, current_admin: UserModel = Depends(get_current_admin)):
    """
    批量导入图书数据：接受一个 BookCreate 数组。
    简单策略：如果 ISBN 已存在则跳过该条，避免重复。
    """
    client_ip = request.client.host if request and request.client else None
    logger.info(
        "POST /books/batch/import | batch_import_books called | admin_id=%s count=%s ip=%s",
        current_admin.id,
        len(books),
        client_ip,
    )
    created: List[BookModel] = []
    with SessionLocal() as db:
        for item in books:
            # 若提供 ISBN，避免重复
            if item.isbn:
                existed = db.query(BookModel).filter(BookModel.isbn == item.isbn).first()
                if existed:
                    logger.info(
                        "POST /books/batch/import | skip existed isbn=%s", item.isbn
                    )
                    continue
            db_book = BookModel(
                title=item.title,
                author=item.author,
                description=item.description,
                isbn=item.isbn,
                cover_url=item.cover_url,
                category_id=item.category_id,
                stock=item.stock,
                price=item.price,
                status=item.status or "available",
            )
            if item.publish_date:
                try:
                    db_book.publish_date = datetime.strptime(
                        item.publish_date, "%Y-%m-%d"
                    ).date()
                except ValueError:
                    logger.warning(
                        "POST /books/batch/import | invalid publish_date | title=%s value=%s",
                        item.title,
                        item.publish_date,
                    )
            db.add(db_book)
            created.append(db_book)
        db.commit()
        for b in created:
            db.refresh(b)

    logger.info(
        "POST /books/batch/import | success | admin_id=%s created=%s",
        current_admin.id,
        len(created),
    )
    return created


@app.get("/books/batch/export", response_model=List[Book])
def batch_export_books(current_admin: UserModel = Depends(get_current_admin)):
    """
    批量导出图书数据：简单返回所有图书记录。
    如需导出为 CSV/Excel，可在前端或单独服务中再做转换。
    """
    logger.info(
        "GET /books/batch/export | batch_export_books called | admin_id=%s",
        current_admin.id,
    )
    with SessionLocal() as db:
        books = db.query(BookModel).order_by(BookModel.id).all()
        logger.info(
            "GET /books/batch/export | success | admin_id=%s count=%s",
            current_admin.id,
            len(books),
        )
        return books


@app.delete("/tags/{tag_id}")
async def delete_tag(
    tag_id: int,
    request: Request,
    current_admin: UserModel = Depends(get_current_admin),
):
    logger.info(
        "DELETE /tags/%s | delete_tag called | user_id=%s",
        tag_id,
        current_admin.id,
    )
    with SessionLocal() as db:
        db_tag = db.query(TagModel).filter(TagModel.id == tag_id).first()
        if not db_tag:
            logger.warning(
                "DELETE /tags/%s | tag not found | user_id=%s", tag_id, current_admin.id
            )
            raise HTTPException(status_code=404, detail="标签不存在")
        db.delete(db_tag)
        db.commit()
        log_operation(db, current_admin, "delete_tag", "tag", tag_id, None, request)
        logger.info(
            "DELETE /tags/%s | delete_tag success | user_id=%s",
            tag_id,
            current_admin.id,
        )
        return {"message": "删除成功"}


# ==================== 借阅管理 ====================


@app.post("/borrow", response_model=BorrowRecord)
async def borrow_book(
    payload: BorrowCreate,
    request: Request,
    current_user: UserModel = Depends(get_current_user),
):
    logger.info(
        "POST /borrow | borrow_book called | user_id=%s level=%s book_id=%s days=%s",
        current_user.id,
        getattr(current_user, "level", "normal"),
        payload.book_id,
        payload.days,
    )
    # 简单会员等级借阅上限控制
    level_limits = {
        "normal": 5,
        "vip": 10,
        "svip": 20,
    }
    user_level = getattr(current_user, "level", "normal") or "normal"
    max_borrow = level_limits.get(user_level, 5)

    with SessionLocal() as db:
        # 统计当前未归还/逾期的借阅数量
        active_count = (
            db.query(func.count(BorrowRecordModel.id))
            .filter(
                BorrowRecordModel.user_id == current_user.id,
                BorrowRecordModel.status.in_(["borrowed", "overdue"]),
            )
            .scalar()
            or 0
        )
        if active_count >= max_borrow:
            logger.warning(
                "POST /borrow | reach borrow limit | user_id=%s level=%s active=%s max=%s",
                current_user.id,
                user_level,
                active_count,
                max_borrow,
            )
            raise HTTPException(
                status_code=400,
                detail=f"当前会员等级最多可同时借阅 {max_borrow} 本图书，如需更多请先归还部分图书或提升等级",
            )

        book = db.query(BookModel).filter(BookModel.id == payload.book_id).with_for_update().first()
        if not book:
            logger.warning(
                "POST /borrow | book not found | user_id=%s book_id=%s",
                current_user.id,
                payload.book_id,
            )
            raise HTTPException(status_code=404, detail="图书不存在")
        # 只有状态为 available 的图书允许借阅；维护中 / 已下架 / 已借出 均视为不可借
        if book.stock <= 0 or book.status != "available":
            logger.warning(
                "POST /borrow | insufficient stock or already borrowed | user_id=%s book_id=%s stock=%s status=%s",
                current_user.id,
                payload.book_id,
                book.stock,
                book.status,
            )
            raise HTTPException(status_code=400, detail="库存不足或图书已借出")

        now = datetime.utcnow()
        record = BorrowRecordModel(
            book_id=book.id,
            user_id=current_user.id,
            borrow_date=now,
            due_date=now + timedelta(days=payload.days),
            status="borrowed",
        )
        book.stock -= 1
        if book.stock == 0:
            book.status = "borrowed"

        db.add(record)
        db.commit()
        db.refresh(record)
        log_operation(db, current_user, "borrow_book", "book", book.id, f"record_id={record.id}", request)
        logger.info(
            "POST /borrow | borrow_book success | user_id=%s book_id=%s record_id=%s",
            current_user.id,
            book.id,
            record.id,
        )
        return record


@app.post("/borrow/{record_id}/renew", response_model=BorrowRecord)
async def renew_borrow(
    record_id: int,
    payload: BorrowRenewRequest,
    request: Request,
    current_user: UserModel = Depends(get_current_user),
):
    """
    续借功能：仅允许状态为 borrowed 的记录续借，限制续借次数。
    """
    logger.info(
        "POST /borrow/%s/renew | renew_borrow called | user_id=%s days=%s",
        record_id,
        current_user.id,
        payload.days,
    )
    if payload.days <= 0:
        raise HTTPException(status_code=400, detail="续借天数必须为正整数")

    MAX_RENEW_TIMES = 2

    with SessionLocal() as db:
        record = (
            db.query(BorrowRecordModel)
            .filter(BorrowRecordModel.id == record_id)
            .first()
        )
        if not record:
            logger.warning(
                "POST /borrow/%s/renew | record not found | user_id=%s",
                record_id,
                current_user.id,
            )
            raise HTTPException(status_code=404, detail="借阅记录不存在")
        if record.user_id != current_user.id and current_user.role != "admin":
            logger.warning(
                "POST /borrow/%s/renew | no permission | current_user_id=%s owner_user_id=%s role=%s",
                record_id,
                current_user.id,
                record.user_id,
                current_user.role,
            )
            raise HTTPException(status_code=403, detail="无权续借他人的借阅记录")
        if record.status != "borrowed":
            raise HTTPException(status_code=400, detail="仅借阅中的记录可以续借")
        if record.renew_count >= MAX_RENEW_TIMES:
            raise HTTPException(
                status_code=400,
                detail=f"该记录最多可续借 {MAX_RENEW_TIMES} 次",
            )

        record.due_date = record.due_date + timedelta(days=payload.days)
        record.renew_count += 1

        db.commit()
        db.refresh(record)
        log_operation(
            db,
            current_user,
            "renew_borrow",
            "borrow_record",
            record.id,
            f"renew_count={record.renew_count}",
            request,
        )
        logger.info(
            "POST /borrow/%s/renew | success | user_id=%s renew_count=%s",
            record_id,
            current_user.id,
            record.renew_count,
        )
        return record


@app.post("/borrow/{record_id}/return", response_model=BorrowRecord)
async def return_book(
    record_id: int,
    request: Request,
    current_user: UserModel = Depends(get_current_user),
):
    logger.info(
        "POST /borrow/%s/return | return_book called | user_id=%s",
        record_id,
        current_user.id,
    )
    with SessionLocal() as db:
        record = (
            db.query(BorrowRecordModel)
            .filter(BorrowRecordModel.id == record_id)
            .first()
        )
        if not record:
            logger.warning(
                "POST /borrow/%s/return | record not found | user_id=%s",
                record_id,
                current_user.id,
            )
            raise HTTPException(status_code=404, detail="借阅记录不存在")
        if record.user_id != current_user.id and current_user.role != "admin":
            logger.warning(
                "POST /borrow/%s/return | no permission | current_user_id=%s owner_user_id=%s role=%s",
                record_id,
                current_user.id,
                record.user_id,
                current_user.role,
            )
            raise HTTPException(status_code=403, detail="无权归还他人的借阅记录")
        if record.status == "returned":
            logger.warning(
                "POST /borrow/%s/return | already returned | user_id=%s",
                record_id,
                current_user.id,
            )
            raise HTTPException(status_code=400, detail="该记录已归还")

        book = db.query(BookModel).filter(BookModel.id == record.book_id).first()
        if not book:
            logger.error(
                "POST /borrow/%s/return | book not found | user_id=%s book_id=%s",
                record_id,
                current_user.id,
                record.book_id,
            )
            raise HTTPException(status_code=404, detail="图书不存在")

        record.return_date = datetime.utcnow()
        if record.return_date > record.due_date and record.status != "overdue":
            record.status = "overdue"
        else:
            record.status = "returned"

        book.stock += 1
        if book.stock > 0:
            book.status = "available"

        db.commit()
        db.refresh(record)
        log_operation(db, current_user, "return_book", "book", book.id, f"record_id={record.id}", request)
        logger.info(
            "POST /borrow/%s/return | return_book success | user_id=%s book_id=%s",
            record_id,
            current_user.id,
            book.id,
        )
        # 简单“到书通知”逻辑：如果有等待该书的预约，标记队首为 notified
        reservation_user_id = None
        if book.stock > 0:
            pending = (
                db.query(ReservationModel)
                .filter(
                    ReservationModel.book_id == book.id,
                    ReservationModel.status == "pending",
                )
                .order_by(ReservationModel.created_at)
                .first()
            )
            if pending:
                pending.status = "notified"
                reservation_user_id = pending.user_id
                db.commit()
                logger.info(
                    "POST /borrow/%s/return | notify reservation | book_id=%s user_id=%s",
                    record_id,
                    book.id,
                    pending.user_id,
                )

        return {"record": record, "notified_user_id": reservation_user_id}


@app.get("/borrow/records", response_model=List[BorrowRecord])
async def list_borrow_records(current_user: UserModel = Depends(get_current_user)):
    logger.info(
        "GET /borrow/records | list_borrow_records called | user_id=%s role=%s",
        current_user.id,
        current_user.role,
    )
    with SessionLocal() as db:
        query = db.query(BorrowRecordModel)
        if current_user.role != "admin":
            query = query.filter(BorrowRecordModel.user_id == current_user.id)
        records = query.order_by(BorrowRecordModel.id.desc()).all()
        logger.info(
            "GET /borrow/records | list_borrow_records success | user_id=%s role=%s count=%s",
            current_user.id,
            current_user.role,
            len(records),
        )
        return records


@app.get("/borrow/overdue", response_model=List[BorrowRecord])
async def list_overdue_records(current_user: UserModel = Depends(get_current_user)):
    """
    逾期管理：查看逾期记录。
    - 普通用户：只看自己的逾期记录；
    - 管理员：查看全部逾期记录。
    """
    logger.info(
        "GET /borrow/overdue | called | user_id=%s role=%s",
        current_user.id,
        current_user.role,
    )
    with SessionLocal() as db:
        query = db.query(BorrowRecordModel).filter(
            BorrowRecordModel.status == "overdue"
        )
        if current_user.role != "admin":
            query = query.filter(BorrowRecordModel.user_id == current_user.id)
        records = query.order_by(BorrowRecordModel.due_date.asc()).all()
        logger.info(
            "GET /borrow/overdue | success | user_id=%s role=%s count=%s",
            current_user.id,
            current_user.role,
            len(records),
        )
        return records


@app.post("/reservations", response_model=dict)
async def create_reservation(
    payload: ReservationCreate,
    request: Request,
    current_user: UserModel = Depends(get_current_user),
):
    """
    预约功能：为当前用户对某本书创建预约记录（排队）。
    扫码/手动均可，只要前端能拿到对应的 book_id 或 ISBN -> book_id。
    """
    logger.info(
        "POST /reservations | create_reservation called | user_id=%s book_id=%s",
        current_user.id,
        payload.book_id,
    )
    with SessionLocal() as db:
        book = db.query(BookModel).filter(BookModel.id == payload.book_id).first()
        if not book:
            raise HTTPException(status_code=404, detail="图书不存在")

        # 如果图书当前可借，提示用户直接借阅，无需预约
        if book.status == "available" and book.stock > 0:
            raise HTTPException(status_code=400, detail="图书当前有库存，可直接借阅，无需预约")

        # 是否已经有待处理预约
        existed = (
            db.query(ReservationModel)
            .filter(
                ReservationModel.book_id == book.id,
                ReservationModel.user_id == current_user.id,
                ReservationModel.status.in_(["pending", "notified"]),
            )
            .first()
        )
        if existed:
            raise HTTPException(status_code=400, detail="你已对该图书有未完成的预约")

        reservation = ReservationModel(
            book_id=book.id,
            user_id=current_user.id,
            status="pending",
        )
        db.add(reservation)
        db.commit()
        db.refresh(reservation)
        log_operation(
            db,
            current_user,
            "create_reservation",
            "book",
            book.id,
            f"reservation_id={reservation.id}",
            request,
        )
        logger.info(
            "POST /reservations | success | user_id=%s book_id=%s reservation_id=%s",
            current_user.id,
            book.id,
            reservation.id,
        )
        return {"reservation_id": reservation.id}


@app.get("/reservations/my", response_model=List[dict])
async def list_my_reservations(current_user: UserModel = Depends(get_current_user)):
    """查看当前用户的预约排队情况。"""
    logger.info(
        "GET /reservations/my | called | user_id=%s",
        current_user.id,
    )
    with SessionLocal() as db:
        rows = (
            db.query(ReservationModel, BookModel)
            .join(BookModel, BookModel.id == ReservationModel.book_id)
            .filter(ReservationModel.user_id == current_user.id)
            .order_by(ReservationModel.created_at)
            .all()
        )

        # 计算在该书队列中的位置
        result = []
        for res, book in rows:
            ahead_count = (
                db.query(func.count(ReservationModel.id))
                .filter(
                    ReservationModel.book_id == res.book_id,
                    ReservationModel.status == "pending",
                    ReservationModel.created_at < res.created_at,
                )
                .scalar()
                or 0
            )
            result.append(
                {
                    "id": res.id,
                    "book_id": res.book_id,
                    "book_title": book.title,
                    "status": res.status,
                    "created_at": res.created_at,
                    "position": int(ahead_count) + 1,
                }
            )

        logger.info(
            "GET /reservations/my | success | user_id=%s count=%s",
            current_user.id,
            len(result),
        )
        return result


@app.post("/reservations/{reservation_id}/cancel", response_model=dict)
async def cancel_reservation(
    reservation_id: int,
    request: Request,
    current_user: UserModel = Depends(get_current_user),
):
    """取消自己的预约。"""
    logger.info(
        "POST /reservations/%s/cancel | called | user_id=%s",
        reservation_id,
        current_user.id,
    )
    with SessionLocal() as db:
        res = (
            db.query(ReservationModel)
            .filter(ReservationModel.id == reservation_id)
            .first()
        )
        if not res:
            raise HTTPException(status_code=404, detail="预约记录不存在")
        if res.user_id != current_user.id and current_user.role != "admin":
            raise HTTPException(status_code=403, detail="无权取消他人的预约")
        if res.status in ["cancelled", "completed"]:
            raise HTTPException(status_code=400, detail="该预约已结束")

        res.status = "cancelled"
        db.commit()
        log_operation(
            db,
            current_user,
            "cancel_reservation",
            "book",
            res.book_id,
            f"reservation_id={res.id}",
            request,
        )
        logger.info(
            "POST /reservations/%s/cancel | success | user_id=%s",
            reservation_id,
            current_user.id,
        )
        return {"message": "取消成功"}
#
# ==================== 基础统计 ====================
#


@app.get("/stats/overview", response_model=StatsOverview)
async def stats_overview(current_admin: UserModel = Depends(get_current_admin)):
    """基础统计概览，仅管理员可见。"""
    logger.info(
        "GET /stats/overview | stats_overview called | admin_id=%s username=%s",
        current_admin.id,
        current_admin.username,
    )
    with SessionLocal() as db:
        total_books = db.query(func.count(BookModel.id)).scalar() or 0
        available_books = (
            db.query(func.count(BookModel.id))
            .filter(BookModel.status == "available")
            .scalar()
            or 0
        )
        borrowed_books = (
            db.query(func.count(BookModel.id))
            .filter(BookModel.status == "borrowed")
            .scalar()
            or 0
        )
        overdue_records = (
            db.query(func.count(BorrowRecordModel.id))
            .filter(BorrowRecordModel.status == "overdue")
            .scalar()
            or 0
        )
        total_users = db.query(func.count(UserModel.id)).scalar() or 0
        total_borrow_records = (
            db.query(func.count(BorrowRecordModel.id)).scalar() or 0
        )
        active_borrow_records = (
            db.query(func.count(BorrowRecordModel.id))
            .filter(BorrowRecordModel.status.in_(["borrowed", "overdue"]))
            .scalar()
            or 0
        )

        result = StatsOverview(
            total_books=total_books,
            available_books=available_books,
            borrowed_books=borrowed_books,
            overdue_records=overdue_records,
            total_users=total_users,
            total_borrow_records=total_borrow_records,
            active_borrow_records=active_borrow_records,
        )
        logger.info(
            "GET /stats/overview | stats_overview success | admin_id=%s result=%s",
            current_admin.id,
            result.model_dump(),
        )
        return result


@app.get("/stats/borrow-daily", response_model=List[BorrowDailyStatsItem])
async def stats_borrow_daily(
    days: int = 7,
    current_admin: UserModel = Depends(get_current_admin),
):
    """最近 N 天的按天借阅/归还数量，仅管理员可见。"""
    if days <= 0:
        raise HTTPException(status_code=400, detail="days 必须为正整数")

    logger.info(
        "GET /stats/borrow-daily | stats_borrow_daily called | admin_id=%s days=%s",
        current_admin.id,
        days,
    )
    today = datetime.utcnow().date()
    start_date = today - timedelta(days=days - 1)
    start_dt = datetime.combine(start_date, datetime.min.time())

    with SessionLocal() as db:
        # 借阅按天统计
        borrow_rows = (
            db.query(
                func.date(BorrowRecordModel.borrow_date).label("d"),
                func.count(BorrowRecordModel.id),
            )
            .filter(BorrowRecordModel.borrow_date >= start_dt)
            .group_by("d")
            .all()
        )
        borrow_map = {row[0]: row[1] for row in borrow_rows}

        # 归还按天统计
        return_rows = (
            db.query(
                func.date(BorrowRecordModel.return_date).label("d"),
                func.count(BorrowRecordModel.id),
            )
            .filter(
                BorrowRecordModel.return_date.isnot(None),
                BorrowRecordModel.return_date >= start_dt,
            )
            .group_by("d")
            .all()
        )
        return_map = {row[0]: row[1] for row in return_rows}

        items: List[BorrowDailyStatsItem] = []
        cur = start_date
        while cur <= today:
            items.append(
                BorrowDailyStatsItem(
                    date=cur,
                    borrow_count=int(borrow_map.get(cur, 0) or 0),
                    return_count=int(return_map.get(cur, 0) or 0),
                )
            )
            cur += timedelta(days=1)

        logger.info(
            "GET /stats/borrow-daily | stats_borrow_daily success | admin_id=%s days=%s count=%s",
            current_admin.id,
            days,
            len(items),
        )
        return items


@app.get("/admin/members/stats/activity", response_model=List[MemberActivityItem])
async def member_activity_stats(
    current_admin: UserModel = Depends(get_current_admin),
):
    """会员活跃度分析：每个会员借阅总次数、近 30 天借阅次数、最近借阅时间。"""
    logger.info(
        "GET /admin/members/stats/activity | called | admin_id=%s",
        current_admin.id,
    )
    with SessionLocal() as db:
        # 总借阅次数和最近借阅时间
        sub_total = (
            db.query(
                BorrowRecordModel.user_id.label("uid"),
                func.count(BorrowRecordModel.id).label("total_cnt"),
                func.max(BorrowRecordModel.borrow_date).label("last_borrow_at"),
            )
            .group_by(BorrowRecordModel.user_id)
            .subquery()
        )
        # 最近 30 天借阅次数
        since = datetime.utcnow() - timedelta(days=30)
        sub_30d = (
            db.query(
                BorrowRecordModel.user_id.label("uid"),
                func.count(BorrowRecordModel.id).label("recent_cnt"),
            )
            .filter(BorrowRecordModel.borrow_date >= since)
            .group_by(BorrowRecordModel.user_id)
            .subquery()
        )

        rows = (
            db.query(
                UserModel.id,
                UserModel.username,
                UserModel.level,
                UserModel.status,
                func.coalesce(sub_total.c.total_cnt, 0),
                sub_total.c.last_borrow_at,
                func.coalesce(sub_30d.c.recent_cnt, 0),
            )
            .outerjoin(sub_total, sub_total.c.uid == UserModel.id)
            .outerjoin(sub_30d, sub_30d.c.uid == UserModel.id)
            .order_by(func.coalesce(sub_total.c.total_cnt, 0).desc(), UserModel.id)
            .all()
        )

        result: List[MemberActivityItem] = [
            MemberActivityItem(
                user_id=r[0],
                username=r[1],
                level=r[2] or "normal",
                status=r[3],
                total_borrow_count=int(r[4] or 0),
                last_borrow_at=r[5],
                recent_30d_borrow_count=int(r[6] or 0),
            )
            for r in rows
        ]
        logger.info(
            "GET /admin/members/stats/activity | success | admin_id=%s count=%s",
            current_admin.id,
            len(result),
        )
        return result


@app.get("/admin/members/stats/preferences", response_model=List[MemberPreferenceItem])
async def member_preference_stats(
    user_id: Optional[int] = None,
    current_admin: UserModel = Depends(get_current_admin),
):
    """
    会员借阅偏好分析：
    - 若指定 user_id，则返回该会员在各分类上的借阅数量分布；
    - 否则返回所有会员在各分类上的借阅数量分布。
    """
    logger.info(
        "GET /admin/members/stats/preferences | called | admin_id=%s user_id=%s",
        current_admin.id,
        user_id,
    )
    with SessionLocal() as db:
        query = (
            db.query(
                BorrowRecordModel.user_id,
                UserModel.username,
                CategoryModel.id.label("category_id"),
                CategoryModel.name.label("category_name"),
                func.count(BorrowRecordModel.id).label("borrow_count"),
            )
            .join(UserModel, UserModel.id == BorrowRecordModel.user_id)
            .join(BookModel, BookModel.id == BorrowRecordModel.book_id)
            .outerjoin(CategoryModel, CategoryModel.id == BookModel.category_id)
        )
        if user_id is not None:
            query = query.filter(BorrowRecordModel.user_id == user_id)

        rows = (
            query.group_by(
                BorrowRecordModel.user_id,
                UserModel.username,
                CategoryModel.id,
                CategoryModel.name,
            )
            .order_by(BorrowRecordModel.user_id, func.count(BorrowRecordModel.id).desc())
            .all()
        )

        result: List[MemberPreferenceItem] = [
            MemberPreferenceItem(
                user_id=r.user_id,
                username=r.username,
                category_id=r.category_id,
                category_name=r.category_name,
                borrow_count=int(r.borrow_count or 0),
            )
            for r in rows
        ]
        logger.info(
            "GET /admin/members/stats/preferences | success | admin_id=%s user_id=%s count=%s",
            current_admin.id,
            user_id,
            len(result),
        )
        return result

