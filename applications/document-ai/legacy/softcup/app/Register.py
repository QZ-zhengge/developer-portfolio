# ========== 导入必要的模块和库 ==========

# SQLAlchemy 数据库 ORM 相关模块
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean  # 数据库引擎和字段类型
from sqlalchemy.ext.declarative import declarative_base  # 用于创建数据库模型基类
from sqlalchemy.orm import sessionmaker, Session  # 用于创建数据库会话

# Pydantic 数据验证模块，用于定义请求和响应的数据格式
from pydantic import BaseModel, EmailStr, validator  # BaseModel 用于定义数据模型，EmailStr 用于邮箱验证

# datetime 模块，用于处理时间戳
from datetime import datetime

# passlib 密码加密库，用于对用户密码进行哈希加密
from passlib.context import CryptContext

# re 正则表达式模块，用于验证用户名、手机号等格式
import re

# ========== 数据库配置部分 ==========

# 定义数据库连接 URL（格式：数据库类型+驱动://user:CHANGE_ME@主机地址:端口/数据库名）
# 这里使用 MySQL 数据库，如果你用的是其他数据库，需要修改连接字符串
DATABASE_URL = "mysql+pymysql://user:CHANGE_ME@localhost:3306/your_database"

# 创建数据库引擎，用于连接和管理数据库
# echo=True 会在控制台打印 SQL 语句，生产环境建议设置为 False
engine = create_engine(DATABASE_URL, echo=True)

# 创建会话工厂，用于生成数据库会话对象
# autocommit=False 表示不自动提交事务，需要手动 commit
# autoflush=False 表示不自动刷新，手动控制数据同步时机
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 创建数据库模型基类，所有数据表模型都继承自这个类
Base = declarative_base()

# ========== 密码加密配置 ==========

# 创建密码加密上下文，使用 bcrypt 算法进行密码哈希
# schemes=["bcrypt"] 指定使用 bcrypt 加密算法
# deprecated="auto" 表示自动处理过时的加密方案
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ========== 数据库模型定义（对应数据库中的 users 表）==========

class User(Base):
    """用户数据表模型类"""

    # 指定该模型对应的数据库表名
    __tablename__ = "users"

    # 用户 ID，主键，自增整数
    # primary_key=True 表示主键
    # index=True 表示创建索引，提高查询效率
    id = Column(Integer, primary_key=True, index=True)

    # 用户名，字符串类型，最大长度 50，唯一且不能为空
    # unique=True 表示值必须唯一，不能重复
    # nullable=False 表示不能为 NULL
    username = Column(String(50), unique=True, index=True, nullable=False)

    # 用户邮箱，字符串类型，最大长度 100，唯一且不能为空
    email = Column(String(100), unique=True, index=True, nullable=False)

    # 用户手机号，字符串类型，最大长度 20，唯一但允许为空
    phone = Column(String(20), unique=True, nullable=True)

    # 加密后的密码，字符串类型，最大长度 255，不能为空
    hashed_password = Column(String(255), nullable=False)

    # 账号是否激活，布尔类型，默认值为 True（激活状态）
    is_active = Column(Boolean, default=True)

    # 账号创建时间，日期时间类型，默认值为当前 UTC 时间
    created_at = Column(DateTime, default=datetime.utcnow)

    # 账号更新时间，日期时间类型，更新记录时自动更新为当前时间
    # onupdate=datetime.utcnow 表示记录被更新时自动更新时间
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# 创建所有定义的数据库表（如果表不存在则自动创建）
# bind=engine 指定使用上面创建的数据库引擎
Base.metadata.create_all(bind=engine)


# ========== Pydantic 数据验证模型（用于请求和响应的数据结构）==========

