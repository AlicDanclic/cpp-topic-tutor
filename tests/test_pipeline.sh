#!/usr/bin/env bash
# 端到端测试：从“拷贝构造与深浅拷贝”spec 生成完整讲解包并校验所有产物。
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(cd "$HERE/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

SPEC="$SKILL_DIR/examples/input/copy_topic.json"
DEST_ROOT="$TMP/out"

echo "==> 运行完整流水线"
SKILL_DIR="$SKILL_DIR" bash "$SKILL_DIR/scripts/solve.sh" --spec "$SPEC" --out "$DEST_ROOT"

# 目录名与文件名都由 spec 推导（栏目化标题），此处不硬编码
SLUG="$(python3 -c "import sys;sys.path.insert(0,'$SKILL_DIR/scripts/lib');import spec as s;n=s.normalize(s.load_spec(sys.argv[1]));print(n['slug'])" "$SPEC")"
FILE_NAME="$(python3 -c "import sys;sys.path.insert(0,'$SKILL_DIR/scripts/lib');import spec as s;n=s.normalize(s.load_spec(sys.argv[1]));print(n['file_name'])" "$SPEC")"
DOC_TITLE="$(python3 -c "import sys;sys.path.insert(0,'$SKILL_DIR/scripts/lib');import spec as s;n=s.normalize(s.load_spec(sys.argv[1]));print(n['doc_title'])" "$SPEC")"

DEST="$DEST_ROOT/$SLUG"
DOCX="$DEST/$FILE_NAME.docx"
fail() { echo "[FAIL] $1"; exit 1; }

echo "==> 校验产物（目录名：$SLUG）"
[[ -f "$DOCX" ]] || fail "Word 缺失: $DOCX"
[[ "$FILE_NAME" == *"【我为同学解难题|第 318 期】C++程序设计 拷贝构造与深浅拷贝 第 22 期"* ]] || fail "文件名未栏目化: $FILE_NAME"
[[ -f "$DEST/README.md" ]] || fail "交付 README 缺失"
[[ -f "$DEST/report/summary.json" ]] || fail "汇总缺失"

# 代码图必须真的存在，且体量足够（不是空图）
for i in 01 02 03; do
  [[ -f "$DEST/images/sec-$i-code.png" ]] || fail "小节代码图缺失: sec-$i-code.png"
done
[[ -f "$DEST/images/demo-deep-copy-code.png" ]] || fail "示例源码图缺失"
[[ -f "$DEST/images/demo-deep-copy.png" ]] || fail "运行截图缺失"
[[ -f "$DEST/images/99-summary.png" ]] || fail "要点卡片缺失"

# 架构图 + 可编辑源 + Layout Tree
[[ -f "$DEST/images/arch-copy-memory.png" ]] || fail "架构图 PNG 缺失"
[[ -f "$DEST/images/arch-copy-memory.drawio" ]] || fail "架构图 .drawio 源缺失（不可编辑）"
[[ -f "$DEST/images/arch-copy-memory.layout-tree.json" ]] || fail "Layout Tree 未归档"

# 示例必须是“一个”
[[ -x "$DEST/bin/deep-copy" ]] || fail "可执行文件缺失: deep-copy"
[[ -f "$DEST/demos/deep-copy.cpp" ]] || fail "源码缺失: deep-copy"

# SVG 源留档
[[ -d "$DEST/sources" ]] || fail "sources/ 未留档 SVG 源"
ls "$DEST/sources"/*.svg >/dev/null 2>&1 || fail "sources/ 里没有 .svg"

echo "==> 校验示例运行结果"
"$DEST/bin/deep-copy" > "$TMP/actual.txt"
diff <(printf 'a.data 与 b.data 相同: 否\n修改 b 之后 a.get() = 10\n修改 b 之后 b.get() = 99\n') "$TMP/actual.txt" \
  || fail "deep-copy 输出与预期不一致"

echo "==> 校验汇总"
python3 - "$DEST/report/summary.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
assert d["ok"], f"存在失败的示例: {d}"
assert d["total"] == 1, f"示例必须恰好 1 个，实际 {d['total']}"
assert d["compiled_ok"] == 1, d
print(f"    {d['compiled_ok']}/{d['total']} 示例编译并运行成功（恰好 1 个）")
PY

echo "==> 校验 Word 结构"
python3 - "$DOCX" "$SPEC" <<'PY'
import json, sys, os
sys.path.insert(0, os.path.join(os.environ["SKILL_DIR"], "scripts", "lib"))
from docx import Document
import spec as spec_mod

doc = Document(sys.argv[1])
text = "\n".join(p.text for p in doc.paragraphs)

# 文件名与标题都是栏目化的
sp = spec_mod.normalize(spec_mod.load_spec(sys.argv[2]))
stem = os.path.basename(sys.argv[1])[:-len(".docx")]
assert stem == sp["file_name"], f"文件名不符: {stem} != {sp['file_name']}"
assert "【我为同学解难题|第" in stem and "C++程序设计" in stem, stem
assert stem.endswith(f"第 {sp['series_no']} 期"), stem

# 大标题：栏目化但不带“第 n 期”
assert text.startswith(sp["doc_title"]), f"大标题不符: {text[:60]}"
assert sp["doc_title"] in text
assert sp["doc_title"] + f" 第 {sp['series_no']} 期" not in text, "大标题不应带第 n 期"

# 不再有的两节
for banned in ("学习目标", "知识结构"):
    assert banned not in text, f"Word 里不应出现“{banned}”"

spec = json.load(open(sys.argv[2], encoding="utf-8"))
for sec in spec["sections"]:
    assert sec["heading"] in text, sec["heading"]

# 格式规范：正文小四 + 首行缩进 2 字符；标题三号加粗顶格；文末落款
from docx.oxml.ns import qn
for para in doc.paragraphs:
    r = para.runs[0] if para.runs else None
    if r is None or not r.text.strip():
        continue
    pPr = para._p.find(qn("w:pPr"))
    ind = pPr.find(qn("w:ind")) if pPr is not None else None
    flc = ind.get(qn("w:firstLineChars")) if ind is not None else None
    size = r.font.size.pt if r.font.size else None
    if para.style.name.startswith("Heading"):
        assert size == 16 and r.font.bold, f"标题须三号加粗: {para.text[:20]} (size={size})"
        assert flc == "0", f"标题须顶格: {para.text[:20]} firstLineChars={flc}"
    elif size == 12 and not r.font.bold and para.style.name == "Normal" and \
            not para.text.startswith(("作者", "审核", "源码（", "运行结果")):
        assert flc == "200", f"正文须首行缩进2字符: {para.text[:20]} firstLineChars={flc}"

tail = [x.text for x in doc.paragraphs if x.text.strip()][-2:]
assert tail[0].startswith("作者："), f"倒数第二行应为作者：{tail}"
assert tail[1].startswith("审核："), f"最后一行应为审核：{tail}"

# 纯黑 / 无底纹 / 无斜体 / 无下划线 / 无表格 / 中文引号
assert not doc.tables, f"不应有表格: {len(doc.tables)}"
for i, para in enumerate(doc.paragraphs):
    for r in para.runs:
        assert not r.font.italic, f"P{i} 有斜体"
        assert not r.font.underline, f"P{i} 有下划线"
        if r.font.color and r.font.color.rgb is not None:
            assert str(r.font.color.rgb) == "000000", f"P{i} 非纯黑: {r.font.color.rgb}"
    pPr2 = para._p.find(qn("w:pPr"))
    assert pPr2 is None or pPr2.find(qn("w:shd")) is None, f"P{i} 有底纹"
    assert "「" not in para.text and "」" not in para.text, f"P{i} 用了日文引号"

# 图片不加图注
for i, para in enumerate(doc.paragraphs):
    if not para._p.xpath('.//*[local-name()="drawing"]') or i + 1 >= len(doc.paragraphs):
        continue
    nxt = doc.paragraphs[i + 1]
    size = nxt.runs[0].font.size.pt if (nxt.runs and nxt.runs[0].font.size) else None
    if nxt.text.strip() and nxt.alignment == 1 and size is not None and size <= 10:
        raise AssertionError(f"P{i} 图片下方疑似图注: {nxt.text[:24]}")

# 代码必须走图片：正文里不应出现成段的 C++ 源码
assert "#include <iostream>" not in text, "代码仍在以文本形式出现，应改为 codeimg 图片"

# 示例与练习条数
heads = [p.text for p in doc.paragraphs if p.style.name.startswith("Heading")]
demo_heads = [h for h in heads if h.startswith("示例 ")]
assert len(demo_heads) == 1, f"示例应恰好 1 个，实际 {len(demo_heads)}: {demo_heads}"

i = [k for k, p in enumerate(doc.paragraphs) if p.text.strip() == "练习"]
assert len(i) == 1, "应有且仅有一个“练习”章节"
after = [p.text for p in doc.paragraphs[i[0] + 1:] if p.text.strip()]
questions = [t for t in after if t[:2] in ("1.", "2.", "3.") and "参考答案" not in t]
assert len(questions) == 2, f"练习应恰好 2 题，实际 {len(questions)}"

# 图片数量：每个有代码的小节 + 示例源码 + 截图 + 架构图 + 要点卡
code_secs = len([s for s in spec["sections"] if s.get("code", "").strip()])
expect_imgs = code_secs + 1 + 1 + 1 + 1
assert len(doc.inline_shapes) >= expect_imgs, \
    f"内嵌图片 {len(doc.inline_shapes)} < 期望 {expect_imgs}"
print(f"    文件名 {stem}.docx；大标题 {sp['doc_title']}")
print(f"    格式：正文小四+首行缩进2字符；标题三号加粗顶格；纯黑无底纹无表格")
print(f"    落款：{tail[0]} / {tail[1]}")
print(f"    内嵌图片 {len(doc.inline_shapes)} 张；示例 1 个；练习 2 题；无“学习目标/知识结构”")
PY

echo ""
echo "[PASS] test_pipeline.sh"
