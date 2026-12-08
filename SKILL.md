---
name: cpp-topic-tutor
description: 把一个 C/C++ 知识点（选题，如指针、地址、数组、引用、拷贝构造、文件读写等）加工成“我为同学解难题”风格的讲解包：带代码图的 Word 文档、可编译运行的示例程序、SVG 绘制的讲解图与 draw.io 架构图。当用户说“讲一下指针/数组/结构体”“做一个知识点讲解”“生成解难题那一期的格式”“要带代码的 Word + 可运行代码”时使用。
metadata:
  version: "2.0.0"
  language: "zh-CN"
  output: "docx + runnable demo + codeimg 代码图 + SVG 讲解图 + drawio 架构图"
---

# C++ 知识点讲解包

输入一个**知识点/选题**（不是一道题），输出一个文件夹：
**带代码图的 Word 文档** + **一个可编译运行的示例** + **配图**（代码图 / SVG 讲解图 / 架构图）。

## 何时使用

- 用户给出一个 C/C++ **知识点**：指针、数组、字符串、引用、拷贝构造、文件读写……
- 要做成“我为同学解难题”系列那种**分小节讲解 + 代码图 + 配图**的文章。
- 需要交付**可运行**的示例程序与**可直接打开的 Word**。

不适用：只求某个具体题目的一次性解答（那是“解题”，不是“知识点讲解”）。

## 核心原则

1. **正文不写客套章节**：没有“学习目标”，没有“知识结构”。开头只有本篇导读，随后直接进小节。
2. **代码一律是图**：所有代码片段与示例源码由 `codeimg` 技能渲染成 Carbon 风格高亮图（Word 里不贴等宽文本块）。
3. **其余配图一律是 SVG**：要点卡片、运行截图、说明卡由 `image_builder` 生成 `.svg` 再转 PNG，源文件留档在 `sources/`。
4. **只有架构图走 layout-engineer**：需要“哪个对象指向哪块内存”这类结构关系时才画，由 Layout Tree → draw.io → PNG，几何可复算、可回 draw.io 编辑。
5. **示例只给一个、练习只给两道**：一篇讲透一个例子 + 两个问题，比堆五个例子有效。
6. **失败不静默**：spec 非法、编译失败都非零退出；codeimg / layout-engineer 不可用时**显式降级并告警**，不假装成功。

## 快速开始

```bash
cp assets/templates/topic.json.tmpl my-topic.json
#    必填：topic / issue / series_no / overview / sections[] / demos[1] / exercises[2]
#    可选：architecture（需要架构图时）、id（自定义目录名）
bash scripts/solve.sh --spec my-topic.json --out out/
# 产物：out/<目录名>/{ 【栏目化文件名】.docx, images/, sources/, demos/, bin/, outputs/, report/ }
```

## 文档命名规则（栏目化）

标题与文件名都不是裸主题，而是套上栏目前缀。由 `topic` / `issue` / `series_no` 三个字段推导：

| 字段 | 含义 | 示例 |
|---|---|---|
| `topic` | 本期主题 | `拷贝构造与深浅拷贝` |
| `issue` | 专栏**总**期号 | `318` |
| `series_no` | C++ 系列第几期 | `22` |
| `column` | 栏目名，默认“我为同学解难题” | 一般不用改 |

推导结果：

| 用途 | 结果 |
|---|---|
| Word **大标题**（`doc_title`） | `【我为同学解难题|第 318 期】C++程序设计 拷贝构造与深浅拷贝` |
| **文件名**（`title` → `file_name`） | `【我为同学解难题|第 318 期】C++程序设计 拷贝构造与深浅拷贝 第 22 期.docx` |
| 目录名（`slug`） | 默认同文件名；给 `id` 时用 `id` |

- `issue` 写成 `318` / `"318"` / `"第 318 期"` 都行，统一成纯数字。
- **不填期号不会报错**，标题会留占位 `第 X 期`——不猜期号，猜错比留空更糟。
- 大标题**不带**末尾“第 22 期”（那段是文件名的一部分，避免标题过长折行）。
- 文件名里的空格转 `-`，`【】|` 等全角符号保留，可直接给 Word 用户看。

## 工作流（5 步）

