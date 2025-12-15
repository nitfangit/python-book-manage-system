# 全局异常处理使用指南

本项目已实现类似 Spring Boot 的全局异常处理机制。

## 功能特性

1. **统一的错误响应格式**
2. **自动异常捕获和处理**
3. **详细的错误日志记录**
4. **开发/生产环境区分**

## 错误响应格式

所有异常都会返回统一的 JSON 格式：

```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE",
    "message": "错误消息",
    "status": 400,
    "path": "/api/users",
    "method": "POST"
  }
}
```

## 自定义异常类

### 1. BusinessException - 业务异常

```python
from app.exceptions import BusinessException

# 抛出业务异常
if some_condition:
    raise BusinessException("业务逻辑错误", error_code="CUSTOM_ERROR")
```

### 2. NotFoundException - 资源不存在

```python
from app.exceptions import NotFoundException

# 抛出资源不存在异常
user = db.query(User).filter(User.id == user_id).first()
if not user:
    raise NotFoundException("用户不存在")
    # 或
    raise NotFoundException(resource="用户")
```

### 3. UnauthorizedException - 未授权

```python
from app.exceptions import UnauthorizedException

if not is_authenticated:
    raise UnauthorizedException("请先登录")
```

### 4. ForbiddenException - 禁止访问

```python
from app.exceptions import ForbiddenException

if not has_permission:
    raise ForbiddenException("您没有权限执行此操作")
```

### 5. ValidationException - 参数验证失败

```python
from app.exceptions import ValidationException

if not valid_data:
    raise ValidationException("参数验证失败")
```

## 使用示例

### 示例1：在路由中使用自定义异常

```python
from app.exceptions import NotFoundException, BusinessException

@app.get("/users/{user_id}")
async def get_user(user_id: int):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise NotFoundException("用户不存在")
    
    if user.status != "active":
        raise BusinessException("用户账号已被禁用", error_code="USER_DISABLED")
    
    return user
```

### 示例2：替换现有的 HTTPException

**之前：**
```python
if not user:
    raise HTTPException(status_code=404, detail="用户不存在")
```

**现在：**
```python
from app.exceptions import NotFoundException

if not user:
    raise NotFoundException("用户不存在")
```

### 示例3：参数验证异常（自动处理）

FastAPI 会自动捕获 Pydantic 验证错误：

```python
class UserCreate(BaseModel):
    username: str
    email: str

@app.post("/users")
async def create_user(user: UserCreate):
    # 如果请求体不符合 UserCreate 模型，会自动返回验证错误
    return {"message": "用户创建成功"}
```

## 已注册的异常处理器

1. **BaseAPIException** - 所有自定义 API 异常
2. **HTTPException** - FastAPI HTTP 异常
3. **RequestValidationError** - 请求参数验证错误
4. **SQLAlchemyError** - 数据库操作异常
5. **ValueError** - 值错误
6. **Exception** - 所有未捕获的异常（兜底处理）

## 环境区分

- **开发环境**：显示详细错误信息
- **生产环境**：隐藏敏感信息，只返回通用错误消息

设置环境变量：
```bash
# Windows
set ENV=development

# Linux/Mac
export ENV=development
```

## 日志记录

所有异常都会自动记录日志：
- 警告级别：业务异常、参数验证错误
- 错误级别：数据库错误、未捕获异常

## 最佳实践

1. **优先使用自定义异常**：提供更清晰的错误代码和消息
2. **合理使用异常类型**：根据错误类型选择合适的异常类
3. **提供有意义的错误消息**：帮助前端和用户理解问题
4. **使用错误代码**：方便前端根据错误代码进行不同处理

## 对比 Spring Boot

| Spring Boot | FastAPI |
|------------|---------|
| `@ControllerAdvice` | `app.add_exception_handler()` |
| `@ExceptionHandler` | 异常处理器函数 |
| `ResponseEntity` | `JSONResponse` |
| `@ResponseStatus` | `status_code` 参数 |

