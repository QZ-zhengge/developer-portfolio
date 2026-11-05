"""数据库连接与初始化模块"""
import yaml
from sqlalchemy import create_engine, Column, Integer, String, DateTime, BigInteger, Text, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

Base = declarative_base()


class User(Base):
    """用户表"""
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False)
    password_hash = Column(String(128), nullable=False)
    role = Column(String(20), default='user')  # init_admin / admin / user
    is_active = Column(Integer, default=1)    # 1=激活, 0=禁用
    created_at = Column(DateTime, default=datetime.now)
    last_login = Column(DateTime, nullable=True)


class FileRecord(Base):
    """文件记录表"""
    __tablename__ = 'file_records'

    id = Column(Integer, primary_key=True, autoincrement=True)
    file_path = Column(String(512), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_size = Column(BigInteger, default=0)
    is_folder = Column(Integer, default=0)
    upload_user_id = Column(Integer, nullable=True)
    uploaded_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class OperationLog(Base):
    """操作日志表"""
    __tablename__ = 'operation_logs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=True)
    operation = Column(String(20), nullable=False)
    file_path = Column(String(512))
    file_name = Column(String(255))
    ip_address = Column(String(45))
    created_at = Column(DateTime, default=datetime.now)
    status = Column(String(20), default='success')


def load_config():
    """加载配置文件"""
    with open('config.yaml', 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def get_engine():
    """获取数据库引擎"""
    config = load_config()
    db = config['database']
    url = f"mysql+pymysql://{db['username']}:{db['password']}@{db['host']}:{db['port']}/{db['name']}?charset=utf8mb4"
    return create_engine(url, pool_pre_ping=True, echo=False)


def get_session():
    """获取数据库会话"""
    engine = get_engine()
    Session = sessionmaker(bind=engine)
    return Session()


def init_db():
    """初始化数据库表"""
    engine = get_engine()
    Base.metadata.create_all(engine)


def create_database_if_not_exists():
    """创建数据库（如果不存在）"""
    config = load_config()
    db = config['database']
    url = f"mysql+pymysql://{db['username']}:{db['password']}@{db['host']}:{db['port']}/?charset=utf8mb4"
    engine = create_engine(url, echo=False)
    with engine.connect() as conn:
        conn.execute(text(f"CREATE DATABASE IF NOT EXISTS {db['name']} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"))
        conn.commit()