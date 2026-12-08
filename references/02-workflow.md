# 02 · spec 规范与流程

## 1. 端到端流程

```
[知识点选题]  例：拷贝构造与深浅拷贝
   │  人工/模型整理
   ▼
topic.json ──spec.py validate──▶ normalized spec（示例=1、练习=2 在此强制）
   │
   ├─ runner.py ──▶ demos/<name>.cpp + bin/<name> + outputs/* + report/
   │
   ├─ gen_images.py（三类图分发）
   │    ├─ codeimg_bridge  ──▶ images/sec-NN-code.png、demo-*-code.png
   │    ├─ arch_builder    ──▶ images/arch-*.png + .drawio + .layout-tree.json
   │    └─ image_builder   ──▶ images/99-summary.png、demo-*.png（SVG）
   │
   ├─ gen_docx.py ──▶ <slug>.docx（代码以图内嵌）
   │
   └─ package.sh ──▶ <slug>.zip
```

命令：

```bash
bash scripts/solve.sh --spec topic.json --out out/ \
     [--no-compile] [--no-fallback] [--skip-zip] [--std c++17] [--timeout 5]
```

`--no-fallback`：codeimg / layout-engineer 不可用时直接失败（验收用），不降级。

## 2.0 命名规则（栏目化）

文档标题与文件名由三个字段推导，`title` 不用手写：

```jsonc
{
  "topic": "拷贝构造与深浅拷贝",     // 主题
  "issue": 318,                     // 专栏总期号（接受 "第 318 期" 写法）
  "series_no": 22,                  // C++ 系列第几期
  "column": "我为同学解难题"         // 栏目名，一般不用改
}
```

| 用途 | 生成结果 |
|---|---|
| Word 大标题 `doc_title` | `【我为同学解难题\|第 318 期】C++程序设计 拷贝构造与深浅拷贝` |
| 文件名 `title` / `file_name` | `【我为同学解难题\|第 318 期】C++程序设计 拷贝构造与深浅拷贝 第 22 期` |
| 目录名 `slug` | 默认同文件名；spec 显式给 `id` 时改用 `id`（连载拆期用） |

规则细节：

- `issue` / `series_no` 接受 `318`、`"318"`、`"第 318 期"`，统一归一化为纯数字。
- 缺期号**不报错**，标题留占位 `第 X 期`（不猜期号）。
- 大标题不带末尾“第 22 期”；那段只出现在文件名里，避免标题过长。
- `slugify` 把空格与非法字符折成 `-`，全角符号（`【】|`）保留。
- 中文目录名与中文文件名在 Linux / macOS 上都没问题；打包 zip 时同样保留。

## 2. spec 完整字段

```jsonc
{
  "id": "copy-constructor",              // 可选：自定义目录名（不填则同文件名）
  "topic": "拷贝构造与深浅拷贝",          // 必填：主题
  "issue": 318,                          // 必填：专栏总期号
  "series_no": 22,                       // 必填：C++ 系列第几期
  // "title" 不必手写，由上面三项自动生成
  "subject": "C++",
  "source": "我为同学解难题 | 第 N 期",
  "difficulty": "中等",
  "audience": "C/C++ 初学者（期末复习）",
  "tags": ["拷贝构造", "深拷贝", "浅拷贝"],
  "overview": "本篇从“什么时候发生拷贝”讲起……",   // 必填
  "key_points": ["改写的是同一块内存", "析构会 double free"],  // 小结用
  "sections": [                           // 必填，≥1
    {
      "heading": "什么时候发生拷贝",
      "body": "讲解正文，\n\n用空行分段。",
      "code": "int a = 10;",              // 可选：会渲染成 codeimg 代码图
      "code_lang": "cpp",
      "output": "该片段的预期输出",        // 可选：仍是文本块
      "tip": "注意 & 是取地址运算符。"      // 可选
    }
  ],
  "architecture": {                       // 可选：架构图（layout-engineer）
    "file": "arch-copy-memory.png",
    "title": "浅拷贝与深拷贝：内存到底归谁",
    "view": "diagram",
    "caption": "内存归属对照",            // Word 里的一级标题
    "rows": [
      { "label": "① 栈上的对象",
        "items": [{ "id": "obj-a", "label": "对象 a", "note": ["data 是指针"] }] },
      { "label": "② 堆上的内存",
        "items": [{ "id": "heap-one", "label": "堆内存块", "note": ["两个对象共用"] }] }
    ],
    "edges": [
      { "from": "obj-a", "to": "heap-one", "label": "a.data", "role": "data" }
    ]
  },
  "demos": [                              // 必填，**恰好 1 个**，完整可编译程序
    {
      "name": "deep-copy",
      "label": "深拷贝：各有一块自己的内存",
      "desc": "对比上一个例子……",
      "code": "#include <iostream>\nint main(){...}",
      "run_input": "",                    // 可选 stdin
      "expect": "",                       // 可选，填了就与真实输出比对
      "show_source": true
    }
  ],
  "exercises": [                          // **恰好 2 道**
    { "q": "第一题", "answer": "参考答案" },
    { "q": "第二题", "answer": "参考答案" }
  ],
  "extra_images": []                      // 可选（仍走 SVG）
}
```

