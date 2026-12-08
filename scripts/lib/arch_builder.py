#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""layout-engineer 桥：把 spec.architecture 画成 draw.io 架构图并导出 PNG。

为什么走 layout-engineer 而不是自己画：
    架构图要求“几何可复算、可校验、可重画”——这正是 Layout Tree 的强项。
    这里只做三件事：翻译 spec → 项目骨架、调 build-tree、调序列化器出图。
    所有坐标由 src/layout/index.ts 里的纯函数算出，本文件不出现任何像素值。

流程（全在临时工作目录内，不污染交付目录）：
    1. new-project.mjs --kind drawio 生成自包含项目（含 vendor/layout-engine）
    2. 覆写 variables/ 与 src/layout/index.ts
    3. build-tree.mjs        → layout-tree/<view>.json（并做纯函数性检查）
    4. check-confirmation --write-fixture（CI 夹具确认，非人工）
    5. serializers/drawio.mjs → drawio/<view>.drawio + .png
    6. 把 .drawio 与 .png 拷回交付目录 images/

依赖：node ≥ 22.6、layout-engineer 技能目录。缺失即抛 ArchUnavailable，
由调用方降级（不会静默出一张错图）。
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent.parent


class ArchUnavailable(RuntimeError):
    """layout-engineer 不可用（找不到技能目录 / node 版本低 / 构建失败）。"""


def _candidates() -> list[Path]:
    out: list[Path] = []
    # 显式设置时**只**用这个路径（覆盖，而不是追加）：便于验收降级路径
    env = os.environ.get("CPP_TUTOR_LAYOUT_ENGINEER", "").strip()
    if env:
        return [Path(env).expanduser()]
    out.append(SKILL_DIR.parent / "layout-engineer")
    out.append(Path("~/.pi/agent/skills/layout-engineer").expanduser())
    return out


def find_layout_dir() -> Path | None:
    for d in _candidates():
        if (d / "scriptS_placeholder").exists():  # pragma: no cover - 占位，见下方真实判定
            return d
        if (d / "layout" / "scripts" / "build-tree.mjs").is_file() and \
           (d / "drawio" / "scripts" / "serializers" / "drawio.mjs").is_file():
            return d
    return None


def available() -> bool:
    if shutil.which("node") is None:
        return False
    return find_layout_dir() is not None


# ---------------------------------------------------------------- 项目骨架

_LAYOUT_TS = """// 卡片行布局的变量（唯一几何来源；渲染器不参与任何坐标计算）
import { DRAWIO_METRICS, SPACE } from "./tokens.ts";

// MARGIN 必须 ≥ DRAWIO_METRICS.minMargin（64），否则 check-drawio 会判边距不足
export const CANVAS_W = 1120;
export const MARGIN = SPACE.xxl;
export const TITLE_H = 48;
export const TITLE_GAP = SPACE.xxl;
export const ROW_GAP = SPACE.xxl;
export const ROW_PAD = SPACE.md;
export const PAD = SPACE.md;
export const HEAD_H = DRAWIO_METRICS.layerHeadH;
export const ITEM_H = 64;
export const ITEM_GAP = SPACE.lg;
export const LEGEND_ROW_H = SPACE.lg;
export const LEGEND_ITEMS = ["数据流向", "控制 / 释放"];
"""

