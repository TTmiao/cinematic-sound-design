"""Measure local audio or the first audio track of a video. Never edits files."""
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import re
import subprocess
import sys
from cue import FORMATS, local


def finite(value):
    try:
        f = float(value)
        return f if math.isfinite(f) else None
    except (ValueError, TypeError):
        return None


def analyze(path, start=0.0, end=None):
    if not path.is_file():
        raise ValueError(f"Missing file: {path.name}")
    media = ["-protocol_whitelist", "file", "-format_whitelist", FORMATS, "-i", str(path)]
    blob = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "a:0",
                                    "-show_entries", "stream=channels,sample_rate,duration",
                                    "-of", "json", *media])
    streams = json.loads(blob)["streams"]
    if not streams:
        raise ValueError(f"No audio: {path.name}")
    st = streams[0]
    duration = finite(st.get("duration"))
    if duration is None:
        raise ValueError("Unknown stream duration. First provide local PCM audio.")
    stop = duration if end is None else end
    if not 0 <= start < stop <= duration + .00001 or not math.isfinite(stop):
        raise ValueError(f"Invalid analysis interval: {path.name}")
    section = f"asetpts=PTS-STARTPTS,atrim=start={start}:end={stop},asetpts=PTS-STARTPTS,"
    proc = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-v", "info",
                           *media, "-map", "0:a:0", "-vn", "-af",
                           section+"loudnorm=I=-16:TP=-1:LRA=11:print_format=json", "-f", "null", "-"],
                          capture_output=True, check=True)
    stats = re.findall(rb'\{[^{}]*"input_i"[^{}]*\}', proc.stderr)
    if not stats:
        raise ValueError(f"No meter report: {path.name}")
    m = json.loads(stats[-1])
    return {"name": path.name, "channels": st["channels"], "sample_rate": int(st["sample_rate"]),
            "duration": duration, "start": start, "end": stop, "lufs_i": finite(m["input_i"]),
            "dbtp": finite(m["input_tp"]), "lra": finite(m["input_lra"])}


def compare(a, b, tolerance=.5):
    def clock(st):
        return Fraction(round(st["duration"] * st["sample_rate"]), st["sample_rate"])
    same = abs(clock(a)-clock(b)) <= Fraction(1, min(a["sample_rate"], b["sample_rate"]))
    valid = all(x["lufs_i"] is not None for x in (a,b))
    delta = round(b["lufs_i"] - a["lufs_i"], 2) if valid else None
    return dict(duration_within_one_sample=same, same_channel_count=(a["channels"] == b["channels"]),
                b_minus_a_lu=delta, tolerance_lu=tolerance,
                level_within_tolerance=(abs(delta) <= tolerance if valid else None))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("a")
    p.add_argument("b", nargs="?")
    p.add_argument("--start", type=float, default=0)
    p.add_argument("--end", type=float)
    p.add_argument("--tolerance", type=float, default=.5)
    args = p.parse_args()
    if not 0 <= args.tolerance < float("inf"):
        p.error("Use a finite nonnegative tolerance")
    try:
        result = {k:analyze(local(src, Path.cwd()), args.start, args.end)
                  for k,src in (("a",args.a),("b",args.b)) if src}
        if args.b:
            result["comparison"] = compare(result["a"], result["b"], args.tolerance)
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
