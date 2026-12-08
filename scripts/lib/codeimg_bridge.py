#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""codeimg 桥：把 C++ 代码片段渲染成 Carbon 风格语法高亮图。

为什么不是自己画：语法高亮要真分词（Shiki），自研正则高亮必然出错。
本桥只做“调用 codeimg 技能”，不做任何绘制。

查找顺序（任一可用即用）：
    1. 环境变量 CPP_TUTOR_CODEIMG（指向 codeimg 技能目录）
    2. 同级技能目录 <skills>/codeimg（本技能通常就在 <skills>/ 下）
    3. ~/.pi/agent/skills/codeimg
    4. PATH 里的 python 能 import codeimg（用户自己 pip 装过）

用法：
    from codeimg_bridge import render_code_image, CodeimgUnavailable
    render_code_image(code, "images/01-code.png", lang="cpp")
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent.parent  # .../cpp-topic-tutor

# 与 codeimg 的默认主题保持一致（浅色卡片 + 圆角，适合 Word 白底版面）
DEFAULT_THEME = "github-light"
DEFAULT_MAX_W = 900


class CodeimgUnavailable(RuntimeError):
    """codeimg 技能不可用（找不到目录 / 缺 node / 分词失败）。"""


def _candidate_dirs() -> list[Path]:
    out: list[Path] = []
    # 显式设置时**只**用这个路径（覆盖，而不是追加）：便于验收降级路径
    env = os.environ.get("CPP_TUTOR_CODEIMG", "").strip()
    if env:
        return [Path(env).expanduser()]
    out.append(SKILL_DIR.parent / "codeimg")
    out.append(Path("~/.pi/agent/skills/codeimg").expanduser())
    return out


def find_codeimg_dir() -> Path | None:
    """返回含 src/codeimg 的 codeimg 技能目录。"""
    for d in _candidate_dirs():
        if (d / "src" / "codeimg" / "__init__.py").is_file():
            return d
    return None


def available() -> bool:
    return find_codeimg_dir() is not None


def _run_cli(codeimg_dir: Path, code: str, out_path: Path, lang: str,
             theme: str, max_w: int, overflow: str) -> None:
    """走 `python -m codeimg code -`（stdin 输入），隔离进程，避免污染本进程。"""
    env = dict(os.environ)
    env["PYTHONPATH"] = str(codeimg_dir / "src") + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable, "-m", "codeimg", "code", "-",
        "-o", str(out_path),
        "--lang", lang,
        "--theme", theme,
        "--max-w", str(max_w),
        "--overflow", overflow,
    ]
    proc = subprocess.run(cmd, cwd=str(codeimg_dir), env=env, input=code,
                          capture_output=True, text=True, timeout=120)
    if proc.returncode != 0 or not out_path.exists():
        detail = (proc.stderr or proc.stdout or "").strip()[:400]
        raise CodeimgUnavailable(f"codeimg 渲染失败（rc={proc.returncode}）：{detail}")


def render_code_image(code: str, out_path: str, *, lang: str = "cpp",
                      theme: str = DEFAULT_THEME, max_w: int = DEFAULT_MAX_W,
                      overflow: str = "shrink", logger=None) -> str:
    """把一段代码渲染成图片，返回图片路径。

    overflow 默认 shrink：超宽行缩字号而不是裁掉右侧（缺尾巴的图没法交付）。
    """
    code = (code or "").rstrip("\n")
    if not code.strip():
        raise CodeimgUnavailable("代码为空，无法出图")
    out = Path(out_path).resolve()   # 必须绝对路径：子进程 cwd 在 codeimg 技能目录

    codeimg_dir = find_codeimg_dir()
    if codeimg_dir is not None:
        _run_cli(codeimg_dir, code, out, lang, theme, max_w, overflow)
        if logger:
            logger.debug("codeimg: %s -> %s", lang, out)
        return str(out)

    # 回退：用户自己装过 codeimg 包
    try:
        import codeimg  # type: ignore
    except ImportError as exc:
        raise CodeimgUnavailable(
            "找不到 codeimg 技能：设置 CPP_TUTOR_CODEIMG 指向其目录，"
            "或把它放在同级 skills/codeimg，或 pip install 该包"
        ) from exc
    codeimg.render_one(code, str(out), lang=lang, theme=theme, max_w=max_w, overflow=overflow)
    return str(out)
