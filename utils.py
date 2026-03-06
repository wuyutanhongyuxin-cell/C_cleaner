# -*- coding: utf-8 -*-
"""CDiskCleaner 工具函数 - 权限检查、格式化、日志、安全校验"""
import os
import sys
import ctypes
import logging
import shutil
from datetime import datetime
from config import (FORBIDDEN_EXTENSIONS, FORBIDDEN_DIRS,
                    USER_PERSONAL_DIRS, LOG_DIR)


def is_admin():
    """检查当前是否以管理员权限运行"""
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def request_admin():
    """如果不是管理员权限，提示用户并退出程序"""
    if not is_admin():
        print("❌ 此工具需要管理员权限运行！")
        print('   请右键点击命令提示符，选择"以管理员身份运行"。')
        sys.exit(1)


def format_size(size_bytes):
    """将字节数转换为人类可读格式（自动选择 B/KB/MB/GB）"""
    if size_bytes <= 0:
        return "0 B"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size_bytes < 1024.0:
            return f"{int(size_bytes)} {unit}" if unit == "B" \
                else f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} PB"


def get_dir_size(path):
    """递归计算目录总大小（字节），出错时跳过并返回已统计部分"""
    total = 0
    try:
        for entry in os.scandir(path):
            try:
                if entry.is_file(follow_symlinks=False):
                    total += entry.stat(follow_symlinks=False).st_size
                elif entry.is_dir(follow_symlinks=False):
                    total += get_dir_size(entry.path)
            except (PermissionError, FileNotFoundError, OSError):
                continue
    except (PermissionError, FileNotFoundError, OSError):
        pass
    return total


def get_file_age_days(path):
    """计算文件最后修改时间距今天数，出错返回 -1"""
    try:
        mtime = os.path.getmtime(path)
        age = (datetime.now() - datetime.fromtimestamp(mtime)).days
        return max(age, 0)
    except (OSError, ValueError):
        return -1


def is_path_forbidden(path):
    """检查路径是否在禁止操作目录中（标准化后比较）"""
    norm = os.path.normpath(os.path.abspath(path)).lower()
    # 精确匹配禁止目录（防止直接删除根目录）
    if norm in FORBIDDEN_DIRS:
        return True
    # 需要连同子目录一起保护的目录
    _protected = [
        os.path.normpath(p).lower() for p in [
            r"C:\Windows\System32", r"C:\Windows\WinSxS",
            r"C:\Program Files", r"C:\Program Files (x86)",
        ]
    ]
    for d in _protected:
        if norm.startswith(d + os.sep):
            return True
    # 检查用户个人目录（Desktop、Documents 等）
    users_prefix = os.path.normpath(r"C:\Users").lower() + os.sep
    if norm.startswith(users_prefix):
        parts = norm[len(users_prefix):].split(os.sep)
        if len(parts) >= 2:
            folder = parts[1]
            for personal in USER_PERSONAL_DIRS:
                if folder == personal.lower():
                    return True
    return False


def is_ext_forbidden(path):
    """检查文件扩展名是否在禁止删除列表中"""
    _, ext = os.path.splitext(path)
    return ext.lower() in FORBIDDEN_EXTENSIONS


def setup_logger():
    """初始化日志系统，同时输出到文件和控制台，返回 logger 实例"""
    os.makedirs(LOG_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = os.path.join(LOG_DIR, f"cleanup_{timestamp}.log")

    logger = logging.getLogger("CDiskCleaner")
    logger.setLevel(logging.DEBUG)
    # 避免重复添加 handler
    if logger.handlers:
        return logger

    # 文件 handler：记录所有级别
    fh = logging.FileHandler(log_file, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fmt = logging.Formatter("[%(asctime)s] [%(levelname)s] %(message)s",
                            datefmt="%Y-%m-%d %H:%M:%S")
    fh.setFormatter(fmt)
    logger.addHandler(fh)

    # 控制台 handler：仅显示 INFO 及以上
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)
    ch.setFormatter(fmt)
    logger.addHandler(ch)

    return logger


def get_disk_usage():
    """获取 C 盘磁盘使用情况，返回 {total, used, free} 字典（字节）"""
    try:
        usage = shutil.disk_usage("C:\\")
        return {"total": usage.total, "used": usage.used, "free": usage.free}
    except OSError:
        return {"total": 0, "used": 0, "free": 0}
