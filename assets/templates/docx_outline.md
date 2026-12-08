# 知识点 Word 大纲模板

生成脚本按此结构组织 `<slug>.docx`。`{{...}}` 为 spec 字段。

**注意**：本模板已移除“学习目标”与“知识结构”两节——正文从导读直接进入讲解小节。

---

## {{title}}
{{subject}} · {{difficulty}} · {{audience}} · {{source}}
关键词：{{tags | join(" / ")}}

### 一、本篇导读
{{overview}}

### 二、讲解正文
#### N. {{sections[N].heading}}
{{sections[N].body}}

> 提示：{{sections[N].tip}}

![代码](images/sec-{{N}}-code.png)   ← codeimg 渲染，不是文本块

运行结果（有 output 时才出现）：
```
{{sections[N].output}}
```

#### 架构图（仅当 spec.architecture 存在）
![{{architecture.caption}}](images/{{architecture.file}})

### 三、可运行示例（恰好 1 个）
#### 示例 1：{{demos[0].label}}
{{demos[0].desc}}

![示例源码](images/demo-{{demos[0].name}}-code.png)
![运行结果](images/demo-{{demos[0].name}}.png)

### 四、小结
- {{key_points[0]}}
- {{key_points[1]}}

![关键要点](images/99-summary.png)

### 五、练习（恰好 2 题）
1. {{exercises[0].q}}
   参考答案：{{exercises[0].answer}}
2. {{exercises[1].q}}
   参考答案：{{exercises[1].answer}}

### 附：如何运行示例
```
g++ -std=c++17 demos/<name>.cpp -o bin/<name>
./bin/<name>
```

---

## 约束

- 正文无“学习目标”“知识结构”章节。
- 代码以 codeimg 图片呈现；仅当 codeimg 不可用时降级为文本并标红说明。
- 运行结果、提示框仍是文本块（输出块蓝底、提示框黄底）。
- 图片居中、宽 14cm、带图注。
- 代码每行 ≤ 76 列。
- 无占位文字。
