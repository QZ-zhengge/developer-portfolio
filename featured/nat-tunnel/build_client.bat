@echo off
REM 客户端构建脚本 (Windows)

echo =========================================
echo   内网穿透客户端 - 构建脚本
echo =========================================

REM 清理
echo 清理旧构建...
if exist build rmdir /s /q build
mkdir build

REM 获取版本
set VERSION=1.0.0

REM 构建函数
setlocal enabledelayedexpansion

REM Windows amd64
echo.
echo 构建: client-windows-amd64.exe
set GOOS=windows
set GOARCH=amd64
set OUTPUT=build\client-windows-amd64.exe
go build -ldflags="-s -w -X main.Version=%VERSION%" -o "%OUTPUT%" .\cmd\client

echo.
echo =========================================
echo   构建完成!
echo =========================================
dir build /b
echo.
echo 使用示例:
echo   client-windows-amd64.exe -server 192.0.2.1:7000 -local 127.0.0.1:8080
pause