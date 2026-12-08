# 01 · 总览

## 1. 解决什么问题

“我为同学解难题”系列是**按知识点**讲的：某一期讲指针、某一期讲拷贝构造。
这类文章的产出成本高：要梳理概念、写可运行的代码、跑出结果、截图、排版成 Word。

本技能把这条流水线固化成脚本：输入一个知识点，输出一个标准讲解包。

一句话：**知识点 → spec → (编译运行 1 个示例 + 三类配图 + Word) → 一个文件夹**。

## 2. 与“解题”的区别

| | 知识点讲解（本技能） | 解题 |
|---|---|---|
| 输入 | 一个概念/选题（指针、数组…） | 一道具体题目 |
| 主体 | 多小节讲解 + 每节一块代码图 | 单份解法 + 测试用例 |
| 代码 | 一个可运行示范程序 + 若干讲解片段 | 一个 AC 程序 |
| 输出 | 教程型 Word | 题解型 Word |

## 3. 产物地图

```
out/<slug>/
├── <slug>.docx              主交付物（教程型 Word，代码全部是图）
├── README.md                交付说明
├── images/
│   ├── sec-NN-code.png      各小节代码图（codeimg 渲染）
│   ├── demo-<name>-code.png 示例源码代码图（codeimg 渲染）
│   ├── demo-<name>.png      示例运行截图（SVG 生成，内容取自真实 stdout）
│   ├── arch-*.png           架构图（layout-engineer 渲染，仅当 spec.architecture 存在）
│   ├── arch-*.drawio        架构图可编辑源（可直接导入 draw.io）
│   ├── arch-*.layout-tree.json  Layout Tree（几何唯一事实来源）
│   ├── 99-summary.png       要点卡片（SVG 生成）
│   └── index.json           图片与源清单
├── sources/*.svg            所有 SVG 图的源文件（留档，可再编辑）
├── demos/*.cpp              示例源码
├── bin/*                    可执行文件
├── outputs/*.out            实际输出
└── report/                  summary.json + compile.log + run.log
```

同级还有 `<slug>.zip`。

## 4. 组件职责

```
solve.sh
  ├─ spec.py          载入并规范化 topic.json（示例=1、练习=2 在此强制）
  ├─ runner.py        编译那一个 demo、运行、写 outputs/ 与 report/
  ├─ gen_images.py    三类图的分发器
  │    ├─ codeimg_bridge.py   → 代码图（调 codeimg 技能，Shiki 分词）
  │    ├─ arch_builder.py     → 架构图（调 layout-engineer 技能，Layout Tree → drawio → PNG）
  │    └─ image_builder.py    → 其余图（本地 SVG → cairosvg → PNG）
  ├─ gen_docx.py → docx_builder.py   组稿（代码以图嵌入）
  └─ package.sh      打 zip + README
```

## 5. spec ↔ 产物对应

| spec 字段 | 去向 |
|---|---|
| `title` | Word 标题、slug、目录名 |
| `overview` | Word“本篇导读” |
| `sections[].heading` | Word 一级标题 |
| `sections[].body` | 正文段落 |
| `sections[].code` | `images/sec-NN-code.png`（codeimg）+ Word 内嵌图 |
| `sections[].output` | Word 输出块（仍是文本） |
| `sections[].tip` | 提示框 |
| `architecture` | `images/arch-*.png/.drawio/.layout-tree.json` + Word 架构图区块 |
| `demos[0]` | `demos/*.cpp`、`bin/*`、`outputs/*`、`demo-*-code.png`、`demo-*.png`、Word“可运行示例” |
| `key_points` | Word“小结”+ `99-summary.png` |
| `exercises`（2 条） | Word“练习” |
| `extra_images` | 附加图（仍走 SVG） |

**已移除的章节**：`objectives` 不再渲染“学习目标”，也不再生成“知识结构”章节（字段保留仅为兼容旧 spec）。

## 6. 非目标

- 不自动抓取/生成题面（避免网络依赖）。
- 不做题目判题（那是另一个技能）。
- 不生成 Windows `.exe`（本机 Linux，产出 ELF 可执行文件）。
- 不自己实现语法高亮 —— 一律交给 codeimg。
