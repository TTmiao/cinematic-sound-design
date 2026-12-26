# 事件表、分轨与试听

在技能包和安装目录之外，用独立的项目副本目录执行。计划和输出相对当前工作目录，素材相对事件表所在目录。脚本全部使用本地文件。先检查剪辑帧率、入点、锁定范围和声音来源。把时间线第一帧当作 0，时间区间含起点、不含终点。工程时间码若从一小时开始，先换成相对帧。不要把丢帧时间码当作十进制秒。

## 无素材先排计划

下面是一个假设的 8 秒镜头。前 4 秒有解说，第 120 帧开门。素材从第 3 帧开始取，第 9 帧有接触声。因此片段从第 114 帧摆入。素材路径相对于事件表文件夹。

```json
{
  "fps": "30",
  "duration_frame": 240,
  "events": [
    {"track":"vo","label":"01 解说","start_frame":4,"end_frame":115,"file":"vo.wav"},
    {"track":"foley","label":"02 门闩","offset_frame":3,"source_focus_frame":9,
     "focus_frame":120,"end_frame":147,"fade_out_frame":4,"file":"door.wav"},
    {"track":"ambience","label":"02 室外","start_frame":109,"end_frame":240,
     "fade_in_frame":16,"fade_out_frame":12,"gain_db":-8,"balance":0.2,"file":"air.wav"}
  ]
}
```

```powershell
$skillDir = Read-Host '输入 cinematic-sound-design 目录的完整路径'
python -B "$skillDir/scripts/cue.py" plan.json --strict-silence
```

- 计划阶段可省略 file。输出按时间排序的 TSV，包含毫秒、轨道、标签、可选焦点和 purpose。重叠人声提示仅指需要复听，不代表已判定遮蔽。
- 使用秒可直接写 duration、start、end、offset、focus、source_focus、fade_in、fade_out。加上 `_frame` 后该字段使用整数帧，需要 fps。精确帧率写 `"24000/1001"` 或 `"30000/1001"`，用 48 kHz 采样位置取整。同一字段不能同时传两种时钟。
- 手工摆放给 start。自动摆放则省略 start，填入 source_focus 和 focus。起点等于目标焦点减去素材焦点与截取入点之差。起点为负或焦点出界会报错。只有 focus 时只是标记，不移动事件。
- 轨道为 vo、dialogue、music、ambience、foley、sfx、tonal、silence。silence 表示所有轨都应静音，不会自动压低其他轨。检验严格模式或混音遇冲突就停止。只撤掉音乐时，直接截短音乐事件。
- gain_db 为静态增益。balance 从 −1 到 1，负值衰减右声道，正值衰减左声道，0 保持原样。并非环绕声定位。

## 制作预混

仅在已同意制作试听且文件使用权清楚时，给每个相关事件指定 file。优先使用可核对采样长度的 PCM WAV。准备好 FFmpeg 与 ffprobe 后执行。

```powershell
python -B "$skillDir/scripts/cue.py" plan.json --mix preview.wav
python -B "$skillDir/scripts/cue.py" plan.json --mix effects.wav --only ambience foley sfx
python -B "$skillDir/scripts/measure.py" A.wav B.wav
python -B "$skillDir/scripts/measure.py" A.wav B.wav --start 2 --end 6 --tolerance 0.5
```

预混包含裁剪、左右平衡、线性淡化、静态增益、对齐、求和与带延迟补偿的峰值限制。输出为新建的 48 kHz、双声道、24 位 WAV。只取文件第一音轨。分轨仍从第零帧开始。单独渲染的限制器遇到过大峰值时，分轨相加可能不同于全混。保留余量，验证相加误差。混响、降噪、自动闪避、变速、编辑器导入与工程写入均需另行处理。

## 判断差异

1. A 和 B 沿用同一画面、同一原声、同一主输出增益。每个对照窗口只改变一个条件。先听效果，回到全混，再用小音量和单声道检查。
2. measure 以首音轨起点为 0。读取 FFmpeg loudnorm 的输入统计，不改文件。lufs_i 是测量区间综合响度，dbtp 是真峰值。静默或区间太短可能返回 null，不能解释为 0 LUFS。时长与声道始终检查整条音轨。
3. 默认 0.5 LU 只是比较提示，交付以项目规格为准。测量接近不能证明同步、质感或对白清楚。记录哪一句、哪一帧、哪一层改善或退步。未听到实际输出时标为待试听。
