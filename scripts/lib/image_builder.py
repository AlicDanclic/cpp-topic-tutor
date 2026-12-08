#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 SVG 绘制讲解图，再经 cairosvg 光栅化为 PNG。

为什么要 SVG 而不是 Pillow 直接画：
    1. 矢量稿可直接放大、可人工改、可进版本库 diff；
    2. 文字排版交给渲染器，中英文混排与换行度量不再靠手算像素；
    3. 同一份 .svg 既能进 Word（转 PNG），也能贴网页 / README。

约定：每个 render_* 同时落两个文件——`<name>.svg`（源）与 `<name>.png`（交付）。
PNG 只是 SVG 的一次序列化，不存在“两套实现”。

依赖：cairosvg + 系统 CJK 字体。
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from xml.sax.saxutils import escape

try:
    import cairosvg
except ImportError as exc:  # pragma: no cover
    raise SystemExit("需要 cairosvg：pip install cairosvg") from exc

# ---------------------------------------------------------------- 字体

CJK_FAMILY = "Noto Sans CJK SC"
MONO_FAMILY = "Noto Sans Mono CJK SC"

_FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
]

PRIMARY = "#2F5597"
NODE_FILL = "#DEEAF6"
ACCENT = "#C00000"
INK = "#1F2A3D"
INK_SOFT = "#4A5568"
BORDER = "#DDDDDD"
SURFACE = "#F7F7F7"


def cjk_available() -> bool:
    return any(os.path.exists(p) for p in _FONT_CANDIDATES)


def _family() -> str:
    """有 CJK 字体才写字体族；没有就让 fontconfig 回退（可能出豆腐块）。"""
    return CJK_FAMILY if cjk_available() else "sans-serif"


# ---------------------------------------------------------------- 基础

def _svg_open(width: int, height: int, bg: str = "#FFFFFF") -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        f'<rect width="{width}" height="{height}" fill="{bg}"/>',
    ]


def _write(parts: list[str], out_path: str, *, scale: float = 2.0) -> str:
    """落 .svg 与 .png。PNG 走 cairosvg，scale=2 保证 Word 里 14cm 宽仍然清晰。"""
    parts.append("</svg>")
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    svg_text = "\n".join(parts)
    svg_path = out.with_suffix(".svg")
    svg_path.write_text(svg_text, encoding="utf-8")
    cairosvg.svg2png(bytestring=svg_text.encode("utf-8"), write_to=str(out), scale=scale)
    return str(out)


def _wrap_svg_text(text: str, font_size: float, max_width: float) -> list[str]:
    """按**估算**宽度折行（CJK 按字号，拉丁按 0.55 字号）。

    这里不做真字体度量：SVG 由渲染器排版，估算只用于“每行能放几个字”的断行决策。
    """
    if not text:
        return [""]
    lines: list[str] = []
    cur = ""
    cur_w = 0.0
    for ch in text:
        w = font_size if ord(ch) >= 0x2E80 else font_size * 0.55
        if ch == "\n":
            lines.append(cur)
            cur, cur_w = "", 0.0
            continue
        if cur_w + w > max_width and cur:
            lines.append(cur)
            cur, cur_w = ch, w
        else:
            cur += ch
            cur_w += w
    lines.append(cur)
    return lines


def _text_lines(lines: list[str], x: float, y0: float, line_h: float,
                size: float, fill: str, *, anchor: str = "start",
                family: str | None = None, bold: bool = False, mono: bool = False) -> list[str]:
    fam = family or (MONO_FAMILY if mono else _family())
    if mono and not cjk_available():
        fam = "monospace"
    out = []
    for i, ln in enumerate(lines):
        weight = ' font-weight="bold"' if bold else ""
        out.append(
            f'<text x="{x:.1f}" y="{y0 + i * line_h:.1f}" font-family="{escape(fam)}" '
            f'font-size="{size}" fill="{escape(fill)}" text-anchor="{anchor}"{weight}>'
            f'{escape(ln)}</text>'
        )
    return out


# ---------------------------------------------------------------- 概念关系图

