#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""编译并运行知识点里的所有示例程序，产出 outputs/ 与 report/。

用法：
    python3 scripts/lib/runner.py --spec topic.json --out out/<slug> \
        [--std c++17] [--timeout 5] [--verbose]

退出码：0 成功（含部分示例运行失败），3 全部编译失败 / 无示例编译成功。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import get_logger, normalize_output, run_cmd, write_text  # noqa: E402
import spec as spec_mod  # noqa: E402


def compile_one(
    src: str,
    out_bin: str,
    *,
    std: str = "c++17",
    cxxflags: str = "-O2 -Wall",
    logger=None,
) -> tuple[bool, str]:
    logger = logger or get_logger()
    Path(out_bin).parent.mkdir(parents=True, exist_ok=True)
    cmd = ["g++", f"-std={std}", *cxxflags.split(), src, "-o", out_bin]
    rc, stdout, stderr = run_cmd(cmd, logger=logger)
    log = "$ " + " ".join(cmd) + "\n" + stdout + stderr
    if rc == 0:
        try:
            os.chmod(out_bin, 0o755)
        except OSError:
            pass
        logger.info("编译成功: %s", out_bin)
        return True, log
    logger.error("编译失败: %s", src)
    return False, log


def build_demo_console(name: str, code_file: str, bin_path: str, demo: dict, actual: str, ok: bool) -> list[str]:
    lines = [
        f"$ g++ -std=c++17 -O2 -Wall {code_file} -o {bin_path}",
        "$ ./" + Path(bin_path).name,
    ]
    if demo.get("run_input", "").strip():
        lines.append(f"(stdin) {demo['run_input'].strip()}")
    lines.append("")
    lines.extend((actual or "(无输出)").split("\n"))
    if demo.get("expect", "").strip():
        lines.append("")
        lines.append("[结果] " + ("✓ 与预期一致" if ok else "✗ 与预期不一致"))
    return lines


def run(
    spec: dict,
    out_dir: str,
    *,
    std: str = "c++17",
    cxxflags: str = "-O2 -Wall",
    timeout: float = 5.0,
    logger=None,
) -> dict:
    logger = logger or get_logger()
    out = Path(out_dir)
    demo_dir = out / "demos"
    bin_dir = out / "bin"
    out_dir_ = out / "outputs"
    report_dir = out / "report"
    for d in (demo_dir, bin_dir, out_dir_, report_dir):
        d.mkdir(parents=True, exist_ok=True)

    demos = spec_mod.materialize_demos(spec, str(demo_dir))

    results = []
    all_compile_logs = []
    compiled_any = False
    for demo in demos:
        name = demo["name"]
        bin_path = str(bin_dir / name)
        ok_c, clog = compile_one(
            demo["src"], bin_path, std=std, cxxflags=cxxflags, logger=logger
        )
        all_compile_logs.append(f"# ==== {name} ====\n{clog}")
        entry = {
            "name": name,
            "label": demo.get("label") or name,
            "desc": demo.get("desc", ""),
            "src": demo["src"],
            "bin": bin_path if ok_c else "",
            "compile_ok": ok_c,
            "run_input": demo.get("run_input", ""),
            "expect": demo.get("expect", ""),
            "actual": "",
            "status": "compile_error",
            "matched": None,
        }
        if ok_c:
            compiled_any = True
            rc, stdout, stderr = run_cmd(
                [bin_path], input_text=demo.get("run_input", ""), timeout=timeout
            )
            actual = normalize_output(stdout)
            timed_out = rc == 124
            entry["actual"] = actual
            entry["stderr"] = stderr.strip()
            entry["rc"] = rc
            if timed_out:
                entry["status"] = "timeout"
            else:
                entry["status"] = "ok"
            if demo.get("expect", "").strip():
                entry["matched"] = actual == normalize_output(demo["expect"])
                if not entry["matched"]:
                    entry["status"] = "mismatch"
            write_text(out_dir_ / f"{name}.out", stdout)
            logger.info("示例 %s 运行完成（%s）", name, entry["status"])
        else:
            write_text(out_dir_ / f"{name}.out", "")
            logger.warning("示例 %s 编译失败", name)
        results.append(entry)

    write_text(report_dir / "compile.log", "\n\n".join(all_compile_logs))

    errors = [r for r in results if r["status"] in ("compile_error",)]
    summary = {
        "slug": spec["slug"],
        "title": spec["title"],
        "demos": results,
        "total": len(results),
        "compiled_ok": sum(1 for r in results if r["compile_ok"]),
        "run_ok": sum(1 for r in results if r["status"] == "ok"),
        "ok": len(errors) == 0 and compiled_any,
    }
    write_text(report_dir / "summary.json", json.dumps(summary, ensure_ascii=False, indent=2))
    write_text(report_dir / "run.log", "\n".join(
        f"[{r['status']}] {r['name']}" for r in results
    ))

    return {"ok": summary["ok"], "summary": summary, "demos": results}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="编译并运行知识点示例")
    parser.add_argument("--spec", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--std", default="c++17")
    parser.add_argument("--cxxflags", default="-O2 -Wall")
    parser.add_argument("--timeout", type=float, default=5.0)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv)

    logger = get_logger(args.verbose)
    try:
        sp = spec_mod.normalize(spec_mod.load_spec(args.spec))
        spec_mod.validate(sp)
    except spec_mod.SpecError as exc:
        logger.error("spec 非法: %s", exc)
        return 2

    result = run(sp, args.out, std=args.std, cxxflags=args.cxxflags,
                 timeout=args.timeout, logger=logger)
    return 0 if result["ok"] else 3


if __name__ == "__main__":
    raise SystemExit(main())
