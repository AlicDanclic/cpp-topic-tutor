#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""环境自检：Python、g++、python-docx、Pillow、cairosvg、中文字体、zip、
codeimg（代码图）、layout-engineer（架构图，可选）。

用法：python3 scripts/lib/check_env.py
退出码：0 全部就绪；1 存在缺失。
"""
from __future__ import annotations

import importlib
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def check_python_module(name: str, hint: str) -> bool:
    try:
        mod = importlib.import_module(name)
        version = getattr(mod, "__version__", "")
        print(f"[OK]   python:{name} {version}")
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"[FAIL] python:{name} 缺失（{exc}）→ {hint}")
        return False


def check_binary(name: str, hint: str) -> bool:
    path = shutil.which(name)
    if path:
        print(f"[OK]   {name}: {path}")
        return True
    print(f"[FAIL] {name} 缺失 → {hint}")
    return False


def check_fonts() -> bool:
    candidates = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    ]
    found = [p for p in candidates if os.path.exists(p)]
    if found:
        print(f"[OK]   中文字体: {found[0]}")
        return True
    print("[WARN] 未找到中文字体，图片中文可能显示为方框 → apt-get install fonts-noto-cjk")
    return True  # 非致命


def check_codeimg() -> bool:
    """codeimg 技能：代码图渲染的唯一来源。"""
    import codeimg_bridge as cib

    d = cib.find_codeimg_dir()
    if d is None:
        print("[FAIL] codeimg 技能缺失 → 放到同级 skills/codeimg 或设 CPP_TUTOR_CODEIMG")
        return False
    if shutil.which("node") is None:
        print("[FAIL] node 缺失 → codeimg 需要 node ≥ 18（Shiki 分词）")
        return False
    print(f"[OK]   codeimg: {d}")
    return True


def check_layout_engineer() -> bool:
    """layout-engineer 技能：仅 spec 带 architecture 时才必需。"""
    import arch_builder as ab

    d = ab.find_layout_dir()
    if d is None:
        print("[WARN] layout-engineer 缺失 → 架构图将降级为说明卡（其余功能不受影响）")
        return True
    print(f"[OK]   layout-engineer: {d}")
    return True


def main() -> int:
    print(f"Python: {sys.version.split()[0]}  ({sys.executable})\n")
    ok = True
    ok &= check_python_module("docx", "pip install python-docx")
    ok &= check_python_module("PIL", "pip install Pillow")
    ok &= check_python_module("cairosvg", "pip install cairosvg（SVG → PNG）")
    ok &= check_binary("g++", "apt-get install g++")
    check_binary("zip", "apt-get install zip（打包为可选功能）")
    check_fonts()
    ok &= check_codeimg()
    check_layout_engineer()

    print()
    if ok:
        print("环境就绪 ✓")
        return 0
    print("环境不完整 ✗，请按上面提示安装。")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
