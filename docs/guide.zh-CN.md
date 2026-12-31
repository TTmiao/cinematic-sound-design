[返回首页](../README.md) · [安装与更新](install.md) · [English](guide.en.md)

# 从教程到时间线

想快速试一次，请先用[窗外的海](../examples/window/README.md)。下文的命令从解压包根目录执行。脚本只读本地数据，明确选择写入结果、生成试听或启动提炼调用时会在对应步骤说明。

<a href="assets/workflow.zh-CN.png"><picture><source srcset="https://cdn.jsdelivr.net/gh/TTmiao/cinematic-sound-design@658bb1a776062b20c8001f3025bff014fe17b781/docs/assets/workflow.zh-CN.png">![四步决策流程](assets/workflow.zh-CN.png)</picture></a>

## 1　拿到片子先明确哪件事更重要

| 手里有什么 | 先给什么 | 暂时不能下的结论 |
|---|---|---|
| 文案或分镜 | 用镜号和相对顺序写声音焦点与素材需求 | 精确音量、最终同步、成片听感 |
| 锁画视频和混合音轨 | 按实际帧率看切点，列出要改的声音层 | 混合音轨中的独立调节余量 |
| 有许可的分轨文件 | 做同画面、同原声、同主增益的 A/B 和分轨预听 | 客户偏好、最终交付是否获批 |
| 新教程或旧笔记 | 核查来源版本、观察类型和时间范围 | 标题暗示的做法、只靠波形推测的听感 |

例如一段展厅片。第 120 帧是门闩接触，解说到第 116 帧还在读一个专名。普通版可从第 117 帧试入室外底声。保密版等第 120 帧揭晓。两个版本都不能挪解说。

```powershell
python -B skills/cinematic-sound-design/scripts/select_rules.py --scene 实景转场 --voice --brief
python -B skills/cinematic-sound-design/scripts/select_rules.py --scene 实景转场 --voice --surprise --brief
python -B skills/cinematic-sound-design/scripts/select_rules.py --ids R13 R57 --sources
```

第一条从场景和人声条件选卡。第二条去掉会提前泄露的提示。第三条只看具体做法的证据。文字稿来自可见字幕，抖音来自局部画面观察。定位秒与项目工程帧号是两种坐标。

### 五个新场景

| 画面问题 | 场景参数 | 先比较什么 |
|---|---|---|
| 第二张图卡压住专名 | `--scene 图卡压字 --voice` | 只在冲突处依次试原量、压低和撤掉，其他音轨不动 |
| 两次重拍间动作松散 | `--scene 拍间衔接` | 固定重拍，先判断是否有意留白，再试短声或长声 |
| 人物冲过障碍仍在奔跑 | `--scene 主观沉浸` | 保持风声，比较脱险后第一口气的力度 |
| 听者穿过舱门 | `--scene 空间穿越` | 先听声源如何远去，再检查遮挡。只有听者跨水面才切换水下环境 |
| 水球从悬浮到坠落 | `--scene 物理形变` | 固定接触帧，先试材料变化。配乐可编辑时再比较乐句停顿 |

