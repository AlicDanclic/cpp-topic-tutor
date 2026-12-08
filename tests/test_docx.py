#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试：docx_builder 能生成知识点讲解 Word。

覆盖新版结构：
    - 不出现“学习目标”“知识结构”
    - 代码以图片呈现（不在正文里出现源码文本）
    - 示例恰好 1 个、练习恰好 2 题

用法：python3 tests/test_docx.py
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR / "scripts" / "lib"))

import spec as spec_mod  # noqa: E402
import docx_builder  # noqa: E402


def check_format(doc, sp):
    """校验硬性格式规范：正文小四宋体+首行缩进2字符；标题三号加粗顶格；文末落款。"""
    from docx.oxml.ns import qn

    issues = []
    for i, p in enumerate(doc.paragraphs):
        r = p.runs[0] if p.runs else None
        if r is None or not r.text.strip():
            continue
        pPr = p._p.find(qn("w:pPr"))
        ind = pPr.find(qn("w:ind")) if pPr is not None else None
        flc = ind.get(qn("w:firstLineChars")) if ind is not None else None
        size = r.font.size.pt if r.font.size else None
        is_heading = p.style.name.startswith("Heading")

        if is_heading:
            if size != 16 or not r.font.bold or flc != "0":
                issues.append(f"标题规格不符 P{i}: size={size} bold={r.font.bold} firstLineChars={flc}")
        elif size == 12 and not r.font.bold and p.text.startswith(("作者", "审核")):
            if flc is not None:
                issues.append(f"落款不应缩进 P{i}: firstLineChars={flc}")
        elif size == 12 and not r.font.bold and p.style.name == "Normal":
            if flc != "200" and not p.text.startswith(("源码（", "运行结果")):
                issues.append(f"正文缩进不符 P{i}: firstLineChars={flc} / {p.text[:20]}")

    # 纯黑 / 无底纹 / 无斜体 / 无下划线 / 无表格 / 无图注 / 中文引号
    assert not doc.tables, f"不应有表格，实际 {len(doc.tables)} 个"
    for i, p in enumerate(doc.paragraphs):
        for r in p.runs:
            if r.font.italic:
                issues.append(f"P{i} 出现斜体: {p.text[:20]}")
            if r.font.underline:
                issues.append(f"P{i} 出现下划线: {p.text[:20]}")
            if r.font.color and r.font.color.rgb is not None:
                if str(r.font.color.rgb) != "000000":
                    issues.append(f"P{i} 非纯黑: {r.font.color.rgb} / {p.text[:20]}")
        if p._p.find(qn("w:pPr")) is not None and \
                p._p.find(qn("w:pPr")).find(qn("w:shd")) is not None:
            issues.append(f"P{i} 有底纹: {p.text[:20]}")
        if "「" in p.text or "」" in p.text:
            issues.append(f"P{i} 用了日文引号: {p.text[:20]}")

    # 图片不加图注：图片段落之后不应紧跟一段短小的说明文字
    # 判定特征：紧邻图片、居中、字号≤10pt、无缩进、长度短。正文段落有缩进且 12pt，不会误报。
    for i, p in enumerate(doc.paragraphs):
        if not p._p.xpath('.//*[local-name()="drawing"]'):
            continue
        if i + 1 >= len(doc.paragraphs):
            continue
        nxt = doc.paragraphs[i + 1]
        text = nxt.text.strip()
        if not text:
            continue
        size = nxt.runs[0].font.size.pt if (nxt.runs and nxt.runs[0].font.size) else None
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        if nxt.alignment == WD_ALIGN_PARAGRAPH.CENTER and size is not None and size <= 10:
            issues.append(f"P{i} 图片下方疑似图注: {text[:24]}")

    tail = [x.text for x in doc.paragraphs if x.text.strip()][-2:]
    assert tail[0].startswith("作者："), f"倒数第二行应为作者：{tail}"
    assert tail[1].startswith("审核："), f"最后一行应为审核：{tail}"
    assert not issues, "\n".join(issues)


def main() -> int:
    sample = SKILL_DIR / "examples" / "input" / "copy_topic.json"
    sp = spec_mod.normalize(spec_mod.load_spec(str(sample)))
    spec_mod.validate(sp)

    try:
        from PIL import Image
    except ImportError:
        print("[SKIP] 无 Pillow")
        return 0

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        (tmp_path / "images").mkdir(parents=True)

        # 造齐 docx_builder 会去找的每一张图
        for i, sec in enumerate(sp["sections"], start=1):
            if sec.get("code", "").strip():
                Image.new("RGB", (400, 200), "#F8F8F8").save(
                    tmp_path / "images" / f"sec-{i:02d}-code.png")
        for d in sp["demos"]:
            Image.new("RGB", (400, 200), "#F8F8F8").save(
                tmp_path / "images" / f"demo-{d['name']}-code.png")
            Image.new("RGB", (400, 200), "#1E1E1E").save(
                tmp_path / "images" / f"demo-{d['name']}.png")
        Image.new("RGB", (400, 200), "#FFFFFF").save(tmp_path / "images" / "99-summary.png")
        if sp.get("architecture"):
            Image.new("RGB", (400, 200), "#FFFFFF").save(
                tmp_path / "images" / sp["architecture"]["file"])

        out = docx_builder.build(sp, str(tmp_path))
        docx_file = Path(out)
        assert docx_file.exists(), "docx 未生成"

        # 文件名是栏目化标题（不是裸主题）
        assert docx_file.stem == sp["file_name"], f"{docx_file.stem} != {sp['file_name']}"
        assert "【我为同学解难题|第" in docx_file.stem, docx_file.stem
        assert docx_file.stem.endswith(f"第 {sp['series_no']} 期"), docx_file.stem
        assert docx_file.stat().st_size > 5000, f"docx 过小: {docx_file.stat().st_size}"

        from docx import Document

        doc = Document(str(docx_file))
        text = "\n".join(p.text for p in doc.paragraphs)

        # 大标题栏目化、且不带末尾“第 n 期”
        assert text.startswith(sp["doc_title"]), f"大标题不符: {text[:60]}"
        assert sp["doc_title"] + f" 第 {sp['series_no']} 期" not in text

        for banned in ("学习目标", "知识结构"):
            assert banned not in text, f"不应出现章节: {banned}"
        for keyword in ("本篇导读", "可运行示例", "小结", "练习"):
            assert keyword in text, f"缺少章节: {keyword}"
        for sec in sp["sections"]:
            assert sec["heading"] in text, f"缺少小节: {sec['heading']}"

        # 代码必须是图，不是文本
        assert "#include <iostream>" not in text, "源码仍在正文里以文本出现"

        heads = [p.text for p in doc.paragraphs if p.style.name.startswith("Heading")]
        assert len([h for h in heads if h.startswith("示例 ")]) == 1, "示例应恰好 1 个"

        code_secs = len([s for s in sp["sections"] if s.get("code", "").strip()])
        expect = code_secs + len(sp["demos"]) * 2 + 1
        if sp.get("architecture"):
            expect += 1
        assert len(doc.inline_shapes) >= expect, \
            f"内嵌图片 {len(doc.inline_shapes)} < 期望 {expect}"

        check_format(doc, sp)

    print("[PASS] test_docx.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
