---
name: articlekit
description: 把工作过程写成可发表中文技术文章：检测 AI 味、出图、导 Word、交付自查。
---

# articlekit

写中文技术文章的四步流程，每一步都有可跑的检查。

## 何时用

- 用户要把一段真实工作（实验、排错、调参、回测）写成文章
- 文章写完要发公众号、GitHub 或知乎，需要 Word 稿
- 文章"没人看"或"读起来像 AI 写的"，要定位原因

## 工作流

### 一、先取素材

不读过程记录不动笔。需要拿到：

- 参数表、日志、报错原文
- 能量出来的数字（自己跑一遍，不要抄记录）
- 失败尝试和失败原因

素材落成两个文件：`numbers.json`（证据）和 `img/`（图）。

### 二、写正文

按 `references/writing-rules.md` 走。核心四条：

1. 数字照抄，路径和报错原文照抄
2. 失败的实验照样写，写清现象、参数、归因
3. 段落以事实、动作或数字开头
4. 结构服从内容，不套"背景-问题-方案-总结"

### 三、出图

用 `articlekit.figures`，按 `references/figure-rules.md`：

```python
from articlekit.figures import Canvas, RED, BLUE
c = Canvas(1800, 1000, "标题写结论", "副标题写坐标含义")
ax = c.axes((0, 100), (0.4, 0.9), xlabel="横轴")
ax.hline(0.8, color=RED, label="合格线")
ax.line([(0, 0.45), (100, 0.79)], color=BLUE, label_points=True)
c.note("一句话说清这张图证明了什么")
c.save("img/a.jpg")
```

检测框必须来自检测器，不要手画。阈值线必须画。

### 四、交付前

```bash
articlekit tone article.md                     # A 级必须为 0
articlekit lint article.md --evidence numbers.json   # 错误必须为 0
articlekit docx article.md article.docx
```

三条都过了再发。`tone` 报 A 级命中就先改那几处，B 级看密度是否超过参考值。

## 判断标准

- `tone` 的 A 级：0 处
- 破折号：0
- 分号：0
- 顿号密度：≤ 1.78/千字
- `lint` 的 error：0
- 每张图：有图注、编号连续、不超出正文宽

## 常见坑

| 坑 | 后果 | 处理 |
|---|---|---|
| 图片路径相对 md 写错 | Word 里一堆 `[缺图]` | 先跑 `lint` |
| 竖图按 160mm 插 | 超过一页高 | 裁成横图或缩到 100mm |
| 数字四舍五入 | 读者复现不出来 | `--evidence` 卡住 |
| 中文字体没设 eastAsia | Word 打开变宋体 | 用 `docxbuild`，别自己拼 |
| 图是手画框 | 框偏了，数字全被怀疑 | 用检测器 bbox |

## 参考

- `references/writing-rules.md` 写作纪律
- `references/figure-rules.md` 图表规范
- `references/docx-rules.md` Word 排版口径
- `examples/faceswap_audit/` 完整案例：19 条产物、10 张图、可复跑
