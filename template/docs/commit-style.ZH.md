# Commit message 规范

**为什么有这份**：读 commit 的是同事、别的团队、以后接手这个仓库的人，还有每一层审查模型。目标是**让人扫一眼就懂这一笔改了什么、碰了哪些圈层、哪里是 mock**，不是把所有细节塞进去。

本文是 `docs/commit-style.md`（英文版，权威）的中文对照，逐条对应；内容冲突时以 `docs/commit-style.md` 为准。来源：Agentrule 模版（起因：别的团队嫌提交信息太长，读不下去）。规则总纲见 `RULE.ZH.md` 第 18 节。

<!-- 模版说明（落地后删掉）：scope 列表按项目改。范本可以先留着，等本项目有了好提交再换。 -->

---

## 范本（照这个写）

```
core(location): a position older than two minutes is never sent as the present one

- With no new reading, the one in hand still goes while it is at most two minutes old;
  past that there is nothing to send. The request carries no time for the position, so
  the phone must not pass an old one off as where it is now.

L1: src/core/location/**. check green.

Co-Authored-By: <实际运行的模型>
```

（范本来自别的项目。本项目有了自己的好提交之后，换成那一个，并列出两三个好范本的提交号。）

## 结构

```
<scope>: <一句话结果>              ← 标题，英文，≤72 字符，写「现在怎样」而不是「做了什么动作」

- <要点，2–4 条，一条一件事>        ← 改了什么 + 为什么；要点写不下就该拆 commit

<圈层行>. <检查一句>.               ← 一行搞定
Co-Authored-By: <实际运行的模型>
```

- **scope** 用已有的：【项目填写】例如 `core(<区域>)`、`<模块名>` / `<模块名>(<部分>)`、`docs`、`docs(reviews)`、`test(<区域>)`、`chore`。新模块用模块名。
- **标题写结果**：`the QR code never fails on text it cannot hold` 好过 `fix QR crash`。
- **圈层行**：`L2 only: src/modules/<name>/screens/**.`；碰到 L1 / L0 时写出来：`L1: hooks/use-feedback.ts; L0: src/core/query/policy.ts (two confirmations, <日期>).`
- **检查一句**：`check green (1,166).` 就够；新加了验证工具才点名。

## 长度 —— 看必要性，不看数字

**10–15 行是常态。真有内容，超了没关系。**

判断标准只有一条：

> **这一行，读的人会因此知道什么、或做什么？**
> 答不上来就删。

答不上来的（所以是废话）：逐轮审查过程、哪个模型说了什么、探针输出、变异检查明细、「我考虑过 A 但选了 B」的心路、把各项检查分行铺开。
答得上来的（所以该留）：碰了哪些圈层、什么是 mock 什么是真的、哪些行为变了、哪些坑以后别踩、哪些要等后端。

## 必须有

- **圈层行**（`RULE.ZH.md` 第 4 节）。
- **检查结果**，跟在圈层行后面，一句话。
- **诚实边界**：mock / 只在模拟器上验证过 / 等后端确认的，用一条要点带过。
- **Co-Authored-By**：写**实际运行的模型**（跨模型就写两行）。

## 不要写

- ❌ 审查过程记录（第几层、几轮、谁提的）—— 那些在 `docs/reviews/` 里。标题里写来源可以：`<scope>: fixes from the Codex review of step 3`。
- ❌ 逐项验证细节、探针输出、测试名清单。
- ❌ 长篇设计取舍 —— 该进**代码注释**（贴着代码活）。
- ❌ **仓库负责人（{{OWNER}}）自己的名字** —— 提交作者就是负责人本人。第三方的授权（别的团队）要留名，那是有用的出处。
- ❌ **夸大** —— 没验证别说 verified，部分修好别说 fixed，只在模拟器上看过别说 works on device。
- ❌ **生产数据、个人信息、密钥** —— 一个字都不行（`RULE.ZH.md` 第 15 节）。

## 审查修复的提交

- 能按功能拆就按功能拆；一批小修放一个提交时，标题写清来源，要点仍写「现在怎样」，不写「谁指出的」。
- 超过 4 条要点时先想想能不能拆；拆不开就保留，但每条一件事。

## 提交前 5 秒自检

1. 逐行问：读的人会因此知道什么 / 做什么？答不上来就删。
2. 圈层 + 检查那一行在不在？
3. 有没有负责人的名字？有没有把「部分完成」写成「完成」？
4. `{{CHECK_CMD}}` 刚才的退出码是 0 吗？
