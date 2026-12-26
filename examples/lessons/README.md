# 离线练习 · 从教学片段提取证据

[返回手册](../../docs/guide.zh-CN.md) · [English guide](../../docs/guide.en.md)

三个示例均为自拟。window.json 是画面观察，voice.srt 是字幕。handmade.json 是供校验器读取的手写候选，其中没有真实模型回执。以下步骤不需要账户、网络、分词表或第三方包。

从解压目录执行。先选择一个尚不存在的练习目录。脚本拒绝覆盖。如果你用的是 macOS 或 Linux，先用 `mkdir lesson-work` 和 `mkdir lesson-work/clean` 创建两个目录，随后执行相同的 Python 命令。

```powershell
New-Item -ItemType Directory -Path 'lesson-work'
New-Item -ItemType Directory -Path 'lesson-work/clean'
python -B skills/video-to-skill/scripts/curate.py prepare examples/lessons/window.json examples/lessons/voice.srt --encoding chars --budget 300 --cap 700 --out lesson-work/batch.json
python -B skills/video-to-skill/scripts/run_text.py lesson-work/batch.json --workdir lesson-work/clean --format grouped --out lesson-work/unused.json
python -B skills/video-to-skill/scripts/audit.py lesson-work/batch.json examples/lessons/handmade.json --compact
```

预演应显示选中 2 份材料，未运行模型，unused.json 不会产生。审计应看到 3 个候选，missing 为空。请先回看素材的 2、5、8 秒与字幕第 1、3 秒，辨认相反条件。

只确认已核对的来源。下面先接受 window 的版本，故意把 voice 留到下一批。

```powershell
python -B skills/video-to-skill/scripts/curate.py accept lesson-work/batch.json --accept window --out lesson-work/reviewed.json
python -B skills/video-to-skill/scripts/curate.py prepare examples/lessons/window.json examples/lessons/voice.srt --encoding chars --budget 300 --cap 700 --index lesson-work/reviewed.json --out lesson-work/next.json
```

应看到 already_reviewed 为 1，selected 为 1。索引只标记审核版本，是否改变长期规则另行决定。需要一次授权提炼时再看[方案 A](../../skills/video-to-skill/references/capture.md)。

## English

Run the commands from the kit root. The two inputs and three suggestions are handwritten. The dry run should select two sources without contacting a model or creating unused.json. The audit should find three suggestions with no missing sources. After accepting only window, the next batch selects voice and skips window. Units are characters. This exercise has no measured model usage.
