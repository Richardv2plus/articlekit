# 标题写清对象、版本、数字反差

第一段直接给结论和数字，不要背景铺垫。

## 一、做了什么

把过程按时间或按实验编号写下来。参数、路径、报错原文照抄。

| 项目 | 值 |
|---|---|
| 硬件 | 写具体型号 |
| 版本 | 写 commit 或版本号 |

## 二、跑出来的数

![图注写清这张图说明什么](img/example.png)

*图 1：图注可以写成整行斜体。*

## 三、失败的尝试

失败的实验照样写进去，读者信的是"这个人真的做过"。

```
# 可复跑的命令
python run.py --seed 42
```

## 四、还没解决

留一节写自己没搞定的部分。

## 交付前

```bash
articlekit tone article.md
articlekit lint article.md --evidence numbers.json
articlekit docx article.md article.docx
```
