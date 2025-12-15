"""
全局异常处理模块
类似 Spring Boot 的 @ControllerAdvice 和 @ExceptionHandler
"""
from fastapi import Request, status
from fastapi.exceptions import RequestValidationError
from fastapi import HTTPException
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
import logging
import traceback

logger = logging.getLogger("library_api")


class BaseAPIException(Exception):
    """基础 API 异常类"""
    def __init__(self, message: str, status_code: int = 500, error_code: str = None):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code or "INTERNAL_ERROR"
        super().__init__(self.message)


class BusinessException(BaseAPIException):
    """业务异常"""
    def __init__(self, message: str, error_code: str = "BUSINESS_ERROR", status_code: int = 400):
        super().__init__(message, status_code, error_code)


class NotFoundException(BaseAPIException):
    """资源不存在异常"""
    def __init__(self, message: str = "资源不存在", resource: str = None):
        if resource:
            message = f"{resource}不存在"
        super().__init__(message, status.HTTP_404_NOT_FOUND, "NOT_FOUND")


class UnauthorizedException(BaseAPIException):
    """未授权异常"""
    def __init__(self, message: str = "未授权访问"):
        super().__init__(message, status.HTTP_401_UNAUTHORIZED, "UNAUTHORIZED")


class ForbiddenException(BaseAPIException):
    """禁止访问异常"""
    def __init__(self, message: str = "禁止访问"):
        super().__init__(message, status.HTTP_403_FORBIDDEN, "FORBIDDEN")


class ValidationException(BaseAPIException):
    """参数验证异常"""
    def __init__(self, message: str = "参数验证失败"):
        super().__init__(message, status.HTTP_400_BAD_REQUEST, "VALIDATION_ERROR")


def create_error_response(
    status_code: int,
    message: str,
    error_code: str = None,
    details: dict = None,
    request: Request = None
) -> JSONResponse:
    """
    创建统一的错误响应
    
    Args:
        status_code: HTTP 状态码
        message: 错误消息
        error_code: 错误代码
        details: 详细信息
        request: 请求对象
    
    Returns:
        JSONResponse: 统一的错误响应格式
    """
    error_response = {
        "success": False,
        "error": {
            "code": error_code or "UNKNOWN_ERROR",
            "message": message,
            "status": status_code
        }
    }
    
    if details:
        error_response["error"]["details"] = details
    
    # 开发环境可以包含请求路径
    if request:
        error_response["error"]["path"] = str(request.url.path)
        error_response["error"]["method"] = request.method
    
    return JSONResponse(
        status_code=status_code,
        content=error_response
    )


async def base_api_exception_handler(request: Request, exc: BaseAPIException) -> JSONResponse:
    """处理自定义 API 异常"""
    logger.warning(
        f"API Exception | path={request.url.path} | code={exc.error_code} | message={exc.message}"
    )
    return create_error_response(
        status_code=exc.status_code,
        message=exc.message,
        error_code=exc.error_code,
        request=request
    )


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """处理 FastAPI HTTPException"""
    logger.warning(
        f"HTTP Exception | path={request.url.path} | status={exc.status_code} | detail={exc.detail}"
    )
    
    # 根据状态码确定错误代码
    error_code_map = {
        400: "BAD_REQUEST",
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
        409: "CONFLICT",
        422: "VALIDATION_ERROR",
        500: "INTERNAL_ERROR",
    }
    
    error_code = error_code_map.get(exc.status_code, "HTTP_ERROR")
    
    return create_error_response(
        status_code=exc.status_code,
        message=str(exc.detail),
        error_code=error_code,
        request=request
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """处理请求参数验证异常"""
    errors = exc.errors()
    error_messages = []
    
    for error in errors:
        field = ".".join(str(loc) for loc in error.get("loc", []))
        message = error.get("msg", "验证失败")
        error_messages.append(f"{field}: {message}")
    
    error_message = "; ".join(error_messages) if error_messages else "参数验证失败"
    
    logger.warning(
        f"Validation Error | path={request.url.path} | errors={error_messages}"
    )
    
    return create_error_response(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        message=error_message,
        error_code="VALIDATION_ERROR",
        details={"errors": errors},
        request=request
    )


async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    """处理数据库异常"""
    logger.error(
        f"Database Error | path={request.url.path} | error={str(exc)}",
        exc_info=True
    )
    
    # 生产环境不暴露详细错误信息
    message = "数据库操作失败，请稍后重试"
    
    # 开发环境可以显示详细错误
    import os
    if os.getenv("ENV") == "development":
        message = f"数据库错误: {str(exc)}"
    
    return create_error_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        message=message,
        error_code="DATABASE_ERROR",
        request=request
    )


async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
    """处理 ValueError"""
    logger.warning(
        f"Value Error | path={request.url.path} | error={str(exc)}"
    )
    
    return create_error_response(
        status_code=status.HTTP_400_BAD_REQUEST,
        message=str(exc),
        error_code="VALUE_ERROR",
        request=request
    )


async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """处理所有未捕获的异常"""
    logger.error(
        f"Unhandled Exception | path={request.url.path} | type={type(exc).__name__} | error={str(exc)}",
        exc_info=True
    )
    
    # 记录完整的堆栈跟踪
    traceback_str = traceback.format_exc()
    logger.error(f"Traceback: {traceback_str}")
    
    # 生产环境不暴露详细错误信息
    message = "服务器内部错误，请稍后重试"
    
    # 开发环境可以显示详细错误
    import os
    if os.getenv("ENV") == "development":
        message = f"未处理的异常: {str(exc)}"
    
    return create_error_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        message=message,
        error_code="INTERNAL_ERROR",
        request=request
    )

