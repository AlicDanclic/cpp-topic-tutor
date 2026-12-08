# 进阶用法

## 1. 同一知识点拆成多期

`source` 标注期号，`id` 或 `title` 区分：

```jsonc
{ "id": "pointer-part1", "title": "指针与地址（上）", "source": "第 231 期" }
{ "id": "pointer-part2", "title": "指针与数组（下）", "source": "第 232 期" }
```

生成后是同级的两个目录，互不干扰。

## 2. 一节带多段代码

`section.code` 支持在一段里放多个代码片段，用空行分隔并非必须——
若想分开讲，就拆成多个 `sections`，每节一个主题、一段代码，可读性最好。

## 3. 需要真实运行的中间结果图

实例：讲“指针与数组”时想画内存布局。用 `extra_images`：

```jsonc
"extra_images": [
  { "type": "note", "title": "int 数组在内存中的布局",
    "lines": ["a[0] 在低地址", "a[1] 紧邻 a[0]（int 相隔 4 字节）", "a 等价于 &a[0]"],
    "file": "memory-layout.png" }
]
```

`extra_images` 仍走 SVG；但**画“谁指向谁”请用 `architecture`**（走 layout-engineer），
几何可校验、可回 draw.io 编辑：

```jsonc
"architecture": {
  "file": "arch-array.png", "title": "数组与指针", "view": "diagram",
  "rows": [
    { "label": "① 栈", "items": [{"id": "arr", "label": "int a[3]", "note": ["首元素在低地址"]}] },
    { "label": "② 堆", "items": [{"id": "heap", "label": "(本例无堆)", "note": ["纯栈数组"]}] }
  ],
  "edges": []
}
```

然后在某个 section 里写 `"image": "memory-layout.png"` 即可插入。

## 4. 运行需要标准输入的示例

```jsonc
{
  "name": "io-demo",
  "code": "#include <iostream>\nint main(){int n;std::cin>>n;...}",
  "run_input": "5\n1 2 3 4 5\n",
  "expect": "15\n"
}
```

`expect` 填了就自动比对，Word 里会显示“与预期一致 / 不一致”。

## 5. 图形库 / 多文件示例

本技能默认**单文件控制台程序**。多文件/图形库示例建议：
- 把核心逻辑写成单文件可运行示例进入 `demos`；
- 图形部分只截图，作为 `extra_images` 的 `note` 插入。

## 6. 主题定制

`assets/config/defaults.json`：

```json
{
  "compile": { "std": "c++20", "cxxflags": "-O2 -Wall" },
  "image": { "primary": "#2F5597" },
  "docx": { "body_font": "宋体", "code_font": "Consolas", "pic_width_cm": 14 }
}
```

## 7. 接入 CI

```yaml
- run: pip install python-docx Pillow
- run: bash scripts/solve.sh --spec topic.json --out out/
- uses: actions/upload-artifact@v4
  with: { name: lecture, path: out/ }
```

## 8. 只出文档、不编译

纯概念章节（暂无示例）可用 `--no-compile`，但更推荐仍放一个最小 demo，
因为“可运行”是本期交付的核心价值。
