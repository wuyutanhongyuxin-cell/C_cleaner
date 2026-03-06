# CLAUDE.md — Windows C 盘深度清理工具

---

## 项目专属区域

### 项目名称
CDiskCleaner

### 一句话描述
一个 Python 编写的 Windows C 盘深度清理脚本，以**安全优先、先扫描后删除、全程日志**为原则，帮助普通用户释放系统盘空间。

### 技术栈
- **语言**：Python 3.10+（仅使用标准库 + psutil）
- **运行环境**：Windows 10/11，需管理员权限
- **依赖**：
  - `psutil`（磁盘信息采集）
  - 其余全部用标准库（os, shutil, subprocess, glob, winreg, ctypes, logging, json, datetime）
- **部署**：本地运行，无需服务器

### 项目结构
```
CDiskCleaner/
├── CLAUDE.md              # 本文件，Claude Code 持久化上下文
├── todo.md                # 里程碑和进度跟踪
├── requirements.txt       # 依赖清单（仅 psutil）
├── main.py                # 入口文件，菜单 + 流程控制（<200行）
├── scanner.py             # 扫描引擎：识别可清理项目并计算大小（<200行）
├── cleaner.py             # 清理引擎：执行删除操作（<200行）
├── analyzer.py            # 大文件/大目录分析器（<200行）
├── utils.py               # 工具函数：权限检查、格式化、日志初始化（<150行）
├── config.py              # 配置常量：路径列表、安全规则、文件年龄阈值（<100行）
├── logs/                  # 运行日志目录
│   └── cleanup_YYYYMMDD_HHMMSS.log
└── README.md              # 使用说明
```

### 当前阶段
初始开发。详见 todo.md。

---

## 开发者背景

我不是专业开发者，使用 Claude Code 辅助编程。请：
- 代码加中文注释，关键逻辑额外解释
- 遇到复杂问题先给方案让我确认，不要直接大改
- 报错时解释原因 + 修复方案，不要只贴代码
- 优先最简实现，不要过度工程化

---

## 核心安全原则（最重要，必须严格遵守）

