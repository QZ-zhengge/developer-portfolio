"""
数据验证工具
"""
import re


def validate_username(username):
    """
    验证用户名
    
    Args:
        username: 用户名
    
    Returns:
        tuple: (是否有效, 错误信息)
    """
    if not username:
        return False, '用户名不能为空'
    
    if len(username) < 3:
        return False, '用户名至少需要 3 个字符'
    
    if len(username) > 20:
        return False, '用户名不能超过 20 个字符'
    
    if not re.match(r'^[a-zA-Z0-9_]+$', username):
        return False, '用户名只能包含字母、数字和下划线'
    
    return True, None


def validate_email(email):
    """
    验证邮箱
    
    Args:
        email: 邮箱地址
    
    Returns:
        tuple: (是否有效, 错误信息)
    """
    if not email:
        return False, '邮箱不能为空'
    
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(pattern, email):
        return False, '邮箱格式不正确'
    
    return True, None


def validate_password(password):
    """
    验证密码强度
    
    Args:
        password: 密码
    
    Returns:
        tuple: (是否有效, 错误信息)
    """
    if not password:
        return False, '密码不能为空'
    
    if len(password) < 6:
        return False, '密码至少需要 6 个字符'
    
    if len(password) > 128:
        return False, '密码不能超过 128 个字符'
    
    return True, None


def validate_file_size(file_size, max_size):
    """
    验证文件大小
    
    Args:
        file_size: 文件大小（字节）
        max_size: 最大允许大小（字节）
    
    Returns:
        tuple: (是否有效, 错误信息)
    """
    if file_size > max_size:
        max_size_mb = max_size / (1024 * 1024)
        return False, f'文件大小超过限制（最大 {max_size_mb:.1f}MB）'
    
    return True, None
