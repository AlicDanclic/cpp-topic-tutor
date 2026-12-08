#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 python-docx 生成“我为同学解难题”风格的知识点讲解 Word。

格式规范（硬性）：
    正文：宋体小四，首行缩进 2 字符
    标题：宋体三号，顶格，加粗
    全文纯黑；无底纹背景；无斜体、无下划线；无表格；图片不加图注
    文末两行：作者 / 审核

用法：
    python3 scripts/lib/docx_builder.py --spec topic.json --out out/<slug>
退出码：0 成功，2 spec 非法，4 缺图片，5 其他失败。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import get_logger  # noqa: E402
import spec as spec_mod  # noqa: E402

try:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor
except ImportError as exc:  # pragma: no cover
    raise SystemExit("需要 python-docx：pip install python-docx") from exc

BODY_FONT = "宋体"
CODE_FONT = "Consolas"
# 格式规范：正文小四宋体、标题宋体三号顶格加粗
BODY_SIZE_PT = 12          # 小四
HEADING_SIZE_PT = 16       # 三号
HEADING_COLOR = "000000"   # 标题纯黑，不用主题蓝
BODY_INDENT_CHARS = 2      # 首行缩进两个字符
# 底纹常量已停用（规范要求不加任何背景颜色），保留名称仅为兼容旧调用
CODE_SHADE = None
OUT_SHADE = None


# ---------------------------------------------------------------- 基础样式

def _set_run_font(run, name=BODY_FONT, size=12, bold=False, color=None, italic=False):
    """统一字体设置。全文字色一律黑色，禁用斜体与下划线（color 参数仅为兼容旧调用）。"""
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = False          # 规范：不使用斜体
    run.font.underline = False       # 规范：不使用下划线
    run.font.color.rgb = RGBColor(0, 0, 0)   # 规范：一律黑色
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:eastAsia"), name)
    rfonts.set(qn("w:ascii"), name)
    rfonts.set(qn("w:hAnsi"), name)


def _shade(paragraph, fill):
    """已停用：规范要求不加任何背景颜色，保留空实现避免旧调用报错。"""
    return None


def set_first_line_indent(paragraph, chars=BODY_INDENT_CHARS, size=BODY_SIZE_PT):
    """首行缩进 N 个字符。

    同时写两个属性：
      w:firstLineChars —— Word 按“字符数”缩进，随字号自动调整（推荐）
      w:firstLine      —— 以 twip 为单位的等效值，给不认 Chars 的阅读器兜底
    """
    pf = paragraph.paragraph_format
    pf.first_line_indent = Pt(size * chars)
    pPr = paragraph._p.get_or_add_pPr()
    ind = pPr.find(qn("w:ind"))
    if ind is not None:
        ind.set(qn("w:firstLineChars"), str(int(chars * 100)))


def add_para(doc, text, *, size=BODY_SIZE_PT, bold=False, align=None, color=None,
             indent_chars=BODY_INDENT_CHARS):
    """正文段落：小四宋体，默认首行缩进两个字符。

    indent_chars=0 用于居中元信息、图注等非正文行。
    """
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    if indent_chars:
        set_first_line_indent(p, indent_chars, size)
    run = p.add_run(text)
    _set_run_font(run, BODY_FONT, size, bold, color)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.5
    return p


def add_heading(doc, text, level=1):
    """各级标题统一：宋体三号、顶格（无缩进、左对齐）、加粗。"""
    h = doc.add_heading(level=level)
    run = h.add_run(text)
    _set_run_font(run, BODY_FONT, HEADING_SIZE_PT, bold=True, color=HEADING_COLOR)
    pf = h.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf.first_line_indent = Pt(0)
    pf.left_indent = Pt(0)
    pf.space_before = Pt(12)
    pf.space_after = Pt(6)
    pf.line_spacing = 1.5
    pPr = h._p.get_or_add_pPr()
    ind = pPr.find(qn("w:ind"))
    if ind is not None:
        ind.set(qn("w:firstLineChars"), "0")
    return h


def add_code_block(doc, code, *, shade=None, size=10):
    lines = code.replace("\r\n", "\n").replace("\t", "    ").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    for line in lines:
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.line_spacing = 1.0
        pf.left_indent = Cm(0.5)
        pf.right_indent = Cm(0.3)
        run = p.add_run(line if line else " ")
        _set_run_font(run, CODE_FONT, size)


