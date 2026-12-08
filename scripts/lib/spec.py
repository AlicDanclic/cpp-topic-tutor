#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""知识点 spec（topic.json）的加载、校验与规范化。

一个“选题”= 一个知识点（如：指针、数组、结构体、数据类型）。
spec 描述：导读、若干讲解小节（每节带代码图）、恰好 1 个可运行示例、恰好 2 道练习，
以及可选的架构图（architecture）。

命名规则（栏目化）：
    title  = 【我为同学解难题|第 X 期】C++程序设计 <主题>
    body   = 【我为同学解难题|第 X 期】C++程序设计 <主题> 第 n 期
    slug   = 同 title（作为 docx 文件名与目录名）
  其中 X 是专栏总期号（如 318），n 是 C++ 系列的第几期（如 22）。
  两者都由 spec 的 issue / series_no 字段声明，未声明时按占位处理。

用法：
    python3 scripts/lib/spec.py --spec pointer.json --normalized /tmp/n.json
退出码：0 成功，2 spec 非法。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import get_logger, slugify, write_text  # noqa: E402



# ---------------------------------------------------------------- 命名规则

DEFAULT_COLUMN = "我为同学解难题"


def normalize_issue(value) -> str:
    """专栏总期号：接受 318 / "318" / "第318期" / "第 318 期"，统一为纯数字串。

    未提供时返回空串，标题里留占位 "第 X 期"——不猜期号，猜错比留空更糟。
    """
    if value is None:
        return ""
    if isinstance(value, int):
        return str(value)
    text = str(value).strip()
    if not text:
        return ""
    digits = re.sub(r"[^0-9]", "", text)
    return digits or ""


def normalize_series_no(value) -> str:
    """C++ 系列第几期：同 issue 的宽松解析；未提供时返回空串。"""
    return normalize_issue(value)


def format_title(column: str, issue: str, topic: str, series_no: str, *,
                 with_series: bool) -> str:
    """拼装栏目化标题。

    doc_title（Word 大标题）: 【我为同学解难题|第 318 期】C++程序设计 拷贝构造与深浅拷贝
    title（文件名/完整名）   : 同上 + " 第 22 期"
    slug（目录名）           : 默认同 title；spec 里显式给 id 时改用 id（便于连载归档）
    """
    col = column or DEFAULT_COLUMN
    tag = f"第 {issue} 期" if issue else "第 X 期"
    head = f"【{col}|{tag}】C++程序设计"
    body = f"{head} {topic}".strip()
    if with_series and series_no:
        body = f"{body} 第 {series_no} 期"
    return body


class SpecError(ValueError):
    """spec 校验失败。"""