### 绝对禁止操作
1. **禁止删除任何 `.dll`、`.sys`、`.exe`、`.inf`、`.cat` 文件**
2. **禁止修改注册表**
3. **禁止操作 `C:\Windows\System32` 目录下的任何内容**（仅允许操作 `C:\Windows\Temp`）
4. **禁止删除 `C:\Windows\WinSxS` 中的任何内容**（仅可通过 DISM 命令清理）
5. **禁止删除用户个人文件**（Desktop、Documents、Pictures、Music、Videos 等）
6. **禁止删除正在被占用的文件**（捕获 PermissionError 后跳过，不重试）
7. **禁止递归删除任何根目录**（如 `C:\`、`C:\Windows`、`C:\Users`）
8. **禁止清理 `C:\Program Files` 和 `C:\Program Files (x86)` 中的内容**

### 必须遵守的安全机制
1. **先扫描，再确认，最后删除** — 扫描结果必须让用户看到并确认后才执行删除
2. **Dry-Run 模式** — 默认以模拟模式运行，加 `--execute` 参数才真正删除
3. **文件年龄过滤** — 仅删除超过 N 天未修改的临时文件（默认 7 天，可配置）
4. **全程日志** — 每个被删除的文件/目录都记录完整路径和大小到日志文件
5. **删除前后对比** — 记录清理前后的 C 盘可用空间，计算释放量
6. **错误隔离** — 单个文件删除失败不影响整体流程，记录错误后继续

---

## 清理目标清单（按安全等级分层）

### 第一层：完全安全（默认执行）
| 清理项 | 路径/命令 | 说明 |
|--------|-----------|------|
| Windows 临时文件 | `C:\Windows\Temp\*` | 系统级临时文件 |
| 用户临时文件 | `%TEMP%\*`（即 `C:\Users\<user>\AppData\Local\Temp\*`） | 当前用户临时文件 |
| 所有用户临时文件 | 遍历 `C:\Users\*\AppData\Local\Temp\*` | 多用户场景 |
| 缩略图缓存 | `C:\Users\*\AppData\Local\Microsoft\Windows\Explorer\thumbcache_*.db` | Windows 自动重建 |
| Windows 日志文件 | `C:\Windows\Logs\**\*.log`（排除最近 3 天） | 旧日志 |
| 内存转储 | `C:\Windows\memory.dmp`、`C:\Windows\Minidump\*` | 蓝屏转储文件 |
| 回收站 | PowerShell `Clear-RecycleBin -Force` | 清空回收站 |
| Windows 错误报告 | `C:\ProgramData\Microsoft\Windows\WER\*` | 错误报告存档 |

### 第二层：低风险（用户确认后执行）
| 清理项 | 路径/命令 | 说明 |
|--------|-----------|------|
| Windows Update 缓存 | `C:\Windows\SoftwareDistribution\Download\*` | 已安装更新的安装包 |
| 旧 Windows 安装 | `C:\Windows.old\`（整个目录） | 系统升级残留 |
| DISM 组件清理 | `DISM /Online /Cleanup-Image /StartComponentCleanup` | WinSxS 瘦身（官方命令） |
| Delivery Optimization | `C:\Windows\SoftwareDistribution\DeliveryOptimization\*` | P2P 更新缓存 |
| Windows 预取 | `C:\Windows\Prefetch\*.pf`（超过 30 天的） | 程序预取缓存 |
| DNS 缓存 | `ipconfig /flushdns`（命令） | 非文件，刷新 DNS 缓存 |

### 第三层：需谨慎（明确告知风险后执行）
| 清理项 | 路径/命令 | 说明 |
|--------|-----------|------|
| 浏览器缓存 | Chrome / Edge / Firefox 各自的 Cache 目录 | 清除后需重新加载网页 |
| npm 缓存 | `%AppData%\npm-cache\*` | 重新安装时需重新下载 |
| pip 缓存 | `%LocalAppData%\pip\Cache\*` | 重新安装时需重新下载 |
| Conda 缓存 | `%UserProfile%\.conda\pkgs\*` | 可能较大 |
| NuGet 缓存 | `%LocalAppData%\NuGet\v3-cache\*` | .NET 包缓存 |

### 分析功能（只读，不删除）
| 功能 | 说明 |
|------|------|
| C 盘大文件 TOP 20 | 扫描 C 盘，列出最大的 20 个文件（>100MB） |
| C 盘大目录 TOP 20 | 列出占用最大的 20 个一级子目录 |
| 用户 AppData 分析 | 按子目录大小排序，找出空间大户 |

---

## 浏览器缓存路径参考

```python
BROWSER_CACHE_PATHS = {
    "Chrome": r"{LOCALAPPDATA}\Google\Chrome\User Data\Default\Cache",
    "Chrome_Code_Cache": r"{LOCALAPPDATA}\Google\Chrome\User Data\Default\Code Cache",
    "Edge": r"{LOCALAPPDATA}\Microsoft\Edge\User Data\Default\Cache",
    "Edge_Code_Cache": r"{LOCALAPPDATA}\Microsoft\Edge\User Data\Default\Code Cache",
    "Firefox": r"{LOCALAPPDATA}\Mozilla\Firefox\Profiles\*\cache2",
}
```

---

## 代码规范

### 错误处理
- 所有文件操作必须 `try-except`，捕获 `PermissionError`、`FileNotFoundError`、`OSError`
- 失败时记录日志并跳过，**绝不中断整体流程**
- 对用户显示友好的中文提示

### 函数设计
- 单个函数不超过 30 行
- 函数名用英文动词开头：`scan_temp_files()`、`delete_with_log()`、`get_dir_size()`
- 每个函数有 docstring，说明输入输出

### 日志格式
```
[2025-03-06 14:30:01] [INFO] 开始扫描 C:\Windows\Temp
[2025-03-06 14:30:01] [INFO] 发现 342 个文件，总计 1.23 GB
[2025-03-06 14:30:02] [DELETE] C:\Windows\Temp\abc123.tmp (4.5 MB)
[2025-03-06 14:30:02] [SKIP] C:\Windows\Temp\locked.tmp (被占用)
[2025-03-06 14:30:03] [ERROR] C:\Windows\Temp\xxx.log - PermissionError
[2025-03-06 14:30:05] [SUMMARY] 清理完成：释放 1.18 GB，跳过 12 个文件，失败 3 个文件
```

### 输出格式
- 使用表格对齐显示扫描结果（类别 | 文件数 | 大小 | 状态）
- 大小用人类可读格式（KB/MB/GB 自动切换）
- 关键操作前后显示 C 盘剩余空间对比

---

## 配置管理
- 所有可配置项集中在 `config.py`
- 包括：文件年龄阈值、扫描路径列表、排除路径列表、日志保留天数
- 不需要 `.env`（无 API Key）

---

## 关键实现提示

### 管理员权限检查
```python
import ctypes
def is_admin():
    """检查是否以管理员权限运行"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False
```

### 安全删除函数模板
```python
def safe_delete(path, dry_run=True):
    """
    安全删除文件或目录。
    dry_run=True 时仅记录不删除。
    返回 (成功与否, 释放大小bytes)
    """
    # 1. 检查路径是否在白名单目录下
    # 2. 检查文件扩展名是否在禁止列表
    # 3. 获取文件大小
    # 4. 如果 dry_run，仅记录日志并返回
    # 5. 尝试删除，捕获所有异常
    # 6. 记录结果到日志
```

### 调用 Windows 内置工具
```python
# DISM 清理（需管理员）
subprocess.run(
    ["DISM", "/Online", "/Cleanup-Image", "/StartComponentCleanup"],
    capture_output=True, text=True, timeout=300
)

# 清空回收站（PowerShell）
subprocess.run(
    ["powershell", "-Command", "Clear-RecycleBin -Force -ErrorAction SilentlyContinue"],
    capture_output=True, text=True
)

# 刷新 DNS
subprocess.run(["ipconfig", "/flushdns"], capture_output=True, text=True)
```

---

## 沟通规范

| 我说 | 你做 |
|------|------|
| "清理一下" | 执行项目健康度检查 |
| "拆一下" | 检查指定文件行数，给拆分方案 |
| "现在到哪了" | 总结进度，参考 todo.md |
| "省着点" | 回复精简，不重复输出完整文件 |
| "全力跑" | 并行开干，不用每步确认 |
| "加个清理项" | 先确认路径和安全等级，再加入对应层级 |

---

## 测试方法

由于这是系统清理工具，测试策略：
1. **Dry-Run 测试**：默认运行模式，确认扫描结果正确
2. **在虚拟机中实际测试**：有条件时在 VM 中用 `--execute` 测试真实删除
3. **对比验证**：清理前后用 `shutil.disk_usage("C:\\")` 对比空间变化
4. **边界测试**：空目录、被锁文件、超长路径、Unicode 文件名
