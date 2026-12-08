#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""公共工具：路径、slug、日志、子进程执行。

依赖：仅标准库。
"""
from __future__ import annotations

import logging
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path
from typing import Iterable, List, Sequence, Tuple

LOGGER_NAME = "cpp_problem_solver"


def get_logger(verbose: bool = False) -> logging.Logger:
    logger = logging.getLogger(LOGGER_NAME)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
        logger.addHandler(handler)
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)
    return logger


def slugify(text: str, fallback: str = "problem") -> str:
    """把标题转换为安全的目录/文件名。

    中文保留，空格转连字符，去除文件系统非法字符。
    """
    text = unicodedata.normalize("NFKC", text or "").strip()
    if not text:
        return fallback
    # 文件系统非法字符
    text = re.sub(r'[\\/:*?"<>|\r\n\t]+', "-", text)
    # 空白折叠
    text = re.sub(r"\s+", "-", text)
    text = re.sub(r"-+", "-", text).strip("-.")
    # 限制长度，避免超长文件名
    if len(text) > 80:
        text = text[:80].rstrip("-.")
    return text or fallback


def ensure_dir(path: os.PathLike | str) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def run_cmd(
    args: Sequence[str],
    *,
    cwd: os.PathLike | str | None = None,
    input_text: str | None = None,
    timeout: float | None = None,
    logger: logging.Logger | None = None,
) -> Tuple[int, str, str]:
    """执行命令，返回 (returncode, stdout, stderr)。永不抛超时异常。"""
    logger = logger or get_logger()
    logger.debug("run: %s", " ".join(args))
    try:
        proc = subprocess.run(
            list(args),
            cwd=str(cwd) if cwd else None,
            input=input_text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        return proc.returncode, proc.stdout, proc.stderr
    except FileNotFoundError as exc:
        return 127, "", f"command not found: {exc}"
    except subprocess.TimeoutExpired as exc:
        return 124, exc.stdout or "", (exc.stderr or "") + "\n[timeout]"
    except Exception as exc:  # pragma: no cover - defensive
        return 1, "", f"unexpected error: {exc}"


def normalize_output(text: str) -> str:
    """归一化文本用于比较：统一换行、去行尾空白、去末尾空行。"""
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in text.split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


def write_text(path: os.PathLike | str, content: str) -> Path:
    p = Path(path)
    ensure_dir(p.parent)
    p.write_text(content, encoding="utf-8")
    return p


def read_text(path: os.PathLike | str) -> str:
    return Path(path).read_text(encoding="utf-8")


def truncate_lines(text: str, max_lines: int, marker: str = "…") -> List[str]:
    lines = text.split("\n")
    if len(lines) <= max_lines:
        return lines
    head = lines[: max_lines - 1]
    head.append(marker)
    return head


def chunk(items: Iterable, size: int) -> Iterable[list]:
    bucket: list = []
    for item in items:
        bucket.append(item)
        if len(bucket) == size:
            yield bucket
            bucket = []
    if bucket:
        yield bucket
