"""
数据库迁移脚本
用于初始化数据库和创建管理员账号
"""
import os
import sys

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models.user import User
from app.models.resume import ResumeAnalysis
from app.models.paper import PaperAnalysis
from werkzeug.security import generate_password_hash


def init_database():
    """初始化数据库"""
    app = create_app()
    with app.app_context():
        print("创建数据库表...")
        db.create_all()
        print("✓ 数据库表创建完成")


def create_admin_user():
    """创建管理员账号"""
    app = create_app()
    with app.app_context():
        # 检查是否已存在管理员
        admin = User.query.filter_by(is_admin=True).first()
        if admin:
            print(f"管理员账号已存在: {admin.username}")
            return
        
        print("\n创建管理员账号")
        print("-" * 40)
        
        username = input("管理员用户名: ").strip()
        email = input("管理员邮箱: ").strip()
        password = input("管理员密码: ").strip()
        
        if not all([username, email, password]):
            print("错误: 所有字段都是必填的")
            return
        
        # 检查用户名和邮箱是否已存在
        if User.query.filter_by(username=username).first():
            print(f"错误: 用户名 '{username}' 已存在")
            return
        
        if User.query.filter_by(email=email).first():
            print(f"错误: 邮箱 '{email}' 已存在")
            return
        
        # 创建管理员
        admin = User(
            username=username,
            email=email,
            password=password,
            is_admin=True,
            is_active=True
        )
        
        db.session.add(admin)
        db.session.commit()
        
        print(f"✓ 管理员账号 '{username}' 创建成功")


def reset_database():
    """重置数据库（危险操作）"""
    app = create_app()
    with app.app_context():
        confirm = input("确定要重置数据库吗？所有数据将被删除！(yes/no): ")
        if confirm.lower() != 'yes':
            print("操作已取消")
            return
        
        print("删除所有表...")
        db.drop_all()
        print("重新创建表...")
        db.create_all()
        print("✓ 数据库重置完成")


def show_stats():
    """显示数据库统计"""
    app = create_app()
    with app.app_context():
        print("\n数据库统计")
        print("-" * 40)
        print(f"用户总数: {User.query.count()}")
        print(f"简历分析总数: {ResumeAnalysis.query.count()}")
        print(f"论文检测总数: {PaperAnalysis.query.count()}")
        
        # 显示最近注册用户
        recent_users = User.query.order_by(User.created_at.desc()).limit(5).all()
        if recent_users:
            print("\n最近注册用户:")
            for user in recent_users:
                print(f"  - {user.username} ({user.email})")


def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("用法: python manage.py <命令>")
        print("\n可用命令:")
        print("  init     - 初始化数据库")
        print("  admin    - 创建管理员账号")
        print("  reset    - 重置数据库（危险）")
        print("  stats    - 显示数据库统计")
        return
    
    command = sys.argv[1]
    
    if command == 'init':
        init_database()
    elif command == 'admin':
        create_admin_user()
    elif command == 'reset':
        reset_database()
    elif command == 'stats':
        show_stats()
    else:
        print(f"未知命令: {command}")
        print("使用 'python manage.py' 查看可用命令")


if __name__ == '__main__':
    main()
