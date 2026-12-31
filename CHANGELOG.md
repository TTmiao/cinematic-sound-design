# 更新记录

## v0.4.0 · 图卡、拍间衔接与空间声景

- 从 Film Editing Pro 整理 R59–R62。隔离落选音效，逐处判断图卡是否遮挡台词，按空档选择短声或长声。新增图卡压字、拍间衔接和原则 T8。
- 从 OpenAI Developers 制作说明整理 R63–R70。按身体负荷设计呼吸，单独中断声源，根据距离、遮挡、材料和介质调整声场，利用乐句停顿，分开循环和触发声，逐声源写提示词。新增主观沉浸、空间穿越、物理形变。
- 现有 74 张卡、8 条原则和 37 种场景。视频来源用 `seconds` 定位，新增的文章来源用 `section` 和带章节的 `link` 定位。配乐锁定时跳过 R68。课程提炼技能、混音脚本和 A/B 示例沿用上一版。

Twelve new decisions cover dialogue masking, rhythm and spatial storytelling. The selector now supports five more scene queries and article citations. JSON consumers should check the source kind before reading timestamps.

## v0.3.1 · 配乐锁定与预告限制

- `--no-tonal` 只排除调性或音高提示。新增 `--lock-music` 保护原配乐时间、混音与处理，可组合使用。只有混合音轨时提示保留原混。
- 有对白时 R12 保留已经锁定的原话。禁止预告时也排除可能提早暴露变化的滤波与音高上行。原卡与来源保持不变。
- 增加口播访谈对照、显式卡号冲突和 32 个场景的 16 种条件组合测试。

The score lock is independent of tonal filtering. The patch preserves dialogue timing and removes two anticipatory cues from surprise reveals.

## v0.3.0 · V03

- 以同一包提供两个独立技能。保留首版 16 条决策，增加 46 条。按 32 种场景和 7 条原则检索，分别标注字幕与画面依据。
- 新增人声优先、禁止提前揭晓、避开调性层、简版与 JSON 选择。确认偏好与公开规则分开。
- 支持按帧排事件、精确帧率、以素材重心反推起点、淡化与左右平衡、分轨导出、响度与真峰值比较。
- 教程筛选增加总预算、手选时间行、重复识别、显式复核索引和合并候选。保留旧版逐源模式。新增清单校验、漏项和单来源回查。
- 包含安装器、中英文图文手册、本地练习、音效 A/B 示例和离线测试。

## Earlier local version · V02

Six initial videos, sixteen sound decisions and a low-context text extraction workflow. This kit preserves those original rule IDs and their evidence locations.
