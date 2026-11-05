@echo off
REM 服务器端构建脚本 (Windows)

echo =========================================
echo   内网穿透服务器 - 构建脚本
echo =========================================

REM 清理
echo 清理旧构建...
if exist build rmdir /s /q build
mkdir build

set VERSION=1.0.0

REM Windows 版本
echo.
echo 构建: server-windows-amd64.exe
go build -ldflags="-s -w -X main.Version=%VERSION%" -o "build\server-windows-amd64.exe" .\cmd\server

REM Linux 版本 (需要交叉编译工具)
echo.
echo 可选: 使用以下命令在 Linux 上交叉编译:
echo   GOOS=linux GOARCH=amd64 go build -o server-linux-amd64 .\cmd\server

echo.
echo =========================================
echo   构建完成!
echo =========================================
dir build /b
echo.
echo 使用示例:
echo   server-windows-amd64.exe -port 7000 -proxy-port 7001 -auth mysecret
pause