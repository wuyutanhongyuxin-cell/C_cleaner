# -*- coding: utf-8 -*-
"""CDiskCleaner 扫描引擎 - 识别可清理项目并计算大小"""
import os
import glob
import logging
from config import (SAFE_TARGETS, MODERATE_TARGETS, CAUTIOUS_TARGETS,
                    BROWSER_CACHE_PATHS, DEFAULT_FILE_AGE_DAYS,
                    PREFETCH_AGE_DAYS, LOG_RETAIN_DAYS)
from utils import (is_path_forbidden, is_ext_forbidden,
                   get_file_age_days, format_size)

logger = logging.getLogger("CDiskCleaner")


def _collect_files(path_pattern, age_days=None):
    """收集匹配路径模式的所有文件，返回 {路径: 大小} 字典"""
    result = {}
    try:
        matched = glob.glob(path_pattern, recursive=False)
        for item in matched:
            try:
                item = os.path.abspath(item)
                if os.path.isfile(item):
                    _check_and_add_file(item, age_days, result)
                elif os.path.isdir(item):
                    _scan_dir_files(item, age_days, result)
            except (PermissionError, FileNotFoundError, OSError) as e:
                logger.debug(f"跳过 {item}: {e}")
    except Exception as e:
        logger.debug(f"glob 匹配失败 {path_pattern}: {e}")
    return result


def _check_and_add_file(filepath, age_days, result):
    """检查单个文件是否可清理，通过则加入结果字典"""
    if is_path_forbidden(filepath) or is_ext_forbidden(filepath):
        return
    if age_days is not None:
        file_age = get_file_age_days(filepath)
        if file_age < 0 or file_age < age_days:
            return
    try:
        size = os.path.getsize(filepath)
        result[filepath] = size
    except OSError:
        pass


def _scan_dir_files(dirpath, age_days, result):
    """递归扫描目录中的可清理文件"""
    try:
        for root, dirs, files in os.walk(dirpath):
            if is_path_forbidden(root):
                dirs.clear()  # 不进入禁止目录
                continue
            for fname in files:
                fpath = os.path.join(root, fname)
                _check_and_add_file(fpath, age_days, result)
    except (PermissionError, OSError) as e:
        logger.debug(f"扫描目录失败 {dirpath}: {e}")


def scan_category(category_name, paths, age_days=None):
    """扫描某一类清理目标，返回 {路径: 大小} 字典"""
    all_files = {}
    for path_pattern in paths:
        found = _collect_files(path_pattern, age_days)
        all_files.update(found)
    total = sum(all_files.values())
    logger.info(f"扫描 [{category_name}]: {len(all_files)} 个文件, "
                f"共 {format_size(total)}")
    return all_files


def scan_temp_files(age_days=None):
    """扫描所有临时文件（第一层安全项中的临时文件类别）"""
    if age_days is None:
        age_days = DEFAULT_FILE_AGE_DAYS
    result = {}
    for key in ("Windows 临时文件", "用户临时文件", "所有用户临时文件"):
        if key in SAFE_TARGETS:
            result[key] = scan_category(key, SAFE_TARGETS[key], age_days)
    return result


def scan_windows_update_cache():
    """扫描 Windows Update 缓存（第二层）"""
    paths = MODERATE_TARGETS.get("Windows Update 缓存", [])
    return scan_category("Windows Update 缓存", paths)


def scan_browser_cache():
    """扫描所有浏览器缓存（第三层）"""
    all_files = {}
    for browser, path in BROWSER_CACHE_PATHS.items():
        found = _collect_files(path)
        if found:
            logger.info(f"  浏览器 [{browser}]: {len(found)} 个文件, "
                        f"共 {format_size(sum(found.values()))}")
        all_files.update(found)
    return all_files


def scan_dev_cache():
    """扫描开发工具缓存：npm/pip/conda/nuget（第三层）"""
    result = {}
    for key in ("npm 缓存", "pip 缓存", "Conda 缓存", "NuGet 缓存"):
        if key in CAUTIOUS_TARGETS:
            result[key] = scan_category(key, CAUTIOUS_TARGETS[key])
    return result


def scan_all(age_days=None):
    """汇总扫描所有层级，返回按层级分组的结果字典"""
    if age_days is None:
        age_days = DEFAULT_FILE_AGE_DAYS
    result = {"safe": {}, "moderate": {}, "cautious": {}}
    # 第一层：安全项
    for name, paths in SAFE_TARGETS.items():
        if not paths:  # 回收站等命令类跳过文件扫描
            result["safe"][name] = {}
            continue
        ad = LOG_RETAIN_DAYS if name == "Windows 日志文件" else age_days
        result["safe"][name] = scan_category(name, paths, ad)
    # 第二层：低风险
    for name, paths in MODERATE_TARGETS.items():
        if not paths:
            result["moderate"][name] = {}
            continue
        ad = PREFETCH_AGE_DAYS if name == "Windows 预取" else None
        result["moderate"][name] = scan_category(name, paths, ad)
    # 第三层：谨慎
    result["cautious"]["浏览器缓存"] = scan_browser_cache()
    for name, paths in CAUTIOUS_TARGETS.items():
        if name == "浏览器缓存":
            continue
        result["cautious"][name] = scan_category(name, paths)
    return result


def print_scan_report(scan_result):
    """以表格格式打印扫描报告"""
    levels = [("safe", "第一层（安全）"), ("moderate", "第二层（低风险）"),
              ("cautious", "第三层（谨慎）")]
    grand_total_files = 0
    grand_total_size = 0
    print(f"\n{'='*60}")
    print(f"  {'类别':<20} {'文件数':>8} {'大小':>12}")
    print(f"{'='*60}")
    for level_key, level_name in levels:
        categories = scan_result.get(level_key, {})
        if not categories:
            continue
        print(f"\n  ▸ {level_name}")
        print(f"  {'-'*56}")
        for cat_name, files in categories.items():
            count = len(files)
            size = sum(files.values())
            grand_total_files += count
            grand_total_size += size
            mark = "✓" if count > 0 else "-"
            print(f"  {mark} {cat_name:<18} {count:>8} {format_size(size):>12}")
    print(f"\n{'='*60}")
    print(f"  合计: {grand_total_files} 个文件, "
          f"共 {format_size(grand_total_size)}")
    print(f"{'='*60}\n")
