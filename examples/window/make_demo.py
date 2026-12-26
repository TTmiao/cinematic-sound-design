"""Produce only synthetic test effects and plans. Does not fetch or generate music."""
from array import array
import argparse
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import wave

RATE = 48000
FPS = 30
SCRIPT = Path(__file__).resolve().parents[2] / "skills" / "cinematic-sound-design" / "scripts"
CLIP = FPS * 5


def noise(n, rng, shape):
    # Three independent one-pole filters form quiet air, surf and a dry mechanical catch.
    slow = fast = mid = 0.0
    channel = []
    for i in range(n):
        t = i / RATE
        white = rng.uniform(-1, 1)
        slow += 0.014 * (white - slow)
        mid += 0.093 * (white - mid)
        fast += 0.35 * (white - fast)
        if shape == "surf":
            surge = 0.47 + 0.48 * math.exp(-((t - .53) / .48) ** 2) + .36 * math.exp(-((t - 2.16) / .38) ** 2)
            y = (.85 * slow + .31 * mid + .11 * (fast - mid)) * surge
        elif shape == "room":
            y = .06 * slow + .012 * mid
        else:
            y = 0
            for onset, gain, decay in ((.10, .68, .018), (.141, .46, .032), (.215, .11, .04)):
                if t >= onset:
                    y += gain * (.65 * (fast - mid) + .8 * mid) * math.exp(-(t-onset)/decay)
        channel.append(y)
    return channel


def render(path, shape, length, seed):
    rng = random.Random(seed)
    n = length * RATE
    left, diffuse = noise(n, rng, shape), noise(n, rng, shape)
    values = array("h")
    for i in range(n):
        for x in (left[i], left[i] * .72 + diffuse[i] * .69):
            values.append(round(32767 * max(-.95, min(.95, x))))
    if sys.byteorder == "big":
        values.byteswap()
    with path.open("xb") as raw, wave.open(raw, "wb") as stream:
        stream.setnchannels(2)
        stream.setsampwidth(2)
        stream.setframerate(RATE)
        stream.writeframes(values.tobytes())


def plan(lead_frames):
    return {"fps": str(FPS), "duration_frame": CLIP, "events": [
        dict(track="ambience", label="Room", file="room.wav", start_frame=0,
             end_frame=75, fade_in_frame=6, fade_out_frame=3),
        dict(track="foley", label="Latch", file="latch.wav", focus_frame=70,
             source_focus_frame=3, end_frame=82, fade_out_frame=2),
        dict(track="ambience", label="Surf", file="surf.wav", start_frame=75-lead_frames,
             end_frame=150, fade_in_frame=5, fade_out_frame=12, gain_db=-4)
    ]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True, help="A new folder for the example")
    p.add_argument("--render", action="store_true", help="Use local FFmpeg to render A and B")
    args = p.parse_args()
    root = args.out.absolute()
    if root.exists() or root.is_symlink() or not root.parent.is_dir():
        p.error("Choose a new directory in an existing folder")
    root.mkdir()
    for i, (label, duration) in enumerate((("room", 3), ("latch", 1), ("surf", 4))):
        render(root / f"{label}.wav", label, duration, 725 + i)
    for tag, lead in (("A", 0), ("B", 18)):
        path = root / f"{tag}.json"
        with path.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(plan(lead), out, indent=2)
            out.write("\n")
        command = [sys.executable, "-B", str(SCRIPT / "cue.py"), str(path), "--strict-silence"]
        if args.render:
            command.extend(["--mix", str(root / f"{tag}.wav")])
        subprocess.run(command, check=True)
    if args.render:
        subprocess.run([sys.executable, "-B", str(SCRIPT / "measure.py"),
                        str(root / "A.wav"), str(root / "B.wav")], check=True)
    print(f"Created {root}")


if __name__ == "__main__":
    main()
