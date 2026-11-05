"""
SoftCup 应用入口
"""
import os
from app import create_app, db
from app.models import User, ResumeAnalysis, PaperAnalysis

# 创建应用实例
app = create_app(os.getenv('FLASK_ENV', 'development'))


@app.shell_context_processor
def make_shell_context():
    """为 flask shell 提供上下文"""
    return {
        'db': db,
        'User': User,
        'ResumeAnalysis': ResumeAnalysis,
        'PaperAnalysis': PaperAnalysis
    }


@app.cli.command()
def init_db():
    """初始化数据库"""
    db.create_all()
    print('数据库初始化完成！')


@app.cli.command()
def create_admin():
    """创建管理员账号"""
    import getpass
    
    username = input('管理员用户名: ')
    email = input('管理员邮箱: ')
    password = getpass.getpass('管理员密码: ')
    
    user = User(username=username, email=email, password=password)
    user.is_admin = True
    
    db.session.add(user)
    db.session.commit()
    
    print(f'管理员账号 {username} 创建成功！')


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
