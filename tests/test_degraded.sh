#!/usr/bin/env bash
# 测试：codeimg / layout-engineer 不可用时的降级与 --no-fallback 行为。
#
# 覆盖两条路径：
#   1. 默认：降级为说明卡 + 告警，退出码 0（流水线不中断）
#   2. --no-fallback：直接失败，退出码 4（验收用）
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(cd "$HERE/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

SPEC="$SKILL_DIR/examples/input/copy_topic.json"
DEGRADED_ENV="CPP_TUTOR_CODEIMG=/nonexistent CPP_TUTOR_LAYOUT_ENGINEER=/nonexistent"

echo "==> 路径 1：默认降级（退出码应为 0）"
set +e
env CPP_TUTOR_CODEIMG=/nonexistent CPP_TUTOR_LAYOUT_ENGINEER=/nonexistent \
  python3 "$SKILL_DIR/scripts/gen_images.py" --spec "$SPEC" --out "$TMP/degraded" \
  > "$TMP/d1.log" 2>&1
RC=$?
set -e
[[ $RC -eq 0 ]] || { echo "[FAIL] 降级路径退出码 $RC（应 0）"; cat "$TMP/d1.log"; exit 1; }
grep -q "降级" "$TMP/d1.log" || { echo "[FAIL] 降级未告警"; cat "$TMP/d1.log"; exit 1; }
[[ -f "$TMP/degraded/images/arch-copy-memory.png" ]] || { echo "[FAIL] 降级架构图未生成"; exit 1; }

# 降级架构图必须是“红框说明卡”，不是假装成功的架构图
python3 - "$TMP/degraded/images/arch-copy-memory.png" <<'PY'
import sys
from PIL import Image
import numpy as np
a = np.array(Image.open(sys.argv[1]).convert("RGB")).astype(int)
# 红框 #C00000 像素必须存在（说明卡有 3px 红边）
red = ((np.abs(a - np.array([0xC0, 0x00, 0x00])).sum(axis=2)) < 30)
assert red.sum() > 500, f"降级卡缺少红色警示边框（红像素 {red.sum()}）"
print(f"    降级卡红框像素 {red.sum()}")
PY

echo "==> 路径 2：--no-fallback 必须失败（退出码应为 4）"
set +e
env CPP_TUTOR_CODEIMG=/nonexistent \
  python3 "$SKILL_DIR/scripts/gen_images.py" --spec "$SPEC" --out "$TMP/strict" \
  --no-fallback > "$TMP/d2.log" 2>&1
RC=$?
set -e
[[ $RC -eq 4 ]] || { echo "[FAIL] --no-fallback 退出码 $RC（应 4）"; cat "$TMP/d2.log"; exit 1; }
grep -q "画图失败" "$TMP/d2.log" || { echo "[FAIL] 未报画图失败"; cat "$TMP/d2.log"; exit 1; }

echo ""
echo "[PASS] test_degraded.sh"
