#!/usr/bin/env bash
# 打包交付目录为 zip。
#
# 用法：
#   bash scripts/package.sh --dir out/demo [--name demo-package]
#
# 说明：--name 决定 zip 文件名；不传时用交付目录名（含栏目化标题）。
#
# 退出码：0 成功，1 参数错误。
set -euo pipefail

DIR=""
NAME=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --dir) DIR="$2"; shift 2 ;;
    --name) NAME="$2"; shift 2 ;;
    -h|--help) grep '^#' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "[error] 未知参数: $1" >&2; exit 1 ;;
  esac
done

[[ -n "$DIR" && -d "$DIR" ]] || { echo "[error] 交付目录不存在: $DIR" >&2; exit 1; }

BASE="$(basename "$DIR")"
[[ -n "$NAME" ]] || NAME="$BASE"

# 若目录内没有 README，补一份最小说明
if [[ ! -f "$DIR/README.md" ]]; then
  cat > "$DIR/README.md" <<EOF
# 交付说明

本目录由 cpp-problem-solver 生成。

- \`$(basename "$(ls "$DIR"/*.docx 2>/dev/null | head -1)" 2>/dev/null)\` — 讲解文档
- \`images/\` — 流程图、运行截图、要点卡片
- \`src/\` — C++ 源码
- \`bin/\` — 可执行文件
- \`testcases/\` — 测试用例
- \`report/\` — 运行日志与结果
EOF
fi

cd "$DIR"
ZIP_OUT="$(cd .. && pwd)/$NAME.zip"
rm -f "$ZIP_OUT"
if command -v zip >/dev/null 2>&1; then
  zip -qr "$ZIP_OUT" . -x '*.zip'
  echo "[ok] 打包完成: $ZIP_OUT"
else
  # 回退到 Python 的 zipfile，避免强依赖 zip 命令
  python3 - "$ZIP_OUT" . <<'PY'
import os, sys, zipfile
out, root = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for base, _dirs, files in os.walk(root):
        for name in files:
            full = os.path.join(base, name)
            if full.endswith(".zip"):
                continue
            z.write(full, os.path.relpath(full, root))
print(f"[ok] 打包完成(python): {out}")
PY
fi
