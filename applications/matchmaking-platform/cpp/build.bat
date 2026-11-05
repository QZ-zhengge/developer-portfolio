@echo off
setlocal enabledelayedexpansion

echo ===============================================
echo  Integrated Project C++ - Build Script
echo ===============================================

set "CMAKE_EXE=C:\Program Files\CMake\bin\cmake.exe"
set "BUILD_DIR=build"
set "SOURCE_DIR=%~dp0"
set "SOURCE_DIR=%SOURCE_DIR:~0,-1%"
set "MSVC_PATH=C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvarsall.bat"
set "VCPKG_PATH=%SOURCE_DIR%\vcpkg\scripts\buildsystems\vcpkg.cmake"

echo Initializing MSVC environment...
if exist "%MSVC_PATH%" (
    call "%MSVC_PATH%" x64
    if %errorlevel% neq 0 (
        echo Warning: MSVC environment initialization failed
    )
) else (
    echo Warning: MSVC vcvarsall.bat not found
)

if not exist "%BUILD_DIR%" (
    mkdir "%BUILD_DIR%"
)

cd /d "%BUILD_DIR%"

echo Detecting available generators...

REM Try Visual Studio 2026 (version 18) with vcpkg toolchain
echo Trying Visual Studio 18 2026 (v143) with vcpkg...
if exist "%VCPKG_PATH%" (
    "%CMAKE_EXE%" -G "Visual Studio 18 2026" -A x64 -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE="%VCPKG_PATH%" "%SOURCE_DIR%"
) else (
    "%CMAKE_EXE%" -G "Visual Studio 18 2026" -A x64 -DCMAKE_BUILD_TYPE=Release "%SOURCE_DIR%"
)

if %errorlevel% equ 0 (
    echo Building with MSBuild...
    "%CMAKE_EXE%" --build . --config Release --target main
    if %errorlevel% equ 0 (
        goto :success
    )
)

echo ===============================================
echo Build failed!
echo ===============================================
echo Possible causes:
echo   1. Missing dependencies - install via vcpkg:
echo      cd vcpkg
echo      .\vcpkg install crow:x64-windows libmariadb:x64-windows nlohmann-json:x64-windows openssl:x64-windows
echo   2. vcpkg toolchain not found at: %VCPKG_PATH%
echo   3. OpenSSL not installed or OPENSSL_ROOT_DIR not set
echo ===============================================
pause
exit /b 1

:success
echo ===============================================
echo Build successful!
echo ===============================================
cd /d "%SOURCE_DIR%"
echo.
echo Executable location:
echo   Release: %SOURCE_DIR%\%BUILD_DIR%\Release\main.exe
echo   Debug:   %SOURCE_DIR%\%BUILD_DIR%\Debug\main.exe
echo.
echo Run with:
echo   %BUILD_DIR%\Release\main.exe
pause