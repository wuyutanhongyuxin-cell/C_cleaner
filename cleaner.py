# -*- coding: utf-8 -*-
"""CDiskCleaner 清理引擎 - 执行安全删除操作"""
import os
import shutil
import subprocess
import logging
from utils import is_path_forbidden, is_ext_forbidden, format_size

logger = logging.getLogger("CDiskCleaner")


def safe_delete_file(path, dry_run=True):
    """
    安全删除单个文件。
    返回 (是否成功, 释放大小bytes)。dry_run=True 时仅记录不删除。
    """
    path = os.path.abspath(path)
    # 安全检查：路径是否禁止
    if is_path_forbidden(path):
        logger.warning(f"[拒绝] 路径在禁止列表中: {path}")
        return False, 0
    # 安全检查：扩展名是否禁止
    if is_ext_forbidden(path):
        logger.warning(f"[拒绝] 禁止删除的文件类型: {path}")
        return False, 0
    try:
        size = os.path.getsize(path)
    except OSError:
        return False, 0
    # 模拟模式：仅记录
    if dry_run:
        logger.debug(f"[模拟删除] {path} ({format_size(size)})")
        return True, size
    # 实际删除
    try:
        os.remove(path)
        logger.info(f"[DELETE] {path} ({format_size(size)})")
        return True, size
    except PermissionError:
        logger.warning(f"[SKIP] {path} (被占用)")
        return False, 0
    except (FileNotFoundError, OSError) as e:
        logger.error(f"[ERROR] {path} - {e}")
        return False, 0


def safe_delete_dir(path, dry_run=True):
    """
    安全删除目录：逐文件检查扩展名后删除，最后清理空目录。
    返回 (是否成功, 释放大小bytes)。dry_run=True 时仅记录。
    """
    path = os.path.abspath(path)
    if is_path_forbidden(path):
        logger.warning(f"[拒绝] 目录在禁止列表中: {path}")
        return False, 0
    freed = 0
    # 逐文件安全删除（检查扩展名和路径）
    try:
        for root, dirs, files in os.walk(path, topdown=False):
            for f in files:
                ok, size = safe_delete_file(os.path.join(root, f), dry_run)
                if ok:
                    freed += size
            # 删除已清空的子目录
            if not dry_run:
                try:
                    os.rmdir(root)
                except OSError:
                    pass
    except (PermissionError, OSError) as e:
        logger.error(f"[ERROR] 遍历目录失败 {path} - {e}")
    return freed > 0, freed


def clean_category(file_dict, dry_run=True):
    """批量清理一个类别的文件，返回统计 {deleted, skipped, failed, freed}"""
    stats = {"deleted": 0, "skipped": 0, "failed": 0, "freed": 0}
    for fpath, fsize in file_dict.items():
        ok, size = safe_delete_file(fpath, dry_run)
        if ok:
            stats["deleted"] += 1
            stats["freed"] += size
        else:
            stats["failed"] += 1
    return stats


def run_dism_cleanup(dry_run=True):
    """调用 DISM 组件清理（需管理员权限），返回是否成功"""
    if dry_run:
        logger.info("[模拟] DISM /Online /Cleanup-Image /StartComponentCleanup")
        return True
    try:
        logger.info("正在执行 DISM 组件清理，可能需要几分钟...")
        result = subprocess.run(
            ["DISM", "/Online", "/Cleanup-Image", "/StartComponentCleanup"],
            capture_output=True, text=True, timeout=600
        )
        if result.returncode == 0:
            logger.info("DISM 组件清理完成")
            return True
        logger.warning(f"DISM 返回码: {result.returncode}\n{result.stderr}")
        return False
    except (subprocess.TimeoutExpired, OSError) as e:
        logger.error(f"DISM 执行失败: {e}")
        return False


def clear_recycle_bin(dry_run=True):
    """清空回收站（通过 PowerShell），返回是否成功"""
    if dry_run:
        logger.info("[模拟] 清空回收站")
        return True
    try:
        result = subprocess.run(
            ["powershell", "-Command",
             "Clear-RecycleBin -Force -ErrorAction SilentlyContinue"],
            capture_output=True, text=True, timeout=60
        )
        logger.info("回收站已清空")
        return result.returncode == 0
    except (subprocess.TimeoutExpired, OSError) as e:
        logger.error(f"清空回收站失败: {e}")
        return False


def flush_dns(dry_run=True):
    """刷新 DNS 缓存，返回是否成功"""
    if dry_run:
        logger.info("[模拟] 刷新 DNS 缓存")
        return True
    try:
        result = subprocess.run(
            ["ipconfig", "/flushdns"], capture_output=True, text=True, timeout=30
        )
        logger.info("DNS 缓存已刷新")
        return result.returncode == 0
    except (subprocess.TimeoutExpired, OSError) as e:
        logger.error(f"刷新 DNS 失败: {e}")
        return False


def clean_all(scan_result, levels, dry_run=True):
    """
    根据用户选择的层级列表执行清理。
    levels: 包含 "safe"/"moderate"/"cautious" 的列表。
    返回汇总统计字典。
    """
    total_stats = {"deleted": 0, "skipped": 0, "failed": 0, "freed": 0}
    level_map = {"safe": "第一层", "moderate": "第二层", "cautious": "第三层"}
    for level in levels:
        categories = scan_result.get(level, {})
        print(f"\n  ▸ 正在清理 {level_map.get(level, level)} ...")
        for cat_name, file_dict in categories.items():
            # 处理命令类清理项（无文件路径）
            if cat_name == "回收站":
                clear_recycle_bin(dry_run)
                continue
            if cat_name == "DISM 组件清理":
                run_dism_cleanup(dry_run)
                continue
            if cat_name == "DNS 缓存":
                flush_dns(dry_run)
                continue
            if not file_dict:
                continue
            stats = clean_category(file_dict, dry_run)
            total_stats["deleted"] += stats["deleted"]
            total_stats["failed"] += stats["failed"]
            total_stats["freed"] += stats["freed"]
            print(f"    {cat_name}: 清理 {stats['deleted']} 个文件, "
                  f"释放 {format_size(stats['freed'])}")
    return total_stats
