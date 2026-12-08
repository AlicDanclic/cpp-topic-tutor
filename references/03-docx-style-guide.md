# 03 · Word 排版规范

目标：生成的 `.docx` 可直接打印/发布，版式接近“我为同学解难题”系列。

## 1. 文档骨架（固定顺序）

```
标题（居中，20pt，深蓝，栏目化：doc_title，不带“第 n 期”）
  副标题：学科 · 难度 · 面向 · 来源；关键词
一、本篇导读        overview（按空行分段）
二、讲解正文（逐节）
    N. <section.heading>
      body（按空行分段）
      [提示框]
      [images/sec-NN-code.png]        ← 代码以图呈现
      [运行结果：输出块]               ← 没有 code 的小节不出现
      [可选配图]
三、<architecture.caption>             ← 仅当 spec.architecture 存在
四、可运行示例（恰好 1 个）
    示例 1：<label>
      desc
      [images/demo-<name>-code.png]    ← 源码也是图
      [images/demo-<name>.png]         ← 运行截图
五、小结            key_points（项目符号）+ images/99-summary.png
六、练习            exercises（恰好 2 题：问题 + 参考答案）
附：如何运行示例     编译/运行命令
```

**已移除**：原“二、学习目标”“三、知识结构”两节不再生成。
`objectives` 字段保留只为兼容旧 spec，不再参与渲染。

## 1b. 标题与文件名的区别

| 位置 | 取值 | 示例 |
|---|---|---|
| Word 内大标题 | `doc_title` | 【我为同学解难题\|第 318 期】C++程序设计 拷贝构造与深浅拷贝 |
| docx 文件名 | `file_name` | 【我为同学解难题\|第 318 期】C++程序设计 拷贝构造与深浅拷贝 第 22 期.docx |

大标题不放“第 22 期”是因为它已经出现在文件名里，重复会让标题过长折行；
而文件名带上它，是为了在一堆同栏目稿件里能按系列期号排序。

## 2. 样式约定（格式规范，硬性）

| 元素 | 规则 |
|---|---|
| **正文** | **宋体、小四（12pt）、首行缩进 2 字符、1.5 倍行距** |
| **标题**（含文档大标题与各级小标题） | **宋体、三号（16pt）、顶格（无缩进）、加粗、纯黑** |
| 代码图 | 居中，宽 14cm，**不加图注** |
| 代码块 | 仅降级时使用：Consolas 10pt，**无底纹** |
| 输出块 | Consolas 10pt，**无底纹** |
| 提示框 | 小四宋体，`提示：` 前缀，**无底纹**，首行缩进 2 字符 |
| **文末落款** | **正文末尾固定两行：`作者：` 与 `审核：`**（小四宋体、不缩进、左对齐） |

### 2.0 颜色与装饰（硬性禁止项）

| 项目 | 规则 |
|---|---|
| 文字颜色 | **一律纯黑 `#000000`**，不用任何彩色、不用灰色 |
| 段落底纹 | **禁止**，`w:shd` 一律不写 |
| 斜体 | **禁止**，`font.italic = False` |
| 下划线 | **禁止**，`font.underline = False` |
| 表格 | **禁止**，文档中不得出现 `add_table` |
| 图片图注 | **禁止**，图片单独成段、居中，下方不写任何说明 |
| 引号 | **用中文双引号 `“”`**，不用日文引号 `「」` |

实现上集中在 `_set_run_font()` 一处：

```python
run.font.italic = False
run.font.underline = False
run.font.color.rgb = RGBColor(0, 0, 0)
```

原来用于“代码块灰底 / 输出块蓝底 / 提示框黄底”的 `_shade()` 已改为空实现，
配色常量 `CODE_SHADE` / `OUT_SHADE` 置为 `None`，防止旧调用回潮。

### 2.1 首行缩进怎么实现

同时写两个属性，缺一不可：

```python
pf.first_line_indent = Pt(12 * 2)              # 兜底：24pt 等效
ind = p._p.get_or_add_pPr().find(qn("w:ind"))
ind.set(qn("w:firstLineChars"), "200")         # 200 = 2 字符，随字号自适应
```

- `w:firstLineChars` 是 Word 的“按字符缩进”，改字号后仍是 2 个字；
- `w:firstLine`（twip）给不认 Chars 的阅读器兜底；
- 标题必须显式写 `firstLineChars=0`，否则会继承正文缩进，就不是“顶格”了。

### 2.2 文末落款

```python
add_signoff(doc, spec)   # 由 spec.author / spec.reviewer 填充
```

```
作者：张三
审核：李四
```

- 字段没填时保留冒号（`作者：`），打印后可手签，不留“None / 待填”这类脏文字。
- 落款**不缩进**——它是稿件落款，不属于正文段落。
| 输出块 | Consolas 10pt，蓝底 `#EAF1FB` |
| 提示框 | 11pt，`#806000`，底色 `#FFF8E1` |
| 图片 | 居中，宽 14cm，图注小五号灰色 |
| 代码行宽 | ≤ 76 列，超出手动断行 |

## 3. 代码呈现：图片优先

正文代码由 `codeimg` 渲染成图后插入；只有 codeimg 不可用时才降级为文本块。

```python
code_png = images / f"sec-{i:02d}-code.png"
if code_png.exists():
    add_image(doc, str(code_png), f"代码  {sec['heading']}", 14.0)
else:
    add_para(doc, "代码（codeimg 不可用，降级为文本）：", color="C00000")
    add_code_block(doc, sec["code"])
```

## 3b. 文本块实现（输出 / 降级）

```python
def add_code_block(doc, code, shade="F4F4F4"):
    for line in code.split("\n"):
        p = doc.add_paragraph()
        run = p.add_run(line or " ")
        _set_run_font(run, "Consolas", 10)
        _shade(p, shade)
```

要点：
- 用**等宽字体 + 保留前导空格**，不要用空格伪造缩进。
- 每个代码行是独立段落，行距固定 1.0，段前段后 0，视觉上连成一块底纹。
- 输出块换一种底色，和源码区分。

## 4. 中文字体

`python-docx` 必须同时设置 `w:eastAsia`，否则中文不生效：

```python
rfonts = run._element.get_or_add_rPr().get_or_add_rFonts()
rfonts.set(qn("w:eastAsia"), "宋体")
```

## 5. 图片插入

```python
doc.add_picture(path, width=Cm(14))
```
- 插入前设段落居中；图下加图注。
- 图片不存在直接抛错（退出码 4），避免文档引用空图。

## 6. 检查清单

- [ ] 标题、导读、至少 1 个小节
- [ ] **无“学习目标”“知识结构”章节**
- [ ] 每个有代码的小节都插入了 code 图（不是文本块）
- [ ] 示例恰好 1 个，且源码图 + 运行截图都在
- [ ] 练习恰好 2 题
- [ ] 有 architecture 时架构图已内嵌
- [ ] 要点卡片已内嵌
- [ ] 正文全部小四宋体、首行缩进 2 字符（`firstLineChars=200`）
- [ ] 所有标题三号加粗、顶格（`firstLineChars=0`）
- [ ] 文末有“作者：”“审核：”两行
- [ ] 无 `TODO` / `xxx` 占位文字
