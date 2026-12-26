"""Budgeted, incremental evidence selection. Never sends text or endorses advice."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys

from distill import load, clean, choose
from audit import evidence_block, fingerprint, manifest_digest, validate_batch

REVISION = 3
KINDS = {"transcript", "screen", "notes", "project"}
PROFILE = {
    "sound": """ambien,atmospher,silence,silent,breath,listen,voice,dialog,foley,room tone,field record,
    sound effect,whoosh,impact,transition,pitch,reverb,delay,filter,frequency,volume,fade,layer,
    riser,texture,drone,pad,drum,bridge,pause,reverse,cut,beat,swell,mask,tempo,sync,
    人声,拟声,拟音,氛围,环境,节拍,音乐,音调,音效,声场,混响,淡出,停顿,脚步,转场,对齐,衔接,留白,音量,声音,节奏,声画,层,过渡"""
}


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def store(path, data):
    with Path(path).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def terms(text):
    return sorted({w.strip().casefold() for w in text.replace("\n", "").split(",") if w.strip()})


def digest(*items):
    return hashlib.sha256(json.dumps(items, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def clocked(rows):
    return "\n".join(f"{int(t)} {s}" for t, s in rows)


def index(path):
    if not path:
        return {}
    data = read(path)
    if data.get("index_version") != 1 or not isinstance(data.get("reviewed"), dict):
        raise ValueError("Expected reviewed index v1")
    return data["reviewed"]


def prepare(args):
    if args.cap <= 0 or args.budget <= 0:
        raise ValueError("Budgets must be positive")
    if args.encoding == "chars":
        count = len
    else:
        import tiktoken
        enc = tiktoken.get_encoding(args.encoding)
        count = lambda s: len(enc.encode_ordinary(s))
    keywords = terms(PROFILE.get(args.profile, "") + "," + args.terms)
    prior = index(args.index)
    covered = {row["revision"]: key for key, row in prior.items()}
    catalog, selected, seen, used = {}, {}, {}, ""
    policy = [REVISION, keywords, args.budget, args.encoding]
    for path in args.inputs:
        key, chapters, raw = load(path)
        if key in catalog or not re.fullmatch(r"[\w.-]{1,100}", key):
            raise ValueError("Use unique neutral IDs without spaces")
        meta = read(path) if path.suffix.lower() not in {".srt", ".vtt"} else {}
        meta = meta if isinstance(meta, dict) else {}
        kind = meta.get("evidence_kind", "transcript")
        if kind not in KINDS or not isinstance(chapters, list):
            raise ValueError(f"Invalid evidence kind or chapters in {key}")
        if not all(isinstance(c, str) for c in chapters):
            raise ValueError(f"Non-text chapter in {key}")
        pins = meta.get("pins", [])
        if not isinstance(pins, list) or not all(type(n) is int and n >= 0 for n in pins):
            raise ValueError(f"Use integer anchor seconds for {key}")
        dur = meta.get("duration")
        if dur is not None and (type(dur) not in (int, float) or not math.isfinite(dur)
                                or dur <= 0 or any(t >= dur for t, _ in raw)):
            raise ValueError(f"Time outside duration for {key}")
        try:
            rows = clean(raw)
        except ValueError as err:
            if str(err) != "No usable captions":
                raise
            rows = []
        version = digest(raw, chapters, pins, kind, dur, policy)
        info = catalog[key] = dict(evidence_kind=kind, revision=version, cues=len(raw),
                                   raw=count(clocked(raw)), clean=count(clocked(rows)), selected=0)
        if not rows:
            info["status"] = "no_evidence"
            continue
        if prior.get(key, {}).get("revision") == version:
            info["status"] = "already_reviewed"
            continue
        if version in covered:
            info.update(status="same_evidence", same_as=covered[version])
            continue
        if not set(pins).issubset({int(t) for t, _ in rows}):
            raise ValueError(f"Anchor missing after cleaning for {key}")
        same = digest(rows, chapters, sorted(pins), kind, dur)
        if same in seen:
            info.update(status="same_evidence", same_as=seen[same])
            continue
        if pins:
            picked = clocked([(t,s) for t,s in rows if int(t) in pins])
            if count(picked) > args.budget:
                info["status"] = "pins_over_budget"
                continue
        else:
            picked = choose(rows, chapters, keywords, args.budget, count)
        if not picked:
            info["status"] = "no_match"
            continue
        block = (used + "\n" if used else "") + f"[{key}]\n{picked}"
        if count(block) > args.cap:
            info["status"] = "deferred"
            continue
        used, seen[same] = block, key
        info.update(status="selected", selected=count(picked))
        selected[key] = dict(info, evidence=picked, needs_review=True)
    batch = dict(unit=args.encoding, sources=selected, catalog=catalog,
                 policy=policy, cap=args.cap, block_units=count(used), selection_sha256=fingerprint(used))
    if used != evidence_block(batch):
        raise ValueError("Internal evidence mismatch")
    batch["manifest_sha256"] = manifest_digest(batch)
    return batch


def accept(args):
    batch = read(args.batch)
    text = validate_batch(batch)
    if batch.get("selection_sha256") != fingerprint(text):
        raise ValueError("Selection changed since preparation")
    prior = index(args.index)
    for key in args.accept:
        record = batch["sources"].get(key)
        if record is None or record.get("status") != "selected":
            raise ValueError(f"Cannot mark skipped source {key}")
        prior[key] = dict(revision=record["revision"], selected_sha256=fingerprint(record["evidence"]))
    return dict(index_version=1, reviewed=prior)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__)
    cmd = p.add_subparsers(dest="mode", required=True)
    a = cmd.add_parser("prepare")
    a.add_argument("inputs", nargs="+", type=Path)
    a.add_argument("--profile", choices=["sound", "general"], default="general")
    a.add_argument("--terms", default="")
    a.add_argument("--budget", type=int, default=500, help="Per source, excluding ID")
    a.add_argument("--cap", type=int, default=8000, help="Total evidence with IDs, excluding instructions")
    a.add_argument("--encoding", choices=["o200k_base","cl100k_base","chars"], default="o200k_base")
    b = cmd.add_parser("accept", help="Explicitly record reviewed input versions, not creative preferences")
    b.add_argument("batch", type=Path)
    b.add_argument("--accept", nargs="+", required=True, metavar="ID")
    for sub in (a,b):
        sub.add_argument("--index", type=Path)
        sub.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    try:
        if args.mode == "prepare":
            data = prepare(args)
            from collections import Counter
            print(data["unit"], data["block_units"], dict(Counter(x["status"] for x in data["catalog"].values())))
        else:
            data = accept(args)
            print("Reviewed versions", len(data["reviewed"]))
        store(args.out, data)
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, ImportError, OSError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
