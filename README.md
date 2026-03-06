# CDiskCleaner - Windows C 盘深度清理工具

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D6?logo=windows&logoColor=white" alt="Windows">
  <img src="https://img.shields.io/badge/License-MIT-green" alt="License">
  <img src="https://img.shields.io/badge/Mode-Dry--Run%20Default-orange" alt="Dry-Run">
</p>

一个 Python 编写的 Windows C 盘深度清理脚本，以 **安全优先、先扫描后删除、全程日志** 为原则，帮助普通用户释放系统盘空间。

---

## 功能特点

- **三层清理策略**：安全项 → 低风险项 → 谨慎项，按风险等级分层
- **默认模拟模式**：不加 `--execute` 参数绝不删除任何文件
- **空间分析**：大文件 TOP 20、大目录 TOP 20、AppData 占用分析
- **全程日志**：每个操作都记录到 `logs/` 目录
- **交互式菜单**：无需记命令，选择数字即可操作
- **命令行参数**：支持脚本化/自动化使用

---

## 安全机制

> **CDiskCleaner 把安全放在第一位。以下规则是硬约束，代码中强制执行。**

| 安全规则 | 说明 |
|----------|------|
| 默认 Dry-Run | 不加 `--execute` 只扫描不删除 |
| 禁止删除系统文件 | `.dll`、`.sys`、`.exe`、`.inf`、`.cat`、`.drv` 一律不碰 |
| 禁止操作核心目录 | `System32`、`WinSxS`、`Program Files` 完全隔离 |
| 保护用户个人文件 | `Desktop`、`Documents`、`Pictures` 等目录不会被清理 |
| 文件年龄过滤 | 只清理超过 N 天未修改的临时文件（默认 7 天） |
| 先扫描再确认 | 扫描结果展示后，非模拟模式需手动确认才执行 |
| 错误隔离 | 单个文件失败不中断整体流程 |
| 完整日志 | 每个删除/跳过/失败都记录路径和原因 |

---

## 安装

### 环境要求
- Python 3.10+
- Windows 10/11
- 管理员权限

### 安装步骤

```bash
# 克隆仓库
git clone https://github.com/wuyutanhongyuxin-cell/C_cleaner.git
cd C_cleaner

# 安装依赖
pip install -r requirements.txt
```

---

## 使用方法

### 交互式菜单（推荐新手使用）

```bash
# 以管理员身份运行命令提示符，然后执行：
python main.py
```

将显示交互菜单：

```
==================================================
  CDiskCleaner - Windows C 盘深度清理工具
==================================================
  当前 C 盘空间：已用 186.3 GB / 总计 237.9 GB（可用 51.6 GB）
--------------------------------------------------
  ⚠️  当前为模拟模式，不会实际删除。加 --execute 参数真正执行。
--------------------------------------------------
  [1] 快速清理（安全项，无需确认）
  [2] 标准清理（安全项 + 低风险项）
  [3] 深度清理（全部项目）
  [4] C 盘空间分析（只读）
  [5] 自定义清理（选择具体项目）
  [0] 退出
--------------------------------------------------
```

### 命令行参数

```bash
# 模拟模式 - 只扫描不删除（默认）
python main.py --level 1          # 第一层安全项
python main.py --level 2          # 第一层 + 第二层
python main.py --level 3          # 全部三层
python main.py --all              # 等同于 --level 3

# 真正执行删除
python main.py --level 1 --execute

# 自定义文件年龄（只清理超过 30 天的文件）
python main.py --level 1 --age 30

# 仅运行空间分析（只读，不删除）
python main.py --analyze
```

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--execute` | 真正执行删除 | 关闭（模拟模式） |
| `--level` | 清理层级 1/2/3 | 无（交互选择） |
| `--all` | 执行全部层级 | 关闭 |
| `--age` | 临时文件保留天数 | 7 |
| `--analyze` | 仅空间分析 | 关闭 |

---

## 清理项目说明

### 第一层：完全安全（默认执行）

| 清理项 | 说明 |
|--------|------|
| Windows 临时文件 | `C:\Windows\Temp` 中的过期文件 |
| 用户临时文件 | `%TEMP%` 中的过期文件 |
| 缩略图缓存 | Windows 资源管理器缩略图缓存 |
| Windows 日志 | 超过 3 天的系统日志文件 |
| 内存转储 | 蓝屏崩溃转储文件 |
| 回收站 | 清空回收站 |
| 错误报告 | Windows 错误报告存档 |

### 第二层：低风险（需确认）

| 清理项 | 说明 |
|--------|------|
| Windows Update 缓存 | 已安装更新的安装包缓存 |
| 旧 Windows 安装 | `C:\Windows.old` 系统升级残留 |
| DISM 组件清理 | WinSxS 组件存储瘦身（官方命令） |
| Delivery Optimization | P2P 更新分发缓存 |
| Windows 预取 | 超过 30 天的程序预取缓存 |
| DNS 缓存 | 刷新 DNS 解析缓存 |

### 第三层：需谨慎（明确告知风险）

| 清理项 | 说明 | 风险 |
|--------|------|------|
| 浏览器缓存 | Chrome/Edge/Firefox 缓存 | 网页需重新加载 |
| npm 缓存 | Node.js 包管理器缓存 | 重新安装需重新下载 |
| pip 缓存 | Python 包管理器缓存 | 重新安装需重新下载 |
| Conda 缓存 | Anaconda/Miniconda 包缓存 | 可能较大 |
| NuGet 缓存 | .NET 包管理器缓存 | 重新安装需重新下载 |

---

## 项目结构

```
CDiskCleaner/
├── main.py            # 入口文件，菜单与流程控制
├── scanner.py         # 扫描引擎，识别可清理项目
├── cleaner.py         # 清理引擎，执行安全删除
├── analyzer.py        # 空间分析器（只读）
├── config.py          # 配置常量，路径和安全规则
├── utils.py           # 工具函数，权限检查与日志
├── requirements.txt   # Python 依赖
├── todo.md            # 开发进度
├── logs/              # 运行日志目录
└── README.md          # 本文件
```

---

## 常见问题

### Q: 模拟模式和真正执行有什么区别？
**A:** 模拟模式（默认）只会扫描并列出可以清理的文件和预计释放空间，不会删除任何文件。加上 `--execute` 参数后才会真正执行删除操作，且会在删除前要求你手动确认。

### Q: 会不会误删重要文件？
**A:** 不会。工具内置了多层安全检查：禁止删除系统文件（.dll/.sys/.exe 等）、禁止操作核心系统目录（System32/WinSxS/Program Files）、保护用户个人文件夹（桌面/文档/图片等）。每个文件删除前都会经过路径和扩展名双重校验。

### Q: 提示"需要管理员权限"怎么办？
**A:** 右键点击「命令提示符」或「PowerShell」，选择「以管理员身份运行」，然后再执行 `python main.py`。

### Q: 清理后系统会不会出问题？
**A:** 第一层清理项是完全安全的，Windows 会自动重建这些临时文件和缓存。第二层和第三层会在执行前明确提示风险，由你自行决定。

### Q: 日志文件在哪里？
**A:** 在项目目录下的 `logs/` 文件夹中，文件名格式为 `cleanup_YYYYMMDD_HHMMSS.log`，记录了每次运行的完整操作记录。

### Q: 支持定时自动清理吗？
**A:** 目前不支持内置定时功能，但可以配合 Windows 任务计划程序实现。例如：
```bash
python main.py --level 1 --execute --age 30
```

---

## 许可证

MIT License
