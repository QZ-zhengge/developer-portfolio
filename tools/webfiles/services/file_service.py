"""文件操作服务模块"""
import os
import shutil
import hashlib
from pathlib import Path
from datetime import datetime
import yaml


def load_config():
    """加载配置文件"""
    with open('config.yaml', 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def get_root_directory():
    """获取根目录"""
    config = load_config()
    return config['app']['root_directory']


def validate_path(requested_path: str) -> tuple[bool, str]:
    """验证路径是否在根目录下，防止路径穿越"""
    root = Path(get_root_directory()).resolve()
    try:
        requested = (root / requested_path).resolve()
        if not str(requested).startswith(str(root)):
            return False, "路径不在允许范围内"
        return True, str(requested)
    except Exception as e:
        return False, str(e)


def list_directory(relative_path: str = "") -> tuple[str, str, list]:
    """列出目录内容"""
    valid, full_path = validate_path(relative_path)
    if not valid:
        raise ValueError(full_path)

    root = Path(get_root_directory()).resolve()
    current_path = full_path

    # 计算上级目录
    rel_path = Path(relative_path)
    if relative_path:
        parent = str(rel_path.parent) if rel_path.parent != Path('.') else ""
    else:
        parent = None

    # 列出目录内容
    items = []
    try:
        for entry in sorted(os.scandir(full_path), key=lambda x: (not x.is_dir(), x.name.lower())):
            stat = entry.stat()
            items.append({
                'name': entry.name,
                'path': os.path.join(relative_path, entry.name) if relative_path else entry.name,
                'is_folder': entry.is_dir(),
                'size': stat.st_size,
                'modified_time': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
            })
    except PermissionError:
        raise ValueError("无权限访问该目录")

    return relative_path, parent, items


def upload_file(relative_path: str, file, username: str) -> tuple[bool, str]:
    """上传文件"""
    valid, full_path = validate_path(relative_path)
    if not valid:
        return False, full_path

    upload_dir = Path(full_path)
    if not upload_dir.exists():
        upload_dir.mkdir(parents=True, exist_ok=True)

    dest_path = upload_dir / file.filename

    try:
        with open(dest_path, 'wb') as f:
            for chunk in file.file:
                f.write(chunk)
        return True, f"文件 {file.filename} 上传成功"
    except Exception as e:
        return False, f"上传失败: {str(e)}"


def download_file(relative_path: str):
    """下载文件"""
    valid, full_path = validate_path(relative_path)
    if not valid:
        raise ValueError(full_path)

    file_path = Path(full_path)
    if not file_path.exists():
        raise ValueError("文件不存在")
    if file_path.is_dir():
        raise ValueError("不能下载文件夹")

    return full_path, file_path.name


def delete_item(relative_path: str) -> tuple[bool, str]:
    """删除文件或文件夹"""
    valid, full_path = validate_path(relative_path)
    if not valid:
        return False, full_path

    path = Path(full_path)
    if not path.exists():
        return False, "文件或文件夹不存在"

    try:
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()
        return True, "删除成功"
    except Exception as e:
        return False, f"删除失败: {str(e)}"


def get_file_info(relative_path: str) -> dict:
    """获取文件信息"""
    valid, full_path = validate_path(relative_path)
    if not valid:
        raise ValueError(full_path)

    path = Path(full_path)
    if not path.exists():
        raise ValueError("文件或文件夹不存在")

    stat = path.stat()
    return {
        'name': path.name,
        'path': relative_path,
        'is_folder': path.is_dir(),
        'size': stat.st_size if not path.is_dir() else 0,
        'modified_time': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S'),
        'created_time': datetime.fromtimestamp(stat.st_ctime).strftime('%Y-%m-%d %H:%M:%S')
    }


def create_folder(relative_path: str, folder_name: str) -> tuple[bool, str]:
    """创建文件夹"""
    valid, full_path = validate_path(relative_path)
    if not valid:
        return False, full_path

    new_folder_path = Path(full_path) / folder_name
    try:
        new_folder_path.mkdir(parents=True, exist_ok=False)
        return True, f"文件夹 {folder_name} 创建成功"
    except Exception as e:
        return False, f"创建失败: {str(e)}"