"""Inspect or install two plain-file skills. Never overwrite an existing file."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys

BASE = Path(__file__).resolve().parents[1]
NAMES = ("video-to-skill", "cinematic-sound-design")
VERSION = "0.3.1"
PERSONAL = "cinematic-sound-design/taste/confirmed.json"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def default_root(host):
    if host == "codex":
        return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "skills"
    return Path.home() / ("." + host) / "skills"


def no_links(path):
    for part in (*reversed(path.parents), path):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024:
            raise ValueError(f"Symbolic link or junction: {part}")
        if part != path and not stat.S_ISDIR(info.st_mode):
            raise ValueError(f"Not a directory: {part}")


def files_under(root):
    no_links(root)
    if root.exists() and not root.is_dir():
        raise ValueError(f"Expected a folder: {root}")
    if not root.exists():
        return
    for d, dirs, files in os.walk(root, onerror=fail_walk):
        for name in dirs:
            no_links(Path(d) / name)
        for name in files:
            f = Path(d) / name
            no_links(f)
            if not f.is_file():
                raise ValueError(f"Not a regular file: {f}")
            yield f


def fail_walk(error):
    raise error


def package(base=BASE):
    manifest = base / "manifest.json"
    no_links(manifest)
    spec = json.loads(manifest.read_text(encoding="utf-8-sig"))
    if spec.get("version") != VERSION:
        raise ValueError("Release version mismatch")
    root = base / "skills"
    found = {}
    for path in files_under(root):
        rel = path.relative_to(root)
        name = rel.as_posix()
        if "__pycache__" in rel.parts and rel.suffix == ".pyc":
            continue
        if (rel.parts[0] not in NAMES or not re.fullmatch(r"[-A-Za-z0-9_./]+", name)
                or rel.suffix not in {".md", ".json", ".txt", ".yaml", ".py", ".js"}):
            raise ValueError(f"Unexpected file in package: {name}")
        found[name] = sha(path.read_bytes())
    if (found != spec.get("files") or not all(n + "/SKILL.md" in found for n in NAMES)
            or len(found) != len({s.casefold() for s in found})):
        raise ValueError("Package files differ from manifest.json. Extract a clean archive.")
    return found


def inspect(base, dest, selection):
    if (not dest.is_absolute() or ".." in dest.parts or dest == Path(dest.anchor)
            or dest.as_posix().startswith("//")):
        raise ValueError("Choose an absolute local skills folder, not a drive root")
    no_links(dest)
    if dest.exists() and not dest.is_dir():
        raise ValueError("Destination is not a folder")
    if dest == base or dest.is_relative_to(base) or base.is_relative_to(dest):
        raise ValueError("Keep the extracted archive outside the installation folder")
    expected = package(base)
    actions = {}
    for name in selection:
        target = dest / name
        for f in files_under(target):
            rel = f.relative_to(dest)
            if "__pycache__" in rel.parts and f.suffix == ".pyc":
                continue
            if rel.as_posix() not in expected:
                actions[rel.as_posix()] = "EXTRA"
        for rel, digest in sorted(expected.items()):
            if rel.split("/", 1)[0] != name:
                continue
            f = dest / rel
            no_links(f)
            if not f.exists():
                status = "ADD"
            elif not f.is_file():
                status = "CONFLICT"
            elif sha(f.read_bytes()) == digest:
                status = "OK"
            elif rel == PERSONAL and isinstance(json.loads(f.read_text(encoding="utf-8-sig")), list):
                status = "KEEP_PREFERENCES"
            else:
                status = "CONFLICT"
            actions[rel] = status
    return actions, expected


def run(dest, selection, mode="plan", base=BASE):
    actions, expected = inspect(base, dest, selection)
    print(f"{mode.upper()}  v{VERSION}  ->  {dest}")
    for name in selection:
        group = [s for rel, s in actions.items() if rel.startswith(name + "/")]
        print(name, " ".join(f"{s}={group.count(s)}" for s in sorted(set(group))))
    for rel, s in actions.items():
        if s not in {"OK", "ADD"}:
            print(s, rel)
    if set(actions.values()) & {"CONFLICT", "EXTRA"}:
        print("Stopped before copying. Compare and back up the existing folders.", file=sys.stderr)
        return 2
    todo = [name for name, op in actions.items() if op == "ADD"]
    if mode == "verify":
        if todo:
            print("Missing:", *todo, sep="\n", file=sys.stderr)
            return 1
        print("Verified installed files.")
    if mode == "install":
        # Preflight all selected folders before creating anything. No destructive recovery.
        for rel in todo:
            payload = (base / "skills" / rel).read_bytes()
            if sha(payload) != expected[rel]:
                raise ValueError("Package changed during installation")
            f = dest / rel
            no_links(f)
            f.parent.mkdir(parents=True, exist_ok=True)
            no_links(f)
            with f.open("xb") as out:
                out.write(payload)
        after, _ = inspect(base, dest, selection)
        if not set(after.values()) <= {"OK", "KEEP_PREFERENCES"}:
            raise ValueError("Install not verified. Inspect the target before retrying.")
        print(f"Verified. Added {len(todo)} files. No existing files replaced.")
    for command in ("ffmpeg", "ffprobe", "codex"):
        print(command, "available" if shutil.which(command) else "optional, not on PATH")
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--agent", choices=("codex", "claude", "agents"), default="codex")
    p.add_argument("--root", type=Path, help="Absolute path to the skills folder itself")
    p.add_argument("--only", choices=NAMES, help="Select a single skill")
    modes = p.add_mutually_exclusive_group()
    for option in ("plan", "install", "verify"):
        modes.add_argument("--" + option, action="store_const", const=option, dest="mode")
    a = p.parse_args()
    dest = a.root.expanduser() if a.root else default_root(a.agent)
    try:
        return run(dest, [a.only] if a.only else NAMES, a.mode or "plan")
    except (OSError, ValueError, TypeError, AttributeError, KeyError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
