#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""专家包自检：检查本包自身是否完整、配置是否自相矛盾。

零依赖，仅用 Python 标准库。检查项：

    D01  必需文件齐全
    D02  四个 SKILL.md 都有 frontmatter 且含 name / description
    D03  根 SKILL.md 的 version 与 plugin.json 的 version 一致
    D04  plugin.json 可解析，author.name 为 莫扎特.AI
    D05  plugin.json 的 skills 列表与实际 skills/ 子目录一一对应
    D06  plugin.json 未引用不存在的 avatar
    D07  文档中出现的 skills/… scripts/… 路径全部真实存在
    D08  文档相对链接全部可达（无死链）
    D09  无残留的幽灵脚本引用（register_expert / package_expert）
    D10  frontmatter 的 tags 为内联数组（块列表符号不解析）
    D11  三个捆绑技能都在 Agent 定义的 skills 数组里登记

用法：
    python scripts/doctor.py
    python scripts/doctor.py --json

退出码：0 = 全通过；1 = 存在失败项。
"""

import json
import re
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent

RESULTS = []

REQUIRED = [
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

SKILL_FILES = [
    "SKILL.md",
    "skills/requirement-structuring/SKILL.md",
    "skills/wechat-cloud-bootstrap/SKILL.md",
    "skills/miniprogram-compliance-check/SKILL.md",
]

GHOST_REFS = ["register_expert", "package_expert"]
AVATAR_RE = re.compile(r"avatars/")

# 说明历史缺陷的句子会包含被禁止的字符串（如「修掉不存在的 register_expert」）。
# 这类行必须放过，否则要么误报、要么只能删掉有价值的变更记录。
HISTORY_MARKERS = ("上一版", "不存在", "幽灵", "已删", "已改为", "不再", "v1.0.1", "v1.0.0", "历史", "回归")


def is_history_line(line):
    return any(m in line for m in HISTORY_MARKERS)


def read(rel_path):
    p = PKG / rel_path
    if not p.is_file():
        return ""
    return p.read_text(encoding="utf-8", errors="replace")


def frontmatter(text):
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    block = text[3:end]
    fm = {}
    for line in block.splitlines():
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_\-]*)\s*:\s*(.*)$", line)
        if m:
            fm[m.group(1)] = m.group(2).strip()
    return fm


def ok(name, passed, detail=""):
    RESULTS.append({"check": name, "pass": bool(passed), "detail": detail})
    if not passed:
        print(f"[FAIL] {name}" + (f" —— {detail}" if detail else ""), file=sys.stderr)


def main():
    as_json = "--json" in sys.argv[1:]
    md_files = sorted(PKG.glob("*.md")) + sorted(PKG.glob("skills/**/*.md")) + sorted(PKG.glob("scripts/*.md"))

    # D01 必需文件
    missing = [p for p in REQUIRED if not (PKG / p).is_file()]
    ok("D01 必需文件齐全", not missing, f"缺少 {missing}")

    # D02 frontmatter
    bad_fm = []
    for rel in SKILL_FILES:
        fm = frontmatter(read(rel))
        if not fm.get("name") or not fm.get("description"):
            bad_fm.append(rel)
    ok("D02 四个 SKILL.md 均有 name/description", not bad_fm, f"缺 frontmatter：{bad_fm}")

    # D03 版本一致
    root_fm = frontmatter(read("SKILL.md"))
    try:
        plugin = json.loads(read(".codebuddy-plugin/plugin.json"))
    except json.JSONDecodeError as e:
        plugin = {}
        print(f"[FAIL] plugin.json 解析失败：{e}", file=sys.stderr)
    v_skill = root_fm.get("version", "")
    v_plugin = str(plugin.get("version", ""))
    ok("D03 版本号一致", v_skill and v_skill == v_plugin, f"SKILL.md={v_skill} / plugin.json={v_plugin}")

    # D04 author
    author = (plugin.get("author") or {}).get("name", "")
    ok("D04 署名正确", author == "莫扎特.AI", f"author.name={author!r}")

    # D05 skills 列表与目录一致
    declared = [Path(s).name for s in plugin.get("skills", [])]
    actual = sorted(p.name for p in (PKG / "skills").iterdir() if p.is_dir())
    ok("D05 plugin.json skills 与目录一致",
       sorted(declared) == actual, f"声明 {sorted(declared)} / 实际 {actual}")

    # D06 avatar
    avatar = plugin.get("avatar", "")
    ok("D06 avatar 未断链", not avatar or (PKG / avatar).is_file(), f"avatar={avatar}")

    # D07 文档里的 skills/… scripts/… 路径存在
    path_refs = []
    for p in md_files:
        text = read(p.relative_to(PKG).as_posix())
        for line in text.splitlines():
            if is_history_line(line):
                continue
            for m in re.finditer(r"`((?:skills|scripts|agents)/[A-Za-z0-9_\-./]+)`", line):
                path_refs.append((p.relative_to(PKG).as_posix(), m.group(1)))
    broken = [(src, ref) for src, ref in path_refs if not (PKG / ref.rstrip("/")).exists()]
    ok("D07 文档引用的包内路径都存在", not broken, f"{broken[:4]}")

    # D08 相对链接
    dead = []
    for p in md_files:
        text = read(p.relative_to(PKG).as_posix())
        for m in re.finditer(r"\]\(([^)#\s]+)\)", text):
            target = m.group(1)
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            if not (p.parent / target).exists():
                dead.append((p.relative_to(PKG).as_posix(), target))
    ok("D08 文档相对链接无死链", not dead, f"{dead[:4]}")

    # D09 幽灵脚本
    ghost = []
    for p in md_files:
        text = read(p.relative_to(PKG).as_posix())
        for line in text.splitlines():
            if is_history_line(line):
                continue
            for g in GHOST_REFS:
                if g in line:
                    ghost.append((p.relative_to(PKG).as_posix(), g))
    ok("D09 无幽灵脚本引用", not ghost, f"{ghost[:4]}")

    # D10 tags 内联
    tags_raw = root_fm.get("tags", "")
    ok("D10 tags 为内联数组", tags_raw.startswith("[") and tags_raw.endswith("]"), f"tags={tags_raw[:40]}")

    # D11 agent skills 登记齐全
    agent = read("agents/wx-miniprogram-dev.md")
    m = re.search(r"^skills:\s*\[(.*?)\]", agent, re.M)
    listed = [s.strip().strip("\"'") for s in m.group(1).split(",")] if m else []
    ok("D11 Agent 登记了全部捆绑技能",
       sorted(listed) == actual, f"agent={sorted(listed)} / 目录={actual}")

    failed = [r for r in RESULTS if not r["pass"]]

    if as_json:
        print(json.dumps({"package": str(PKG), "total": len(RESULTS),
                          "failed": len(failed), "results": RESULTS},
                         ensure_ascii=False, indent=2))
    else:
        print(f"包路径：{PKG}")
        for r in RESULTS:
            mark = "OK  " if r["pass"] else "FAIL"
            print(f"  [{mark}] {r['check']}" + (f"  ({r['detail']})" if r["detail"] and not r["pass"] else ""))
        print(f"\n合计 {len(RESULTS)} 项，通过 {len(RESULTS) - len(failed)}，失败 {len(failed)}")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
