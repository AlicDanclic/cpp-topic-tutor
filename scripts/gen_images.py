#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成知识点交付包所需的图片。

三类图的出处严格分工：
    代码图    → 一律由 codeimg 技能渲染（Shiki 分词 + Carbon 风格卡片）
    架构图    → 一律由 layout-engineer 技能渲染（Layout Tree → drawio → PNG）
    其余图    → 本地 SVG 绘制（image_builder），再经 cairosvg 转 PNG

产物（images/，每张图同时保留 .svg 或 .drawio 源）：
    sec-<n>-code.png        每个小节代码片段的代码图
    demo-<name>-code.png    示例源码的代码图
    demo-<name>.png         示例运行截图（由真实 stdout 生成）
    <arch.file>             架构图（仅当 spec.architecture 存在）
    99-summary.png          关键要点回顾

用法：
    python3 scripts/gen_images.py --spec topic.json --out out/<slug> [--verbose]
退出码：0 成功，2 spec 非法，4 画图失败。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))

from common import get_logger  # noqa: E402
import spec as spec_mod  # noqa: E402
import image_builder as ib  # noqa: E402
import codeimg_bridge as cib  # noqa: E402
import arch_builder as ab  # noqa: E402


def _demo_console_lines(out_dir: Path, demo: dict, summary_by_name: dict) -> list[str]:
    info = summary_by_name.get(demo["name"], {})
    out_file = out_dir / "outputs" / f"{demo['name']}.out"
    actual = out_file.read_text(encoding="utf-8") if out_file.exists() else ""
    lines = [
        f"$ g++ -std=c++17 demos/{demo['name']}.cpp -o bin/{demo['name']}",
        f"$ ./bin/{demo['name']}",
    ]
    if demo.get("run_input", "").strip():
        lines.append("(stdin) " + demo["run_input"].strip().replace("\n", "\\n"))
    lines.append("")
    if info.get("status") == "compile_error":
        return lines + ["[编译失败，详见 report/compile.log]"]
    lines.extend((actual or "(无输出)").split("\n") if actual else ["(编译或运行失败)"])
    if info.get("status") == "mismatch":
        lines += ["", "[结果] ✗ 与预期不一致"]
    elif info.get("matched"):
        lines += ["", "[结果] ✓ 与预期一致"]
    return lines


