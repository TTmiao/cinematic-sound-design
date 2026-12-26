"""Check card evidence and separate local text counts from CLI usage."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

FIELDS = ("when", "do", "check")
EXTRA = ("relation", "feeling", "principle", "avoid", "basis")


def evidence_block(batch):
    blocks = []
    for key, source in batch["sources"].items():
        text = source["evidence"]
        if not re.fullmatch(r"[\w .-]{1,160}", key) or not isinstance(text, str):
            raise ValueError("Invalid source ID or evidence")
        if text.strip():
            if not all(re.fullmatch(r"\d+ \S.*", line) for line in text.splitlines()):
                raise ValueError("Expected time-coded evidence")
            blocks.append(f"[{key}]\n{text}")
    return "\n".join(blocks)


def fingerprint(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def manifest_digest(batch):
    # Exclude only the digest itself. Persist no absolute paths or raw extras.
    source = {k: v for k, v in batch.items() if k != "manifest_sha256"}
    return fingerprint(json.dumps(source, sort_keys=True, ensure_ascii=False, separators=(",", ":")))


def validate_batch(batch):
    text = evidence_block(batch)
    prepared = {"catalog", "policy", "block_units", "cap", "manifest_sha256", "selection_sha256"}
    if prepared.intersection(batch) and not prepared.issubset(batch):
        raise ValueError("Incomplete prepared batch")
    if "manifest_sha256" in batch and manifest_digest(batch) != batch["manifest_sha256"]:
        raise ValueError("Batch metadata changed after preparation")
    if "selection_sha256" in batch and fingerprint(text) != batch["selection_sha256"]:
        raise ValueError("Evidence changed after preparation")
    if "catalog" in batch:
        policy = batch["policy"]
        if not isinstance(policy, list) or len(policy) != 4 or policy[3] != batch["unit"]:
            raise ValueError("Invalid batch policy")
        budget, cap = policy[2], batch["cap"]
        if not all(type(v) is int and v > 0 for v in (budget, cap)):
            raise ValueError("Invalid cap or budget")

        def size(s):
            n = len(s) if batch["unit"] == "chars" else local_count(s, batch["unit"])
            if n is None:
                raise ValueError("Need tiktoken to verify a token budget")
            return n

        if not (type(batch["block_units"]) is int and size(text) == batch["block_units"] <= cap):
            raise ValueError("Incorrect total or exceeded evidence budget")
        selected = {k for k, v in batch["catalog"].items() if v["status"] == "selected"}
        if selected != set(batch["sources"]):
            raise ValueError("Catalog and selected sources disagree")
        for key, rec in batch["sources"].items():
            if (not rec["evidence"].strip() or type(rec["selected"]) is not int
                    or not 0 < size(rec["evidence"]) == rec["selected"] <= budget):
                raise ValueError("Incorrect size or exceeded source budget")
            if not all(rec.get(k) == v for k, v in batch["catalog"][key].items()):
                raise ValueError("Catalog and selected metadata disagree")
    return text


def local_count(text, unit):
    if unit == "chars":
        return None
    if unit not in {"o200k_base", "cl100k_base"}:
        raise ValueError("Unknown encoding")
    try:
        import tiktoken
    except ImportError:
        return None
    return len(tiktoken.get_encoding(unit).encode_ordinary(text))


def model_counts(usage):
    if not isinstance(usage, list) or not usage:
        raise ValueError("Expected usage for each completed turn")
    for u in usage:
        if not isinstance(u, dict) or any(type(u.get(k)) is not int or u[k] < 0 for k in ("input_tokens","output_tokens")):
            raise ValueError("Invalid CLI usage")
        for field, base in [("cached_input_tokens", "input_tokens"), ("reasoning_output_tokens", "output_tokens")]:
            if field in u and (type(u[field]) is not int or not 0 <= u[field] <= u[base]):
                raise ValueError("Usage subset exceeds total")
    totals = {}
    for key in ("input_tokens", "output_tokens", "cached_input_tokens",
                "reasoning_output_tokens", "cache_write_input_tokens"):
        if key in {"input_tokens", "output_tokens"} or all(key in u for u in usage):
            if not all(type(u.get(key)) is int and u[key] >= 0 for u in usage):
                raise ValueError("Invalid CLI usage")
            totals[key] = sum(u[key] for u in usage)
    totals["total"] = totals["input_tokens"] + totals["output_tokens"]
    if "cached_input_tokens" in totals:
        totals["uncached_input"] = totals["input_tokens"] - totals["cached_input_tokens"]
        if totals["uncached_input"] < 0:
            raise ValueError("Cache hits exceed input")
    return totals


def audit(batch, run):
    validate_batch(batch)
    sources = batch["sources"]
    version = run.get("schema_version", 1)
    if type(version) is not int or version not in (1, 2, 3):
        raise ValueError("Unsupported schema version")
    if "evidence_sha256" in run and fingerprint(evidence_block(batch)) != run["evidence_sha256"]:
        raise ValueError("Selected evidence changed")
    if not isinstance(run.get("messages"), list) or not run["messages"]:
        raise ValueError("No model answer")
    if version >= 2 and len(run["messages"]) != 1:
        raise ValueError("Expected one answer")
    cards = json.loads(run["messages"][-1])
    if not isinstance(cards, list) or (not cards and version == 1):
        raise ValueError("Expected a list of cards")
    required = FIELDS + EXTRA if version == 2 else FIELDS
    stamps = {k: {int(x) for x in re.findall(r"(?m)^(\d+) ", s["evidence"])}
              for k, s in sources.items()}
    by_id = dict.fromkeys(sources, 0)
    references = 0
    for i, card in enumerate(cards, 1):
        if version == 3:
            if not isinstance(card, dict) or set(card) != {"when", "do", "refs"}:
                raise ValueError(f"Bad suggestion {i}")
            if not all(isinstance(card[f], str) and card[f].strip() for f in ("when", "do")):
                raise ValueError(f"Empty suggestion {i}")
            if not isinstance(card["refs"], dict) or not card["refs"]:
                raise ValueError(f"Missing evidence on suggestion {i}")
            for key, at in card["refs"].items():
                if key not in stamps or not isinstance(at, list) or not at or not all(
                        type(t) is int and t in stamps[key] for t in at) or len(at) != len(set(at)):
                    raise ValueError(f"Bad time or source on suggestion {i}")
                by_id[key] += 1
                references += len(at)
            continue
        if not isinstance(card, dict) or card.get("id") not in sources:
            raise ValueError(f"Unknown source on card {i}")
        key, at = card["id"], card.get("at")
        if not isinstance(at, list) or not at or not all(type(x) is int and x in stamps[key] for x in at):
            raise ValueError(f"Missing source line on card {i}")
        if version == 2 and set(card) != {"id", "at", *required}:
            raise ValueError(f"Unexpected fields on card {i}")
        if not all(isinstance(card.get(k), str) and card[k].strip() for k in required):
            raise ValueError(f"Empty decision field on card {i}")
        by_id[key] += 1
        references += len(set(at))
    totals = {key: sum(s[key] for s in sources.values()) for key in ("raw", "clean", "selected", "cues")}
    result = dict(unit=batch["unit"], text=totals, cards=by_id, references=references,
                  missing=[k for k, v in by_id.items() if not v])
    result["items"] = len(cards)
    result["format"] = "grouped" if version == 3 else "cards"
    if "catalog" in batch:
        from collections import Counter
        result["coverage"] = dict(Counter(x["status"] for x in batch["catalog"].values()))
        result["evidence_block_units"] = batch["block_units"]
    if run.get("batch_sha256") and run["batch_sha256"] != manifest_digest(batch):
        raise ValueError("Run used a different batch")
    if "usage" in run:
        result["model"] = model_counts(run["usage"])
    n = run.get("prompt_local")
    if n is not None and (type(n) is not int or n < 0):
        raise ValueError("Bad prompt count")
    if run.get("prompt"):
        if not all(not s["evidence"] or s["evidence"] in run["prompt"] for s in sources.values()):
            raise ValueError("Prompt differs from selected evidence")
        n = local_count(run["prompt"], batch["unit"])
    if n is not None and batch["unit"] != "chars":
        result["prompt_local"] = n
        if "model" in result and len(run["usage"]) == 1:
            result["input_minus_prompt"] = result["model"]["input_tokens"] - n
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("batch", type=Path)
    p.add_argument("run", type=Path)
    p.add_argument("--compact", action="store_true", help="Omit per-source counts")
    p.add_argument("--gaps", action="store_true", help="Show only unrepresented selected evidence")
    p.add_argument("--source", help="Show verified candidates for just one source")
    a = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        batch, run = (json.loads(f.read_text(encoding="utf-8-sig")) for f in (a.batch, a.run))
        result = audit(batch, run)
        if a.compact:
            result["represented"] = len(result.pop("cards")) - len(result["missing"])
        if a.gaps:
            result = {k: batch["sources"][k]["evidence"] for k in result["missing"]}
        elif a.source:
            if a.source not in batch["sources"]:
                p.error("Not a selected source")
            result = [v for v in json.loads(run["messages"][-1])
                      if v.get("id") == a.source or a.source in v.get("refs", {})]
        print(json.dumps(result, ensure_ascii=False, indent=None if a.compact else 2))
    except (OSError, KeyError, TypeError, ValueError, AttributeError, IndexError) as e:
        p.error(str(e))
