# 批量模式

一次生成多个知识点（多期连载）讲解包。

## 1. 目录约定

```
batch/
├── topics/
│   ├── pointer.json
│   ├── array.json
│   └── struct.json
└── out/
```

每个 JSON 都是一份合法 topic spec。

## 2. 串行批量

```bash
for spec in topics/*.json; do
  echo "==> $spec"
  bash "$SKILL_DIR/scripts/solve.sh" --spec "$spec" --out out/ || echo "[FAIL] $spec"
done
```

`|| echo` 保证一个失败不阻断其余。

## 3. 并行

知识点之间无共享状态，可并行：

```bash
ls topics/*.json | xargs -P 4 -I{} bash scripts/solve.sh --spec {} --out out/
```

要求每个 `id`/`title` 生成的 slug 唯一，否则会互相覆盖。

## 4. 汇总索引

批量结束后生成一份总目录，便于检查：

```bash
python3 - <<'PY'
import json, pathlib
rows = []
for p in pathlib.Path("out").glob("*/report/summary.json"):
    d = json.loads(p.read_text(encoding="utf-8"))
    rows.append((d["title"], d["run_ok"], d["total"], d["ok"]))
for title, run_ok, total, ok in sorted(rows):
    print(f"{'OK ' if ok else 'ERR'}  {title}: {run_ok}/{total} 示例可运行")
PY
```

## 5. 收敛策略

| 规模 | 建议 |
|---|---|
| ≤ 10 个知识点 | 串行，便于看日志 |
| 10–50 | `xargs -P 4` |
| > 50 | 并行编译，串行生成 Word（避免字体/资源竞争） |

## 6. 连载一致性

同一系列建议共享：

- 相同的 `source` 前缀；
- 统一的 `audience` 与 `difficulty` 用词；
- 统一在最后放“下一篇预告”到 `exercises` 或 overview。

这样多期文档风格才会一致。
