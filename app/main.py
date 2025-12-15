"""
FastAPI 应用入口
类似 Spring Boot 的 Application 主类
"""
import logging
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import SQLAlchemyError

from .config import settings
from .database import Base, engine
from .exceptions import (
    BaseAPIException,
    base_api_exception_handler,
    http_exception_handler,
    validation_exception_handler,
    sqlalchemy_exception_handler,
    value_error_handler,
    general_exception_handler,
)
from .controllers import (
    book_router,
    user_router,
    auth_router,
    category_router,
    tag_router,
    borrow_router,
    reservation_router,
    stats_router,
)

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("library_api")

# 创建 FastAPI 应用
app = FastAPI(
    title="图书管理系统 API",
    docs_url=None,  # 先关闭默认 /docs，下面自定义一个
)

# ==================== 中间件配置 ====================
# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== 静态文件 ====================
# 挂载静态文件目录
app.mount("/static", StaticFiles(directory=str(settings.BASE_DIR / "static")), name="static")

# ==================== 全局异常处理 ====================
# 注册异常处理器（类似 Spring Boot 的 @ControllerAdvice）
app.add_exception_handler(BaseAPIException, base_api_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(SQLAlchemyError, sqlalchemy_exception_handler)
app.add_exception_handler(ValueError, value_error_handler)
app.add_exception_handler(Exception, general_exception_handler)

# ==================== 路由注册 ====================
# 注册所有 Controller 路由（类似 Spring Boot 的 @RestController）
app.include_router(auth_router)
app.include_router(user_router)
app.include_router(book_router)
app.include_router(category_router)
app.include_router(tag_router)
app.include_router(borrow_router)
app.include_router(reservation_router)
app.include_router(stats_router)

# ==================== 数据库初始化 ====================
try:
    Base.metadata.create_all(bind=engine)
    logger.info("数据库表创建成功或已存在")
except Exception as e:
    logger.error(f"数据库表创建失败: {e}")
    logger.warning("服务将继续启动，但数据库操作可能会失败。请检查 MySQL 是否运行，数据库 book_db 是否存在。")

# ==================== 基础路由 ====================
@app.get("/health")
def health_check(request: Request):
    """健康检查"""
    return {"status": "ok", "message": "服务运行正常"}


@app.get("/")
def root(request: Request):
    """根路径，返回前端页面"""
    return FileResponse(settings.INDEX_FILE)


@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    """自定义 Swagger UI（使用 CDN）"""
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=app.title + " - Swagger UI",
        oauth2_redirect_url=app.swagger_ui_oauth2_redirect_url,
        swagger_js_url="https://unpkg.com/swagger-ui-dist@5.9.0/swagger-ui-bundle.js",
        swagger_css_url="https://unpkg.com/swagger-ui-dist@5.9.0/swagger-ui.css",
    )