| 步骤 | 动作 | 脚本 | 产物 |
|---|---|---|---|
| 1 | 把知识点写成 spec | 人工 + `assets/templates/topic.json.tmpl` | `topic.json` |
| 2 | 校验 spec（示例=1、练习=2） | `scripts/lib/spec.py` | 规范化 spec |
| 3 | 编译并运行那一个示例 | `scripts/lib/runner.py` | `bin/`、`outputs/`、`report/` |
| 4 | 出图：代码图 / SVG / 架构图 | `scripts/gen_images.py` + `lib/codeimg_bridge.py` + `lib/arch_builder.py` | `images/`、`sources/` |
| 5 | 生成 Word、打包 | `scripts/gen_docx.py`、`scripts/package.sh` | `<slug>.docx`、`<slug>.zip` |

编排入口：`scripts/solve.sh`。

## 格式规范（硬性）

| 元素 | 规格 |
|---|---|
| **正文** | 宋体，小四（12pt），**首行缩进 2 字符**，1.5 倍行距 |
| **标题** | 宋体，**三号（16pt）**，**顶格（无缩进）**，加粗（含文档大标题与各级小标题） |
| **文末落款** | 正文最后固定两行：`作者：` / `审核：`（取自 `spec.author`、`spec.reviewer`，未填留冒号可手签） |
| 图片 | 居中 14cm，**不加图注** |
| 文字颜色 | **一律纯黑**，不用彩色或灰色 |
| 装饰 | **无底纹、无斜体、无下划线、无表格** |
| 引号 | 用中文双引号 `“”`，不用日文引号 `「」` |

实现要点：首行缩进同时写 `w:firstLineChars=200`（按字符，随字号自适应）与 `firstLine`（twip 兜底）；
标题显式写 `firstLineChars=0`，否则会继承正文缩进、破坏“顶格”。

## 配图分工（不要混用）

| 图 | 谁画 | 产物 | 为什么 |
|---|---|---|---|
| 代码片段 / 示例源码 | **codeimg** 技能 | `sec-*-code.png`、`demo-*-code.png` | 语法高亮必须真分词（Shiki），自研正则必错 |
| 要点卡片 / 运行截图 / 说明卡 | 本地 **SVG** → cairosvg | `99-summary.png`、`demo-*.png` 等 | 矢量为源、文字排版交给渲染器、可 diff |
| 架构图（对象→内存、模块调用关系） | **layout-engineer** 技能 | `arch-*.png` + `.drawio` + `.layout-tree.json` | 几何集中在 Layout Tree，可校验、可重画、可回 draw.io 编辑 |

## 导航

- 总览与产物结构：`references/01-overview.md`
- spec 字段与流程：`references/02-workflow.md`
- Word 排版规范：`references/03-docx-style-guide.md`
- 配图规范（三类图的边界）：`references/04-image-generation.md`
- 排错：`references/troubleshooting.md`
- 进阶：`references/advanced/01-advanced-usage.md`、`references/advanced/02-batch-mode.md`
- 真实选题示例：`examples/input/copy_topic.json`（拷贝构造与深浅拷贝，含架构图）

## 关键规则

- `topic` / `issue` / `series_no` 决定标题与文件名，见上节；`title` 不必手写，会自动生成。
- `sections` 每节都要有 `heading` 和 `body`（或 `code`）。
- `demos` **恰好 1 个**，`code` 必须是完整可编译程序（含 `#include` 与 `main`）。
- `exercises` **恰好 2 道**。
- `architecture` 可选：不写就不出版块；写了要保证 `edges.from/to` 指向已声明的 item `id`。
- 代码行宽 ≤ 76 列（codeimg 超宽会缩字号，但缩到 9px 仍放不下就会顶出版心）。
- 讲解顺序：先概念 → 再语法 → 再示例 → 最后易错点/小结。
- 正文小四宋体、首行缩进 2 字符；所有标题三号加粗顶格；文末必须有“作者：”“审核：”两行。
- 全文纯黑、无底纹、无斜体下划线、无表格、图片不加图注；引号一律中文双引号。

## 自检

```bash
python3 scripts/lib/check_env.py   # 环境（含 codeimg / layout-engineer / cairosvg）
bash tests/test_pipeline.sh        # 端到端
python3 tests/test_docx.py         # 文档结构
```
