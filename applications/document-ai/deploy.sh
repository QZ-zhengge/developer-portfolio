#!/bin/bash
# 部署脚本 for Linux/macOS
# 用法: ./deploy.sh

echo "=========================================="
echo "SoftCup 部署脚本"
echo "=========================================="

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到 Python3"
    exit 1
fi

echo "✓ Python3 已安装"

# 创建虚拟环境
echo ""
echo "创建虚拟环境..."
python3 -m venv venv
source venv/bin/activate

# 安装依赖
echo ""
echo "安装依赖..."
pip install --upgrade pip
pip install -r requirements.txt

# 检查 .env 文件
if [ ! -f .env ]; then
    echo ""
    echo "警告: 未找到 .env 文件"
    echo "请复制 .env.example 为 .env 并填写配置"
    cp .env.example .env
fi

# 创建上传目录
echo ""
echo "创建上传目录..."
mkdir -p uploads/resumes
mkdir -p uploads/papers
mkdir -p logs

# 初始化数据库
echo ""
echo "初始化数据库..."
export FLASK_APP=run.py
flask init-db

echo ""
echo "=========================================="
echo "部署完成!"
echo "=========================================="
echo ""
echo "启动应用:"
echo "  source venv/bin/activate"
echo "  python run.py"
echo ""
echo "访问: http://localhost:5000"