_INDEX_TS = """/**
 * 布局计算入口（纯函数）—— {TITLE}（drawio 架构图 · 单视图 {VIEW}）
 *
 * 契约：buildLayout(breakpoint) -> LayoutTree
 * 硬约束：无副作用；所有数字来自 variables/；锚点与途经点算完再进树。
 */
import {
  anchor, canvas, edge, half, num, route, tree,
} from "../../vendor/layout-engine/builder.mjs";
import {
  DRAWIO, DRAWIO_ACCENT, DRAWIO_METRICS, SPACE, TYPE,
} from "../../variables/tokens.ts";
import {
  CANVAS_W, HEAD_H, ITEM_GAP, ITEM_H, LEGEND_ITEMS, LEGEND_ROW_H,
  MARGIN, PAD, ROW_GAP, ROW_PAD, TITLE_GAP, TITLE_H,
} from "../../variables/layout.ts";

const ex = (sym: string, numeric: string) => `${sym} = ${numeric}`;

/** 内容表：文字不是几何，与版面参数无关（按行注解，避免被当成布局变量）。 */
const ROWS = {ROWS} as const;

const EDGES = {EDGES} as const;

const TITLE = {TITLE_LABEL};

const FILL = {FILL};

function layout(breakpoint: string) {
  const contentW = CANVAS_W - MARGIN - MARGIN;
  const innerX = MARGIN + ROW_PAD;
  const innerW = contentW - ROW_PAD - ROW_PAD;

  // 每个行容器的高度固定：标题带 + 一行卡片 + 内边距
  const rowH = HEAD_H + ITEM_H + ROW_PAD;
  const rowCount = ROWS.length;
  const titleY = MARGIN;
  const rowYs = ROWS.map((_, i) => titleY + TITLE_H + TITLE_GAP + i * (rowH + ROW_GAP));
  // 图例（颜色语义）放在所有层之下：规范要求每张架构图都有图例
  const legendY = titleY + TITLE_H + TITLE_GAP + rowCount * (rowH + ROW_GAP) - ROW_GAP + ROW_GAP;
  const legendH = HEAD_H + LEGEND_ITEMS.length * LEGEND_ROW_H + ROW_PAD;
  const canvasH = legendY + legendH + MARGIN;

  const titleNode = {
    id: "title",
    label: TITLE,
    kind: "title",
    x: MARGIN,
    y: titleY,
    w: contentW,
    h: TITLE_H,
    refs: ["MARGIN", "CANVAS_W", "TITLE_H"],
    expr: {
      x: ex("MARGIN", num(MARGIN)),
      y: ex("TITLE_Y", num(titleY)),
      w: ex("CANVAS_W - MARGIN - MARGIN", `${num(CANVAS_W)} - ${num(MARGIN)} - ${num(MARGIN)}`),
      h: ex("TITLE_H", num(TITLE_H)),
    },
    children: [],
  };

  const legendNode = {
    id: "legend",
    label: "图例 · 颜色与线型语义",
    kind: "legend",
    x: MARGIN,
    y: legendY,
    w: contentW,
    h: legendH,
    refs: ["MARGIN", "CANVAS_W", "HEAD_H", "LEGEND_ROW_H", "ROW_PAD"],
    expr: {
      x: ex("MARGIN", num(MARGIN)),
      y: ex("TITLE_Y + TITLE_H + TITLE_GAP + ROWS * (ROW_H + ROW_GAP)",
            `${num(titleY)} + ${num(TITLE_H)} + ${num(TITLE_GAP)} + ${rowCount} * (${num(rowH)} + ${num(ROW_GAP)})`),
      w: ex("CANVAS_W - MARGIN - MARGIN", `${num(CANVAS_W)} - ${num(MARGIN)} - ${num(MARGIN)}`),
      h: ex("HEAD_H + LEGEND_ROW_H*N + ROW_PAD",
            `${num(HEAD_H)} + ${num(LEGEND_ROW_H)}*${LEGEND_ITEMS.length} + ${num(ROW_PAD)}`),
    },
    children: LEGEND_ITEMS.map((label, i) => ({
      id: `legend-${i + 1}`,
      label,
      kind: "legendItem",
      x: innerX,
      y: legendY + HEAD_H + i * LEGEND_ROW_H,
      w: innerW,
      h: LEGEND_ROW_H,
      refs: ["LEGEND_ROW_H"],
      expr: {
        x: ex("MARGIN + PAD", `${num(innerX)}`),
        y: ex(`LEGEND_Y + HEAD_H + ${i} * LEGEND_ROW_H`,
              `${num(legendY)} + ${num(HEAD_H)} + ${i} * ${num(LEGEND_ROW_H)}`),
        w: ex("INNER_W", num(innerW)),
        h: ex("LEGEND_ROW_H", num(LEGEND_ROW_H)),
      },
      children: [],
    })),
  };

  const allItems: Record<string, unknown> = {};
  const rowNodes = ROWS.map((row, ri) => {
    const n = row.items.length;
    const itemW = n === 1 ? innerW : (innerW - (n - 1) * ITEM_GAP) / n;
    const nodeY = rowYs[ri] + HEAD_H;
    const children = row.items.map((it, i) => {
      const x = innerX + i * (itemW + ITEM_GAP);
      const node = {
        id: it.id,
        label: it.label,
        kind: "plain",
        note: it.note,
        x,
        y: nodeY,
        w: itemW,
        h: ITEM_H,
        refs: [`R${ri + 1}_NODE_Y`, "ITEM_W", "ITEM_H"],
        expr: {
          x: ex(`R${ri + 1}_ITEM_X + ${i} * (ITEM_W + ITEM_GAP)`,
                `${num(innerX)} + ${i} * (${num(itemW)} + ${num(ITEM_GAP)})`),
          y: ex(`R${ri + 1}_NODE_Y`, num(nodeY)),
          w: ex("ITEM_W", num(itemW)),
          h: ex("ITEM_H", num(ITEM_H)),
        },
        children: [],
      };
      allItems[it.id] = node;
      return node;
    });
    return {
      id: `row-${ri + 1}`,
      label: row.label,
      kind: "layer",
      accent: FILL,
      x: MARGIN,
      y: rowYs[ri],
      w: contentW,
      h: rowH,
      refs: [`R${ri + 1}_Y`, "MARGIN", "CANVAS_W", "HEAD_H", "ITEM_H", "ROW_PAD"],
      expr: {
        x: ex("MARGIN", num(MARGIN)),
        y: ri === 0
          ? ex("TITLE_Y + TITLE_H + TITLE_GAP", `${num(titleY)} + ${num(TITLE_H)} + ${num(TITLE_GAP)}`)
          : ex(`R${ri}_Y + ROW_H + ROW_GAP`,
               `${num(rowYs[ri - 1])} + ${num(rowH)} + ${num(ROW_GAP)}`),
        w: ex("CANVAS_W - MARGIN - MARGIN", `${num(CANVAS_W)} - ${num(MARGIN)} - ${num(MARGIN)}`),
        h: ex("HEAD_H + ITEM_H + ROW_PAD", `${num(HEAD_H)} + ${num(ITEM_H)} + ${num(ROW_PAD)}`),
      },
      children,
    };
  });

  const edges = EDGES.map((e) => {
    const from = allItems[e.from] as Record<string, unknown>;
    const to = allItems[e.to] as Record<string, unknown>;
    if (!from || !to) throw new Error(`连线端点不存在: ${e.from} -> ${e.to}`);
    const side = e.side ?? "S";
    const side2 = e.side2 ?? "N";
    return edge({
      id: e.id,
      from: from as never,
      to: to as never,
      fromSide: side,
      toSide: side2,
      via: route(from as never, side, to as never, side2),
      role: e.role ?? "data",
      arrow: e.arrow ?? "forward",
    });
  });

  const snapshot: Record<string, number | string> = {
    CANVAS_W,
    CANVAS_H: canvasH,
    MARGIN,
    TITLE_Y: titleY,
    TITLE_H,
    TITLE_GAP,
    ROW_GAP,
    ROW_PAD,
    HEAD_H,
    ITEM_H,
    ITEM_GAP,
    ITEM_W: ROWS[0].items.length === 1
      ? innerW
      : (innerW - (ROWS[0].items.length - 1) * ITEM_GAP) / ROWS[0].items.length,
    INNER_W: innerW,
    ROW_H: rowH,
    LEGEND_Y: legendY,
    LEGEND_H: legendH,
    LEGEND_ROW_H,
    DRAWIO_FILL_MIX: DRAWIO_METRICS.fillMix,
    ...Object.fromEntries(rowYs.map((y, i) => [`R${i + 1}_Y`, y])),
    ...Object.fromEntries(rowYs.map((y, i) => [`R${i + 1}_NODE_Y`, y + HEAD_H])),
    ...Object.fromEntries(ROWS.map((_, i) => [`R${i + 1}_ITEM_X`, innerX])),
    ...Object.fromEntries(ROWS.map((r, i) => [`R${i + 1}_COUNT`, r.items.length])),
    // 色板与字阶必须进快照：渲染器只从快照读 token，读不到就报错而不是猜默认值
    ...Object.fromEntries(Object.entries(DRAWIO).map(([k, v]) => [`DRAWIO_${k.toUpperCase()}`, v])),
    ...Object.fromEntries(Object.entries(DRAWIO_ACCENT).map(([k, v]) => [`DRAWIO_ACCENT_${k.toUpperCase()}`, v])),
    ...Object.fromEntries(Object.entries(DRAWIO_METRICS).map(([k, v]) => [
      `DRAWIO_${k.replace(/[a-z]/g, (c) => c.toUpperCase()).replace(/^/g, "")}`.replace("DRAWIO_DRAWIO_", "DRAWIO_"), v])),
    ...Object.fromEntries(Object.entries(TYPE).map(([k, v]) => [`TYPE_${k.toUpperCase()}`, v])),
  };

  return tree({
    canvas: canvas({ w: CANVAS_W, h: canvasH, breakpoint }),
    variableSnapshot: snapshot,
    elements: [titleNode, ...rowNodes, legendNode],
    edges,
  });
}

export function buildLayout(breakpoint: string) {
  const view = {VIEW};
  if (breakpoint !== view) {
    throw new Error(`本视图只声明了画布 ${view}，收到 ${breakpoint}`);
  }
  return layout(breakpoint);
}
"""


