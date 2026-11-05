"""认证路由模块"""
from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from datetime import datetime, timedelta
import yaml
import bcrypt

from database import get_session, User
from schemas import UserLogin, UserCreate, UserResponse, TokenResponse

router = APIRouter(prefix="/api/auth", tags=["认证"])
security = HTTPBearer()


def load_config():
    """加载配置文件"""
    with open('config.yaml', 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))


def get_password_hash(password: str) -> str:
    """哈希密码"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def create_access_token(data: dict) -> str:
    """创建JWT Token"""
    config = load_config()
    expire = datetime.utcnow() + timedelta(hours=config['app']['jwt_expire_hours'])
    to_encode = data.copy()
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, config['app']['jwt_secret'], algorithm="HS256")


def decode_token(token: str) -> dict:
    """解码Token"""
    config = load_config()
    try:
        payload = jwt.decode(token, config['app']['jwt_secret'], algorithms=["HS256"])
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Token无效或已过期")


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """获取当前用户"""
    token = credentials.credentials
    payload = decode_token(token)
    username = payload.get("sub")
    if username is None:
        raise HTTPException(status_code=401, detail="无效的Token")

    session = get_session()
    user = session.query(User).filter(User.username == username).first()
    session.close()

    if user is None:
        raise HTTPException(status_code=401, detail="用户不存在")

    return user


async def require_admin(current_user: User = Depends(get_current_user)):
    """要求管理员权限"""
    if current_user.role not in ('admin', 'init_admin') or current_user.is_active != 1:
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return current_user


@router.post("/login", response_model=TokenResponse)
async def login(user_login: UserLogin):
    """用户登录"""
    session = get_session()
    user = session.query(User).filter(User.username == user_login.username).first()

    if not user:
        session.close()
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    # 检查是否被禁用（init_admin 在首次登录时不禁用）
    if user.is_active != 1 and user.role != 'init_admin':
        session.close()
        raise HTTPException(status_code=403, detail="账户已被禁用")

    if not verify_password(user_login.password, user.password_hash):
        session.close()
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    # 更新最后登录时间
    user.last_login = datetime.now()
    session.commit()

    # 生成Token
    access_token = create_access_token(data={"sub": user.username})
    session.close()

    return TokenResponse(access_token=access_token)


@router.post("/register", response_model=UserResponse)
async def register(user_create: UserCreate, current_user: User = Depends(require_admin)):
    """注册新用户（需要管理员权限）"""
    session = get_session()

    # 检查是否已存在
    existing = session.query(User).filter(User.username == user_create.username).first()
    if existing:
        session.close()
        raise HTTPException(status_code=400, detail="用户名已存在")

    # 当前用户是 init_admin，只能创建一个 admin 后失效
    if current_user.role == 'init_admin':
        new_role = 'admin'
    else:
        # admin 可以创建 admin 或 user
        new_role = 'admin'

    # 创建用户
    new_user = User(
        username=user_create.username,
        password_hash=get_password_hash(user_create.password),
        role=new_role
    )
    session.add(new_user)
    session.commit()
    session.refresh(new_user)

    # 提前提取数据，避免 session 关闭后无法访问
    user_data = {
        "id": new_user.id,
        "username": new_user.username,
        "role": new_user.role,
        "is_active": new_user.is_active,
        "created_at": new_user.created_at,
        "last_login": new_user.last_login
    }

    # init_admin 创建第一个 admin 后禁用自己
    if current_user.role == 'init_admin':
        current_user.is_active = 0
        session.commit()

    session.close()

    return UserResponse.model_validate(user_data)


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    """获取当前用户信息"""
    return UserResponse.model_validate(current_user)


@router.put("/users/{user_id}/role")
async def update_user_role(
    user_id: int,
    role: str = None,
    is_active: int = None,
    current_user: User = Depends(require_admin)
):
    """更新用户角色或激活状态（仅管理员）"""
    if current_user.role != 'admin':
        raise HTTPException(status_code=403, detail="仅超级管理员可分配管理员权限")

    session = get_session()
    target_user = session.query(User).filter(User.id == user_id).first()
    if not target_user:
        session.close()
        raise HTTPException(status_code=404, detail="用户不存在")

    if role and role in ('admin', 'user'):
        target_user.role = role
    if is_active is not None:
        target_user.is_active = is_active

    session.commit()
    session.close()

    return {"message": "用户信息更新成功"}