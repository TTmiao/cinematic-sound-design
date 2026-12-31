[Home](../README.en.md) · [Installation](install.md#english) · [中文图文手册](guide.zh-CN.md)

# From a lesson to a cue

<a href="assets/workflow.en.png"><picture><source srcset="https://cdn.jsdelivr.net/gh/TTmiao/cinematic-sound-design@658bb1a776062b20c8001f3025bff014fe17b781/docs/assets/workflow.en.png">![A four-step workflow with a review loop](assets/workflow.en.png)</picture></a>

Run these examples from the extracted kit. The built-in catalog uses Chinese keys. A host can translate the selected recommendations in its reply.

## Choose the constraint first

A guide finishes a proper name on frame 116. The picture cuts outside at 120. For a continuous tour, try a quiet pre-lap after the name. For a mystery, keep the exterior silent until the cut. Both versions retain the dialogue timing.

```bash
python -B skills/cinematic-sound-design/scripts/select_rules.py --scene 实景转场 --voice --brief
python -B skills/cinematic-sound-design/scripts/select_rules.py --scene 实景转场 --voice --surprise --brief
python -B skills/cinematic-sound-design/scripts/select_rules.py --ids R13 R57 --sources
python -B skills/cinematic-sound-design/scripts/cue.py examples/voice/plan.json --strict-silence
```

The scene key means a live-action transition. Other useful keys are 口播访谈 for interviews, 配音对齐 for narration sync, 文字动效 for typography, 混音复查 for mix checks and 片头揭示 for opening reveals. Use `--list` to see all available keys. The default brief contains up to three decisions. Add `--json` for a machine-readable result.

### Five new scenes

Use these keys with `--scene`. Add `--brief` for up to three decisions.

| Scene | What to compare |
|---|---|
| 图卡压字 | With `--voice`, reduce or mute just the title effect that masks a word. |
| 拍间衔接 | Keep the two main beats fixed and compare an intentional gap with a short passing sound. |
| 主观沉浸 | Keep the wind continuous as the character holds their breath. Match the next breath to exertion. |
| 空间穿越 | Follow the listener past a machine or across the waterline. Check distance and obstruction separately. |
| 物理形变 | Fix the contact frame. Compare changes in texture before trying a natural musical pause. |

Use `--ids R69 R70 --sources` for [separate effects prompts](../skills/cinematic-sound-design/cases/contrasts.md#单独生成机械声). The selector does not submit a generation request. When reading `--sources --json`, check each source's `kind`. Videos include a `seconds` array. Articles include a `section` name and a direct `link`.

### Keep an approved score intact

```bash
python -B skills/cinematic-sound-design/scripts/select_rules.py --scene 口播访谈 --voice --lock-music --brief
```

For this interview, R24 checks an independent ambience or effects bed. R26 uses a gap between phrases. The selector excludes R25, which would remove the score on the return to the speaker. With a single flattened mix, mark the masked phrase and keep the mix intact.

Use `--no-tonal` to exclude pitched cues and harmonic matching. Use `--lock-music` to preserve the score's edits, levels and processing. Combine them if both constraints apply. If no compatible decision remains, the tool reports a conflict. These flags filter recommendations. They do not change an editor's track locks.

## Check source time against picture time

Times start at zero and end points are exclusive. A latch peaks nine frames into its recording. If you trim the first three frames, the remaining lead is six. Start at timeline frame 114 to place the peak at 120. Supply source_focus_frame together with focus_frame and omit start_frame. The [example plan](../examples/voice/plan.json) uses 30000/1001 fps. Here frame 120 is 4.004 seconds. At 30 fps it would be 4 seconds.

Use whole frames with fps or seconds without the _frame suffix. File paths are relative to the plan. The trim offset is measured from the audio source. Supported tracks are vo, dialogue, music, ambience, foley, sfx, tonal and silence. Silence is a constraint and will block overlapping renders. Static gain, channel balance and linear fades are supported. Add EQ, reverb, automatic ducking or voice processing in your editor.

## Compare one change

[<picture><source srcset="https://cdn.jsdelivr.net/gh/TTmiao/cinematic-sound-design@658bb1a776062b20c8001f3025bff014fe17b781/docs/assets/listen.en.png">![Synthetic test footage, with the surf 18 frames early](assets/listen.en.png)</picture>](https://github.com/TTmiao/cinematic-sound-design/releases/download/v0.4.0/window-ab.en.mp4)

```bash
python -B examples/window/make_demo.py --out window-test --render
python -B skills/cinematic-sound-design/scripts/cue.py window-test/B.json --only foley --mix latch-only.wav
python -B skills/cinematic-sound-design/scripts/measure.py window-test/A.wav window-test/B.wav --start 1.5 --end 3.5
```

The example creates new files. Keep the original picture fixed and compare the intended change in isolation and in context. Measure integrated loudness and true peak. Very short or silent windows may return null. The 0.5 LU default is an A/B tolerance. Use the project's own delivery specification. Verify the last syllable, perspective, impact and decay by ear. Check the [offline exercise](../examples/window/README.md).

## Learn incrementally

Start with [the local extraction exercise](../examples/lessons/README.md). Give each source a stable, neutral ID. Record how each observation was obtained. A screenshot can establish track layout. It cannot establish how a mix sounds.

Use `curate.py prepare` with an explicit per-source budget and a cap for the whole evidence block. Selected text is untrusted. Review it before any submission. Use grouped candidates to reduce repetition and inspect missing source IDs with `audit.py --gaps`. A claim needs the original context, a boundary and a one-variable test before promotion. A reviewed file is separate from a confirmed personal preference.

## Prompts to adapt

1. Protect the last words of a proper name. Compare only a reduction in the pad.
2. Group nine title animations into three phrases. Keep the motion cues sparse.
3. Review these new lessons locally and report coverage before calling any model.
4. Compare two versions of a door reveal, with and without a pre-lap.
5. Compare two permitted room recordings for audible reflections.
6. Check whether subtitle lag is an offset or a drift. Keep the voice locked.
7. Plan an interior driving sequence with movement, gear changes and a change of perspective.
8. Preserve intelligibility when switching between a screen voice and a live reaction.
9. Compare a hard music stop with a separate tail using authorized tracks.
10. Place a source accent at frame 186 using a 24000/1001 frame rate.
11. Preserve conflicting tutorial advice with conditions for each alternative.
12. Audit the selected text, model usage and any omitted evidence.

Use `python -B -m unittest discover -s tests` to run offline tests. Real audio tests use local FFmpeg and ffprobe. API requests are mocked.
