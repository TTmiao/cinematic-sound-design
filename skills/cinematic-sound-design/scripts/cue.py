"""Validate a local cue sheet, or render an explicitly requested 48 kHz preview."""
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import re
import subprocess
import sys

RATE = 48000
TRACKS = {"vo", "dialogue", "music", "ambience", "foley", "sfx", "tonal", "silence"}
FORMATS = "wav,flac,mp3,ogg,aac,aiff,mov,mp4,m4a,3gp,3g2,mj2"


def local(name, base, *, output=False):
    if not isinstance(name, str) or not name or re.search(r"(^[\\/]{2}|://)", name):
        raise ValueError("Expected a local file path")
    if output and (base / name).is_symlink():
        raise ValueError("Output must not be a symbolic link")
    path = (base / name).resolve()
    if path.as_posix().startswith("//"):
        raise ValueError("Network paths are not allowed")
    return path


def number(x, key):
    if type(x) not in (int, float) or not math.isfinite(x):
        raise ValueError(f"Invalid {key}")
    return x


def tc(samples):
    seconds, ms = divmod(round(samples * 1000 / RATE), 1000)
    minutes, seconds = divmod(seconds, 60)
    return f"{minutes//60:02}:{minutes%60:02}:{seconds:02}.{ms:03}"


def position(record, key, fps, required=False):
    frame = key + "_frame"
    if frame in record:
        n = record[frame]
        if key in record or type(n) is not int or n < 0 or fps is None:
            raise ValueError(f"Use one clock for {key}. A nonnegative integer frame requires fps")
        return round(n * RATE / fps)
    if required and key not in record:
        raise ValueError(f"Missing {key} or {frame}")
    value = number(record.get(key, 0), key)
    if value < 0:
        raise ValueError(f"Negative {key}")
    return round(value * RATE)


def sheet(plan):
    fps = Fraction(str(plan["fps"])) if "fps" in plan else None
    if fps is not None and not 0 < fps <= 1000:
        raise ValueError("Invalid fps")
    length = position(plan, "duration", fps, True)
    if length <= 0 or not isinstance(plan["events"], list) or not plan["events"]:
        raise ValueError("Expected positive duration and a nonempty events list")
    rows = []
    for i, source in enumerate(plan["events"], 1):
        if not isinstance(source, dict) or "focus_at" in source:
            raise ValueError(f"Bad or reserved fields in event {i}")
        row = dict(source)
        label = row["label"]
        if row["track"] not in TRACKS or not isinstance(label, str) or not label.strip():
            raise ValueError(f"Invalid track or label in event {i}")
        row["label"] = " ".join(label.split())
        row["b"] = position(row, "end", fps, True)
        row["seek"] = position(row, "offset", fps)
        if "source_focus" in row or "source_focus_frame" in row:
            if any(k in row for k in ("start", "start_frame")) or row["track"] == "silence":
                raise ValueError(f"Use source_focus instead of start on an audible event {i}")
            delta = position(row, "source_focus", fps, True) - row["seek"]
            if delta < 0:
                raise ValueError(f"Source focus precedes the trim in event {i}")
            row["a"] = position(row, "focus", fps, True) - delta
        else:
            row["a"] = position(row, "start", fps, True)
        row["attack"] = position(row, "fade_in", fps)
        row["release"] = position(row, "fade_out", fps)
        gain = number(row.get("gain_db", 0), "gain_db")
        balance = number(row.get("balance", 0), "balance")
        if not 0 <= row["a"] < row["b"] <= length or not -120 <= gain <= 24 or abs(balance) > 1:
            raise ValueError(f"Out of range in event {i}")
        if row["attack"] + row["release"] > row["b"] - row["a"]:
            raise ValueError(f"Fades exceed event {i}")
        if "focus" in row or "focus_frame" in row:
            row["focus_at"] = position(row, "focus", fps)
            if not row["a"] <= row["focus_at"] < row["b"]:
                raise ValueError(f"Focus outside event {i}")
        rows.append(row)
    rows.sort(key=lambda r:r["a"])
    return length, rows