class UserRegister(BaseModel):
    """用户注册请求数据验证模型"""

    # 用户名，字符串类型
    username: str

    # 邮箱，使用 EmailStr 类型会自动验证邮箱格式是否正确
    email: EmailStr

    # 手机号，可选字段（可以为 None）
    phone: str | None = None

    # 登录密码
    password: str

    # 确认密码，用于验证两次输入的密码是否一致
    confirm_password: str

    # 使用 validator 装饰器自定义验证逻辑
    @validator('username')
    def username_valid(cls, v):
        """验证用户名格式：3-20位，只能包含字母、数字、下划线"""
        # 正则表达式：^ 开头，[a-zA-Z0-9_] 允许的字符，{3,20} 长度范围，$ 结尾
        if not re.match(r'^[a-zA-Z0-9_]{3,20}$', v):
            # 如果格式不正确，抛出 ValueError 异常
            raise ValueError('用户名必须是3-20位字母、数字或下划线')
        # 验证通过，返回原值
        return v

    @validator('phone')
    def phone_valid(cls, v):
        """验证手机号格式：如果有值，必须是11位中国大陆手机号"""
        # 如果手机号不为空
        if v:
            # 正则表达式验证手机号格式：1开头，第二位3-9，后面9位数字
            if not re.match(r'^1[3-9]\d{9}$', v):
                # 格式不正确，抛出异常
                raise ValueError('手机号格式不正确')
        # 验证通过，返回原值（可能为空）
        return v

    @validator('password')
    def password_valid(cls, v):
        """验证密码长度：至少6位"""
        # 检查密码长度是否小于6
        if len(v) < 6:
            # 长度不足，抛出异常
            raise ValueError('密码至少6位')
        # 验证通过，返回原值
        return v

    @validator('confirm_password')
    def passwords_match(cls, v, values):
        """验证两次输入的密码是否一致"""
        # values 字典中包含已经验证通过的其他字段值
        # 检查 password 字段是否存在，并且确认密码是否与密码一致
        if 'password' in values and v != values['password']:
            # 两次密码不一致，抛出异常
            raise ValueError('两次输入的密码不一致')
        # 验证通过，返回原值
        return v


class UserResponse(BaseModel):
    """用户信息响应数据模型（返回给前端的数据结构，不包含敏感信息）"""

    # 用户 ID
    id: int

    # 用户名
    username: str

    # 邮箱
    email: str

    # 手机号（可能为空）
    phone: str | None

    # 账号状态
    is_active: bool

    # 注册时间
    created_at: datetime

    # Config 类用于 Pydantic 模型配置
    class Config:
        # from_attributes=True 允许从 ORM 模型实例直接转换
        # （Pydantic v2 中用 from_attributes 替代了 v1 中的 orm_mode）
        from_attributes = True


# ========== 工具函数 ==========