def generate(spec: dict, out_dir: str, *, logger=None, allow_fallback: bool = True) -> list[str]:
    logger = logger or get_logger()
    out = Path(out_dir)
    images = out / "images"
    images.mkdir(parents=True, exist_ok=True)
    produced: list[str] = []
    sources: list[str] = []

    summary_path = out / "report" / "summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.exists() else {}
    summary_by_name = {d["name"]: d for d in summary.get("demos", [])}

    # ── 1. 小节代码 → 代码图（codeimg）──────────────────────────────────
    for i, sec in enumerate(spec["sections"], start=1):
        code = sec.get("code", "")
        if not code.strip():
            continue
        target = images / f"sec-{i:02d}-code.png"
        try:
            produced.append(cib.render_code_image(
                code, str(target), lang=sec.get("code_lang") or "cpp", logger=logger,
            ))
        except cib.CodeimgUnavailable as exc:
            if not allow_fallback:
                raise
            logger.warning("小节 %d 代码图降级（%s）", i, exc)
            produced.append(ib.render_note(
                f"代码：{sec['heading']}",
                [line for line in code.split("\n")],
                str(target),
            ))
        sources.append(str(target.with_suffix(".svg")) if target.with_suffix(".svg").exists() else "")

    # ── 2. 示例源码 → 代码图（codeimg）──────────────────────────────────
    for demo in spec["demos"]:
        target = images / f"demo-{demo['name']}-code.png"
        try:
            produced.append(cib.render_code_image(
                demo["code"], str(target), logger=logger,
                max_w=1000,
            ))
        except cib.CodeimgUnavailable as exc:
            if not allow_fallback:
                raise
            logger.warning("示例 %s 源码图降级（%s）", demo["name"], exc)
            produced.append(ib.render_note(
                f"示例源码：{demo.get('label') or demo['name']}",
                demo["code"].split("\n"), str(target),
            ))

    # ── 3. 运行截图（SVG，内容取自真实 stdout）─────────────────────────
    for demo in spec["demos"]:
        lines = _demo_console_lines(out, demo, summary_by_name)
        produced.append(ib.render_console(
            lines, str(images / f"demo-{demo['name']}.png"),
            title=demo.get("label") or demo["name"],
        ))

    # ── 4. 架构图（layout-engineer）─────────────────────────────────────
    arch = spec.get("architecture")
    if arch:
        if ab.available():
            try:
                result = ab.build_architecture(arch, str(out), logger=logger)
                produced.append(result["png"])
            except ab.ArchUnavailable as exc:
                if not allow_fallback:
                    raise
                logger.warning("架构图降级（%s）", exc)
                produced.append(ab.placeholder(arch, str(out), logger=logger))
        else:
            if not allow_fallback:
                raise ab.ArchUnavailable("layout-engineer 不可用（node 或技能目录缺失）")
            logger.warning("架构图降级：layout-engineer 不可用")
            produced.append(ab.placeholder(arch, str(out), logger=logger))

    # ── 5. 要点卡片（SVG）──────────────────────────────────────────────
    points = spec.get("key_points") or ["掌握本知识点的核心概念"]
    produced.append(ib.render_points(points, str(images / "99-summary.png"),
                                     title="关键要点回顾"))

    # ── 6. 附加图（spec.extra_images，全部走 SVG）───────────────────────
    for i, extra in enumerate(spec.get("extra_images", []), start=1):
        fname = Path(str(extra.get("file") or f"extra{i}.png")).name
        target = images / fname
        etype = extra.get("type", "note")
        if etype == "points":
            ib.render_points(extra.get("points", []), str(target), title=extra.get("title", "要点"))
        elif etype == "console":
            ib.render_console(extra.get("lines", []), str(target), title=extra.get("title", "运行结果"))
        else:
            ib.render_note(extra.get("title", "说明"), extra.get("lines", []), str(target))
        produced.append(str(target))

    # 交付目录内不再保留 .svg 源（Word 只认 PNG）；源图随 zip 一并留档在 sources/
    kept = []
    for p in produced:
        svg = Path(p).with_suffix(".svg")
        if svg.exists():
            src_dir = out / "sources"
            src_dir.mkdir(parents=True, exist_ok=True)
            dst = src_dir / svg.name
            if dst.exists():
                dst.unlink()
            svg.replace(dst)
            kept.append(str(dst))
    for p in produced:
        if Path(p).suffix == ".drawio":
            src_dir = out / "sources"
            src_dir.mkdir(parents=True, exist_ok=True)
            Path(p).replace(src_dir / Path(p).name)

    (images / "index.json").write_text(
        json.dumps({
            "images": [Path(p).name for p in produced if Path(p).exists()],
            "sources": [Path(p).name for p in kept],
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    logger.info("已生成 %d 张图片", len([p for p in produced if Path(p).exists()]))
    return produced


def main(argv=None):
    parser = argparse.ArgumentParser(description="生成知识点交付包图片")
    parser.add_argument("--spec", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--no-fallback", action="store_true",
                        help="codeimg / layout-engineer 不可用时直接失败，不降级")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv)

    logger = get_logger(args.verbose)
    try:
        sp = spec_mod.normalize(spec_mod.load_spec(args.spec))
        spec_mod.validate(sp)
    except spec_mod.SpecError as exc:
        logger.error("spec 非法: %s", exc)
        return 2

    try:
        generate(sp, args.out, logger=logger, allow_fallback=not args.no_fallback)
    except Exception as exc:  # noqa: BLE001
        logger.error("画图失败: %s", exc)
        return 4
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
