#!/usr/bin/env bash
# 运行示例：从 examples/input/copy_topic.json 生成“拷贝构造与深浅拷贝”讲解包。
#
# 用法：bash examples/run_example.sh [输出目录]
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(cd "$HERE/.." && pwd)"
OUT="${1:-$SKILL_DIR/examples/output}"

bash "$SKILL_DIR/scripts/solve.sh" \
  --spec "$HERE/input/copy_topic.json" \
  --out "$OUT" \
  --verbose

echo ""
echo "产物目录：$OUT/copy-constructor-deep-shallow"
find "$OUT/copy-constructor-deep-shallow" -maxdepth 2 -type f | sort