def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        run = p.add_run(str(item))
        _set_run_font(run, BODY_FONT, BODY_SIZE_PT)
        p.paragraph_format.line_spacing = 1.5


def add_numbered(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Number")
        run = p.add_run(str(item))
        _set_run_font(run, BODY_FONT, BODY_SIZE_PT)
        p.paragraph_format.line_spacing = 1.5


def add_tip(doc, text):
    p = doc.add_paragraph()
    set_first_line_indent(p, BODY_INDENT_CHARS, BODY_SIZE_PT)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(8)
    run = p.add_run("提示：" + text)
    _set_run_font(run, BODY_FONT, BODY_SIZE_PT)


def add_image(doc, path, caption="", width_cm=14.0):
    """插入图片（居中）。caption 参数仅为兼容旧调用而保留，规范要求一律不加图注。"""
    if not Path(path).exists():
        raise FileNotFoundError(f"图片不存在: {path}")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    p.add_run().add_picture(path, width=Cm(width_cm))


def add_signoff(doc, spec):
    """文末两行落款：作者：____ 审核：____

    样式跟随正文（小四宋体），但不首行缩进、贴左对齐，符合稿件落款习惯。
    值来自 spec.author / spec.reviewer；未填则保留冒号，方便打印后手签。
    """
    author = str(spec.get("author") or "").strip()
    reviewer = str(spec.get("reviewer") or "").strip()

    # 与正文空开一点距离
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(18)

    for label, value in (("作者", author), ("审核", reviewer)):
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.5
        run = p.add_run(f"{label}：{value}" if value else f"{label}：")
        _set_run_font(run, BODY_FONT, BODY_SIZE_PT)
    return None


# ---------------------------------------------------------------- 组稿

def build(spec, out_dir, *, pic_width_cm=14.0, logger=None):
    logger = logger or get_logger()
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    images = out / "images"
    slug = spec.get("file_name") or spec["slug"]

    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(BODY_SIZE_PT)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
    # 文档默认语言设为中文，避免西文断行规则破坏中文排版
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)

    # 标题区：宋体三号、顶格、加粗（与各级标题同一规格）
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    set_first_line_indent(p, 0)
    # 大标题不带“第 n 期”后缀（那段属于文件名），避免标题过长折行
    run = p.add_run(spec.get("doc_title") or spec["title"])
    _set_run_font(run, BODY_FONT, HEADING_SIZE_PT, bold=True, color=HEADING_COLOR)
    p.paragraph_format.space_after = Pt(10)

    meta = " · ".join(x for x in [
        spec.get("subject", ""), spec.get("difficulty", ""),
        spec.get("audience", ""), spec.get("source", ""),
    ] if x)
    if meta:
        add_para(doc, meta, size=10, align=WD_ALIGN_PARAGRAPH.CENTER, indent_chars=0)
    if spec.get("tags"):
        add_para(doc, "关键词：" + " / ".join(spec["tags"]),
                 size=10, align=WD_ALIGN_PARAGRAPH.CENTER, indent_chars=0)

    # 概述
    add_heading(doc, "本篇导读", 1)
    for para in str(spec["overview"]).split("\n\n"):
        if para.strip():
            add_para(doc, para.strip())

    # 讲解小节
    for i, sec in enumerate(spec["sections"], start=1):
        # 标题自带序号（如“1. 什么时候发生拷贝”）就不再叠加前缀
        heading = sec["heading"]
        add_heading(doc, heading if heading[:1].isdigit() else f"{i}. {heading}", 1)
        for para in sec["body"].split("\n\n"):
            if para.strip():
                add_para(doc, para.strip())
        if sec.get("tip", "").strip():
            add_tip(doc, sec["tip"])
        # 代码以“代码图”呈现，不再贴等宽文本块
        if sec.get("code", "").strip():
            code_png = images / f"sec-{i:02d}-code.png"
            if code_png.exists():
                add_image(doc, str(code_png), width_cm=pic_width_cm)
            else:
                # codeimg 不可用时的显式降级：仍然贴文本，但标注来源
                add_para(doc, "代码（codeimg 不可用，降级为文本）：",
                         size=BODY_SIZE_PT, bold=True, indent_chars=0)
                add_code_block(doc, sec["code"])
        if sec.get("output", "").strip():
            add_para(doc, "运行结果：", size=BODY_SIZE_PT, bold=True, indent_chars=0)
            add_code_block(doc, sec["output"], size=10)
        if sec.get("image", "").strip():
            img_path = images / Path(sec["image"]).name
            if img_path.exists():
                add_image(doc, str(img_path), width_cm=pic_width_cm)

    # 架构图（layout-engineer 渲染；没有架构图时整节跳过）
    arch = spec.get("architecture")
    if arch:
        png = images / Path(arch.get("file") or "arch-diagram.png").name
        if png.exists():
            add_heading(doc, arch.get("caption") or "结构示意", 1)
            add_image(doc, str(png), width_cm=pic_width_cm)

    # 可运行示例（每篇只给一个）
    if spec.get("demos"):
        add_heading(doc, "可运行示例", 1)
        add_para(doc, "以下程序可直接编译运行，完整源码见交付包 demos/ 与 bin/ 目录。")
        for j, demo in enumerate(spec["demos"], start=1):
            add_heading(doc, f"示例 {j}：{demo.get('label') or demo['name']}", 2)
            if demo.get("desc"):
                add_para(doc, demo["desc"])
            code_png = images / f"demo-{demo['name']}-code.png"
            if demo.get("show_source", True):
                if code_png.exists():
                    add_image(doc, str(code_png), width_cm=pic_width_cm)
                elif demo.get("code", "").strip():
                    add_para(doc, "源码（codeimg 不可用，降级为文本）：",
                             size=BODY_SIZE_PT, bold=True, indent_chars=0)
                    add_code_block(doc, demo["code"])
            shot = images / f"demo-{demo['name']}.png"
            if shot.exists():
                add_image(doc, str(shot), width_cm=pic_width_cm)

    # 小结
    summary_png = images / "99-summary.png"
    if summary_png.exists():
        add_heading(doc, "小结", 1)
        if spec.get("key_points"):
            add_bullets(doc, spec["key_points"])
        add_image(doc, str(summary_png), width_cm=pic_width_cm)
    elif spec.get("key_points"):
        add_heading(doc, "小结", 1)
        add_bullets(doc, spec["key_points"])

    # 练习（固定两题）
    if spec.get("exercises"):
        add_heading(doc, "练习", 1)
        for i, ex in enumerate(spec["exercises"], start=1):
            add_para(doc, f"{i}. {ex['q']}", bold=True, size=BODY_SIZE_PT, indent_chars=0)
            if ex.get("answer"):
                add_para(doc, "参考答案：" + ex["answer"], size=BODY_SIZE_PT)

    # 附录
    add_heading(doc, "附：如何运行示例", 1)
    add_para(doc, "交付包内的可执行文件在 bin/ 目录，源码在 demos/ 目录。")
    add_code_block(doc, "\n".join(
        [f"g++ -std=c++17 demos/{d['name']}.cpp -o bin/{d['name']}" for d in spec["demos"]]
        + ["", "# 运行"]
        + [f"./bin/{d['name']}" for d in spec["demos"]]
    ))

    # 文末落款：作者 / 审核（自 spec 读取，未填则留空下划线，便于手写补签）
    add_signoff(doc, spec)

    docx_path = out / f"{slug}.docx"
    doc.save(str(docx_path))
    logger.info("Word 已生成: %s", docx_path)
    return str(docx_path)


def main(argv=None):
    parser = argparse.ArgumentParser(description="生成知识点讲解 Word")
    parser.add_argument("--spec", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--pic-width-cm", type=float, default=14.0)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv)

    logger = get_logger(args.verbose)
    try:
        sp = spec_mod.normalize(spec_mod.load_spec(args.spec))
        spec_mod.validate(sp)
        path = build(sp, args.out, pic_width_cm=args.pic_width_cm, logger=logger)
    except spec_mod.SpecError as exc:
        logger.error("spec 非法: %s", exc)
        return 2
    except FileNotFoundError as exc:
        logger.error("缺少图片: %s", exc)
        return 4
    except Exception as exc:  # pragma: no cover
        logger.error("Word 生成失败: %s", exc)
        return 5
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
