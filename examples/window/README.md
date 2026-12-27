# 窗外的海 · 离线 A/B

[看中文版 MP4](https://github.com/TTmiao/cinematic-sound-design/releases/download/v0.3.1/window-ab.zh-CN.mp4) · [English MP4](https://github.com/TTmiao/cinematic-sound-design/releases/download/v0.3.1/window-ab.en.mp4)

<a href="../../docs/assets/listen.zh-CN.png"><picture><source srcset="https://cdn.jsdelivr.net/gh/TTmiao/cinematic-sound-design@658bb1a776062b20c8001f3025bff014fe17b781/docs/assets/listen.zh-CN.png">![B 的时间线](../../docs/assets/listen.zh-CN.png)</picture></a>

从解压目录运行。只需 Python 标准库即可产生三个合成测试声和两份事件表。加 `--render` 还会调用本机 FFmpeg 与 ffprobe，生成 A.wav 和 B.wav，并测量响度。请给出全新的输出文件夹。

```powershell
python -B examples/window/make_demo.py --out window-test --render
```

| 控制项 | A · 同切 | B · 先听到 |
|---|---:|---:|
| 每版长度 | 150 帧 | 150 帧 |
| 图像切换 | 第 75 帧 | 第 75 帧 |
| 门闩接触 | 第 70 帧 | 第 70 帧 |
| 海声起点 | 第 75 帧 | 第 57 帧 |
| 海声淡入 | 5 帧 | 5 帧 |
| 海声增益 | −4 dB | −4 dB |

首帧是 0。每秒 30 帧，18 帧相当于 0.6 秒。海声由相同的合成素材从头进入，固定结束于第 150 帧，所以两版使用的源长度不同。图里的波形是海声层的相对峰值示意。

- 只听第一秒到两秒半，海声会不会抢走对门闩的注意？
- 关掉画面听第二遍，能否预判窗外是什么？
- 若是自然带看可以提前。若需要保密，等切换后再给室外环境。

这些数字只为复现本例。测试声由固定种子的噪声、滤波和包络生成，不包含旋律、外部录音或客户素材。脚本重建声音与事件表。成品画面在发布页的 MP4 内。

## English

The command generates synthetic room, latch and surf signals with a fixed seed. The optional render uses FFmpeg and ffprobe to create and measure two five-second stereo files. Both cuts use the same latch on frame 70 and the same picture cut on frame 75. A starts the surf on frame 75. B starts it on frame 57. The fixed end means B uses a longer portion of the same source. The illustration is available as an MP4 release asset.
