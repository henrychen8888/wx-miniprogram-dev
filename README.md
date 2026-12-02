# Hy小程序开发（wx-miniprogram-dev）

> 出品：莫扎特.AI ｜ 版本 1.1.0

承接微信小程序完整开发流程的 Agent：需求澄清 → 资质预检 → 技术选型 → 代码生成 → 云服务对接 → 发布审核辅助。先确认再动手，不越资质边界。

## 类型

Agent 型（单个 AI 专家）

## 功能

- **需求结构化**：把模糊想法拆成页面清单、页面流程和数据流（捆绑技能 `requirement-structuring`）
- **代码生成与校验**：微信原生语法（WXML / WXSS / JS / JSON），输出前自查语法与页面注册；项目已落盘时可直接跑 `scripts/check_miniprogram.py`
- **云服务对接**：微信云开发的数据库、存储、云函数初始化与调用（捆绑技能 `wechat-cloud-bootstrap`）
- **合规检查**：捆绑技能 `miniprogram-compliance-check`，核对主体类型与服务类目匹配度，提醒 AppID、ICP 备案、隐私协议等前置条件
- **长期记忆**：`MEMORY.md` 记忆层，每次对话先读，纠正点持续沉淀
- **知识库**：`skills/miniprogram-compliance-check/references/wechat-platform-rules.md` 平台硬约束速查 + `skills/miniprogram-compliance-check/templates/project-profile.md` 项目档案模板

## 使用示例

- 我想做一个小程序，帮我从需求梳理开始，先别急着写代码
- 帮我生成带微信登录和云数据库的项目骨架
- 帮我检查小程序发布前的资质、类目和审核要点
- 我这个小程序目录你帮我体检一下，看有没有注册漏了、JSON 写错了

## 附带脚本（零依赖，仅用 Python 标准库）

| 脚本 | 用途 |
|---|---|
| `scripts/check_miniprogram.py` | 体检一个小程序项目：`app.json` 页面注册 vs 实际四件套、tabBar 路径有效性、JSON 尾逗号/注释、WXML 标签闭合、硬编码密钥扫描 |
| `scripts/doctor.py` | 体检本包自身：文件完整性、frontmatter 齐全性、文档引用路径存在性、版本号一致性 |
| `scripts/install.py` | 复制到专家目录，支持 `--dry-run` 预演；目标已存在默认拒绝覆盖，需 `--force` |

用法见 `scripts/README.md`。三个脚本都不联网、不写包内文件。

## 头像

**本包未内置头像**（上一版 README 与包结构都写过 `avatars/expert.png`，但包里没有该目录，`plugin.json` 的 `avatar` 字段是断链，v1.1.0 已删除该字段）。需要自定义头像时在专家中心上传，规格：PNG 或 JPG，512×512 px，单张不超过 500KB。

## 安装

### 方式一：脚本安装（推荐）

```bash
python scripts/install.py --dry-run     # 先预演，看清会复制哪些文件到哪
python scripts/install.py               # 确认后执行
```

默认目标是 `<用户目录>/.workbuddy/plugins/marketplaces/my-experts/plugins/wx-miniprogram-dev/`，
可用 `--dest <目录>` 覆盖。目标目录已存在时默认拒绝覆盖，加 `--force` 才会先删后拷；
脚本拒绝安装到盘根与用户主目录，避免误删。

### 方式二：手动复制

把整个包目录复制到：

```
<用户目录>/.workbuddy/plugins/marketplaces/my-experts/plugins/wx-miniprogram-dev/
```

（Windows 下 `<用户目录>` 通常是 `C:\Users\<你的用户名>`）

复制完跑一次自检确认完整：

```bash
python scripts/doctor.py
```

## 打包分享

先清掉运行产生的缓存，再压缩（`__pycache__` 与 `*.pyc` 打进去会让平台侧文件类型校验失败）：

```bash
find . -name '__pycache__' -type d -exec rm -rf {} +   # Git Bash / macOS；Windows 资源管理器可手动删
python -c "import shutil; shutil.make_archive('wx-miniprogram-dev', 'zip', '.', '.')"
```

（上一版此处写的是 `python3 scripts/package_expert.py <expert-dir>`，但包内从来没有这个脚本。v1.1.0 起改为可直接执行的命令，不再引用不存在的文件。）

## 包结构

```
wx-miniprogram-dev/
├── SKILL.md
├── README.md
├── MEMORY.md
├── FAQ.md
├── EXAMPLES.md
├── TROUBLESHOOTING.md
├── TECH-CHOICES.md
├── agents/wx-miniprogram-dev.md
├── scripts/{check_miniprogram.py, doctor.py, install.py, README.md}
├── skills/
│   ├── requirement-structuring/SKILL.md
│   ├── wechat-cloud-bootstrap/SKILL.md
│   └── miniprogram-compliance-check/
│       ├── SKILL.md
│       ├── references/wechat-platform-rules.md
│       └── templates/project-profile.md
└── .codebuddy-plugin/plugin.json
```

## 变更记录

### 1.1.0

- 显示名：小程序开发搭档 → **Hy小程序开发**（英文 Mini Program Dev Partner → Hy Mini Program Dev）；署名统一为 **莫扎特.AI**
- 修 `plugin.json` 版本号 `1.0.0` 与 SKILL.md `1.0.1` 不一致
- 修 `plugin.json` 的 `author.name` 误写为用户昵称「莫扎特 ETH」
- 删 `plugin.json` 的断链 `avatar: avatars/expert.png`；README 头像说明改为「未内置」
- 修 Agent 定义 `skills` 数组漏登记 `wechat-cloud-bootstrap`（导致第 5 阶段云开发对接可能找不到承接方）
- 修 3 处文档引用不存在的 `scripts/register_expert.py`、`scripts/package_expert.py`
- 修 5 处知识库路径简写（`templates/…`、`references/…`）导致按路径找不到文件
- 给 `skills/miniprogram-compliance-check/SKILL.md` 补 YAML frontmatter（另两个捆绑技能都有，唯独它没有）
- 新增 `FAQ.md`（集中问答 + 反模式表）、`EXAMPLES.md`（4 组端到端示范）、`TROUBLESHOOTING.md`（错误码 + 8 类故障）、`TECH-CHOICES.md`（选型对比 + 复杂项目规划）
- 新增 3 个可运行脚本；新增「多意图优先级」「能力路由」「降级矩阵」「云开发最小实现」四节

### 1.0.1

- 修正技能路由：微信云开发走本包 `wechat-cloud-bootstrap`，不再误指系统技能 `cloud-service`

---

*本包为静态快照，不含采集或自动更新机制。平台规则（类目清单、免费额度、审核标准）以微信官方文档为准。*