def render_structure(root: str, children: list[str], out_path: str, *,
                     title: str = "概念关系", width: int = 900,
                     primary: str = PRIMARY, fill: str = NODE_FILL,
                     bg: str = "#FFFFFF") -> str:
    """根节点 + 子节点的关系图（可选附加图；正文不再生成“知识结构”章节）。"""
    root = str(root or "知识点").strip()
    children = [str(c).strip() for c in children if str(c).strip()] or ["（无子节点）"]

    margin, gap_x, gap_y = 50, 24, 26
    title_h = 80
    cols = 3 if len(children) > 2 else max(1, len(children))
    avail = width - 2 * margin
    child_w = (avail - gap_x * (cols - 1)) // cols

    wrapped = [_wrap_svg_text(c, 20, child_w - 24) for c in children]
    child_h = [max(56, 22 + len(w) * 26) for w in wrapped]
    rows_h = []
    for i in range(0, len(children), cols):
        rows_h.append(max(child_h[i:i + cols]))
    root_h = 64
    height = title_h + root_h + gap_y + sum(rows_h) + gap_y * (len(rows_h) - 1) + margin

    parts = _svg_open(width, height, bg)
    parts += _text_lines([title], margin, 46, 0, 30, primary, bold=True)

    root_y = title_h
    parts.append(f'<rect x="{margin}" y="{root_y}" width="{width - 2 * margin}" '
                 f'height="{root_h}" rx="14" fill="{primary}"/>')
    root_w = len(root) * 26
    parts += _text_lines([root], width / 2, root_y + root_h / 2 + 9, 0,
                         26, "#FFFFFF", anchor="middle", bold=True)

    y = root_y + root_h + gap_y
    for r, row_start in enumerate(range(0, len(children), cols)):
        band = children[row_start:row_start + cols]
        band_h = rows_h[r]
        # 连线
        parts.append(
            f'<path d="M {width/2} {root_y + root_h} L {width/2} {y - gap_y/2}" '
            f'stroke="{primary}" stroke-width="2" fill="none"/>'
        )
        for c in range(len(band)):
            cx = margin + c * (child_w + gap_x) + child_w / 2
            parts.append(
                f'<path d="M {width/2} {y - gap_y/2} L {cx} {y - gap_y/2} L {cx} {y}" '
                f'stroke="{primary}" stroke-width="2" fill="none"/>'
            )
        for c, child in enumerate(band):
            x = margin + c * (child_w + gap_x)
            h = child_h[row_start + c]
            parts.append(f'<rect x="{x}" y="{y}" width="{child_w}" height="{h}" '
                         f'rx="12" fill="{fill}" stroke="{primary}" stroke-width="2"/>')
            lines = wrapped[row_start + c]
            ty = y + (h - len(lines) * 26) / 2 + 20
            parts += _text_lines(lines, x + child_w / 2, ty, 26, 20,
                                 "#1F3864", anchor="middle")
        y += band_h + gap_y

    return _write(parts, out_path)


# ---------------------------------------------------------------- 控制台截图

def render_console(lines: list[str], out_path: str, *, title: str = "运行结果",
                   width: int = 1000, bg: str = "#1E1E1E", fg: str = "#D4D4D4",
                   bar: str = "#333333") -> str:
    """深色控制台卡片。内容来自真实 stdout，不是手打的。"""
    size, line_h, pad, bar_h = 16, 26, 20, 44
    max_chars = 92

    clean: list[str] = []
    for ln in lines:
        clean.extend(str(ln).replace("\t", "    ").split("\n"))
    if not clean:
        clean = ["(无输出)"]
    if len(clean) > 80:
        clean = clean[:79] + ["…"]

    height = bar_h + pad * 2 + len(clean) * line_h + 10
    parts = _svg_open(width, height, bg)
    parts.append(f'<rect width="{width}" height="{bar_h}" fill="{bar}"/>')
    for i, color in enumerate(("#FF5F56", "#FFBD2E", "#27C93F")):
        parts.append(f'<circle cx="{24 + i * 26}" cy="{bar_h/2}" r="8" fill="{color}"/>')
    parts += _text_lines([title], width / 2, bar_h / 2 + 6, 0, 18,
                         "#DDDDDD", anchor="middle")

    y = bar_h + pad
    for ln in clean:
        shown = ln if len(ln) <= max_chars else ln[: max_chars - 1] + "…"
        color = fg
        if shown.startswith("$"):
            color = "#569CD6"
        elif "✓" in shown and "✗" not in shown:
            color = "#4EC9B0"
        elif "✗" in shown:
            color = "#F48771"
        parts += _text_lines([shown], pad, y + 17, 0, size, color, mono=True)
        y += line_h

    return _write(parts, out_path)


