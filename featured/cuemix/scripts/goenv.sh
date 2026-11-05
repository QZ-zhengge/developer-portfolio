#!/usr/bin/env bash
# CueMix 便携 Go 构建环境（单 exe：CGO_ENABLED=0，全程离线零 cgo 依赖）
export GOROOT="C:/Users/developer/.workbuddy/binaries/go/go"
export GOPATH="C:/Users/developer/.workbuddy/binaries/go/gopath"
export GOCACHE="C:/Users/developer/.workbuddy/binaries/go/gocache"
export GOPROXY="https://goproxy.cn,direct"
export CGO_ENABLED=0
export GOTOOLCHAIN=local
# 注意：PATH 里必须用 /c/... 的 POSIX 形式，写 C:/... 会被冒号截断
export PATH="/c/Users/GJQ/.workbuddy/binaries/go/go/bin:$PATH"