_TOKENS_CACHE: str | None = None


def _tokens_ts(layout_dir: Path, view: str) -> str:
    """直接读 layout-engineer 的 tokens 模板并填占位符。

    为什么不内联一份：色板/字阶是 drawio 序列化器的**唯一**取值来源，
    内联副本一旦漂移，renderer 会在 variableSnapshot 里找不到 token 而报错。
    """
    global _TOKENS_CACHE
    if _TOKENS_CACHE is None:
        tpl = layout_dir / "drawio" / "templates" / "drawio" / "variables" / "tokens.ts.tpl"
        if not tpl.is_file():
            raise ArchUnavailable(f"找不到 tokens 模板: {tpl}")
        _TOKENS_CACHE = tpl.read_text(encoding="utf-8")
    return _TOKENS_CACHE.replace("{{VIEW_JSON}}", json.dumps(view))


def _write_project(project: Path, arch: dict, view: str, layout_dir: Path) -> None:
    (project / "variables").mkdir(parents=True, exist_ok=True)
    (project / "src" / "layout").mkdir(parents=True, exist_ok=True)
    (project / "variables" / "tokens.ts").write_text(_tokens_ts(layout_dir, view), encoding="utf-8")
    (project / "variables" / "layout.ts").write_text(_LAYOUT_TS, encoding="utf-8")
    (project / "layout.config.json").write_text(
        json.dumps({"kind": "drawio", "breakpoints": [view]}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    rows = [{"label": r["label"], "items": [{"id": it["id"], "label": it["label"],
                                             "note": it["note"]} for it in r["items"]]}
            for r in arch["rows"]]
    edges = []
    for i, ed in enumerate(arch.get("edges", []), start=1):
        edges.append({
            "id": f"e{i}", "from": ed["from"], "to": ed["to"],
            "role": ed.get("role") or "data",
            "side": "S", "side2": "N",
        })

    accents = ["compute", "contract", "artifact", "draw", "entry"]
    # 每层一个色相，按层序轮转（语义稳定：同一层永远同一个颜色）
    for i, r in enumerate(rows):
        r["accent"] = accents[i % len(accents)]
    fill = "compute"

    src = (_INDEX_TS
           .replace("{TITLE}", arch.get("title") or arch.get("view") or "架构图")
           .replace("{VIEW}", json.dumps(view))
           .replace("{TITLE_LABEL}", json.dumps(arch.get("title") or "架构图", ensure_ascii=False))
           .replace("{FILL}", json.dumps(fill))
           .replace("{ROWS}", json.dumps(rows, ensure_ascii=False, indent=2))
           .replace("{EDGES}", json.dumps(edges, ensure_ascii=False, indent=2)))
    (project / "src" / "layout" / "index.ts").write_text(src, encoding="utf-8")


def _run(cmd: list[str], cwd: Path, *, timeout: int = 180) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=timeout)
    return proc


def build_architecture(arch: dict, out_dir: str, *, logger=None,
                       keep_project: str | None = None) -> dict:
    """生成架构图，返回 {"png": path, "drawio": path, "tree": path}。"""
    layout_dir = find_layout_dir()
    if layout_dir is None:
        raise ArchUnavailable(
            "找不到 layout-engineer 技能：设置 CPP_TUTOR_LAYOUT_ENGINEER 指向其目录"
        )
    if shutil.which("node") is None:
        raise ArchUnavailable("未找到 node（layout-engineer 需要 node ≥ 22.6）")

    view = arch.get("view") or "diagram"
    # 无论是否保留，都先建一次性工作区再在里面脚手架；keep_project 只控制“事后不删”
    tmp_root = Path(tempfile.mkdtemp(prefix="arch-"))
    if keep_project:
        Path(keep_project).mkdir(parents=True, exist_ok=True)
        tmp_root = Path(keep_project)
    project = tmp_root / "arch-project"

    def step(name: str, cmd: list[str]) -> None:
        proc = _run(cmd, project if project.exists() else Path.cwd())
        if proc.returncode != 0:
            raise ArchUnavailable(
                f"{name} 失败（rc={proc.returncode}）：{(proc.stderr or proc.stdout).strip()[:500]}"
            )
        if logger:
            logger.debug("%s: %s", name, proc.stdout.strip()[:200])

    # 1) 骨架（含 vendor 与 package.json）
    if True:
        scaffold = _run([
            "node", str(layout_dir / "scripts" / "new-project.mjs"),
            "--name", "arch-project", "--out", str(tmp_root),
            "--title", arch.get("title") or "架构图",
            "--kind", "drawio", "--view", view,
        ], layout_dir)
        if scaffold.returncode != 0:
            raise ArchUnavailable(
                f"new-project 失败（rc={scaffold.returncode}）："
                f"{(scaffold.stderr or scaffold.stdout).strip()[:400]}"
            )

    # 2) 内容 + 3) 构建树
    _write_project(project, arch, view, layout_dir)
    step("build-tree", ["node", str(layout_dir / "layout" / "scripts" / "build-tree.mjs"),
                        "--project", str(project)])
    step("write-fixture", ["node", str(layout_dir / "layout" / "scripts" / "validate" /
                                  "check-confirmation.mjs"),
                           "--project", str(project), "--write-fixture"])
    # 校准：check-drawio 从产物 XML 反解几何，与树逐字段比对（不是生成器自证）
    step("check-drawio", ["node", str(layout_dir / "drawio" / "scripts" / "validate" /
                               "check-drawio.mjs"), "--project", str(project)])
    step("drawio", ["node", str(layout_dir / "drawio" / "scripts" / "serializers" / "drawio.mjs"),
                    "--project", str(project)])

    png_src = project / "drawio" / f"{view}.png"
    drawio_src = project / "drawio" / f"{view}.drawio"
    tree_src = project / "layout-tree" / f"{view}.json"
    if not png_src.exists():
        raise ArchUnavailable(f"序列化器没有产出 PNG: {png_src}")

    out = Path(out_dir) / "images"
    out.mkdir(parents=True, exist_ok=True)
    png_dst = out / Path(arch.get("file") or "arch-diagram.png").name
    drawio_dst = out / (png_dst.stem + ".drawio")
    tree_dst = out / (png_dst.stem + ".layout-tree.json")
    shutil.copy2(png_src, png_dst)
    if drawio_src.exists():
        shutil.copy2(drawio_src, drawio_dst)
    if tree_src.exists():
        shutil.copy2(tree_src, tree_dst)

    if not keep_project:
        shutil.rmtree(tmp_root, ignore_errors=True)
    if logger:
        logger.debug("架构图: %s（源 .drawio 同时保留，可回 draw.io 编辑）", png_dst)
    return {
        "png": str(png_dst),
        "drawio": str(drawio_dst) if drawio_dst.exists() else "",
        "tree": str(tree_dst) if tree_dst.exists() else "",
    }


def placeholder(arch: dict, out_dir: str, *, logger=None) -> str:
    """layout-engineer 不可用时的**显式**降级：返回说明图，而不是假装成功。

    这里刻意不画一张“看起来像架构图”的图——错的图比没有图更危险。
    """
    from PIL import Image, ImageDraw

    out = Path(out_dir) / "images"
    out.mkdir(parents=True, exist_ok=True)
    dst = out / Path(arch.get("file") or "arch-diagram.png").name
    w, h = 1000, 160 + 40 * max(1, len(arch.get("rows", [])))
    img = Image.new("RGB", (w, h), "#FFFFFF")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w - 1, h - 1], outline="#C00000", width=3)
    d.text((40, 40), "架构图未能生成：layout-engineer 不可用", fill="#C00000")
    y = 100
    for row in arch.get("rows", []):
        d.text((40, y), f"{row['label']}：" + " · ".join(it["label"] for it in row["items"]),
               fill="#333333")
        y += 40
    img.save(dst)
    if logger:
        logger.warning("架构图降级为说明卡（layout-engineer 不可用）: %s", dst)
    return str(dst)
