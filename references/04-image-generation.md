# 04 · 配图规范

所有配图都不是“随便画一张”，而是按**出处**分工。混用会立刻露馅：
代码图用 Pillow 手画 → 高亮必错；架构图用 SVG 手写坐标 → 改一处就全图崩。

## 1. 三类图，三个出处

| 图 | 唯一出处 | 产物 | 失败时 |
|---|---|---|---|
| 代码片段 / 示例源码 | **codeimg 技能**（Shiki 分词） | `sec-NN-code.png`、`demo-*-code.png` | 降级为说明卡 + 警告日志 |
| 要点卡片 / 运行截图 / 说明卡 | 本地 **SVG**（`image_builder.py`）→ cairosvg | `99-summary.png`、`demo-*.png` | 直接失败（退出码 4） |
| 架构图（对象→内存、模块关系） | **layout-engineer 技能**（Layout Tree → drawio → PNG） | `arch-*.png` + `.drawio` + `.layout-tree.json` | 降级为说明卡 + 警告日志 |

降级**不静默**：`--no-fallback` 时任何降级都变成失败（退出码 4），用于验收。

## 2. 代码图（codeimg）

```python
from codeimg_bridge import render_code_image
render_code_image(code, "images/sec-01-code.png", lang="cpp")
```

- 主题：`github-light`（浅色卡片，配 Word 白底）。
- 宽度：小节 900px、示例源码 1000px。
- 超宽行：`overflow="shrink"`（缩字号而不是裁掉右边）。
- 调用方式：`python -m codeimg code -`（stdin 传代码），隔离进程。

**行宽纪律**：代码 ≤ 76 列。超了不是不能跑，而是图会缩字号；缩到 9px 还放不下就会顶出版心。

## 3. SVG 图（image_builder）

每张图同时落两个文件：`.svg`（源）+ `.png`（交付）。
`gen_images.py` 收尾时把 `.svg` 移到 `sources/`，PNG 留在 `images/`。

三类模板：

| 函数 | 用途 | 关键约束 |
|---|---|---|
| `render_console` | 运行截图 | 深色卡片，内容**必须**来自 `outputs/*.out`，不得手打 |
| `render_points` | 要点卡片 | 每张卡片左侧色条 + 圆形序号 |
| `render_note` | 说明卡 / 降级卡 | 单边框，标题 + 若干行 |
| `render_structure` | 概念关系（可选附加图） | 默认不再用于正文 |

配色（与 `references/03-docx-style-guide.md` 一致）：

| 用途 | 色值 |
|---|---|
| 主色 | `#2F5597` |
| 控制台背景 / 文字 | `#1E1E1E` / `#D4D4D4` |
| 要点色条 | `#C00000` |
| 节点填充 | `#DEEAF6` |

字体：`Noto Sans CJK SC` / `Noto Sans Mono CJK SC`；缺失时退到 `sans-serif` / `monospace`。

## 4. 架构图（layout-engineer）

只有“谁指向谁”这类结构关系才画，普通知识点不需要。

spec 写法（`architecture.rows` 是分层容器，`items` 是卡片，`edges` 是连线）：

```jsonc
"architecture": {
  "file": "arch-copy-memory.png",
  "title": "浅拷贝与深拷贝：内存到底归谁",
  "view": "diagram",
  "rows": [
    { "label": "① 栈上的对象", "items": [{"id": "obj-a", "label": "对象 a", "note": ["data 是指针"]}] },
    { "label": "② 堆上的内存", "items": [{"id": "heap-one", "label": "堆内存块", "note": ["两个对象共用"]}] }
  ],
  "edges": [{ "from": "obj-a", "to": "heap-one", "label": "a.data", "role": "data" }]
}
```

内部流程（全部在临时工作区内完成）：

```
new-project.mjs --kind drawio       项目骨架（含 vendor/layout-engine 与 package.json）
       ↓ 覆写 variables/ 与 src/layout/index.ts（本技能生成纯函数）
build-tree.mjs            → layout-tree/diagram.json（并验证纯函数性：两次计算必须一致）
check-confirmation --write-fixture   → CI 夹具确认（source=fixture，非人工）
check-drawio.mjs          → 从产物 XML 反解几何，与树逐字段比对
serializers/drawio.mjs    → drawio/diagram.drawio + diagram.png
       ↓ 拷回交付目录
images/arch-*.png + .drawio + .layout-tree.json
```

硬约束（都是 layout-engineer 的规范，不是本技能的发明）：

- 边距 ≥ `DRAWIO_MIN_MARGIN`（64px）；否则 check-drawio 报错。
- 每张图必须有图例（`kind="legend"` + 至少一个 `legendItem`）。
- 文字不得横向截断、不得竖向溢出；层标题带不得压住子节点。
- 连线锚点与途经点由布局纯函数算出，序列化器不做几何计算。

**降级说明**：layout-engineer 不可用（缺 node / 缺技能目录）时，`arch_builder.placeholder`
生成一张红框说明卡，**并明确写“架构图未能生成”**——刻意不画一张“看起来像架构图”的错图。

## 5. 交付目录里保留什么

| 目录 | 内容 | 为什么留 |
|---|---|---|
| `images/` | 全部 PNG + `arch-*.drawio` + `arch-*.layout-tree.json` | Word 引用 PNG；`.drawio` 与树供复核和重画 |
| `sources/` | 所有 `.svg` 源 | 改字/改色不需要重新跑流水线 |

## 6. 检查清单

- [ ] 每段有 `code` 的小节都有对应 `sec-NN-code.png`（不是文本块）
- [ ] 示例源码图 + 运行截图都存在
- [ ] 有 `architecture` 时，`.png` / `.drawio` / `.layout-tree.json` 三件齐全
- [ ] `sources/` 里有对应 `.svg`
- [ ] 运行截图的内容与 `outputs/*.out` 完全一致（不得手改）
