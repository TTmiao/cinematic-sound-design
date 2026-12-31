[简体中文](README.md) · [English](README.en.md)

<a href="docs/assets/cover.zh-CN.png"><picture><source srcset="https://cdn.jsdelivr.net/gh/TTmiao/cinematic-sound-design@v0.4.0/docs/assets/cover.zh-CN.png">![视频声音设计。旁白、环境和效果三条声音轨经过同一条播放头。](docs/assets/cover.zh-CN.png)</picture></a>

# 视频声音设计

**窗还没开，要不要先听见海？** 如果想把观众带到室外，可以让海声先来。若窗外的地点必须保密，就等画面揭晓。这个项目把这样的取舍写成可追溯的规则，再用两版声音比较结果。

[下载双技能安装包](https://github.com/TTmiao/cinematic-sound-design/releases/download/v0.4.0/cinematic-sound-design-v0.4.0.zip) · [看 10 秒有声示例](https://github.com/TTmiao/cinematic-sound-design/releases/download/v0.4.0/window-ab.zh-CN.mp4) · [图文手册](docs/guide.zh-CN.md) · [版本和校验值](https://github.com/TTmiao/cinematic-sound-design/releases/tag/v0.4.0)

| 想做什么 | 使用哪个技能 | 得到什么 |
|---|---|---|
| 给现有视频安排声音 | [cinematic-sound-design](skills/cinematic-sound-design/SKILL.md) | 按镜头列出旁白、效果与环境的主次，明确落点、素材缺口和复听方法 |
| 吸收新教程，避免重复提交 | [video-to-skill](skills/video-to-skill/SKILL.md) | 带定位秒的证据、去重候选、漏项和本地与模型用量 |

两者可以分开安装。做片时只需第一项。已有合规素材时可导出 48 kHz 双声道试听 WAV。两项技能均不写入剪辑工程，不合成人声，不附带第三方音乐或音效库。

## 先听一个区别

[<picture><source srcset="https://cdn.jsdelivr.net/gh/TTmiao/cinematic-sound-design@658bb1a776062b20c8001f3025bff014fe17b781/docs/assets/listen.zh-CN.png">![窗外的海。点击打开带声音的 A/B 示例。](docs/assets/listen.zh-CN.png)</picture>](https://github.com/TTmiao/cinematic-sound-design/releases/download/v0.4.0/window-ab.zh-CN.mp4)

前 5 秒是 A，海声与画面同时切入。后 5 秒是 B，海声提前 18 帧，门闩的位置保持不变。先闭眼听一次，再看窗外景色出现的时刻。示例用程序生成的测试声，不含课程原片。浏览器没有声音时请下载 MP4，用系统播放器打开。

[离线复做 A/B](examples/window/README.md) · [查看 R13 的证据](skills/cinematic-sound-design/references/sources.md) · [查相反场景](skills/cinematic-sound-design/cases/contrasts.md)

## 交给智能体安装

复制以下文字交给有本机文件权限的助手，仓库需要访问权限时请先登录 GitHub。

```text
请从 https://github.com/TTmiao/cinematic-sound-design/releases/tag/v0.4.0 获取 v0.4.0 安装包和 SHA256SUMS.txt。
核对 ZIP 的 SHA-256，解压到独立目录。阅读 docs/install.md 和 manifest.json。
用本机 Python 3.10+ 执行 python -B scripts/install.py --plan，核对当前宿主和目标路径。
安装 video-to-skill、cinematic-sound-design 两个技能。若已存在修改或多余文件，先停下列出冲突。
无冲突时执行 --install 和 --verify，再运行声音规则 --check 与不调用模型的离线示例。
保留本地偏好和项目文件。不要替我改全局配置、安装可选依赖或发送材料。
请汇报两个实际目录、文件核验结果、可选能力及首次调用方法。
```

也可手动解压，在含 `manifest.json` 的目录执行。默认目标为 Codex。本机已安装过这两个技能时，请先看[备份、升级和回退](docs/install.md)。

```powershell
python -B scripts/install.py --plan
python -B scripts/install.py --install
python -B scripts/install.py --verify
python -B skills/cinematic-sound-design/scripts/select_rules.py --check
```

<a href="docs/assets/install.zh-CN.png"><picture><source srcset="https://cdn.jsdelivr.net/gh/TTmiao/cinematic-sound-design@658bb1a776062b20c8001f3025bff014fe17b781/docs/assets/install.zh-CN.png">![安装时先预演，再补全缺失文件，最后回读校验。](docs/assets/install.zh-CN.png)</picture></a>

安装器使用 Python 标准库。查看规则和检查事件表不需要网络。混音与测量需要 FFmpeg 和 ffprobe。精确计算本地文本 token 可装 tiktoken。批量模型提炼另需兼容的 Codex CLI 和登录授权。安装器不会替你安装这些软件。

## 你可以这样说

### 解说的最后两个字听不清

> 用 $cinematic-sound-design 检查这段展厅讲解。旁白和镜头都锁定。先判断单听人声是否清楚，再决定只压低哪一层。给我一个能验证专名是否听清的 A/B。

若原配乐也已锁定，加一句“配乐的时间、音量和处理都不要改。只有一条混音时只标出问题”。[查看锁定配乐的例子](docs/guide.zh-CN.md#只许改音效原配乐已经锁定)。

### 连续九张图卡显得太吵

> 用 $cinematic-sound-design 把九次入场看成三组。只保留必要的动作提示，标出应撤掉的声响、准确帧号和试听窗口。先出方案，保留原工程。

### 收到一批新教程

> 用 $video-to-skill 对照现有规则，优先检查新条件、相反做法和旧规则的例外。先在本地筛选，列出候选、缺证和预算，不调用模型。确认后只提交新增材料。

[另有九个可复制的例子](docs/guide.zh-CN.md) · [按场景查全部决策](skills/cinematic-sound-design/references/decisions.md)

## 一条规则怎样进入项目

<a href="docs/assets/workflow.zh-CN.png"><picture><source srcset="https://cdn.jsdelivr.net/gh/TTmiao/cinematic-sound-design@658bb1a776062b20c8001f3025bff014fe17b781/docs/assets/workflow.zh-CN.png">![从可见证据提炼条件，根据叙事选用规则，最后用相同画面复听。](docs/assets/workflow.zh-CN.png)</picture></a>

- **拆解。** 记录哪一条声音动了、相对什么位置、材料能证明什么。
- **抽象。** 区分做法、关系、期望感受和迁移条件。把不适用的情形一并保留。
- **制作。** 每段只定一个焦点。按旁白、悬念和素材约束选择少量卡片，落到具体帧。
- **检验。** 先分轨再全混。每个窗口只动一个条件，听完再决定是否沿用。个人标准只记明确确认过的偏好。

[74 条决策](skills/cinematic-sound-design/techniques/rules.json)覆盖 [37 种场景](skills/cinematic-sound-design/scenarios/routes.json)。[证据索引](skills/cinematic-sound-design/references/sources.md)可定位到 85 条视频中的 408 个时间点和 1 篇制作文章的 4 个章节。

v0.4.0 新增 12 条决策。遇到图卡声盖住台词、主拍之间缺少动作感，试试 Film Editing Pro 的两个案例。想让观众听出人物正在屏息、设备从身边经过，或水体失重后重新落下，可查 OpenAI 的三个声景案例和[独立音效提示词示例](skills/cinematic-sound-design/cases/contrasts.md#单独生成机械声)。

## 实测用了多少 token

<a href="docs/assets/tokens.zh-CN.png"><picture><source srcset="https://cdn.jsdelivr.net/gh/TTmiao/cinematic-sound-design@658bb1a776062b20c8001f3025bff014fe17b781/docs/assets/tokens.zh-CN.png">![完整候选与短候选的输入和输出分开计量。](docs/assets/tokens.zh-CN.png)</picture></a>

同一批 63 份材料，两次独立调用。逐源候选共 37,436 个模型 token，合并候选共 22,600 个，少 39.6%。合并模式漏列了 4 个来源，已回查。在已审阅且内容未变的情况下重跑，63 份材料全部跳过。具体差异受材料、模型与运行环境影响。

[用量口径和漏项](docs/benchmark.md) · [离线提炼练习](examples/lessons/README.md) · [事件表与测量](skills/cinematic-sound-design/references/render.md) · [更新记录](CHANGELOG.md)

## 适用范围

- 可用于配音节奏、字幕同步、动作拟音、空间、音乐进出、分轨试听和复盘。规则本身是中文，英文手册包含英文调用示例。
- 不含 DAW 或剪辑软件扩展，不会修改 Premiere Pro、After Effects 或系统音频设置。没有已授权素材时，输出计划与缺口。
- 教程来源归各自创作者所有，链接只用于定位。使用素材前自行核对许可。请勿把客户项目、原片、整份字幕或个人偏好提交到本仓库。
