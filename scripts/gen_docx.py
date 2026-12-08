#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 Word 讲解文档（薄封装）。

用法：python3 scripts/gen_docx.py --spec topic.json --out out/<slug> [--verbose]
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))

from docx_builder import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
