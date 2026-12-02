#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""安装本专家包到 WorkBuddy 专家目录。

零依赖，仅用 Python 标准库。安全约束：

  * 默认拒绝覆盖已存在的目标（需显式 --force）
  * 拒绝安装到盘根、用户主目录、以及它们的直接父级
  * 复制后逐项自校验，校验不过则明确报错（不回滚删除用户的旧目录）
  * --dry-run 只打印计划，不写磁盘

用法：
    python scripts/install.py --dry-run
    python scripts/install.py
    python scripts/install.py --dest <目录>
    python scripts/install.py --force

退出码：0 = 成功（或 dry-run 计划正常）；1 = 失败；2 = 用法错误。
"""

import argparse
import os
import shutil
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
PKG_NAME = "wx-miniprogram-dev"

VERIFY_FILES = [
    "SKILL.md",
    "README.md",
    "MEMORY.md",
    "FAQ.md",
    "EXAMPLES.md",
    "TROUBLESHOOTING.md",
    "TECH-CHOICES.md",
    "agents/wx-miniprogram-dev.md",
    "scripts/check_miniprogram.py",
    "scripts/doctor.py",
    "scripts/install.py",
    "scripts/README.md",
    "skills/requirement-structuring/SKILL.md",
    "skills/wechat-cloud-bootstrap/SKILL.md",
    "skills/miniprogram-compliance-check/SKILL.md",
    "skills/miniprogram-compliance-check/references/wechat-platform-rules.md",
    "skills/miniprogram-compliance-check/templates/project-profile.md",
    ".codebuddy-plugin/plugin.json",
]

IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", "Thumbs.db")


def default_dest():
    return Path.home() / ".workbuddy" / "plugins" / "marketplaces" / "my-experts" / "plugins" / PKG_NAME


def is_dangerous(path):
    p = path.resolve()
    anchors = {Path(p.anchor).resolve(), Path.home().resolve()}
    if p in anchors:
        return True
    # 允许 X:\ 之外，但拒绝盘根的直接子级（如 C:\Users、C:\Windows）
    try:
        if p.parent == Path(p.anchor):
            return True
    except OSError:
        pass
    return False


def human_size(path):
    total = 0
    for root, _dirs, files in os.walk(path):
        for f in files:
            try:
                total += (Path(root) / f).stat().st_size
            except OSError:
                pass
    if total < 1024:
        return f"{total} B"
    if total < 1024 * 1024:
        return f"{total / 1024:.1f} KB"
    return f"{total / 1024 / 1024:.1f} MB"


def count_files(path):
    """统计会被真正复制的文件数（跳过 __pycache__ / *.pyc / .DS_Store / Thumbs.db）。"""
    total = 0
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for f in files:
            if f.endswith(".pyc") or f in (".DS_Store", "Thumbs.db"):
                continue
            total += 1
    return total


def main():
    ap = argparse.ArgumentParser(description="安装 Hy小程序开发 专家包")
    ap.add_argument("--dest", help="目标目录（默认 ~/.workbuddy/plugins/marketplaces/my-experts/plugins/wx-miniprogram-dev）")
    ap.add_argument("--force", action="store_true", help="目标已存在时先删除再复制")
    ap.add_argument("--dry-run", action="store_true", help="只打印计划，不写磁盘")
    args = ap.parse_args()

    dest = Path(args.dest).expanduser().resolve() if args.dest else default_dest().resolve()
    src_files = count_files(PKG)

    print(f"源目录：{PKG}  ({src_files} 个文件, {human_size(PKG)})")
    print(f"目标：  {dest}")

    if is_dangerous(dest):
        print("\n[拒绝] 目标目录是盘根或用户主目录，这类位置安装会污染系统。请用 --dest 指定具体子目录。",
              file=sys.stderr)
        return 1

    exists = dest.exists()

    if args.dry_run:
        print(f"\n[dry-run] 目标当前状态：{'已存在' if exists else '不存在'}")
        if exists:
            print("[dry-run] 正式安装会被拒绝（默认不覆盖）。确认覆盖需加 --force，它会先删除整个目标目录。")
        else:
            print("[dry-run] 将会创建该目录。")
        print(f"[dry-run] 复制 {src_files} 个文件（跳过 __pycache__ / *.pyc / .DS_Store）")
        print(f"[dry-run] 复制后校验 {len(VERIFY_FILES)} 个关键文件")
        print("\n未写入任何文件。去掉 --dry-run 即执行。")
        return 0

    if exists and not args.force:
        print(f"\n[拒绝] 目标已存在：{dest}")
        print("       默认不覆盖，避免抹掉你已做的本地修改。确认要覆盖请加 --force。")
        print("       只想看会复制什么，用 --dry-run。")
        return 1

    try:
        if exists:
            print(f"\n[--force] 删除已存在的目标：{dest}")
            shutil.rmtree(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(PKG, dest, ignore=IGNORE)
    except OSError as e:
        print(f"\n[失败] 复制出错：{e}", file=sys.stderr)
        return 1

    print(f"\n已复制到：{dest}")

    missing = [f for f in VERIFY_FILES if not (dest / f).is_file()]
    if missing:
        print(f"\n[失败] 复制后校验不通过，缺少 {len(missing)} 个文件：", file=sys.stderr)
        for f in missing:
            print(f"  - {f}", file=sys.stderr)
        print("请重新复制，或检查源包是否完整（python scripts/doctor.py）。", file=sys.stderr)
        return 1

    print(f"[校验] {len(VERIFY_FILES)} 个关键文件全部到位")
    print(f"[校验] 目标共 {count_files(dest)} 个文件，{human_size(dest)}")
    print("\n下一步：在 WorkBuddy 专家中心刷新列表，即可看到「Hy小程序开发」。")
    print("重复安装前建议先跑 python scripts/doctor.py 确认源包完整。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
