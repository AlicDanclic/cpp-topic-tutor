#!/usr/bin/env bash
# cpp-topic-tutor 主编排：知识点 spec -> 可运行示例 + 图片 + Word + zip。
#
# 用法：
#   bash scripts/solve.sh --spec topic.json --out out/ \
#        [--std c++17] [--timeout 5] [--no-compile] [--no-fallback] [--skip-zip] [--verbose]
#
# 依赖（缺一不可，缺了会降级并告警；--no-fallback 则直接失败）：
#   g++ / python3 / python-docx / cairosvg / codeimg 技能 / layout-engineer 技能（仅架构图需要）
#
# 退出码：
#   0 成功 / 1 参数错误 / 2 spec 非法 / 3 示例编译失败 / 4 画图失败 / 5 Word 失败
set -uo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LIB="$SKILL_DIR/scripts/lib"

SPEC=""
OUT="out"
STD="c++17"
TIMEOUT="5"
NO_COMPILE=0
NO_FALLBACK=0
SKIP_ZIP=0
VERBOSE=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --spec) SPEC="$2"; shift 2 ;;
    --out) OUT="$2"; shift 2 ;;
    --std) STD="$2"; shift 2 ;;
    --timeout) TIMEOUT="$2"; shift 2 ;;
    --no-compile) NO_COMPILE=1; shift ;;
    --no-fallback) NO_FALLBACK=1; shift ;;
    --skip-zip) SKIP_ZIP=1; shift ;;
    --verbose) VERBOSE=1; shift ;;
    -h|--help) grep '^#' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "[error] 未知参数: $1" >&2; exit 1 ;;
  esac
done

[[ -n "$SPEC" ]] || { echo "[error] 必须提供 --spec" >&2; exit 1; }
[[ -f "$SPEC" ]] || { echo "[error] spec 文件不存在: $SPEC" >&2; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo "[error] 需要 python3" >&2; exit 1; }

TMP_SPEC="$(mktemp -t topic.XXXXXX.json)"
trap 'rm -f "$TMP_SPEC"' EXIT

# 1) 校验并规范化
if ! python3 "$LIB/spec.py" --spec "$SPEC" --normalized "$TMP_SPEC"; then
  echo "[error] spec 校验失败" >&2
  exit 2
fi

SLUG="$(python3 -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8'))['slug'])" "$TMP_SPEC")"
FILE_NAME="$(python3 -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8'))['file_name'])" "$TMP_SPEC")"
DEST="$OUT/$SLUG"
mkdir -p "$DEST"

echo "[info] 技能目录 : $SKILL_DIR"
echo "[info] 交付目录 : $DEST"
echo "[info] 知识点   : $(python3 -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8'))['topic'])" "$TMP_SPEC")"
echo "[info] 文档名   : $FILE_NAME.docx"

# 2) 编译并运行所有示例
if [[ "$NO_COMPILE" -eq 1 ]]; then
  echo "[warn] --no-compile：跳过编译与运行"
  mkdir -p "$DEST/report" "$DEST/outputs"
  python3 - "$TMP_SPEC" "$DEST/report/summary.json" <<'PY'
import json, sys
spec = json.load(open(sys.argv[1], encoding="utf-8"))
summary = {
    "slug": spec["slug"], "title": spec["title"],
    "demos": [{"name": d["name"], "label": d.get("label", d["name"]), "compile_ok": False,
               "status": "skipped", "actual": "", "expect": d.get("expect", "")} for d in spec["demos"]],
    "total": len(spec["demos"]), "compiled_ok": 0, "run_ok": 0, "ok": False,
    "note": "no-compile",
}
open(sys.argv[2], "w", encoding="utf-8").write(json.dumps(summary, ensure_ascii=False, indent=2))
PY
else
  RUN_ARGS=(--spec "$TMP_SPEC" --out "$DEST" --std "$STD" --timeout "$TIMEOUT")
  [[ "$VERBOSE" -eq 1 ]] && RUN_ARGS+=(--verbose)
  if ! python3 "$LIB/runner.py" "${RUN_ARGS[@]}"; then
    echo "[error] 示例编译失败，日志见 $DEST/report/compile.log" >&2
    exit 3
  fi
