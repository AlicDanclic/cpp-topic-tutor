# 排错手册

按退出码定位。`solve.sh` 退出码：

| 码 | 含义 | 定位 |
|---|---|---|
| 0 | 成功（可能含部分示例失败） | 看 `report/summary.json` |
| 1 | 参数错误 | `--spec` / `--out` |
| 2 | spec 非法 | stderr 列出的问题 |
| 3 | 示例全部编译失败 | `report/compile.log` |
| 4 | 画图失败 | 字体、cairosvg、codeimg、layout-engineer |
| 5 | Word 生成失败 | python-docx 或图片缺失 |

## 常见问题

### 1. `ModuleNotFoundError: No module named 'docx'`
```bash
pip install python-docx
```

### 2. `No module named 'PIL'`
```bash
pip install Pillow
```

### 3b. 代码图没生成，正文里是文本
`gen_images.py` 降级了，日志会有 `WARNING`：
- `codeimg 技能缺失` → 放到同级 `skills/codeimg`，或 `export CPP_TUTOR_CODEIMG=/path/to/codeimg`；
- `node 缺失` → codeimg 需要 node（Shiki 分词）；
- 想看真实失败原因：`bash scripts/solve.sh ... --no-fallback`，会直接报退出码 4 和 stderr。

### 3c. 架构图是红框说明卡（“架构图未能生成”）
layout-engineer 不可用或缺 node：
```bash
export CPP_TUTOR_LAYOUT_ENGINEER=/path/to/layout-engineer
node -v      # 需要 ≥ 22.6（.ts 直跑）
```
注意：降级图**明确标红说明失败**，不会画一张看起来像架构图的错图。

### 3d. `check-drawio` 报边距/图例错误
架构图规范（由 layout-engineer 强制）：
- 节点距画布边 ≥ 64px（`DRAWIO_MIN_MARGIN`）；
- 每张图必须有 `kind="legend"` 容器且至少一个 `legendItem`；
- 层标题带不得压住子节点。
本技能生成的项目骨架已按规范留足边距并自带图例；改 `variables/layout.ts` 时不要碰 `MARGIN`。

### 3e. `Cannot find module '.../vendor/layout-engine/builder.mjs'`
`new-project.mjs` 脚手架没跑成功。先删掉临时项目目录重试，
或手工验证：`node <layout-engineer>/scripts/new-project.mjs --name x --out /tmp/x --kind drawio --view diagram`。

### 3. 图片里的中文是方框/问号
缺中文字体：
```bash
apt-get install -y fonts-noto-cjk
fc-list :lang=zh | head
```
脚本会自动按 `references/04-image-generation.md` 的顺序探测字体。

### 4. 等宽截图里中文错位
说明等宽字体回退到了 DejaVu（不含中文）。确认安装了 Noto CJK；
脚本优先用 `NotoSansCJK-Regular.ttc` 索引 7（Mono CJK SC）。

### 5. 示例编译报 `'iostream' file not found`
把 `g++` 误写成 `gcc`。本技能统一用 `g++ -std=c++17`。

### 6. 某个 demo 编译失败
`report/compile.log` 里有原始 g++ 输出。常见原因：
- `demo.code` 不是完整程序（缺 `#include` 或 `main`）；
- JSON 字符串未转义，代码被截断。

### 7. 示例一直跑不完
死循环。默认 5 秒超时，状态记为 `timeout`。加大时限：`--timeout 30`。

### 8. Word 打开提示内容有问题
生成被中断。删除 `out/<slug>/*.docx` 重跑；若仍失败，检查 `images/` 是否齐全。

### 9. `spec.py` 报 demos / exercises 数量不对
新版规则：`demos` 必须**恰好 1 个**，`exercises` 必须**恰好 2 道**。
多写的删掉，或拆成另一期。报错原文会给出当前数量。

### 10. 路径含空格
所有脚本对路径加引号，支持空格。不要手写未加引号的拼接路径。

## 调试单环节

```bash
python3 scripts/lib/spec.py --spec t.json --normalized /tmp/n.json
python3 scripts/lib/runner.py --spec t.json --out /tmp/t --verbose
python3 scripts/gen_images.py --spec t.json --out /tmp/t --verbose
python3 scripts/gen_docx.py   --spec t.json --out /tmp/t --verbose
```

## 提交问题前请附上

1. `topic.json`（可脱敏）
2. 完整命令与退出码
3. `report/summary.json`
4. `python3 scripts/lib/check_env.py` 输出