def inspect(rows):
    print("start\tend\ttrack\tgain_db\tlabel\tfocus\tpurpose")
    risks, active = [], []
    for row in rows:
        print(tc(row["a"]), tc(row["b"]), row["track"], row.get("gain_db", 0), row["label"],
              tc(row["focus_at"]) if "focus_at" in row else "",
              " ".join(str(row.get("purpose", "")).split()), sep="\t")
        active = [x for x in active if x["b"] > row["a"]]
        for x in active:
            tracks = {x["track"], row["track"]}
            if tracks == {"silence"}:
                continue
            if "silence" in tracks or tracks & {"vo", "dialogue"}:
                risk = "silence conflict" if "silence" in tracks else "check voice masking"
                risks.append(risk)
                print(f"{tc(row['a'])} {risk}: {x['label']} / {row['label']}", file=sys.stderr)
        active.append(row)
    return risks


def mix(length, rows, base, out):
    if out.suffix.lower() != ".wav" or out.exists() or not rows:
        raise ValueError("Supply a new .wav path and at least one audible event")
    args = ["ffmpeg", "-v", "error", "-xerror", "-nostdin", "-n"]
    graph, inputs = [], {}
    for i, row in enumerate(rows):
        src = local(row["file"], base)
        if not src.is_file():
            raise FileNotFoundError(src)
        if src not in inputs:
            media = ["-protocol_whitelist", "file", "-format_whitelist", FORMATS, "-i", str(src)]
            probe = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "a:0",
                                             "-show_entries", "stream=duration", "-of", "json", *media])
            streams = json.loads(probe)["streams"]
            if not streams or not streams[0].get("duration"):
                raise ValueError(f"Missing or unknown audio duration: {src.name}")
            inputs[src] = len(inputs), round(float(streams[0]["duration"]) * RATE)
            args.extend(media)
        stream, available = inputs[src]
        size = row["b"] - row["a"]
        if available < row["seek"] + size:
            raise ValueError(f"Source too short: {src.name} for {row['label']}")
        filters = [f"[{stream}:a:0]aresample={RATE}", "aformat=sample_fmts=fltp:channel_layouts=stereo",
                   f"atrim=start_sample={row['seek']}:end_sample={row['seek']+size}",
                   "asetpts=PTS-STARTPTS", f"volume={row.get('gain_db',0)}dB"]
        if row["attack"]:
            filters.append(f"afade=t=in:ss=0:ns={row['attack']}")
        if row["release"]:
            filters.append(f"afade=t=out:ss={size-row['release']}:ns={row['release']}")
        bal = row.get("balance", 0)
        if bal:
            filters.append(f"pan=stereo|c0={min(1,1-bal):.8f}*c0|c1={min(1,1+bal):.8f}*c1")
        filters.append(f"adelay={row['a']}S:all=1[c{i}]")
        graph.append(",".join(filters))
    feeds = "".join(f"[c{i}]" for i in range(len(rows)))
    graph.append(f"{feeds}amix=inputs={len(rows)}:normalize=0,"
                 f"alimiter=limit=0.9:level=0:latency=1,apad=whole_len={length},"
                 f"atrim=end_sample={length}[preview]")
    subprocess.run([*args, "-filter_complex", ";".join(graph), "-map", "[preview]",
                    "-ar", str(RATE), "-ac", "2", "-c:a", "pcm_s24le", str(out)], check=True)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan")
    parser.add_argument("--mix", metavar="NEW.wav")
    parser.add_argument("--only", nargs="+", choices=sorted(TRACKS-{"silence"}))
    parser.add_argument("--strict-silence", action="store_true")
    opts = parser.parse_args()
    try:
        path = local(opts.plan, Path.cwd())
        length, rows = sheet(json.loads(path.read_text(encoding="utf-8-sig")))
        if opts.only and not opts.mix:
            parser.error("--only requires --mix")
        risks = inspect(rows)
        print(f"duration {tc(length)}", file=sys.stderr)
        if "silence conflict" in risks and (opts.strict_silence or opts.mix):
            raise ValueError("Split or trim events to honor the silence interval")
        if opts.mix is not None:
            use = [r for r in rows if r["track"] != "silence" and (not opts.only or r["track"] in opts.only)]
            mix(length, use, path.parent, local(opts.mix, Path.cwd(), output=True))
    except (ValueError, KeyError, TypeError, OSError, OverflowError, ZeroDivisionError,
            subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
