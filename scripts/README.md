# 脚本用法

三个脚本都是**零依赖**（只用 Python 标准库）、**不联网**、**不修改包内文件**。
Python 3.8+ 即可，不需要安装任何第三方包。

| 脚本 | 作用 | 会写磁盘吗 |
|---|---|---|
| `check_miniprogram.py` | 体检一个**小程序项目** | 否（只读） |
| `doctor.py` | 体检**本包自身** | 否（只读） |
| `install.py` | 把本包安装到专家目录 | 是（仅目标目录） |

---

## check_miniprogram.py —— 小程序项目体检

```bash
python scripts/check_miniprogram.py <项目目录>
python scripts/check_miniprogram.py <项目目录> --json
```

**检查项**

| 码 | 检查内容 | 为什么值得查 |
|---|---|---|
| `W-301` | `app.json` 的 `pages` 注册 vs 实际 `.wxml`/`.js` 文件 | 白屏与「page not found」的头号原因 |
| `W-302` | JSON 注释、尾逗号、解析错误 | 小程序 JSON 不支持注释，一行 `//` 直接编译失败 |
| `W-303` | WXML 标签未闭合 / 错配 | 渲染异常且报错信息往往指不到根因 |
| `W-304` | 疑似硬编码的 AppSecret / 密钥 / 私钥 | 泄漏风险，且换环境必须改代码 |
| `W-305` | `tabBar` 路径是否在 `pages` 中、是否带前导斜杠 | 底部导航点不动 |
| `W-401` | `wx.cloud.init` 是否传 `env`、`cloudfunctionRoot` 是否配置 | 「本地好使、线上报错」的经典根因 |

**退出码**：`0` 无 ERROR / `1` 有 ERROR / `2` 用法错误。可直接接进 CI。

**输出示例**

```
检查目录：/path/to/account-book

[ERROR] 2 项
  [W-301] pages/missing/missing: 已注册但缺少 .wxml 文件
  [W-401] app.js: wx.cloud.init 未传 env —— 多环境时会连到默认环境且线上报错

合计：2 ERROR / 0 WARN
```

**已知边界**（不掩饰）

- WXML 检查基于标签配对，**不做 WXML 语义校验**（`wx:for` 的 `item` 命名、表达式语法是否正确不查）
- 不执行 JS，因此查不出运行时错误
- 只做「配对与注册」这类结构性问题，不判断业务逻辑
- `VOID_TAGS` 白名单覆盖常见自闭合标签，若用了自定义组件且写法非常规，可能出现 W-303 误报，按需忽略

---

## doctor.py —— 本包自身体检

```bash
python scripts/doctor.py
python scripts/doctor.py --json
```

11 项检查，其中 4 项是**防回归断言**（专门用来防止 v1.0.1 那批配置不一致再次出现）：

| 码 | 检查 |
|---|---|
| `D01` | 必需文件齐全（18 个关键文件） |
| `D02` | 四个 SKILL.md 都有 frontmatter 且含 name / description |
| `D03` | 根 SKILL.md 的 version 与 plugin.json 的 version **一致** |
| `D04` | 署名统一为 `莫扎特.AI` |
| `D05` | plugin.json 的 `skills` 列表与 `skills/` 实际子目录**一一对应** |
| `D06` | `avatar` 字段未指向不存在的文件 |
| `D07` | 文档里出现的 `skills/…`、`scripts/…` 路径**全部真实存在** |
| `D08` | 文档相对链接无死链 |
| `D09` | 无 `register_expert` / `package_expert` 这类幽灵脚本引用 |
| `D10` | frontmatter 的 `tags` 是内联数组（块列表符号解析器不认） |
| `D11` | 三个捆绑技能都在 Agent 定义的 `skills` 数组里登记 |

---

## install.py —— 安装到专家目录

```bash
python scripts/install.py --dry-run     # 先看计划
python scripts/install.py               # 执行
python scripts/install.py --dest <目录>  # 自定义目标
python scripts/install.py --force       # 覆盖已存在的目标
```

**安全约束**

- 目标已存在时**默认拒绝**，需要 `--force` 才覆盖（避免抹掉你本地做的改动）
- 拒绝安装到盘根与用户主目录（这类位置会污染系统）
- 复制后逐个校验 18 个关键文件，缺任何一个都会明确报错
- 复制时自动跳过 `__pycache__` / `*.pyc` / `.DS_Store`

**默认目标**

```
~/.workbuddy/plugins/marketplaces/my-experts/plugins/wx-miniprogram-dev/
```

---

## 常见问题

**Q：需要先装什么？**
不需要。Python 3.8+ 自带标准库足够。不需要 `pip install`。

**Q：会联网吗？**
不会。三个脚本都不发任何网络请求。

**Q：`check_miniprogram.py` 报的 WARN 要修吗？**
WARN 属于「规范建议」，不阻塞交付。例如页面文件存在但未注册，可能是有意保留的废弃页面——确认后可忽略。ERROR 必须修。

**Q：可以把 `check_miniprogram.py` 单独拿出来放进我的项目吗？**
可以，脚本不依赖包内其他文件。放进项目后建议改名到 `tools/` 下，避免与小程序目录混淆。

**Q：检查结果和开发者工具报的不一致？**
以开发者工具为准。脚本只做静态结构检查，不做编译与运行。两者不一致时，把脚本输出贴出来，说明它的规则需要修。
