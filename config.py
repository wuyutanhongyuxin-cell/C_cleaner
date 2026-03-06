# -*- coding: utf-8 -*-
"""CDiskCleaner 配置文件 - 清理目标路径、禁止列表和可配置参数"""
import os

# ===== 文件年龄阈值（天） =====
DEFAULT_FILE_AGE_DAYS = 7     # 临时文件默认保留天数
PREFETCH_AGE_DAYS = 30        # 预取文件保留天数
LOG_RETAIN_DAYS = 3           # Windows 日志保留天数

# ===== 日志目录 =====
LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")

# ===== 禁止操作的文件扩展名和目录 =====
FORBIDDEN_EXTENSIONS = {'.dll', '.sys', '.exe', '.inf', '.cat', '.drv'}
FORBIDDEN_DIRS = {
    os.path.normpath(p).lower() for p in [
        r"C:\Windows\System32", r"C:\Windows\WinSxS",
        r"C:\Program Files", r"C:\Program Files (x86)",
        r"C:\Users", r"C:\Windows", r"C:\\",
    ]
}
USER_PERSONAL_DIRS = {"Desktop", "Documents", "Pictures", "Music", "Videos",
                      "Downloads", "Favorites", "Links", "Contacts",
                      "Saved Games", "Searches"}

# ===== 第一层：完全安全（默认执行） =====
_norm = os.path.normpath
_exp = os.path.expandvars
SAFE_TARGETS = {
    "Windows 临时文件": [_norm(r"C:\Windows\Temp")],
    "用户临时文件": [_norm(_exp(r"%TEMP%"))],
    "所有用户临时文件": [_norm(r"C:\Users\*\AppData\Local\Temp")],
    "缩略图缓存": [_norm(r"C:\Users\*\AppData\Local\Microsoft"
                        r"\Windows\Explorer\thumbcache_*.db")],
    "Windows 日志文件": [_norm(r"C:\Windows\Logs")],
    "内存转储": [_norm(r"C:\Windows\memory.dmp"),
               _norm(r"C:\Windows\Minidump")],
    "回收站": [],           # PowerShell 命令清空
    "Windows 错误报告": [_norm(r"C:\ProgramData\Microsoft\Windows\WER")],
}

# ===== 第二层：低风险（用户确认后执行） =====
MODERATE_TARGETS = {
    "Windows Update 缓存": [_norm(r"C:\Windows\SoftwareDistribution\Download")],
    "旧 Windows 安装": [_norm(r"C:\Windows.old")],
    "DISM 组件清理": [],    # DISM 命令执行
    "Delivery Optimization": [
        _norm(r"C:\Windows\SoftwareDistribution\DeliveryOptimization")],
    "Windows 预取": [_norm(r"C:\Windows\Prefetch")],
    "DNS 缓存": [],         # ipconfig 命令执行
}

# ===== 第三层：需谨慎（明确告知风险后执行） =====
CAUTIOUS_TARGETS = {
    "浏览器缓存": [],       # 路径由 BROWSER_CACHE_PATHS 指定
    "npm 缓存": [_norm(_exp(r"%AppData%\npm-cache"))],
    "pip 缓存": [_norm(_exp(r"%LocalAppData%\pip\Cache"))],
    "Conda 缓存": [_norm(_exp(r"%UserProfile%\.conda\pkgs"))],
    "NuGet 缓存": [_norm(_exp(r"%LocalAppData%\NuGet\v3-cache"))],
}

# ===== 浏览器缓存路径 =====
BROWSER_CACHE_PATHS = {
    "Chrome": _norm(_exp(
        r"%LocalAppData%\Google\Chrome\User Data\Default\Cache")),
    "Chrome_Code_Cache": _norm(_exp(
        r"%LocalAppData%\Google\Chrome\User Data\Default\Code Cache")),
    "Edge": _norm(_exp(
        r"%LocalAppData%\Microsoft\Edge\User Data\Default\Cache")),
    "Edge_Code_Cache": _norm(_exp(
        r"%LocalAppData%\Microsoft\Edge\User Data\Default\Code Cache")),
    "Firefox": _norm(_exp(
        r"%LocalAppData%\Mozilla\Firefox\Profiles\*\cache2")),
}