必填：`title`、`overview`、`sections`（≥1）、`demos`（**1**）、`exercises`（**2**）。
每个 demo 的 `code` 必须含 `main`。

约束（`spec.py` 会强制，违反即退出码 2）：

| 字段 | 规则 | 报错示例 |
|---|---|---|
| `demos` | 恰好 1 个 | `demos 必须恰好 1 个（当前 3 个）：每篇只给一个示例` |
| `exercises` | 恰好 2 道 | `exercises 必须恰好 2 题（当前 6 题）` |
| `architecture.edges` | `from`/`to` 必须指向已声明的 item `id` | `architecture.edges #1 的 to 不存在: heap-x` |

`objectives` 字段**已停用**：保留仅为兼容旧 spec，Word 里不再有“学习目标”一节；
同时也不再生成“知识结构”章节。

## 3. 各步骤

### 3.1 校验
```bash
python3 scripts/lib/spec.py --spec pointer.json --normalized /tmp/n.json
```
成功退出 0；失败退出 2 并列出问题。

### 3.2 编译运行
```bash
python3 scripts/lib/runner.py --spec pointer.json --out out/pointer-address
```
对每个 demo：
1. 写 `demos/<name>.cpp`；
2. `g++ -std=c++17 -O2 -Wall` 编译到 `bin/<name>`；
3. 以 `run_input` 为 stdin 运行（默认超时 5s）；
4. 输出写 `outputs/<name>.out`；
5. 若 `expect` 非空，则比对并记 `matched`。

`report/summary.json` 结构：

```json
{
  "title": "指针与地址",
  "total": 3, "compiled_ok": 3, "run_ok": 3, "ok": true,
  "demos": [{"name":"address-basics","compile_ok":true,"status":"ok","matched":true,"actual":"..."}]
}
```

### 3.3 配图（三类图分发）
```bash
python3 scripts/gen_images.py --spec topic.json --out out/<slug> [--no-fallback]
```
内部顺序：
1. 每个有 `code` 的小节 → `images/sec-NN-code.png`（codeimg）
2. 示例源码 → `images/demo-<name>-code.png`（codeimg）
3. 示例运行截图 → `images/demo-<name>.png`（SVG，内容取自 `outputs/`）
4. `architecture` → `images/arch-*.png` + `.drawio` + `.layout-tree.json`（layout-engineer）
5. 要点卡片 → `images/99-summary.png`（SVG）
6. `extra_images` → SVG

收尾把 `.svg` 移入 `sources/`，`.drawio` 与 Layout Tree 留在 `images/`（需可复核重画）。

### 3.4 文档 / 打包
```bash
python3 scripts/gen_docx.py   --spec topic.json --out out/<slug>
bash    scripts/package.sh    --dir out/<slug>
```

## 4. 失败策略

| 失败点 | 行为 | 退出码 |
|---|---|---|
| spec 非法 | 不产出任何文件 | 2 |
| 全部示例编译失败 | 记日志到 `report/compile.log` | 3 |
| 部分示例失败 | 继续产出，Word 中标注 | 0 |
| 画图失败 | 不生成 Word（避免引用缺失图片） | 4 |
| codeimg / layout-engineer 不可用 | 降级为说明卡 + 告警（`--no-fallback` 则改为失败） | 4（仅 --no-fallback） |
| Word 失败 | 保留中间产物 | 5 |

## 5. 幂等性

同一 spec 重复运行会覆盖 `out/<slug>/`。只清理交付目录内部，不动目录外文件。
