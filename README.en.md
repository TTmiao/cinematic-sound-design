[简体中文](README.md) · [English](README.en.md)

<a href="docs/assets/cover.en.png"><picture><source srcset="https://cdn.jsdelivr.net/gh/TTmiao/cinematic-sound-design@v0.4.0/docs/assets/cover.en.png">![Voice, ambience, and effects under a shared playhead.](docs/assets/cover.en.png)</picture></a>

# Cinematic Sound Design

Should the audience hear the sea before the window opens? A sound bridge can lead viewers outside. If the location is a reveal, hold it back. These two skills turn choices like this into source-linked decisions and test them against the same picture.

[Install both skills](https://github.com/TTmiao/cinematic-sound-design/releases/download/v0.4.0/cinematic-sound-design-v0.4.0.zip) · [Watch the 10-second A/B with audio](https://github.com/TTmiao/cinematic-sound-design/releases/download/v0.4.0/window-ab.en.mp4) · [Illustrated guide](docs/guide.en.md) · [Release and checksums](https://github.com/TTmiao/cinematic-sound-design/releases/tag/v0.4.0)

| Task | Skill | Result |
|---|---|---|
| Plan sound for a cut | [cinematic-sound-design](skills/cinematic-sound-design/SKILL.md) | Scene priorities, cue positions, missing assets and audition checks |
| Learn from new tutorials | [video-to-skill](skills/video-to-skill/SKILL.md) | Time-stamped evidence, candidate groups, coverage gaps and usage reports |

Install either skill or both. The decisions are written in Chinese. English instructions and copyable prompts are included. The tools work with your own permitted audio. They do not synthesize speech, edit NLE projects or supply a third-party sound library.

## Listen first

[<picture><source srcset="https://cdn.jsdelivr.net/gh/TTmiao/cinematic-sound-design@658bb1a776062b20c8001f3025bff014fe17b781/docs/assets/listen.en.png">![The window test. Click to open the MP4 with sound.](docs/assets/listen.en.png)</picture>](https://github.com/TTmiao/cinematic-sound-design/releases/download/v0.4.0/window-ab.en.mp4)

A runs for five seconds. The surf starts on the picture cut. In B, it starts 18 frames earlier. The latch and the picture stay fixed. Listen with your eyes closed once, then check the cut. The effects are synthetic test signals. Download the MP4 and use a local player if your browser is silent.

[Rebuild the example](examples/window/README.md) · [Source index](skills/cinematic-sound-design/references/sources.md)

## Ask your agent to install

```text
Open https://github.com/TTmiao/cinematic-sound-design/releases/tag/v0.4.0 and obtain the ZIP and SHA256SUMS.txt.
Check the SHA-256 and extract to a separate directory. Read docs/install.md and manifest.json.
Use Python 3.10+ to run python -B scripts/install.py --plan. Confirm the intended skills root.
Install both video-to-skill and cinematic-sound-design. Stop and report any conflicts.
When the plan is clear, use --install, then --verify. Run the catalog check and the offline example.
Preserve local preferences, existing work and global settings. Do not install extras or submit material.
Report the two actual paths, verification status, missing optional tools and first prompt.
```

From the extracted folder, the same steps for Codex are below. See [install, upgrade and rollback](docs/install.md) for custom directories and existing installations.

```bash
python -B scripts/install.py --plan
python -B scripts/install.py --install
python -B scripts/install.py --verify
python -B skills/cinematic-sound-design/scripts/select_rules.py --check
```

<a href="docs/assets/install.en.png"><picture><source srcset="https://cdn.jsdelivr.net/gh/TTmiao/cinematic-sound-design@658bb1a776062b20c8001f3025bff014fe17b781/docs/assets/install.en.png">![Plan first. Add missing files only. Check the installed content.](docs/assets/install.en.png)</picture></a>

The installer uses the standard library. Rendering and measurement require FFmpeg plus ffprobe. Token budgeting uses tiktoken. An optional model pass needs a compatible, authorized Codex CLI session.

## Try these prompts

- Use $cinematic-sound-design to protect the final two words of the narration. Keep the edit locked. [Keep the score locked](docs/guide.en.md#keep-an-approved-score-intact). Try lowering only a separate effects bed. If the mix is flattened, flag the masked words.
- Use $cinematic-sound-design to treat nine titles as three groups. Identify which accents to remove. Give frame positions and one-variable listening checks.
- Use $video-to-skill to find exceptions in these lessons. Show only new evidence, missing cases and a local budget. Do not call a model yet.

## From observation to edit

<a href="docs/assets/workflow.en.png"><picture><source srcset="https://cdn.jsdelivr.net/gh/TTmiao/cinematic-sound-design@658bb1a776062b20c8001f3025bff014fe17b781/docs/assets/workflow.en.png">![Capture visible evidence, identify a condition, choose a rule and compare two versions.](docs/assets/workflow.en.png)</picture></a>

The library covers 74 decisions across 37 scenes. [The source index](skills/cinematic-sound-design/references/sources.md) links 408 timestamps in 85 videos and four sections of one production article.

The 12 new decisions in v0.4.0 cover competing title effects and dialogue, motion between beats, breathing under exertion, moving sound sources and changing materials. Try the [new scene queries](docs/guide.en.md#five-new-scenes) or [write separate prompts for a machine starting up](skills/cinematic-sound-design/cases/contrasts.md#单独生成机械声).

<a href="docs/assets/tokens.en.png"><picture><source srcset="https://cdn.jsdelivr.net/gh/TTmiao/cinematic-sound-design@658bb1a776062b20c8001f3025bff014fe17b781/docs/assets/tokens.en.png">![Measured input and output for two runs on the same 63 sources.](docs/assets/tokens.en.png)</picture></a>

Two isolated runs used the same selected evidence. The full pass used 37,436 model tokens. The grouped pass used 22,600, a 39.6% reduction. Four sources required manual follow-up. A local rerun with the reviewed index needed no model call. See the [measurement notes](docs/benchmark.md) for scope and limitations.

[Offline lesson exercise](examples/lessons/README.md) · [File layout and guide](docs/guide.en.md) · [Changelog](CHANGELOG.md)

Source links are for verification. Rights to the referenced works remain with the creators. Use authorized assets. Keep full transcripts, client media, personal notes and credentials out of the repository.
