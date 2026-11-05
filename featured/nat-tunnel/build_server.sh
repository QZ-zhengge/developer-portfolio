#!/bin/bash
# 服务器端构建脚本 (Linux/macOS)

set -e

echo "========================================="
echo "  内网穿透服务器 - 构建脚本"
echo "========================================="

# 清理
echo "清理旧构建..."
rm -rf build/
mkdir -p build/

# 获取版本
VERSION=$(git describe --tags 2>/dev/null || echo "1.0.0")

# 构建函数
build() {
    GOOS=$1
    GOARCH=$2
    OUTPUT=$3
    
    echo ""
    echo "构建: $OUTPUT"
    echo "  GOOS: $GOOS"
    echo "  GOARCH: $GOARCH"
    
    if [ "$GOOS" = "windows" ]; then
        OUTPUT="${OUTPUT}.exe"
    fi
    
    GO111MODULE=on go build -ldflags="-s -w -X main.Version=$VERSION" -o "build/$OUTPUT" ./cmd/server
}

# Linux 版本
build linux amd64 "server-linux-amd64"
build linux arm64 "server-linux-arm64"
build linux 386 "server-linux-386"

# Windows 版本
build windows amd64 "server-windows-amd64"

# macOS 版本
build darwin amd64 "server-darwin-amd64"
build darwin arm64 "server-darwin-arm64"

echo ""
echo "========================================="
echo "  构建完成!"
echo "========================================="
ls -lh build/
echo ""
echo "使用示例:"
echo "  Linux:   ./build/server-linux-amd64 -port 7000 -proxy-port 7001"
echo "  Windows: build\server-windows-amd64.exe -port 7000 -proxy-port 7001"