# ---------------------------------------------------------------- 要点卡片

def render_points(points: list[str], out_path: str, *, title: str = "关键要点回顾",
                  width: int = 900, accent: str = ACCENT, bg: str = "#FFFFFF") -> str:
    points = [str(p).strip() for p in points if str(p).strip()] or ["（无要点）"]
    margin, pad, gap, title_h = 50, 22, 20, 90
    box_w = width - 2 * margin
    wrapped = [_wrap_svg_text(p, 21, box_w - 110) for p in points]
    box_h = [max(74, 30 + len(w) * 32) for w in wrapped]

    total = title_h + sum(box_h) + gap * (len(points) - 1) + 50
    parts = _svg_open(width, total, bg)
    parts += _text_lines([title], margin, 46, 0, 30, accent, bold=True)

    y = title_h
    for i, (lines, h) in enumerate(zip(wrapped, box_h)):
        parts.append(f'<rect x="{margin}" y="{y}" width="{box_w}" height="{h}" rx="12" '
                     f'fill="{SURFACE}" stroke="{BORDER}" stroke-width="1"/>')
        parts.append(f'<rect x="{margin}" y="{y}" width="8" height="{h}" rx="4" fill="{accent}"/>')
        cx, cy = margin + 46, y + h / 2
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="20" fill="{accent}"/>')
        parts += _text_lines([str(i + 1)], cx, cy + 7, 0, 20, "#FFFFFF", anchor="middle", bold=True)
        ty = y + (h - len(lines) * 32) / 2 + 22
        parts += _text_lines(lines, margin + 90, ty, 32, 21, "#222222")
        y += h + gap

    return _write(parts, out_path)


# ---------------------------------------------------------------- 通用说明卡

def render_note(title: str, lines: list[str], out_path: str, *, width: int = 900,
                primary: str = PRIMARY, bg: str = "#FFFFFF") -> str:
    margin = 50
    wrapped: list[str] = []
    for ln in (str(x) for x in lines) or ["（空）"]:
        wrapped.extend(_wrap_svg_text(ln, 20, width - 2 * margin - 20))
    height = 100 + len(wrapped) * 34 + 60

    parts = _svg_open(width, height, bg)
    parts.append(f'<rect x="8" y="8" width="{width - 16}" height="{height - 16}" rx="16" '
                 f'fill="none" stroke="{primary}" stroke-width="3"/>')
    parts += _text_lines([title], margin, 46, 0, 28, primary, bold=True)
    parts += _text_lines(wrapped, margin + 10, 116, 34, 20, "#222222")
    return _write(parts, out_path)


# ---------------------------------------------------------------- 名称对照（对照线）

def render_name_table(rows: list[tuple[str, str]], out_path: str, *, title: str,
                      width: int = 900) -> str:
    """两列表：左边概念 / 右边含义。用于“一改俱改”这类对照说明。"""
    margin, row_h, gap, title_h = 50, 44, 10, 80
    height = title_h + len(rows) * (row_h + gap) + 40
    parts = _svg_open(width, height)
    parts += _text_lines([title], margin, 46, 0, 28, PRIMARY, bold=True)
    y = title_h
    for a, b in rows:
        parts.append(f'<rect x="{margin}" y="{y}" width="{width-2*margin}" height="{row_h}" '
                     f'rx="8" fill="{SURFACE}" stroke="{BORDER}"/>')
        parts += _text_lines([a], margin + 16, y + row_h / 2 + 7, 0, 19, PRIMARY, bold=True)
        parts += _text_lines([b], margin + 260, y + row_h / 2 + 7, 0, 19, "#222222")
        y += row_h + gap
    return _write(parts, out_path)


def copy_svg_next_to_png(png_path: str, svg_path: str) -> str:
    """把现成的 svg 拷到交付目录（外部模块生成 svg 时的兜底）。"""
    Path(svg_path).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(svg_path, png_path)
    return png_path
