# 用量实测与证据边界

[中文首页](../README.md) · [English summary](#english-summary) · [本地提炼练习](../examples/lessons/README.md)

<a href="assets/tokens.zh-CN.png"><picture><source srcset="https://cdn.jsdelivr.net/gh/TTmiao/cinematic-sound-design@658bb1a776062b20c8001f3025bff014fe17b781/docs/assets/tokens.zh-CN.png">![逐源和合并模式的实际消耗](assets/tokens.zh-CN.png)</picture></a>

## 核查范围

以下数据来自 v0.3.x。v0.4.0 新增的 Film Editing Pro 视频和 OpenAI 制作文章未参与当时的计量。当前覆盖范围见[证据索引](../skills/cinematic-sound-design/references/sources.md)。

本次目录快照共 424 个条目。两个 YouTube 账号共 330 个视频和短片，其中 295 个打开核对，269 个取得可见字幕行，合计 9,888 行。26 个未取得字幕。抖音账号有 93 条视频与一条图文，在其中 57 条视频抽查画面。未把仅有标题、转写缺失或推广内容直接当作规则。局部电平活动不代表做过完整试听。

| 来源 | 目录 | 用于两次计量的输入 | 最终引用的作品 |
|---|---:|---:|---:|
| Multiply Sound | 302 | 38 | 54 |
| Christopher Balladarez | 28 | 4 | 5 |
| 泡芙教剪辑 | 94 | 21 | 25 |
| 合计 | 424 | 63 | 84 |

最终引用含此前 6 条视频、批次中复核后采纳的材料和针对决策缺口的定点补读。不能把“引用”“送入模型”“列入目录”当作一件事。原始课程视频、可见字幕、画面和个人资料均不随包分发。[索引](../skills/cinematic-sound-design/references/sources.md)可回查采用的证据。

## 63 份相同材料的两次独立调用

42 组可见文字稿和 21 组画面观察。两次采用同一批次、同一证据顺序与同一低上下文运行方式，变化项为提炼指令和结果结构。模型输入来自各次完成事件。合并模式更短，同时缺少逐源完整候选的字段，需另做复核。测试使用 Codex CLI 0.180.0、Python 3.13.15 和 tiktoken 0.14.0。换模型或运行环境后需要重新测量。

| 项目 | 逐源 cards | 合并 grouped |
|---|---:|---:|
| 本地原始文本计数 | 71,287 | 71,287 |
| 清洗后 | 68,461 | 68,461 |
| 逐源选段计数之和 | 6,842 | 6,842 |
| 拼接证据含 ID | 7,054 | 7,054 |
| 本地完整请求计数 | 7,351 | 7,232 |
| 模型实际输入 | 18,973 | 18,854 |
| 其中缓存命中 | 2,432 | 2,432 |
| 未命中缓存的输入 | 16,541 | 16,422 |
| 实际输入与本地请求之差 | 11,622 | 11,622 |
| 模型输出 | 18,463 | 3,746 |
| **单次合计** | **37,436** | **22,600** |
| 候选项 | 105 | 97 |
| 有引用的输入 | 63 / 63 | 59 / 63 |

按 o200k_base 统计带时间行的本地文本。两次实测合计 60,036 个模型 token。单次合并模式少 14,836 个，约 39.6%。输出减少 14,717，约 79.7%。模型输入只少 119。相同的差额 11,622 表明这两次都仍有基础开销。使用量回执没有逐项拆分，不能把差额全部归因于某个插件。

本表仅含这两次提炼命令，不含目录检索、屏幕核对、人工复核、主会话、工程试听或开发的消耗。缓存已经包含在输入内。字符数、本地 token、模型 token 和费用分开看。

### 合并模式漏了什么

| 标记 | 复核决定 |
|---|---|
| M44 | 恢复人物重现时的声音回指，归入 R43 |
| M63 | 保留从相反方向补频段的案例，归入 R42 的补充证据 |
| S145 | 泛化推荐，操作依据不足，不另建卡 |
| S192 | 音乐出入的过渡处理并入 R44 |

两次逐项核对输入、引用 ID、原行秒数及预算。已审版本写入本机索引后，同一组 63 条全部跳过，选中证据为 0，没有启动模型。这个 0 指新增请求，并非整个会话的消耗。版本、内容或策略有变化时会重新筛选。合并候选不会自动成为正式规则。

## 项目使用时的本地计数

| 方式 | V02 | V03 补丁 v0.3.1 |
|---|---:|---:|
| 声音技能入口 | 545 | 421 |
| 提炼技能入口 | 504 | 411 |
| 只读 R2 详情 | 171 | 171 |
| 只读 R2 简版 | 无 | 72 |
| 展厅原四卡详情 | 667 | 667 |
| 展厅原四卡简版 | 无 | 339 |
| 展厅当前完整场景 | 667 | 1,219 |
| 展厅当前前三张简版 | 无 | 279 |

保持同四个卡号，入口加四张含适用条件的简版共 760，旧版完整入口与四卡共 1,212，减少 37.3%。首个发布版 v0.3.0 的同项计数为 770。需要所有依据时仍可查完整卡。新版展厅场景多了可用选项，直接展开完整场景比旧版更长。整份规则原始 JSON 约 14,702 个本地 token，不建议作为每次请求的固定上下文。

```powershell
python -B skills/cinematic-sound-design/scripts/select_rules.py --ids P1 R12 R2 P2 --brief --limit 4
python -B skills/cinematic-sound-design/scripts/select_rules.py --scene 展厅讲解 --brief
```

## English summary

These measurements cover v0.3.x. They exclude the two sources added in v0.4.0.

<a href="assets/tokens.en.png"><picture><source srcset="https://cdn.jsdelivr.net/gh/TTmiao/cinematic-sound-design@658bb1a776062b20c8001f3025bff014fe17b781/docs/assets/tokens.en.png">![The two extraction passes](assets/tokens.en.png)</picture></a>

The inventory contained 424 items. A focused comparison used 42 timestamped transcripts and 21 sets of screen observations. Both passes received the same 7,054-token evidence block. Full candidates used 37,436 model tokens. Grouped suggestions used 22,600. Together the two comparison calls consumed 60,036 tokens. The grouped output had fewer fields and missed four sources. Three were incorporated after review and one lacked sufficient detail. An unchanged local rerun skipped all 63 reviewed inputs.

Each run reported 11,622 more input tokens than its local prompt count. The aggregate usage events do not identify the components of this difference. Cached input is included in total input. No claim is made about billing or the cost of the surrounding research and editing work.