把参数接到 `python -B skills/cinematic-sound-design/scripts/select_rules.py` 后面。写单独的 AI 音效提示词可用 `--ids R69 R70 --sources`，参考[机械装置示例](../skills/cinematic-sound-design/cases/contrasts.md#单独生成机械声)。命令只检索规则，不提交音频生成。

用 `--sources --json` 查出处时，先读每条来源的 `kind`。视频的 `seconds` 是定位秒数组。文章的 `section` 是章节名，`link` 直接指向该节。

### 只许改音效，原配乐已经锁定

```powershell
python -B skills/cinematic-sound-design/scripts/select_rules.py --scene 口播访谈 --voice --lock-music --brief
```

在这段访谈里，先找能单独调节的环境声或效果铺底。若有，听一下它是否挡住专名。若只有一条成片混音，标出听不清的时段，保留原混。这个例子会给出 R24 和 R26，排除“采访回场时撤乐”的 R25。

| 片方的要求 | 选项 | 允许做的事 |
|---|---|---|
| 不加调性音效 | `--no-tonal` | 可以讨论原配乐进出，避开额外的音高提示 |
| 配乐已定版 | `--lock-music` | 音乐的剪点、音量和处理都固定，只讨论能单独调的其他层 |
| 两条都要 | 同时使用两个选项 | 只试符合两项限制的独立声部。没有合适卡片时停止并说明冲突 |

这些选项只用于筛选建议。它们不会替你锁定剪辑软件里的轨道。若项目还有其他限制，先核对素材和分轨，再决定是否实施。

## 2　把听觉重心对到画面

如果录音第 9 帧才真正碰到门闩，而起头 3 帧要剪掉，剩余提前量为 6 帧。将这段声音放在第 114 帧，接触声才会落到第 120 帧。以零为首帧，30 fps 和 48 kHz 下落点是第 192,000 个采样位置。

```powershell
python -B skills/cinematic-sound-design/scripts/cue.py examples/voice/plan.json --strict-silence
```

[示例表](../examples/voice/plan.json)刻意使用 30000/1001 的非整数帧率。第 120 帧对应 4.004 秒。工具支持自动反推入点、定位标记、淡化和左右平衡。终点不包含在事件里。表中声音相交会提示检查人声遮挡。没有真实素材也能先检查范围和重叠。请勿把事例数值当成剪辑规范。

## 3　做一个能听明白的 A/B

[<picture><source srcset="https://cdn.jsdelivr.net/gh/TTmiao/cinematic-sound-design@658bb1a776062b20c8001f3025bff014fe17b781/docs/assets/listen.zh-CN.png">![窗外的海，B 的海声提前 0.60 秒](assets/listen.zh-CN.png)</picture>](https://github.com/TTmiao/cinematic-sound-design/releases/download/v0.4.0/window-ab.zh-CN.mp4)

1. 把两个版本放到同一起点。先听效果或对白独奏，再听全混。不要用主输出音量不同的版本比好坏。
2. 第一遍只听前一句，能不能复述末字。第二遍看动作，判断声音落在准备、接触还是余响。第三遍在小音量或单声道里听是否仍清楚。
3. 记录镜号、变化、反例、选择和理由。例如“换景更连贯，但揭晓被破坏，本片保留同切”。保密要求优先。明确授权并确认适用范围后才能写入长期偏好。

```powershell
python -B examples/window/make_demo.py --out window-test --render
python -B skills/cinematic-sound-design/scripts/cue.py window-test/B.json --only foley --mix latch-only.wav
python -B skills/cinematic-sound-design/scripts/measure.py window-test/A.wav window-test/B.wav --start 1.5 --end 3.5
```

以上会写入新的 window-test 目录和 latch-only.wav，使用前请检查位置。想看完整字段、格式与限制，见[事件表](../skills/cinematic-sound-design/references/render.md)。若播放器无声，先核对进度、输出设备和音轨。用系统播放器打开同一文件，再用 measure 查看响度。不要自动改系统音量或静音状态。

## 4　让新教程进入已有规则库

按[离线示例](../examples/lessons/README.md)操作。正常使用只走一次所需模式。

1. 先给作品稳定的中性 ID，记录公开链接与时间。把字幕、画面观察和项目推断分开。片段之间跳时很大时要复核前后因果。
2. 在本地筛选，先处理最有把握的来源。短候选只做索引。面对相同做法如“复制短尾，单独做混响”，只留新差异和新证据。
3. 对照旧卡，合并相同条件和目的。要突然停止与要自然延续属于不同目标。遇到冲突不靠多数表决。
4. 查 missing 和未选段，验收能否追溯每一项做法。确认后记录审阅版本。采纳规则、保存偏好、授权对外提交材料是分别决定的事。

## 5　十二个可以直接使用的请求

以下每行都可单独复制。中文场景名见[场景表](../skills/cinematic-sound-design/references/decisions.md)。

| 目的 | 请求 |
|---|---|
| 保护专名 | 用 $cinematic-sound-design 查这段展厅解说，保留锁定旁白。只比较下压铺底前后，能否复述最后两个字？ |
| 图卡降噪 | 用 $cinematic-sound-design 把九个字幕动效分成三组，只保留必要提示声，写清撤回条件。 |
| 增量学教程 | 用 $video-to-skill 找这批教程与已有规则的差异，只在本地核对，不调用模型。 |
| 悬念揭示 | 用 $cinematic-sound-design 给这段开门镜头做保密版和普通版，保持切点，避免提前暴露地点。 |
| 录音位置 | 用 $cinematic-sound-design 比较两处录音的字尾反射，记录听不清的词。素材不足就只列试录方法。 |
| 字幕错位 | 用 $cinematic-sound-design 判断是片头空白还是逐渐漂移。保留呼吸和锁定音轨，先给出偏差表。 |
| 车辆跟拍 | 用 $cinematic-sound-design 先确定听点，分开引擎底声、换挡和路面，指出何时该换车外声场。 |
| 新闻插入 | 用 $cinematic-sound-design 让设备声和现场反应能被区分，保护关键词，标出处理结束点。 |
| 音乐收口 | 用 $cinematic-sound-design 从我的授权素材里比较短尾与硬停，下一句不能被拖尾盖住。 |
| 动作落点 | 用 $cinematic-sound-design 以 24000/1001 排事件表，接触声在源第 12 帧，目标第 186 帧，检查预备量。 |
| 冲突核对 | 用 $video-to-skill 对照两条相反的转场教程，保留各自的适用条件、来源秒数和反例。 |
| 用量复核 | 用 $video-to-skill 复查旧批次与运行记录，分开提示、本地文本、实际输入、缓存、输出，列出缺证项。 |

## 常用参数

- `--brief` 默认最多三条，`--limit 2` 再缩短。详细模式会输出完整场景。若明确指定多条卡又希望全返回，省略简版或同步调整上限。
- `--ids` 优先于场景，仍执行冲突检查。`--scene` 也用于匹配已确认偏好。`--feeling 屏息` 按期望感受筛选。`--json` 方便其他本地脚本读取。
- `--voice` 优先保护话语。`--surprise` 抑制提前预告。`--no-tonal` 避免引入强调音高和调性关系的处理。`--lock-music` 保持现有配乐不变。选卡只提供判断，最后仍须逐项检查素材、许可与剪辑约束。

## 排查与复测

- 重跑时不覆盖现有输出。换一个新目录或版本名。遇到证据变化提示，请从原始材料重建批次，不直接修改审计记录。
- 时码对不上先检查项目起始码、实际帧率、素材内偏移和音轨自身的起点。精确校验优先 PCM WAV，压缩音频可能包含编码延迟。
- 命令行下可用 `python -B -m unittest discover -s tests` 复测。网络和模型调用以模拟数据验证。没有 FFmpeg 时会跳过真实音频渲染测试。
