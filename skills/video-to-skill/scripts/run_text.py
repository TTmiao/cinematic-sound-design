"""Plan or execute a single low-context, read-only Codex extraction."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from audit import audit, fingerprint, local_count, model_counts, manifest_digest, validate_batch

TEMPLATE = Path(__file__).resolve().parents[1] / "references" / "extract.txt"
OPTIONS = [
    "-a", "never", "exec", "--ignore-user-config", "--ephemeral",
    "--skip-git-repo-check", "--sandbox", "read-only", "--no-read-memories",
    "--no-subagents", "--web-search", "disabled", "--effort", "low", "--json",
    "-c", "skills.include_instructions=false", "--disable", "apps",
    "--disable", "shell_tool", "--disable", "view_image", "--disable", "image_generation", "-"
]


def invoke(prompt, workdir):
    cli = (shutil.which("codex.cmd") or shutil.which("codex.exe")) if os.name == "nt" else shutil.which("codex")
    if not cli:
        raise ValueError("Codex CLI not found")
    env = os.environ.copy()
    for key in ("OPENAI_API_KEY", "CODEX_API_KEY"):
        env.pop(key, None)
    opts = dict(env=env, cwd=workdir, capture_output=True)
    auth = subprocess.run([cli, "login", "status"], timeout=30, **opts)
    if auth.returncode or (auth.stdout + auth.stderr).strip() != b"Logged in using ChatGPT":
        raise ValueError("ChatGPT login not verified. No extraction started")
    proc = subprocess.run([cli, *OPTIONS], input=prompt.encode("utf-8"), timeout=600, **opts)
    messages, usage, warnings = [], [], 0
    for line in proc.stdout.splitlines():
        event = json.loads(line)
        kind = event.get("type")
        if kind == "turn.completed":
            usage.append(event["usage"])
        elif kind == "item.completed":
            item = event["item"]
            if item["type"] == "agent_message":
                messages.append(item["text"])
            elif item["type"] == "error":
                warnings += 1
            elif item["type"] != "reasoning":
                raise ValueError("Unexpected CLI action during text-only extraction")
        elif kind in {"turn.failed", "error"}:
            raise ValueError("CLI reported failure. No retry")
    if proc.returncode or len(usage) != 1 or len(messages) != 1:
        raise ValueError("Expected one completed turn with one answer. No retry")
    return dict(usage=usage, messages=messages, warning_count=warnings)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("batch", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--workdir", type=Path, required=True)
    p.add_argument("--format", choices=("cards", "grouped"), default="cards",
                   help="grouped: concise candidates, not final decision cards")
    p.add_argument("--execute", action="store_true")
    a = p.parse_args()
    if a.out.exists() or a.out.is_symlink() or not a.out.parent.is_dir() or not a.workdir.is_dir():
        p.error("Provide an existing work directory and a new output path in an existing directory")
    if any(a.workdir.iterdir()):
        p.error("Use a separate empty work directory to keep project context out of this run")
    folder = a.workdir.resolve()
    if a.execute and any((parent / "AGENTS.md").is_file() or (parent / "AGENTS.override.md").is_file()
                         for parent in (folder, *folder.parents)):
        p.error("Use a separate clean working directory outside a project hierarchy")
    batch = json.loads(a.batch.read_text(encoding="utf-8-sig"))
    text = validate_batch(batch)
    grouped = a.format == "grouped"
    template = TEMPLATE.with_name("grouped.txt") if grouped else TEMPLATE
    header = template.read_text(encoding="utf-8-sig").strip()
    if not text or not header:
        p.error("No selected evidence or empty extraction template")
    prompt = header + "\n" + text
    data = dict(schema_version=3 if grouped else 2, prompt_sha256=fingerprint(prompt),
                batch_sha256=manifest_digest(batch), evidence_sha256=fingerprint(text),
                prompt_local=local_count(prompt, batch["unit"]))
    if not a.execute:
        from collections import Counter
        count = sum(bool(s["evidence"].strip()) for s in batch["sources"].values())
        catalog = batch.get("catalog", batch["sources"])
        coverage = Counter(s.get("status", "selected" if s.get("evidence") else "empty")
                           for s in catalog.values())
        print(json.dumps(dict(mode="dry-run", format=a.format, unit=batch["unit"], prompt_local=data["prompt_local"],
                              prompt_chars=len(prompt), total_sources=len(catalog), sources=count,
                              skipped=len(catalog) - count, coverage=coverage)))
        return
    data.update(invoke(prompt, a.workdir.resolve()))
    try:
        data["summary"] = audit(batch, data)
    except (KeyError, TypeError, ValueError, IndexError):
        print(json.dumps({"model": model_counts(data["usage"])}), file=sys.stderr)
        p.error("Invalid model cards or references. No result saved and no retry")
    with a.out.open("x", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    summary = {k: v for k, v in data["summary"].items() if k != "cards"}
    print(json.dumps(dict(mode="executed", warning_count=data["warning_count"], **summary)))


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, IndexError, TypeError) as exc:
        reason = str(exc) if type(exc) is ValueError else type(exc).__name__
        sys.exit(f"Stopped without retry: {reason}")