def hash_password(password: str) -> str:
    """将明文密码进行哈希加密"""
    # 使用 pwd_context 对象的 hash 方法对密码进行加密
    # 返回加密后的密码字符串（包含盐值）
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证明文密码是否与加密密码匹配"""
    # 使用 pwd_context 对象的 verify 方法验证密码
    # 返回 True 表示密码正确，False 表示密码错误
    return pwd_context.verify(plain_password, hashed_password)


def get_user_by_username(db: Session, username: str):
    """根据用户名从数据库中查询用户"""
    # 使用 SQLAlchemy 查询，过滤用户名等于传入值的记录
    # .first() 返回第一条匹配的记录，如果没有则返回 None
    return db.query(User).filter(User.username == username).first()


def get_user_by_email(db: Session, email: str):
    """根据邮箱从数据库中查询用户"""
    # 查询邮箱等于传入值的用户记录
    return db.query(User).filter(User.email == email).first()


# ========== 注册核心逻辑函数 ==========

def register_user(db: Session, user_data: dict) -> dict:
    """
    用户注册核心逻辑函数
    可以被 FastAPI、Flask、Django 等任何后端框架调用

    参数:
        db: 数据库会话对象
        user_data: 用户注册数据字典，包含以下字段：
            - username: 用户名
            - email: 邮箱
            - phone: 手机号（可选）
            - password: 密码
            - confirm_password: 确认密码

    返回:
        dict: 包含注册结果的字典
            - success: 布尔值，表示是否成功
            - data: 成功时返回用户信息，失败时为 None
            - message: 提示信息
            - error: 错误信息（失败时）

    示例:
        result = register_user(db, {
            "username": "testuser",
            "email": "test@example.com",
            "phone": "13800138000",
            "password": "CHANGE_ME",
            "confirm_password": "CHANGE_ME"
        })
    """

    try:
        # 步骤1：验证数据格式
        # 使用 Pydantic 模型进行数据验证
        validated_data = UserRegister(**user_data)

        # 步骤2：检查用户名是否已被注册
        # 调用工具函数查询数据库
        existing_user = get_user_by_username(db, validated_data.username)
        if existing_user:
            # 如果用户名已存在，返回错误信息
            return {
                "success": False,
                "data": None,
                "message": "用户名已被注册",
                "error": "username_exists"
            }

        # 步骤3：检查邮箱是否已被注册
        existing_email = get_user_by_email(db, validated_data.email)
        if existing_email:
            # 如果邮箱已存在，返回错误信息
            return {
                "success": False,
                "data": None,
                "message": "邮箱已被注册",
                "error": "email_exists"
            }

        # 步骤4：创建新用户对象
        # 将验证后的数据传入 User 模型
        # 密码需要先进行哈希加密再存储
        new_user = User(
            username=validated_data.username,  # 用户名
            email=validated_data.email,  # 邮箱
            phone=validated_data.phone,  # 手机号（可能为 None）
            hashed_password=hash_password(validated_data.password)  # 加密后的密码
        )

        # 步骤5：将新用户添加到数据库会话
        db.add(new_user)

        # 步骤6：提交事务，将数据真正写入数据库
        db.commit()

        # 步骤7：刷新用户对象，获取数据库生成的字段（如自增 ID、创建时间等）
        db.refresh(new_user)

        # 步骤8：构建返回数据
        user_response = {
            "id": new_user.id,
            "username": new_user.username,
            "email": new_user.email,
            "phone": new_user.phone,
            "is_active": new_user.is_active,
            "created_at": new_user.created_at.isoformat() if new_user.created_at else None
        }

        # 返回成功结果
        return {
            "success": True,
            "data": user_response,
            "message": "注册成功",
            "error": None
        }

    except Exception as e:
        # 如果发生任何异常，回滚数据库事务
        db.rollback()

        # 获取错误信息
        error_message = str(e)

        # 判断是否是 Pydantic 验证错误
        if "validation error" in error_message.lower():
            error_message = "数据格式验证失败，请检查输入信息"

        # 返回失败结果
        return {
            "success": False,
            "data": None,
            "message": f"注册失败: {error_message}",
            "error": "validation_error"
        }


def check_username_available(db: Session, username: str) -> dict:
    """
    检查用户名是否可用

    参数:
        db: 数据库会话对象
        username: 要检查的用户名

    返回:
        dict: 包含检查结果的字典
            - available: 布尔值，True 表示可用，False 表示已被占用
            - message: 提示信息

    示例:
        result = check_username_available(db, "testuser")
        if result["available"]:
            print("用户名可用")
    """

    # 查询数据库中是否存在该用户名
    user = get_user_by_username(db, username)

    # 返回检查结果
    return {
        "available": user is None,  # 用户不存在即可用
        "message": "用户名可用" if user is None else "用户名已被注册"
    }


def get_db_session():
    """
    获取数据库会话对象
    用于外部调用时创建数据库会话

    返回:
        Session: 数据库会话对象

    示例:
        db = get_db_session()
        result = register_user(db, user_data)
        db.close()
    """

    # 创建并返回数据库会话
    return SessionLocal()


# ========== 使用示例（供参考，实际使用时删除） ==========

"""
# 在其他后端框架中调用注册逻辑的示例

# 示例1：在 FastAPI 中调用
from fastapi import FastAPI, HTTPException, Depends
app = FastAPI()

@app.post("/api/register")
async def register_api(user_data: dict, db: Session = Depends(get_db)):
    result = register_user(db, user_data)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    return result["data"]

# 示例2：在 Flask 中调用
from flask import Flask, request, jsonify
app = Flask(__name__)

@app.route('/api/register', methods=['POST'])
def register_flask():
    user_data = request.get_json()
    db = get_db_session()
    result = register_user(db, user_data)
    db.close()

    if not result["success"]:
        return jsonify({"error": result["message"]}), 400
    return jsonify(result["data"]), 201

# 示例3：直接调用
def test_register():
    # 创建数据库会话
    db = get_db_session()

    # 准备用户数据
    user_info = {
        "username": "newuser",
        "email": "newuser@example.com",
        "phone": "13800138000",
        "password": "CHANGE_ME",
        "confirm_password": "CHANGE_ME"
    }

    # 调用注册函数
    result = register_user(db, user_info)

    # 处理结果
    if result["success"]:
        print(f"注册成功！用户ID: {result['data']['id']}")
    else:
        print(f"注册失败: {result['message']}")

    # 关闭数据库会话
    db.close()

# 示例4：检查用户名是否可用
def test_check_username():
    db = get_db_session()
    result = check_username_available(db, "testuser")
    print(f"用户名是否可用: {result['available']}, {result['message']}")
    db.close()
"""