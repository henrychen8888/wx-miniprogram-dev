#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""小程序项目自检。

零依赖，仅用 Python 标准库。检查微信原生小程序项目的高频低级错误：

    W-301  页面已注册但文件缺失 / 文件存在但未注册
    W-302  JSON 含注释或尾逗号
    W-303  WXML 标签未闭合或错配
    W-304  疑似硬编码密钥
    W-305  tabBar 路径不在 pages 中
    W-401  project.config.json 缺 cloudfunctionRoot 或 app.js 未传 env

用法：
    python scripts/check_miniprogram.py <项目目录>
    python scripts/check_miniprogram.py <项目目录> --json

退出码：0 = 无 ERROR；1 = 存在 ERROR；2 = 用法错误。
"""

import json
import re
import sys
from pathlib import Path

ERRORS = []
WARNS = []
JSON_CACHE = {}

# 常见自闭合标签：出现在未闭合集合里不算错，避免误报
VOID_TAGS = {
    "input", "image", "img", "icon", "progress", "switch", "slider",
    "radio", "checkbox", "import", "include", "wxs", "template",
}

TAG_RE = re.compile(
    r"<!--.*?-->"
    r"|<\s*/\s*([A-Za-z0-9_\-]+)\s*>"
    r"|<\s*([A-Za-z0-9_\-]+)((?:[^<>\"']|\"[^\"]*\"|'[^']*')*?)(/?)\s*>",
    re.S,
)

SECRET_PATTERNS = [
    (re.compile(r"appsecret\s*[:=]\s*['\"][0-9a-zA-Z]{16,}['\"]", re.I), "疑似 AppSecret 硬编码"),
    (re.compile(r"appsecret\s*[:=]\s*[0-9a-f]{16,}", re.I), "疑似 AppSecret 硬编码"),
    (re.compile(r"(?:secret|secretkey|secret_key)\s*[:=]\s*['\"][0-9a-zA-Z_\-]{16,}['\"]", re.I), "疑似 secret 硬编码"),
    (re.compile(r"\bAKID[0-9A-Za-z]{13,}\b"), "疑似腾讯云 SecretId"),
    (re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"), "疑似 OpenAI 风格 API Key"),
    (re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"), "私钥内容"),
]


def err(code, where, msg):
    ERRORS.append((code, str(where), msg))


def warn(code, where, msg):
    WARNS.append((code, str(where), msg))


def read_text(path):
    return path.read_text(encoding="utf-8", errors="replace")


def rel(path, root):
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def scan_json(text):
    """单遍扫描，返回 [(line, kind, detail)]，kind ∈ {comment, trailing_comma}。

    不依赖剥离字符串后的近似判断 —— 那种做法会把 `"a": "b"}` 压成 `: }` 造成误报。
    """
    problems = []
    i, n = 0, len(text)
    line = 1
    in_str = False
    quote = ""
    depth = 0
    last_sig = ""       # 最近一个非空白、非字符串字符
    line_of_last = 1

    while i < n:
        ch = text[i]

        if ch == "\n":
            line += 1
            i += 1
            continue

        if in_str:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                in_str = False
                # 字符串也是一个「值」，必须刷新 last_sig，
                # 否则 `["a", "b"]` 里逗号后面跟的是字符串、`]` 会被误判成尾逗号
                last_sig = '"'
                line_of_last = line
            i += 1
            continue

        if ch in "\"'":
            in_str = True
            quote = ch
            i += 1
            continue

        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            problems.append((line, "comment", "// 行注释"))
            while i < n and text[i] != "\n":
                i += 1
            continue

        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            problems.append((line, "comment", "/* */ 块注释"))
            j = text.find("*/", i + 2)
            if j == -1:
                i = n
            else:
                line += text[i:j + 2].count("\n")
                i = j + 2
            continue

        if ch.isspace():
            i += 1
            continue

        if ch in "{[":
            depth += 1
        elif ch in "}]":
            depth -= 1
            if last_sig == ",":
                problems.append((line_of_last, "trailing_comma",
                                 f"第 {line_of_last} 行的逗号后面直接是 {ch}"))

        last_sig = ch
        line_of_last = line
        i += 1

    return problems


def check_json_syntax(path, root):
    key = str(path)
    if key in JSON_CACHE:          # 同一文件只报一次，避免重复噪声
        return JSON_CACHE[key]

    JSON_CACHE[key] = None
    text = read_text(path)
    problems = scan_json(text)

    for line, kind, detail in problems:
        err("W-302", rel(path, root), f"第 {line} 行：{detail}")

    if any(k == "comment" for _, k, _ in problems):
        return None

    try:
        JSON_CACHE[key] = json.loads(text)
    except json.JSONDecodeError as e:
        err("W-302", rel(path, root), f"JSON 解析失败：第 {e.lineno} 行 {e.msg}")
    return JSON_CACHE[key]


def check_wxml(path, root):
    text = read_text(path)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    stack = []
    for m in TAG_RE.finditer(text):
        close_name, open_name, _attrs, self_close = m.group(1), m.group(2), m.group(3), m.group(4)
        if close_name:
            name = close_name.lower()
            if stack and stack[-1][0] == name:
                stack.pop()
            else:
                # 与栈顶不匹配：尝试在栈中找到并弹出中间项（同时报错）
                idx = next((i for i in range(len(stack) - 1, -1, -1) if stack[i][0] == name), None)
                if idx is None:
                    warn("W-303", rel(path, root), f"多余的闭合标签 </{name}>")
                else:
                    unclosed = [t[0] for t in stack[idx + 1:]]
                    err("W-303", rel(path, root),
                        f"</{name}> 前有未闭合标签：{', '.join('<' + u + '>' for u in unclosed)}")
                    del stack[idx:]
        elif open_name:
            name = open_name.lower()
            if self_close or name in VOID_TAGS:
                continue
            stack.append((name, m.start()))
    if stack:
        names = [t[0] for t in stack]
        err("W-303", rel(path, root), f"文件结束时仍未闭合：{', '.join('<' + n + '>' for n in names[:5])}")


def check_secrets(path, root):
    text = read_text(path)
    for pattern, label in SECRET_PATTERNS:
        if pattern.search(text):
            err("W-304", rel(path, root), f"{label} —— 请改为占位符或环境注入")


def collect_pages(app_json, root):
    pages = app_json.get("pages") or []
    if not isinstance(pages, list) or not pages:
        err("W-301", rel(root / "app.json", root), "pages 为空或不是数组")
        return []
    return [p for p in pages if isinstance(p, str)]


def check_pages(pages, root):
    registered = set()
    for page in pages:
        base = root / page
        registered.add(page)
        wxml = base.with_suffix(".wxml")
        js = base.with_suffix(".js")
        if not wxml.is_file():
            err("W-301", page, "已注册但缺少 .wxml 文件")
        if not js.is_file():
            err("W-301", page, "已注册但缺少 .js 文件")

    pages_dir = root / "pages"
    if pages_dir.is_dir():
        for f in sorted(pages_dir.rglob("*.wxml")):
            rel_page = f.relative_to(root).with_suffix("").as_posix()
            if rel_page not in registered:
                warn("W-301", rel_page, "存在页面文件但未在 app.json 的 pages 中注册")


def check_tabbar(app_json, pages, root):
    tabbar = app_json.get("tabBar")
    if not isinstance(tabbar, dict):
        return
    lst = tabbar.get("list") or []
    if not isinstance(lst, list):
        err("W-305", "app.json", "tabBar.list 不是数组")
        return
    if not (2 <= len(lst) <= 5):
        warn("W-305", "app.json", f"tabBar.list 有 {len(lst)} 项，常规为 2–5 项")
    for item in lst:
        if not isinstance(item, dict):
            continue
        path = item.get("pagePath", "")
        if not path:
            err("W-305", "app.json", "tabBar 项缺少 pagePath")
            continue
        if path.startswith("/"):
            err("W-305", "app.json", f"tabBar 路径不应带前导斜杠：{path}")
            continue
        if path not in pages:
            err("W-305", "app.json", f"tabBar 路径不在 pages 中：{path}")


def check_cloud(root):
    app_js = root / "app.js"
    cfg = root / "project.config.json"
    has_cloud_dir = (root / "cloudfunctions").is_dir()

    if app_js.is_file():
        text = read_text(app_js)
        if "wx.cloud.init" in text:
            m = re.search(r"wx\.cloud\.init\s*\(([^)]*)\)", text, re.S)
            if m and "env" not in m.group(1):
                err("W-401", "app.js", "wx.cloud.init 未传 env —— 多环境时会连到默认环境且线上报错")

    if has_cloud_dir:
        if not cfg.is_file():
            err("W-401", "project.config.json", "存在 cloudfunctions/ 但缺少 project.config.json")
        else:
            data = check_json_syntax(cfg, root)
            if isinstance(data, dict) and not data.get("cloudfunctionRoot"):
                err("W-401", "project.config.json",
                    "存在 cloudfunctions/ 但未配置 cloudfunctionRoot")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    as_json = "--json" in sys.argv[1:]

    if len(args) != 1:
        print("用法：python scripts/check_miniprogram.py <项目目录> [--json]", file=sys.stderr)
        return 2

    root = Path(args[0]).expanduser().resolve()
    if not root.is_dir():
        print(f"目录不存在：{root}", file=sys.stderr)
        return 2

    app_json_path = root / "app.json"
    pages = []
    app_json = {}

    if not app_json_path.is_file():
        err("W-301", "app.json", "缺少 app.json，这不是一个微信原生小程序项目根目录")
    else:
        app_json = check_json_syntax(app_json_path, root) or {}
        if isinstance(app_json, dict) and "pages" in app_json:
            pages = collect_pages(app_json, root)
            check_pages(pages, root)
            check_tabbar(app_json, pages, root)

    for f in sorted(root.rglob("*.json")):
        if "node_modules" in f.parts:
            continue
        if f == app_json_path:
            continue
        check_json_syntax(f, root)

    for f in sorted(root.rglob("*.wxml")):
        if "node_modules" in f.parts:
            continue
        check_wxml(f, root)

    for f in sorted(list(root.rglob("*.js")) + list(root.rglob("*.json")) + list(root.rglob("*.wxml"))):
        if "node_modules" in f.parts or f.suffix == ".min.js":
            continue
        check_secrets(f, root)

    check_cloud(root)

    if as_json:
        print(json.dumps(
            {
                "root": str(root),
                "errors": [{"code": c, "where": w, "message": m} for c, w, m in ERRORS],
                "warnings": [{"code": c, "where": w, "message": m} for c, w, m in WARNS],
            },
            ensure_ascii=False, indent=2))
    else:
        print(f"检查目录：{root}")
        if ERRORS:
            print(f"\n[ERROR] {len(ERRORS)} 项")
            for c, w, m in ERRORS:
                print(f"  [{c}] {w}: {m}")
        if WARNS:
            print(f"\n[WARN] {len(WARNS)} 项")
            for c, w, m in WARNS:
                print(f"  [{c}] {w}: {m}")
        if not ERRORS and not WARNS:
            print("\n全部通过：未发现页面注册、JSON 语法、WXML 标签、密钥泄漏问题。")
        else:
            print(f"\n合计：{len(ERRORS)} ERROR / {len(WARNS)} WARN")
            if ERRORS:
                print("提示：ERROR 必须修复后再交付；修法见 TROUBLESHOOTING.md 对应错误码。")

    return 1 if ERRORS else 0


if __name__ == "__main__":
    sys.exit(main())
