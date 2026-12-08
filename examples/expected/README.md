# 期望输出

运行 `bash examples/run_example.sh` 后，应在 `examples/output/copy-constructor-deep-shallow/` 得到：

```
copy-constructor-deep-shallow/
├── copy-constructor-deep-shallow.docx   # 讲解 Word：7 节正文 + 1 示例 + 2 题 + 架构图
├── README.md
├── images/
│   ├── sec-01-code.png …        # 各小节代码图（codeimg）
│   ├── demo-deep-copy-code.png  # 示例源码代码图（codeimg）
│   ├── demo-deep-copy.png       # 示例运行截图（SVG）
│   ├── arch-copy-memory.png     # 架构图（layout-engineer）
│   ├── arch-copy-memory.drawio  # 可编辑源
│   ├── arch-copy-memory.layout-tree.json
│   ├── 99-summary.png           # 要点卡片（SVG）
│   └── index.json
├── sources/*.svg                # SVG 源留档
├── demos/deep-copy.cpp          # 唯一的示例
├── bin/deep-copy                # 可执行文件
├── outputs/deep-copy.out        # 真实输出
└── report/{summary.json,compile.log,run.log}
```

同级还有 `copy-constructor-deep-shallow.zip`。

## 验收命令

```bash
cd examples/output/copy-constructor-deep-shallow

# 1. 示例可运行，且输出与 expect 一致
./bin/deep-copy
# 期望：
#   a.data 与 b.data 相同: 否
#   修改 b 之后 a.get() = 10
#   修改 b 之后 b.get() = 99

# 2. 汇总：恰好 1 个示例且全部成功
python3 -c "import json;d=json.load(open('report/summary.json'));assert d['ok'] and d['total']==1;print('PASS')"

# 3. 三类图都在
ls images/sec-*-code.png images/demo-*-code.png images/demo-*.png images/99-summary.png
ls images/arch-copy-memory.png images/arch-copy-memory.drawio

# 4. Word 结构：无“学习目标/知识结构”，代码不以文本出现
python3 -c "
from docx import Document
d = Document('copy-constructor-deep-shallow.docx')
t = '\n'.join(p.text for p in d.paragraphs)
assert '学习目标' not in t and '知识结构' not in t
assert '#include <iostream>' not in t
print('images:', len(d.inline_shapes))
"
```

## 常见偏差

| 现象 | 原因 |
|---|---|
| 正文里出现整段源码 | codeimg 不可用，已降级；见 `references/troubleshooting.md` 3b |
| 架构图是红框“未能生成” | layout-engineer 或 node 缺失；见 3c |
| `spec.py` 报 demos 数量不对 | 新版要求恰好 1 个示例、2 道练习 |
