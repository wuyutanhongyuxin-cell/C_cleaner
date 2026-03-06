# -*- coding: utf-8 -*-
"""CDiskCleaner 分析器 - 大文件/大目录分析（只读，不删除）"""
import os
import logging
from utils import format_size, get_dir_size

logger = logging.getLogger("CDiskCleaner")

# 扫描时跳过的系统目录（避免权限问题和超长耗时）
_SKIP_DIRS = {
    "$Recycle.Bin", "System Volume Information",
    "Recovery", "$WinREAgent", "$SysReset",
}


def find_large_files(root="C:\\", min_size_mb=100, top_n=20):
    """
    扫描指定目录，找出最大的 N 个文件（>min_size_mb MB）。
    返回 [(路径, 大小bytes), ...] 按大小降序排列。
    """
    min_bytes = min_size_mb * 1024 * 1024
    large_files = []
    logger.info(f"正在扫描大文件 (>{min_size_mb}MB)，请稍候...")
    try:
        for dirpath, dirnames, filenames in os.walk(root):
            # 跳过系统保留目录
            dirnames[:] = [d for d in dirnames
                           if d not in _SKIP_DIRS
                           and not d.startswith("$")]
            for fname in filenames:
                fpath = os.path.join(dirpath, fname)
                try:
                    size = os.path.getsize(fpath)
                    if size >= min_bytes:
                        large_files.append((fpath, size))
                except (PermissionError, FileNotFoundError, OSError):
                    continue
    except (PermissionError, OSError) as e:
        logger.debug(f"扫描目录出错: {e}")
    # 按大小降序，取前 N 个
    large_files.sort(key=lambda x: x[1], reverse=True)
    return large_files[:top_n]


def find_large_dirs(root="C:\\", top_n=20):
    """
    找出 root 下最大的 N 个一级子目录。
    返回 [(目录路径, 大小bytes), ...] 按大小降序。
    """
    dir_sizes = []
    logger.info("正在分析目录大小，请稍候...")
    try:
        for entry in os.scandir(root):
            if not entry.is_dir(follow_symlinks=False):
                continue
            if entry.name in _SKIP_DIRS or entry.name.startswith("$"):
                continue
            try:
                size = get_dir_size(entry.path)
                dir_sizes.append((entry.path, size))
            except (PermissionError, OSError):
                continue
    except (PermissionError, OSError) as e:
        logger.debug(f"扫描根目录出错: {e}")
    dir_sizes.sort(key=lambda x: x[1], reverse=True)
    return dir_sizes[:top_n]


def _scan_appdata_subdir(appdata_path, results):
    """扫描单个 AppData 目录，将子目录大小信息追加到 results"""
    try:
        for entry in os.scandir(appdata_path):
            if not entry.is_dir(follow_symlinks=False):
                continue
            try:
                size = get_dir_size(entry.path)
                if size > 0:
                    results.append((entry.name, entry.path, size))
            except (PermissionError, OSError):
                continue
    except (PermissionError, OSError) as e:
        logger.debug(f"AppData 分析出错 {appdata_path}: {e}")


def analyze_appdata():
    """
    分析当前用户 AppData 各子目录大小。
    返回 [(目录名, 路径, 大小bytes), ...] 按大小降序。
    """
    results = []
    logger.info("正在分析 AppData 目录...")
    _scan_appdata_subdir(os.path.expandvars(r"%LocalAppData%"), results)
    _scan_appdata_subdir(os.path.expandvars(r"%AppData%"), results)
    results.sort(key=lambda x: x[2], reverse=True)
    return results[:30]


def print_analysis_report(results, title):
    """格式化输出分析结果表格"""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")
    if not results:
        print("  （未发现符合条件的项目）")
        return
    # 判断结果格式：大文件/大目录用二元组，AppData 用三元组
    print(f"  {'序号':>4}  {'大小':>10}  路径")
    print(f"  {'-'*54}")
    for i, item in enumerate(results, 1):
        if len(item) == 3:
            name, path, size = item
            print(f"  {i:>4}  {format_size(size):>10}  {path}")
        else:
            path, size = item
            print(f"  {i:>4}  {format_size(size):>10}  {path}")
    total = sum(item[-1] for item in results)
    print(f"  {'-'*54}")
    print(f"  合计: {format_size(total)}")
    print(f"{'='*60}\n")


def run_full_analysis():
    """运行完整的空间分析（大文件 + 大目录 + AppData）"""
    print("\n" + "="*60)
    print("  CDiskCleaner - C 盘空间分析模式")
    print("="*60)

    # 大目录分析（较快）
    dirs = find_large_dirs("C:\\", top_n=20)
    print_analysis_report(dirs, "C 盘一级目录 TOP 20（按大小排序）")

    # AppData 分析
    appdata = analyze_appdata()
    print_analysis_report(appdata, "AppData 子目录大小分析")

    # 大文件分析（较慢，提示用户）
    print("  正在扫描大文件，可能需要几分钟...")
    files = find_large_files("C:\\", min_size_mb=100, top_n=20)
    print_analysis_report(files, "C 盘大文件 TOP 20（>100MB）")
