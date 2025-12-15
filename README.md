# 图书管理系统

一个基于 Python FastAPI + Vue 3 + Element Plus 的现代化图书管理系统，采用三层架构设计，提供完整的图书管理、借阅、预约、用户管理等功能。

## 📋 目录

- [功能特性](#功能特性)
- [技术栈](#技术栈)
- [项目结构](#项目结构)
- [环境要求](#环境要求)
- [快速开始](#快速开始)
- [配置说明](#配置说明)
- [API 文档](#api-文档)
- [架构说明](#架构说明)
- [开发指南](#开发指南)
- [常见问题](#常见问题)

## ✨ 功能特性

### 核心功能

- **图书管理**
  - 图书的增删改查
  - 图书搜索（支持书名、作者、ISBN）
  - 图书分类管理
  - 图书标签管理
  - 库存管理

- **借阅管理**
  - 图书借阅
  - 图书归还
  - 续借功能（最多 3 次）
  - 借阅记录查询
  - 逾期管理

- **预约管理**
  - 图书预约
  - 预约通知
  - 预约记录查询

- **用户管理**
  - 用户注册/登录
  - 用户信息管理
  - 会员等级管理（normal/vip/svip）
  - 会员证号生成
  - 权限管理（普通用户/管理员）

- **统计功能**
  - 图书统计概览
  - 每日借阅/归还统计
  - 用户活跃度统计

### 业务规则

- **借阅限制**
  - 普通用户（normal）：最多同时借阅 5 本
  - VIP 用户：最多同时借阅 10 本
  - SVIP 用户：最多同时借阅 20 本
  - 同一本书不能重复借阅（需先归还）
  - 库存为 0 时不可借阅

- **续借规则**
  - 每本图书最多续借 3 次
  - 仅借阅中的记录可以续借

- **库存管理**
  - 借阅时库存减 1
  - 归还时库存加 1
  - 库存为 0 时，图书状态自动变为"已借出"
  - 库存大于 0 时，图书状态为"可借"

## 🛠 技术栈

### 后端

- **Python 3.11+**
- **FastAPI** - 现代、快速的 Web 框架
- **SQLAlchemy** - ORM 框架
- **PyMySQL** - MySQL 数据库驱动
- **Pydantic** - 数据验证
- **python-jose** - JWT 认证
- **passlib** - 密码加密

### 前端

- **Vue 3** - 渐进式 JavaScript 框架
- **Element Plus** - Vue 3 UI 组件库

### 数据库

- **MySQL 5.7+** / **MariaDB**

## 📁 项目结构

```
python-project/
├── app/                          # 应用主目录
│   ├── main.py                  # 应用入口（类似 Spring Boot 的 Application）
│   ├── models.py                # 数据库模型（Entity）
│   ├── database.py              # 数据库配置
│   ├── exceptions.py            # 全局异常处理
│   ├── config/                  # 配置模块
│   │   ├── __init__.py
│   │   └── settings.py         # 应用配置
│   ├── utils/                   # 工具模块
│   │   ├── __init__.py
│   │   ├── auth.py             # 认证工具
│   │   ├── database.py         # 数据库工具
│   │   └── logger.py           # 日志工具
│   ├── dto/                     # 数据传输对象
│   │   ├── __init__.py
│   │   ├── book.py
│   │   ├── user.py
│   │   ├── category.py
│   │   ├── tag.py
│   │   ├── auth.py
│   │   ├── borrow.py
│   │   ├── reservation.py
│   │   └── stats.py
│   ├── repositories/            # 数据访问层（Repository）
│   │   ├── __init__.py
│   │   ├── base.py             # 基础 Repository
│   │   ├── book_repository.py
│   │   ├── user_repository.py
│   │   ├── category_repository.py
│   │   ├── tag_repository.py
│   │   ├── borrow_repository.py
│   │   └── reservation_repository.py
│   ├── services/                # 业务逻辑层（Service）
│   │   ├── __init__.py
│   │   ├── book_service.py
│   │   ├── user_service.py
│   │   ├── auth_service.py
│   │   ├── category_service.py
│   │   ├── tag_service.py
│   │   ├── borrow_service.py
│   │   ├── reservation_service.py
│   │   └── stats_service.py
│   └── controllers/             # 控制器层（Controller）
│       ├── __init__.py
│       ├── book_controller.py
│       ├── user_controller.py
│       ├── auth_controller.py
│       ├── category_controller.py
│       ├── tag_controller.py
│       ├── borrow_controller.py
│       ├── reservation_controller.py
│       └── stats_controller.py
├── static/                      # 静态文件
│   └── index.html              # 前端页面
├── migrate_database.py         # 数据库迁移脚本
├── requirements.txt            # Python 依赖
├── run_server.bat              # Windows 启动脚本
├── README.md                   # 项目说明文档
├── ARCHITECTURE.md             # 架构说明文档
├── EXCEPTION_HANDLING.md       # 异常处理说明
└── REFACTORING_SUMMARY.md      # 重构总结文档
```

## 📋 环境要求

- **Python**: 3.11 或更高版本
- **MySQL**: 5.7 或更高版本（或 MariaDB 10.3+）
- **操作系统**: Windows / Linux / macOS

## 🚀 快速开始

### 1. 克隆项目

```bash
git clone <repository-url>
cd python-project
```

### 2. 创建虚拟环境（推荐）

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/macOS
python3 -m venv venv
source venv/bin/activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 配置数据库

创建 MySQL 数据库：

```sql
CREATE DATABASE book_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 5. 配置数据库连接

编辑 `app/config/settings.py` 或设置环境变量：

```bash
# Windows
set DATABASE_URL=mysql+pymysql://user:password@host:port/database?charset=utf8mb4

# Linux/macOS
export DATABASE_URL="mysql+pymysql://user:password@host:port/database?charset=utf8mb4"
```

默认配置（开发环境）：
- 数据库：`book_db`
- 用户名：`root`
- 密码：`root`
- 主机：`localhost`
- 端口：`3306`

### 6. 运行数据库迁移（可选）

如果数据库表结构需要更新，运行迁移脚本：

```bash
python migrate_database.py
```

### 7. 启动服务

**Windows:**

```bash
run_server.bat
```

**Linux/macOS:**

```bash
python -m uvicorn app.main:app --reload
```

**或指定主机和端口：**

```bash
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 8. 访问应用

- **前端界面**: http://localhost:8000/
- **API 文档**: http://localhost:8000/docs
- **健康检查**: http://localhost:8000/health

## ⚙️ 配置说明

### 数据库配置

在 `app/config/settings.py` 中配置数据库连接，或使用环境变量：

```python
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "mysql+pymysql://root:root@localhost:3306/book_db?charset=utf8mb4",
)
```

### 应用配置

在 `app/config/settings.py` 中配置应用设置：

```python
# 安全配置
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-me")  # 生产环境请使用环境变量
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 8  # 8小时

# 应用配置
BASE_DIR = Path(__file__).resolve().parent.parent.parent
INDEX_FILE = BASE_DIR / "static" / "index.html"

# 环境配置
ENV = os.getenv("ENV", "development")
DEBUG = os.getenv("DEBUG", "True").lower() == "true"
```

### 环境变量

可以通过环境变量覆盖配置：

```bash
# 数据库连接
export DATABASE_URL="mysql+pymysql://user:password@host:port/database?charset=utf8mb4"

# JWT 密钥（生产环境必须设置）
export SECRET_KEY="your-secret-key-here"

# 环境类型
export ENV="production"
export DEBUG="False"
```

## 📚 API 文档

### 认证相关

- `POST /auth/login` - 用户登录

### 用户相关

- `POST /users` - 创建用户（注册）
- `GET /users/me` - 获取当前用户信息
- `GET /users/admin/users` - 获取所有用户（管理员）
- `PUT /users/admin/users/{user_id}` - 更新用户（管理员）
- `POST /users/admin/users/{user_id}/card` - 生成会员证号（管理员）

### 图书相关

- `GET /books` - 获取图书列表
- `GET /books/search` - 搜索图书
- `GET /books/{book_id}` - 获取图书详情
- `POST /books` - 创建图书（管理员）
- `PUT /books/{book_id}` - 更新图书（管理员）
- `DELETE /books/{book_id}` - 删除图书（管理员）

### 分类相关

- `GET /categories` - 获取所有分类
- `POST /categories` - 创建分类（管理员）
- `PUT /categories/{category_id}` - 更新分类（管理员）
- `DELETE /categories/{category_id}` - 删除分类（管理员）

### 标签相关

- `GET /tags` - 获取所有标签
- `POST /tags` - 创建标签（管理员）
- `DELETE /tags/{tag_id}` - 删除标签（管理员）

### 借阅相关

- `POST /borrow` - 创建借阅记录
- `GET /borrow/my` - 获取我的借阅记录
- `GET /borrow/records` - 获取借阅记录（兼容接口）
- `POST /borrow/{record_id}/return` - 归还图书
- `POST /borrow/{record_id}/renew` - 续借图书

### 预约相关

- `POST /reservations` - 创建预约

### 统计相关

- `GET /stats/overview` - 获取统计概览（管理员）
- `GET /stats/borrow-daily` - 获取每日借阅统计（管理员）

详细的 API 文档请访问：http://localhost:8000/docs

## 🏗 架构说明

本项目采用类似 Spring Boot 的三层架构设计：

### 架构层次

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

### 各层职责

1. **Controller 层** (`app/controllers/`)
   - 处理 HTTP 请求和响应
   - 参数验证
   - 调用 Service 层

2. **Service 层** (`app/services/`)
   - 业务逻辑处理
   - 数据转换
   - 调用 Repository 层

3. **Repository 层** (`app/repositories/`)
   - 数据库操作
   - SQL 查询
   - 数据持久化

4. **DTO 层** (`app/dto/`)
   - 定义 API 输入输出模型
   - 数据验证

5. **Model 层** (`app/models.py`)
   - 数据库表映射
   - ORM 模型定义

详细的架构说明请参考：[ARCHITECTURE.md](ARCHITECTURE.md)

## 💻 开发指南

### 添加新功能

1. **添加 DTO**
   - 在 `app/dto/` 中定义请求/响应模型

2. **添加 Repository**
   - 在 `app/repositories/` 中添加数据访问方法

3. **添加 Service**
   - 在 `app/services/` 中添加业务逻辑

4. **添加 Controller**
   - 在 `app/controllers/` 中添加路由处理

5. **注册路由**
   - 在 `app/main.py` 中注册新的 router

### 代码规范

- 使用类型提示（Type Hints）
- 遵循 PEP 8 代码风格
- 添加适当的注释和文档字符串
- 使用有意义的变量和函数名

### 异常处理

项目使用统一的异常处理机制，所有异常都会返回统一的错误格式：

```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE",
    "message": "错误消息",
    "status": 400
  }
}
```

详细的异常处理说明请参考：[EXCEPTION_HANDLING.md](EXCEPTION_HANDLING.md)

## ❓ 常见问题

### 1. 数据库连接失败

**问题**: `pymysql.err.OperationalError: (2003, "Can't connect to MySQL server")`

**解决**:
- 检查 MySQL 服务是否启动
- 检查数据库连接配置是否正确
- 检查防火墙设置

### 2. 数据库表不存在

**问题**: `Unknown column 'xxx' in 'field list'`

**解决**:
- 运行数据库迁移脚本：`python migrate_database.py`
- 或手动创建数据库表

### 3. 端口被占用

**问题**: `Address already in use`

**解决**:
- 更改端口：`--port 8001`
- 或停止占用端口的进程

### 4. 前端页面无法访问

**问题**: 访问 http://localhost:8000/ 显示 404

**解决**:
- 检查 `static/index.html` 文件是否存在
- 检查 `app/config/settings.py` 中的路径配置

### 5. JWT Token 过期

**问题**: `401 Unauthorized`

**解决**:
- 重新登录获取新的 Token
- 检查 Token 是否在有效期内

## 🔧 快速参考

### 常用命令

```bash
# 安装依赖
pip install -r requirements.txt

# 启动开发服务器（自动重载）
python -m uvicorn app.main:app --reload

# 启动生产服务器
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000

# 运行数据库迁移
python migrate_database.py

# 检查代码风格（需要安装 flake8）
flake8 app/

# 运行测试（需要配置测试环境）
pytest
```

### 默认账号

- **第一个注册的用户**：自动成为管理员（admin）
- **后续注册的用户**：默认为普通用户（user）

### 会员等级说明

- **normal（普通）**：最多同时借阅 5 本
- **vip**：最多同时借阅 10 本
- **svip**：最多同时借阅 20 本

### API 认证

大部分 API 需要 JWT Token 认证，在请求头中添加：

```
Authorization: Bearer <your-token>
```

获取 Token：通过 `POST /auth/login` 接口登录后返回。

## 📝 更新日志

### v1.0.0 (2024)

- ✅ 完成三层架构重构
- ✅ 实现图书管理功能
- ✅ 实现借阅/归还功能
- ✅ 实现用户认证和授权
- ✅ 实现统计功能
- ✅ 统一异常处理
- ✅ 完善错误提示

## 📄 许可证

本项目采用 MIT 许可证。

## 👥 贡献

欢迎提交 Issue 和 Pull Request！

## 📮 联系方式

如有问题或建议，请通过 Issue 反馈。

---

**Happy Coding! 🎉**

