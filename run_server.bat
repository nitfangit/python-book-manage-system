@echo off
cd /d %~dp0
echo.
echo 使用本地 MySQL: root:root@localhost:3306, 資料庫: book_db
echo 如果還沒有資料庫, 請先在 MySQL 中執行:
echo   CREATE DATABASE book_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
echo.
echo 啟動 FastAPI 服務中...
echo.
python -m uvicorn app.main:app --reload
echo.
echo 服務已結束, 按任意鍵關閉窗口...
pause >nul


