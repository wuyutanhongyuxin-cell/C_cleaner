# -*- coding: utf-8 -*-
"""CDiskCleaner 主入口 - 菜单交互与流程控制"""
import argparse
import sys
from utils import request_admin, setup_logger, format_size, get_disk_usage
from scanner import scan_all, print_scan_report
from cleaner import clean_all
from analyzer import run_full_analysis


def print_header(dry_run):
    """打印程序头部信息，包含当前 C 盘空间状态"""
    usage = get_disk_usage()
    total = format_size(usage["total"])
    used = format_size(usage["used"])
    free = format_size(usage["free"])
    print(f"\n{'='*50}")
    print(f"  CDiskCleaner - Windows C 盘深度清理工具")
    print(f"{'='*50}")
    print(f"  当前 C 盘空间：已用 {used} / 总计 {total}（可用 {free}）")
    print(f"{'-'*50}")
    if dry_run:
        print(f"  ⚠️  当前为模拟模式，不会实际删除。加 --execute 参数真正执行。")
        print(f"{'-'*50}")


def print_menu():
    """打印交互式菜单选项"""
    print(f"  [1] 快速清理（安全项，无需确认）")
    print(f"  [2] 标准清理（安全项 + 低风险项）")
    print(f"  [3] 深度清理（全部项目）")
    print(f"  [4] C 盘空间分析（只读）")
    print(f"  [5] 自定义清理（选择具体项目）")
    print(f"  [0] 退出")
    print(f"{'-'*50}")


def get_levels_for_choice(choice):
    """根据菜单选择返回对应的清理层级列表"""
    mapping = {
        "1": ["safe"],
        "2": ["safe", "moderate"],
        "3": ["safe", "moderate", "cautious"],
    }
    return mapping.get(choice, [])


def show_summary(before, after, stats, dry_run):
    """显示清理前后的空间对比和统计汇总"""
    freed_actual = after["free"] - before["free"]
    mode = "模拟" if dry_run else "实际"
    print(f"\n{'='*50}")
    print(f"  清理{mode}完成！")
    print(f"{'-'*50}")
    print(f"  清理前可用空间: {format_size(before['free'])}")
    print(f"  清理后可用空间: {format_size(after['free'])}")
    if not dry_run:
        print(f"  实际释放空间:   {format_size(freed_actual)}")
    print(f"{'-'*50}")
    print(f"  处理文件数: {stats['deleted']}")
    print(f"  失败文件数: {stats['failed']}")
    print(f"  预计释放:   {format_size(stats['freed'])}")
    print(f"{'='*50}\n")


def run_custom_clean(scan_result, dry_run):
    """自定义清理：让用户选择具体类别"""
    all_cats = {}
    idx = 1
    level_names = {"safe": "安全", "moderate": "低风险", "cautious": "谨慎"}
    for level in ("safe", "moderate", "cautious"):
        cats = scan_result.get(level, {})
        for name, files in cats.items():
            size = sum(files.values())
            tag = level_names[level]
            print(f"  [{idx}] [{tag}] {name}: "
                  f"{len(files)} 个文件, {format_size(size)}")
            all_cats[str(idx)] = (level, name)
            idx += 1
    print(f"  [0] 返回")
    choices = input("\n  请输入要清理的编号（逗号分隔）: ").strip()
    if choices == "0":
        return {"deleted": 0, "failed": 0, "freed": 0, "skipped": 0}
    selected = {}
    for c in choices.split(","):
        c = c.strip()
        if c in all_cats:
            level, name = all_cats[c]
            if level not in selected:
                selected[level] = {}
            selected[level][name] = scan_result[level][name]
    if not selected:
        print("  未选择任何有效项目。")
        return {"deleted": 0, "failed": 0, "freed": 0, "skipped": 0}
    # 非模拟模式下要求二次确认
    if not dry_run:
        confirm = input("  确认执行删除？(y/N): ").strip().lower()
        if confirm != "y":
            print("  已取消。")
            return {"deleted": 0, "failed": 0, "freed": 0, "skipped": 0}
    return clean_all(selected, list(selected.keys()), dry_run)


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description="CDiskCleaner - C 盘清理工具")
    parser.add_argument("--execute", action="store_true",
                        help="真正执行删除（默认为模拟模式）")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--level", type=int, choices=[1, 2, 3], default=None,
                       help="清理层级：1=安全, 2=低风险, 3=全部")
    group.add_argument("--all", action="store_true",
                       help="执行所有层级清理")
    parser.add_argument("--age", type=int, default=7,
                        help="临时文件保留天数（默认7天）")
    parser.add_argument("--analyze", action="store_true",
                        help="仅运行空间分析模式")
    return parser.parse_args()


def main():
    """主函数：权限检查 → 参数解析 → 菜单/命令行执行"""
    request_admin()
    logger = setup_logger()
    args = parse_args()
    dry_run = not args.execute
    # 空间分析模式
    if args.analyze:
        print_header(dry_run)
        run_full_analysis()
        return
    # 命令行直接指定层级
    if args.level or args.all:
        print_header(dry_run)
        levels = ["safe", "moderate", "cautious"] if args.all else \
                 get_levels_for_choice(str(args.level))
        logger.info(f"开始扫描（文件年龄阈值: {args.age} 天）...")
        before = get_disk_usage()
        scan_result = scan_all(args.age)
        print_scan_report(scan_result)
        if not dry_run:
            confirm = input("  确认执行删除？(y/N): ").strip().lower()
            if confirm != "y":
                print("  已取消。")
                return
        stats = clean_all(scan_result, levels, dry_run)
        show_summary(before, get_disk_usage(), stats, dry_run)
        return
    # 交互式菜单模式
    while True:
        print_header(dry_run)
        print_menu()
        choice = input("  请选择操作 [0-5]: ").strip()
        if choice == "0":
            print("  再见！")
            break
        if choice == "4":
            run_full_analysis()
            continue
        levels = get_levels_for_choice(choice)
        if choice == "5" or levels:
            logger.info(f"开始扫描（文件年龄: {args.age} 天）...")
            before = get_disk_usage()
            scan_result = scan_all(args.age)
            print_scan_report(scan_result)
            if choice == "5":
                stats = run_custom_clean(scan_result, dry_run)
            else:
                if not dry_run:
                    confirm = input("  确认执行？(y/N): ").strip().lower()
                    if confirm != "y":
                        print("  已取消。")
                        continue
                stats = clean_all(scan_result, levels, dry_run)
            show_summary(before, get_disk_usage(), stats, dry_run)
        else:
            print("  无效选择，请重试。")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n  已中断，再见！")
