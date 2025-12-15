# 项目架构说明

本项目采用类似 Spring Boot 的三层架构设计，提高代码的可读性和可维护性。

## 目录结构

```
app/
├── main.py                 # 应用入口（类似 Spring Boot 的 Application）
├── config/                 # 配置模块
│   ├── __init__.py
│   └── settings.py        # 应用配置
├── utils/                  # 工具模块
│   ├── __init__.py
│   ├── auth.py            # 认证工具
│   ├── database.py        # 数据库工具
│   └── logger.py          # 日志工具
├── dto/                    # 数据传输对象（DTO）
│   ├── __init__.py
│   ├── book.py            # 图书 DTO
│   ├── user.py            # 用户 DTO
│   ├── category.py        # 分类 DTO
│   ├── tag.py             # 标签 DTO
│   ├── auth.py            # 认证 DTO
│   ├── borrow.py          # 借阅 DTO
│   ├── reservation.py     # 预约 DTO
│   └── stats.py           # 统计 DTO
├── repositories/           # 数据访问层（Repository）
│   ├── __init__.py
│   ├── base.py            # 基础 Repository
│   ├── book_repository.py
│   ├── user_repository.py
│   ├── category_repository.py
│   ├── tag_repository.py
│   ├── borrow_repository.py
│   └── reservation_repository.py
├── services/               # 业务逻辑层（Service）
│   ├── __init__.py
│   ├── book_service.py
│   ├── user_service.py
│   ├── auth_service.py
│   ├── category_service.py
│   ├── tag_service.py
│   ├── borrow_service.py
│   ├── reservation_service.py
│   └── stats_service.py
├── controllers/            # 控制器层（Controller）
│   ├── __init__.py
│   ├── book_controller.py
│   ├── user_controller.py
│   ├── auth_controller.py
│   ├── category_controller.py
│   ├── tag_controller.py
│   ├── borrow_controller.py
│   ├── reservation_controller.py
│   └── stats_controller.py
├── models.py              # 数据库模型（Entity）
├── database.py            # 数据库配置
└── exceptions.py          # 全局异常处理
```

## 架构层次

### 1. Controller 层（控制器层）
- **职责**：处理 HTTP 请求和响应
- **位置**：`app/controllers/`
- **类似**：Spring Boot 的 `@RestController`
- **示例**：`book_controller.py` 处理所有图书相关的 HTTP 请求

### 2. Service 层（业务逻辑层）
- **职责**：实现业务逻辑
- **位置**：`app/services/`
- **类似**：Spring Boot 的 `@Service`
- **示例**：`book_service.py` 包含图书的业务逻辑

### 3. Repository 层（数据访问层）
- **职责**：数据库操作
- **位置**：`app/repositories/`
- **类似**：Spring Boot 的 `@Repository` 或 JPA Repository
- **示例**：`book_repository.py` 包含图书的数据库操作

### 4. DTO 层（数据传输对象）
- **职责**：定义 API 的输入输出模型
- **位置**：`app/dto/`
- **类似**：Spring Boot 的 DTO 类
- **示例**：`book.py` 定义图书相关的请求/响应模型

### 5. Model 层（实体层）
- **职责**：数据库表映射
- **位置**：`app/models.py`
- **类似**：Spring Boot 的 `@Entity`
- **示例**：`Book` 模型对应数据库的 `books` 表

## 数据流向

```
HTTP 请求
    ↓
Controller 层（路由处理）
    ↓
Service 层（业务逻辑）
    ↓
Repository 层（数据访问）
    ↓
Database（数据库）
```

## 使用示例

### Controller 示例

```python
# app/controllers/book_controller.py
@router.get("", response_model=List[Book])
def list_books(db: Session = Depends(get_db)):
    service = BookService(db)
    return service.get_all()
```

### Service 示例

```python
# app/services/book_service.py
class BookService:
    def get_all(self) -> List[Book]:
        books = self.book_repo.get_all()
        return [Book.model_validate(book) for book in books]
```

### Repository 示例

```python
# app/repositories/book_repository.py
class BookRepository(BaseRepository[BookModel]):
    def search(self, keyword: str) -> List[BookModel]:
        return self.db.query(BookModel).filter(...).all()
```

## 优势

1. **职责分离**：每层只负责自己的职责
2. **易于测试**：可以单独测试每一层
3. **易于维护**：代码结构清晰，易于查找和修改
4. **易于扩展**：新增功能只需在对应层添加代码
5. **代码复用**：Service 和 Repository 可以在多个 Controller 中复用

## 对比 Spring Boot

| Spring Boot | FastAPI (本项目) |
|------------|------------------|
| `@RestController` | `APIRouter` (Controller) |
| `@Service` | `Service` 类 |
| `@Repository` | `Repository` 类 |
| `@Entity` | SQLAlchemy Model |
| `DTO` 类 | Pydantic Model |
| `@ControllerAdvice` | `app.add_exception_handler()` |

## 注意事项

1. **依赖注入**：使用 FastAPI 的 `Depends` 进行依赖注入
2. **数据库会话**：每个请求通过 `get_db()` 获取独立的数据库会话
3. **异常处理**：使用全局异常处理器统一处理异常
4. **DTO 转换**：使用 Pydantic 的 `model_validate()` 进行模型转换

