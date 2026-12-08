#!/usr/bin/env bash
# 测试：compile.sh 能编译并运行一个最小 C++ 程序。
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(cd "$HERE/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

cat > "$TMP/hello.cpp" <<'CPP'
#include <iostream>
int main() {
    long long a, b;
    if (!(std::cin >> a >> b)) return 0;
    std::cout << a + b << '\n';
    return 0;
}
CPP

bash "$SKILL_DIR/scripts/compile.sh" --src "$TMP/hello.cpp" --out "$TMP/hello"
[[ -x "$TMP/hello" ]] || { echo "[FAIL] 可执行文件未生成"; exit 1; }

OUT="$(printf '3 4\n' | "$TMP/hello")"
[[ "$OUT" == "7" ]] || { echo "[FAIL] 期望 7，实际 $OUT"; exit 1; }

echo "[PASS] test_compile.sh"