def load_spec(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        raise SpecError(f"spec 文件不存在: {path}")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SpecError(f"JSON 解析失败（第 {exc.lineno} 行）: {exc.msg}") from exc
    if not isinstance(data, dict):
        raise SpecError("spec 顶层必须是 JSON 对象")
    return data


def _list(value, field: str) -> list:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    raise SpecError(f"字段 {field} 必须是数组")


def _slug_name(name: str, fallback: str) -> str:
    s = slugify(name, fallback=fallback)
    # 示例文件名只保留 ASCII 更安全；若 slug 含中文则加序号兜底
    return s


def normalize(spec: dict) -> dict:
    out = json.loads(json.dumps(spec, ensure_ascii=False))

    out["topic"] = str(out.get("topic") or out.get("title") or "").strip()
    out["issue"] = normalize_issue(out.get("issue"))
    out["series_no"] = normalize_series_no(out.get("series_no"))
    out["column"] = str(out.get("column") or DEFAULT_COLUMN).strip()
    out["title"] = format_title(out["column"], out["issue"], out["topic"],
                                out["series_no"], with_series=True)
    out["doc_title"] = format_title(out["column"], out["issue"], out["topic"],
                                    out["series_no"], with_series=False)
    out["slug"] = slugify(out.get("id") or out["title"], fallback=out["topic"] or "topic")
    if out.get("id"):
        # 显式 id 优先（连载拆期时用来区分目录），但文件名仍用栏目化标题
        out["slug"] = slugify(out["id"], fallback="topic")
        out["file_name"] = slugify(out["title"], fallback=out["slug"])
    else:
        out["file_name"] = out["slug"]
    out.setdefault("id", out["slug"])
    out.setdefault("subject", "C++")
    out.setdefault("source", "")
    out.setdefault("difficulty", "未标注")
    out.setdefault("audience", "C/C++ 初学者")
    out.setdefault("tags", [])
    out.setdefault("author", "")
    out.setdefault("reviewer", "")
    out.setdefault("overview", "")
    # objectives 已停用（文档不再输出“学习目标”），保留字段仅为兼容旧 spec
    out.setdefault("objectives", [])
    out.setdefault("key_points", [])

    # 讲解小节
    sections = []
    for i, sec in enumerate(_list(out.get("sections"), "sections"), start=1):
        if not isinstance(sec, dict):
            raise SpecError(f"section #{i} 必须是对象")
        heading = str(sec.get("heading") or f"第 {i} 节").strip()
        sections.append(
            {
                "heading": heading,
                "body": str(sec.get("body", "")).strip(),
                "code": str(sec.get("code", "")),
                "code_lang": str(sec.get("code_lang") or "cpp"),
                "output": str(sec.get("output", "")),
                "tip": str(sec.get("tip", "")),
                "image": str(sec.get("image", "")),
            }
        )
    out["sections"] = sections

    # 可运行示例
    demos = []
    used = set()
    for i, demo in enumerate(_list(out.get("demos"), "demos"), start=1):
        if not isinstance(demo, dict):
            raise SpecError(f"demo #{i} 必须是对象")
        raw_name = str(demo.get("name") or f"demo{i}")
        name = slugify(raw_name, fallback=f"demo{i}")
        if name in used:
            name = f"{name}-{i}"
        used.add(name)
        demos.append(
            {
                "name": name,
                "label": str(demo.get("label") or raw_name),
                "desc": str(demo.get("desc", "")).strip(),
                "code": str(demo.get("code", "")),
                "run_input": str(demo.get("run_input", "")),
                "expect": str(demo.get("expect", "")),
                "show_source": bool(demo.get("show_source", True)),
            }
        )
    out["demos"] = demos

    # 可选架构图（layout-engineer 通道）
    arch = out.get("architecture")
    if isinstance(arch, dict):
        rows = []
        for i, row in enumerate(_list(arch.get("rows"), "architecture.rows"), start=1):
            if not isinstance(row, dict):
                raise SpecError(f"architecture.rows #{i} 必须是对象")
            items = []
            for j, it in enumerate(_list(row.get("items"), f"architecture.rows[{i}].items"), start=1):
                if not isinstance(it, dict):
                    raise SpecError(f"architecture.rows[{i}].items #{j} 必须是对象")
                items.append(
                    {
                        "id": str(it.get("id") or f"r{i}-i{j}"),
                        "label": str(it.get("label") or ""),
                        "note": [str(x) for x in _list(it.get("note"), "item.note")],
                    }
                )
            rows.append({"label": str(row.get("label") or f"第 {i} 层"), "items": items})
        edges = []
        for i, ed in enumerate(_list(arch.get("edges"), "architecture.edges"), start=1):
            if not isinstance(ed, dict):
                raise SpecError(f"architecture.edges #{i} 必须是对象")
            edges.append(
                {
                    "from": str(ed.get("from") or ""),
                    "to": str(ed.get("to") or ""),
                    "label": str(ed.get("label") or ""),
                    "role": str(ed.get("role") or "data"),
                }
            )
        out["architecture"] = {
            "file": str(arch.get("file") or "arch-diagram.png"),
            # 默认用主题而不是栏目化标题：图内标题过长会横向溢出
            "title": str(arch.get("title") or out["topic"]),
            "view": str(arch.get("view") or "diagram"),
            "caption": str(arch.get("caption") or "架构图"),
            "rows": rows,
            "edges": edges,
        }
    elif arch is None:
        out["architecture"] = None
    else:
        raise SpecError("architecture 必须是对象")

    # 练习
    exercises = []
    for i, ex in enumerate(_list(out.get("exercises"), "exercises"), start=1):
        if isinstance(ex, str):
            exercises.append({"q": ex, "answer": ""})
        elif isinstance(ex, dict):
            exercises.append({"q": str(ex.get("q", "")), "answer": str(ex.get("answer", ""))})
        else:
            raise SpecError(f"exercise #{i} 必须是字符串或对象")
    out["exercises"] = exercises

    return out


def validate(spec: dict) -> None:
    problems: list[str] = []

    if not spec.get("title"):
        problems.append("缺少必填字段: title")
    if not spec.get("overview"):
        problems.append("缺少必填字段: overview（知识点概述）")
    if not spec.get("sections"):
        problems.append("sections 至少需要 1 个讲解小节")
    if not spec.get("demos"):
        problems.append("demos 至少需要 1 个可运行示例")
    elif len(spec["demos"]) != 1:
        problems.append(f"demos 必须恰好 1 个（当前 {len(spec['demos'])} 个）：每篇只给一个示例")

    if len(spec.get("exercises", [])) != 2:
        problems.append(f"exercises 必须恰好 2 题（当前 {len(spec.get('exercises', []))} 题）")

    arch = spec.get("architecture")
    if arch:
        if not arch.get("rows"):
            problems.append("architecture.rows 至少需要 1 层")
        ids = {it["id"] for row in arch.get("rows", []) for it in row["items"]}
        for i, ed in enumerate(arch.get("edges", []), start=1):
            if ed["from"] not in ids:
                problems.append(f"architecture.edges #{i} 的 from 不存在: {ed['from']}")
            if ed["to"] not in ids:
                problems.append(f"architecture.edges #{i} 的 to 不存在: {ed['to']}")

    for i, sec in enumerate(spec.get("sections", []), start=1):
        if not sec.get("heading"):
            problems.append(f"section #{i} 缺少 heading")
        if not sec.get("body") and not sec.get("code"):
            problems.append(f"section #{i} 至少要有 body 或 code")

    for i, demo in enumerate(spec.get("demos", []), start=1):
        code = demo.get("code", "")
        if not code.strip():
            problems.append(f"demo #{i} ({demo.get('name')}) 缺少 code")
        elif "main" not in code:
            problems.append(f"demo #{i} ({demo.get('name')}) 的 code 中未找到 main 函数")

    if problems:
        raise SpecError("；".join(problems))


def materialize_demos(spec: dict, demo_dir: str) -> list[dict]:
    """把每个 demo 的代码写到 demo_dir，返回带路径的 demo 列表。"""
    d = Path(demo_dir)
    d.mkdir(parents=True, exist_ok=True)
    results = []
    for demo in spec["demos"]:
        src = d / f"{demo['name']}.cpp"
        write_text(src, demo["code"])
        results.append({**demo, "src": str(src)})
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="校验并规范化知识点 spec")
    parser.add_argument("--spec", required=True)
    parser.add_argument("--normalized", help="输出规范化 JSON 的路径")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv)

    logger = get_logger(args.verbose)
    try:
        spec = normalize(load_spec(args.spec))
        validate(spec)
    except SpecError as exc:
        logger.error("spec 非法: %s", exc)
        return 2

    payload = json.dumps(spec, ensure_ascii=False, indent=2)
    if args.normalized:
        write_text(args.normalized, payload)
        logger.info("规范化写入 %s", args.normalized)
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
