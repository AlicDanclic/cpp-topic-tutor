#!/usr/bin/env bash
# 编译 C++ 源码为可执行文件。
#
# 用法：
#   bash scripts/compile.sh --src src/solution.cpp --out bin/solution \
#        [--std c++17] [--cxxflags "-O2 -Wall"] [--ldflags "-lSDL2"]
#   --src 支持空格分隔的多个源文件。
#
# 退出码：0 成功，1 参数错误，3 编译失败。
set -euo pipefail

STD="c++17"
CXXFLAGS="-O2 -Wall"
LDFLAGS=""
SRC=""
OUT=""
CXX="${CXX:-g++}"

usage() {
  grep '^#' "$0" | sed 's/^# \{0,1\}//'
  exit 1
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --src) SRC="$2"; shift 2 ;;
    --out) OUT="$2"; shift 2 ;;
    --std) STD="$2"; shift 2 ;;
    --cxxflags) CXXFLAGS="$2"; shift 2 ;;
    --ldflags) LDFLAGS="$2"; shift 2 ;;
    -h|--help) usage ;;
    *) echo "[error] 未知参数: $1" >&2; usage ;;
  esac
done

[[ -n "$SRC" && -n "$OUT" ]] || { echo "[error] 必须提供 --src 和 --out" >&2; exit 1; }

command -v "$CXX" >/dev/null 2>&1 || { echo "[error] 找不到编译器: $CXX" >&2; exit 3; }

mkdir -p "$(dirname "$OUT")"

# shellcheck disable=SC2086
if "$CXX" -std="$STD" $CXXFLAGS $SRC -o "$OUT" $LDFLAGS; then
  chmod +x "$OUT" 2>/dev/null || true
  echo "[ok] 编译成功: $OUT"
  exit 0
else
  rc=$?
  echo "[error] 编译失败（退出码 $rc）" >&2
  exit 3
fi
