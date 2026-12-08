<h1 align="center">cpp-topic-tutor</h1>

<p align="center">
  <img src="https://img.shields.io/badge/type-Agent_Skill-blue?style=flat-square" alt="type">
  <img src="https://img.shields.io/badge/format-SKILL.md-green?style=flat-square" alt="format">
  <img src="https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white&style=flat-square" alt="python">
  <img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" alt="license">
  <img src="https://img.shields.io/badge/repo-AlicDanclic-black?logo=github&style=flat-square" alt="repo">
</p>

<p align="center">
  把一个 C/C++ 知识点（选题）加工成带代码图的 Word、可运行示例与练习的讲解包。
</p>

<p align="center">
  <a href="https://github.com/AlicDanclic/cpp-topic-tutor">https://github.com/AlicDanclic/cpp-topic-tutor</a>
</p>

## 目录

- [功能](#功能)
- [安装](#安装)
- [快速上手](#快速上手)
- [目录结构](#目录结构)
- [贡献](#贡献)
- [许可证](#许可证)
- [致谢](#致谢)

---

## 功能

把一个 C/C++ **知识点**（不是一道题）加工成「我为同学解难题」风格的完整讲解包。

- 📘 **Word 文档**：栏目化文件名的正式交付件
- 🖥 **可编译运行的示例**：每个知识点一个 demo，编译通过才算完成
- 🖼 **代码图**：调用 codeimg 渲染 Carbon 风格语法高亮图
- 🧩 **SVG 讲解图 + draw.io 架构图**：需要结构图时可选
- ✍️ **配套练习**：每个知识点固定 2 道

## 安装

### 前置要求

- Python 3（`python-docx`）
- g++ 或 clang++（编译示例）
- 可选：codeimg 技能（出代码图时调用）

```bash
cd cpp-topic-tutor
pip install python-docx
```

## 快速上手

### 第 1 步　写 spec

```bash
cp assets/templates/topic.json.tmpl my-topic.json
```

必填字段：`topic` / `issue` / `series_no` / `overview` / `sections[]` / `demos[1]` / `exercises[2]`
可选字段：`architecture`（要架构图时）、`id`（自定义目录名）

### 第 2 步　一条命令出全部产物

```bash
bash scripts/solve.sh --spec my-topic.json --out out/
```

产物落到 `out/<目录名>/`：

```text
【栏目化文件名】.docx
images/       代码图与讲解图
sources/      示例源码
demos/        每个知识点的 demo
bin/          编译产物
outputs/      运行输出
report/       自检报告
```

## 目录结构

```text
cpp-topic-tutor/
├── SKILL.md
├── scripts/
│   ├── solve.sh          主流程
│   ├── compile.sh        编译示例
│   ├── package.sh        打包产物
│   ├── gen_docx.py        生成 Word
│   └── gen_images.py      生成配图
├── assets/templates/     topic.json 模板
└── tests/                流水线与降级测试
```

## 注意

配图分工不要混用：代码图用 codeimg，结构图用 SVG 或 draw.io。文件名遵循栏目化规则，不要自己起名。

---

## 贡献

欢迎提 Issue 与 PR。改动请先跑本技能自带的自检，保持 `SKILL.md` 的 description 在 1024 字符以内。

## 许可证

本项目采用 **MIT** 许可证，详见 [LICENSE](LICENSE)。


## 致谢

- [Agent Skills 规范](https://agentskills.io/specification)
- [shields.io](https://shields.io/) - 本页徽章来源
