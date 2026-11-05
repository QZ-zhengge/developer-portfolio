# 部署脚本 for Windows
# 用法: .\deploy.ps1

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "SoftCup 部署脚本" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

# 检查 Python
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    Write-Host "错误: 未找到 Python" -ForegroundColor Red
    exit 1
}

Write-Host "✓ Python 已安装" -ForegroundColor Green

# 创建虚拟环境
Write-Host ""
Write-Host "创建虚拟环境..." -ForegroundColor Yellow
python -m venv venv

# 激活虚拟环境
Write-Host ""
Write-Host "激活虚拟环境..." -ForegroundColor Yellow
.\venv\Scripts\Activate.ps1

# 安装依赖
Write-Host ""
Write-Host "安装依赖..." -ForegroundColor Yellow
python -m pip install --upgrade pip
pip install -r requirements.txt

# 检查 .env 文件
if (-not (Test-Path .env)) {
    Write-Host ""
    Write-Host "警告: 未找到 .env 文件" -ForegroundColor Yellow
    Write-Host "请复制 .env.example 为 .env 并填写配置" -ForegroundColor Yellow
    Copy-Item .env.example .env
}

# 创建上传目录
Write-Host ""
Write-Host "创建上传目录..." -ForegroundColor Yellow
New-Item -ItemType Directory -Force -Path uploads\resumes | Out-Null
New-Item -ItemType Directory -Force -Path uploads\papers | Out-Null
New-Item -ItemType Directory -Force -Path logs | Out-Null

# 初始化数据库
Write-Host ""
Write-Host "初始化数据库..." -ForegroundColor Yellow
$env:FLASK_APP = "run.py"
flask init-db

Write-Host ""
Write-Host "==========================================" -ForegroundColor Green
Write-Host "部署完成!" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Green
Write-Host ""
Write-Host "启动应用:" -ForegroundColor Cyan
Write-Host "  .\venv\Scripts\Activate.ps1" -ForegroundColor White
Write-Host "  python run.py" -ForegroundColor White
Write-Host ""
Write-Host "访问: http://localhost:5000" -ForegroundColor Cyan