fi

# 3) 生成图片（代码图 = codeimg；架构图 = layout-engineer；其余 = 本地 SVG）
IMG_ARGS=(--spec "$TMP_SPEC" --out "$DEST")
[[ "$VERBOSE" -eq 1 ]] && IMG_ARGS+=(--verbose)
[[ "${NO_FALLBACK:-0}" -eq 1 ]] && IMG_ARGS+=(--no-fallback)
if ! python3 "$SKILL_DIR/scripts/gen_images.py" "${IMG_ARGS[@]}"; then
  echo "[error] 生成图片失败" >&2
  exit 4
fi

# 4) 生成 Word
DOCX_ARGS=(--spec "$TMP_SPEC" --out "$DEST")
[[ "$VERBOSE" -eq 1 ]] && DOCX_ARGS+=(--verbose)
if ! python3 "$SKILL_DIR/scripts/gen_docx.py" "${DOCX_ARGS[@]}"; then
  echo "[error] 生成 Word 失败" >&2
  exit 5
fi

# 5) 交付 README
python3 - "$TMP_SPEC" "$DEST" <<'PY'
import json, sys
from pathlib import Path
spec = json.load(open(sys.argv[1], encoding="utf-8"))
d = Path(sys.argv[2])
report = json.loads((d / "report" / "summary.json").read_text(encoding="utf-8")) if (d / "report" / "summary.json").exists() else {}
demo_rows = "\n".join(
    f"| `demos/{x['name']}.cpp` | `bin/{x['name']}` | {x.get('status','-')} |" for x in report.get("demos", [])
)
arch_row = ""
if spec.get("architecture"):
    arch_row = f"| `images/{spec['architecture'].get('file')}` | 架构图（layout-engineer · 源 .drawio 见 sources/） |\n"
readme = f"""# {spec.get('doc_title') or spec['title']}

> 知识点讲解 · 由 cpp-topic-tutor 生成 · 难度：{spec.get('difficulty')} · 面向：{spec.get('audience')}
> 交付文件名：`{spec.get('file_name') or spec['slug']}.docx`

## 交付内容

| 路径 | 说明 |
|---|---|
| `{spec.get('file_name') or spec['slug']}.docx` | 知识点讲解 Word（代码以图片呈现） |
{arch_row}| `images/sec-*-code.png` | 各小节代码图（codeimg 渲染） |
| `images/demo-*-code.png` | 示例源码代码图（codeimg 渲染） |
| `images/demo-*.png` | 示例运行截图（取自真实 stdout） |
| `images/99-summary.png` | 关键要点回顾 |
| `sources/*.svg` / `*.drawio` | 图片源文件，可再编辑 |
| `demos/*.cpp` | 可运行示例源码 |
| `bin/*` | 编译后的可执行文件 |
| `outputs/*.out` | 示例实际输出 |
| `report/summary.json` | 编译/运行汇总 |

## 示例程序

| 源码 | 可执行文件 | 状态 |
|---|---|---|
{demo_rows}

## 运行

```bash
for f in demos/*.cpp; do
  n=$(basename "$f" .cpp)
  g++ -std=c++17 "$f" -o "bin/$n" && "./bin/$n"
done
```
"""
(d / "README.md").write_text(readme, encoding="utf-8")
print("[ok] 已写入交付 README.md")
PY

# 6) 打包
if [[ "$SKIP_ZIP" -eq 0 ]]; then
  bash "$SKILL_DIR/scripts/package.sh" --dir "$DEST" || echo "[warn] 打包失败，可忽略"
fi

echo ""
echo "[done] 交付包已生成: $DEST"
