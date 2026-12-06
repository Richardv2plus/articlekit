# articlekit

把"做过的事"写成可发表的中文技术文章，把流程里能自动化的部分做成命令行。

四个命令解决四件事：

| 命令 | 干什么 | 解决什么问题 |
|---|---|---|
| `articlekit tone` | 扫 AI 味，分 A/B/X 三级报出来 | 文章读起来像机器写的 |
| `articlekit lint` | 交付前自查：图片、图注、图号、表格、数字 | 发出去才发现图裂了、数字对不上 |
| `articlekit docx` | Markdown 转 Word（中文排版口径固定） | 每次手动调字体行距 |
| `articlekit figdemo` | 出一张风格演示图 | 验证中文字体和依赖装好了没有 |

图表用 `articlekit.figures`：PIL 直接算像素，中文字体自动挑，不依赖 matplotlib。

![示例图：同一张脸缩到七档后的余弦](docs/example-figure.jpg)

*上面这张就是 `examples/faceswap_audit/` 里真实跑出来的图，没有后期加工。*

```bash
pip install articlekit              # 只装核心（Pillow）
pip install "articlekit[docx]"      # 需要导出 Word 时
```

## 快速开始

```bash
articlekit init my-article          # 生成 article.md 和 img/
cd my-article
articlekit figdemo img/demo.png     # 先确认字体没乱码

# 写完之后
articlekit tone article.md
articlekit lint article.md --evidence numbers.json
articlekit docx article.md article.docx
```

`tone` 的输出长这样：

```
语料：2610 汉字 / 42 段
判定：有 A 级命中，先改这几处

[A] 机械改：固定句式，命中即改
  翻案腔：1 处，0.38/千字
    → 正面直陈：删掉「不是A」，直接给 B
      · L12  这不是一次简单的调参，而是一次范式转移
  提示语冒号：2 处，0.77/千字
    → 把冒号前后的句子合并成一句，或删掉引导语
      · L18  关键问题：为什么小脸必崩
```

`lint` 的输出：

```
[错误] 全文：出现破折号 3 处，中文技术文章里一律换掉
[错误] img/a.png：图片文件不存在
[提醒] 图注：文中出现到图 7，实际只有 5 张插图
[提醒] sim：证据值 0.78 没在正文出现（可能是四舍五入或写错）
```

## 为什么需要这四个检查

写完一篇文章的时间，通常不到核对它的时间的三分之一。我在 19 条换脸产物上踩过的坑：

- 同一批产物，跟 A 源比是 0.29，跟 B 源比是 0.90。**参照物没记录，整批数字作废。** 所以 `--evidence` 要求每个数字都能在正文里原样找到。
- 一张图画完看着挺好，插入 Word 才发现竖图超出一页。所以 `lint` 会读图片尺寸算长宽比。
- 图注和图号差一位，读者翻回去找不到。所以 `lint` 检查编号连续性。
- 破折号和分号是最容易漏的两个机器味标记。`tone` 把它们算成硬指标，不算建议。

## 检测口径

`tone` 是**规则子集**，不是完整的统计检测器。分三级：

- **A 机械改**：固定句式。翻案腔（"不是 A 而是 B"）、提示语冒号（"关键问题："）、空转开场（"在这个……的时代"）、四项顿号并列。命中就改。
- **B 建议改**：密度类。破折号、分号、顿号，按每千汉字算，和人类语料参考值比。攒够了才动。
- **X 只计数**：实测人类比 AI 更爱用的写法（序数词小标题、"这意味着"复述、列表引导语）。看到不要改。

参考密度（每千汉字）：顿号 1.78、破折号 0.12、分号 0.35。阈值来自 629 篇对照语料，换语料后应重新标定。

完整版统计检测（MTLD 词汇多样性、句长分布、同构三连语义判断）在另一套工具里，体积大得多，不适合塞进这个包。

## 图表

```python
from articlekit.figures import BLUE, RED, Canvas

c = Canvas(1800, 1000, "标题写结论", "副标题写坐标含义")
ax = c.axes((20, 70), (0.4, 0.9), xlabel="人脸宽度 px")
ax.gridlines([20, 30, 40, 50, 60, 70], [0.4, 0.5, 0.6, 0.7, 0.8, 0.9])
ax.hline(0.8, color=RED, label="合格线 0.8")
ax.ticks([20, 30, 40, 50, 60, 70], [0.4, 0.5, 0.6, 0.7, 0.8, 0.9])
ax.line([(22, 0.573), (30, 0.654), (68, 0.777)], color=BLUE, label_points=True)
c.note("22px 只剩 0.573")
c.save("out.png")
```

为什么不用 matplotlib：文章里的图只有折线、柱、散点、阈值线四种，但中文字体、负号、导出尺寸每次都要重配。这里直接给像素坐标，出错就是坐标错了，好查。

`Canvas` 会按顺序找微软雅黑、苹方、Noto CJK、文泉驿，找不到就退回 PIL 默认字体（英文正常，中文会变方框，`figdemo` 就是用来提前发现这个的）。

## 目录

```
src/articlekit/
  aitone.py     规则检测 + 分级报告
  mdparse.py    Markdown 子集解析（图片/表格/代码/列表/图注）
  docxbuild.py  python-docx 排版（A4、中文正文、页码、表头底色）
  figures.py    PIL 图表（折线/散点/柱/阈值线/四向标注）
  check.py      交付前自查 + 证据数字核对
  cli.py        四个子命令
references/
  writing-rules.md  写作纪律
  figure-rules.md   图表规范
  docx-rules.md     Word 排版口径
examples/faceswap_audit/
  19 条换脸产物的真实验收案例，含数据和可复跑的出图脚本
tests/            36 个用例，覆盖解析、检测、图表像素、docx 回读
```

## 案例

`examples/faceswap_audit/` 是这套工具的来源：一个真实的换脸验收项目，19 条视频、225 个采样帧。

```bash
python examples/faceswap_audit/figures_swap.py
```

只用 `data/` 里的三个 JSON 就能出 6 张图，不需要视频素材。要重跑量测需要 `ffmpeg`、`opencv-python`、`insightface`，见该目录的 README。

## 测试

```bash
python -m unittest discover -s tests -v
```

36 个用例。测图表的那几个用例会直接读像素，确认阈值线画在计算出来的位置上，防止坐标映射改坏。测 docx 的用例会把生成的文件重新读回来，检查粗体、图片、表格单元格内容。

## 许可

MIT。
