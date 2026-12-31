[中文首页](../README.md) · [English home](../README.en.md) · [English steps](#english)

# 安装、升级和回退

<a href="assets/install.zh-CN.png"><picture><source srcset="https://cdn.jsdelivr.net/gh/TTmiao/cinematic-sound-design@658bb1a776062b20c8001f3025bff014fe17b781/docs/assets/install.zh-CN.png">![三个命令与冲突分支](assets/install.zh-CN.png)</picture></a>

## 先选范围

安装包分为两部分。根目录的说明、示例、测试和安装器留在解压位置。安装器只复制下表中的技能文件。脚本用 Python 3.10 或更高版本，运行 `python --version` 查看。若系统命令是 `py -3` 或 `python3`，替换以下示例中的 `python`。

| 目录 | 文件 | 用途 |
|---|---:|---|
| `skills/cinematic-sound-design` | 19 | 入口、场景、原则、决策、出处、偏好模板、事件表与响度工具 |
| `skills/video-to-skill` | 11 | 入口、证据指引、两种提炼模板、筛选与审计工具 |

[manifest.json](../manifest.json) 列出每个文件的相对路径和 SHA-256。安装器不改应用设置、系统音量、工程、浏览器和网络配置，不安装依赖。根目录的 `scripts/install.py` 与每项技能自己的 `scripts` 分工不同。

## 1　取得文件

打开 [v0.4.0](https://github.com/TTmiao/cinematic-sound-design/releases/tag/v0.4.0)。下载[安装包](https://github.com/TTmiao/cinematic-sound-design/releases/download/v0.4.0/cinematic-sound-design-v0.4.0.zip)和[校验清单](https://github.com/TTmiao/cinematic-sound-design/releases/download/v0.4.0/SHA256SUMS.txt)，放在同一文件夹。安装包是专门打包的 ZIP。GitHub 自带的 Source code 归档校验值不同。

下面使用 PowerShell。在下载目录执行，解压目标必须是空闲的新路径。代码通过 ZIP 校验才能继续。macOS 或 Linux 可用 `shasum -a 256` 或 `sha256sum` 对照清单，使用文件管理器解压即可。

```powershell
$name = 'cinematic-sound-design-v0.4.0.zip'
$line = @(Get-Content -LiteralPath 'SHA256SUMS.txt' | Where-Object { $_.EndsWith("  $name") })
if ($line.Count -ne 1 -or (Get-FileHash -LiteralPath $name -Algorithm SHA256).Hash -ne $line[0].Substring(0,64)) { throw '校验失败，停止安装' }
if (Test-Path -LiteralPath 'sound-kit') { throw '请选择新的解压目录' }
Expand-Archive -LiteralPath $name -DestinationPath 'sound-kit'
Set-Location -LiteralPath 'sound-kit/cinematic-sound-design-v0.4.0'
```

## 2　先看计划

```powershell
python -B scripts/install.py --plan
```

不带操作参数等于 `--plan`。只读检查源清单和目标目录。选择一次目标后，后面的安装和验证都使用相同参数。

| 选择 | 默认目录或含义 |
|---|---|
| `--agent codex` | 默认。设置过 CODEX_HOME 就用该目录下的 skills，否则用 `~/.codex/skills` |
| `--agent agents` | `~/.agents/skills` |
| `--agent claude` | `~/.claude/skills` |
| `--root "绝对路径"` | 指向宿主实际扫描的 skills 目录本身，覆盖上述选择 |
| `--only cinematic-sound-design` | 只装项目声音设计 |
| `--only video-to-skill` | 只装教程提炼 |

检查宿主当前的技能查找位置。请勿把解压包直接放到安装目录或在多个可扫描目录重复安装。脚本拒绝文件链接、符号链接、Windows 目录联接和网络共享路径。其他宿主仅提供放置目录的选项，工具权限和自动调用能力取决于本机宿主。

## 3　安装与核验

```powershell
python -B scripts/install.py --install
python -B scripts/install.py --verify
```

- ADD 是待补齐的文件，OK 表示内容一致。已装同版再跑一次应增加 0 个文件。KEEP_PREFERENCES 表示本地偏好数组已保留。
- CONFLICT 或 EXTRA 会阻止本次复制，先比较文件。脚本不删除已有内容。设备中断导致缺文件时，重新预演确认情况。
- 回到宿主，刷新技能列表或重新启动当前会话。先试下面的离线请求。宿主识别不到时检查解压后是否套了两层同名目录。
- 发布版本见 `manifest.json` 和安装器输出。两个技能沿用 V03 入口标题。在安装好的 cinematic-sound-design 目录执行 `python -B scripts/select_rules.py --check`。v0.4.0 应有 74 条决策、8 条原则、37 种场景、86 个来源和 408 个不同视频定位点。

> 用 $cinematic-sound-design 处理“下一镜地点暂时不能泄露”的转场。按相同画面给出一种首选和一个反例。只作计划。

> 用 $video-to-skill 本地检查示例材料，列出证据行数和缺项。现在不要向模型发送材料。

## 4　哪些工具需要另外准备

| 想做的事 | 需要的内容 | 验证方法 |
|---|---|---|
| 安装、查卡、字符筛选、检查事件 | [Python 3.10+](https://www.python.org/downloads/) 标准库 | `python --version` |
| 生成试听、测量响度 | [FFmpeg 和 ffprobe](https://ffmpeg.org/download.html) | `ffmpeg -version` 和 `ffprobe -version` |
| 本地按 token 计量 | [tiktoken](https://github.com/openai/tiktoken) | 独立环境运行 `python -m pip install -r requirements.txt`，或 [uv](https://docs.astral.sh/uv/) 临时运行 |
| 可选的纯文本提炼调用 | [Codex CLI](https://developers.openai.com/codex/cli/)，已获准的 ChatGPT 登录 | `codex login status` 和 `codex exec --help` |

首次取得依赖和分词表可能联网，离线时先用 `--encoding chars`。字符数不能冒充 token。run_text 的隔离开关可能随 CLI 版本变化。先做预演，参数不兼容时停止，保留已经生成的材料。无需在文件中填写密钥。

## 从旧版本升级或迁移本机修改

从 v0.3.x 升级时，新的文件会与旧版不同。预演报告冲突是正常的保护措施。先在空目录验证新版，再按下列步骤切换。

1. 在安装目录之外备份两个完整技能目录，核对能恢复。尤其保留本地规则、私有案例和 `taste/confirmed.json`。
2. 向一个全新的独立测试路径执行计划、安装、验证。比较新旧差异，不把旧的 scripts、旧目录索引和新版规则混搭。
3. 确认后在宿主关闭时将旧版完整保留到技能搜索范围外，在原位置安装新版。先对照差异再迁入已确认的本地偏好。不要把偏好文件发布到代码仓库。
4. 运行 `--verify` 和规则校验，复做离线例子。若有定制代码会报告差异，请另外核对定制内容。
5. 回退时退出宿主，将本次新装的两个目录移出扫描范围，恢复自己的备份。单项安装只处理该项。无需更改系统设置。

## English

Check the package version in `manifest.json` or the installer output. Both skill headings retain their V03 labels. The v0.4.0 catalog reports 74 decisions, 8 principles, 37 scenes and 86 sources.

Download the [release ZIP](https://github.com/TTmiao/cinematic-sound-design/releases/download/v0.4.0/cinematic-sound-design-v0.4.0.zip) and [SHA256SUMS.txt](https://github.com/TTmiao/cinematic-sound-design/releases/download/v0.4.0/SHA256SUMS.txt). Verify the SHA-256, extract to a fresh folder outside all skill directories and open the folder containing manifest.json. The GitHub source archive has a different checksum.

```bash
python -B scripts/install.py --plan
python -B scripts/install.py --install
python -B scripts/install.py --verify
```

Python 3.10+ is required. The installer places 19 sound-design files and 11 extraction files by default. Use the same options for all three commands. Codex uses CODEX_HOME/skills if set, otherwise ~/.codex/skills. The optional presets `--agent agents` and `--agent claude` select ~/.agents/skills and ~/.claude/skills. Use `--root` with an absolute local skills path to override. Use `--only` with one skill name to install just that folder.

A conflict or extra file stops copying. Existing personal preference arrays are preserved. Back up complete older folders outside the skill search path, test in a separate empty root and compare before replacing an installation. To roll back, move the new folders out of the search path and restore the backups. Reload your host. Run `python -B scripts/select_rules.py --check` inside the installed sound skill.

The manual, tests, installer, and examples stay in the extracted kit. FFmpeg plus ffprobe, tiktoken, and a compatible ChatGPT-authenticated Codex CLI are optional for their respective features. The installer does not download or configure them.
