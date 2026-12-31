"""Select a few reversible sound decisions. No network, no timeline edits."""
import argparse
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
# Explicit constraints override the generic scene's priority order.
ANTICIPATION = set("R1 R5 R7 R10 R13 R30 R38 R43 R44 R45 R47 R58".split())
TONAL = set("R3 R6 R7 R11 R12 R23 R27 R33 R41 R44 R58".split())
# Only reviewed actions on independent effects, field recordings or dialogue.
# New rules must opt in before being suggested against a locked score.
LOCK_SAFE = frozenset((
    "P2 P3 P4 R1 R2 R8 R13 R14 R15 R16 R17 R18 R19 R20 R21 R22 R24 R26 "
    "R28 R30 R35 R38 R39 R41 R42 R43 R45 R46 R49 R50 R51 R52 R53 R57"
).split())
# Later cards are optional when restoring the original V03 library.
EXTRA_LOCK_SAFE = frozenset("R59 R60 R61 R62 R63 R64 R65 R66 R67 R69 R70".split())
FIELDS = ("title", "when", "do", "relation", "feeling", "principle", "avoid", "check", "range")


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))


def catalog():
    rows = read("techniques/rules.json")
    theory = read("theory/principles.json")
    scenes = read("scenarios/routes.json")
    prefs = read("taste/confirmed.json")
    data = read("references/catalog.json")
    src, aliases, used = data["sources"], set(), set()
    if data["version"] != 3 or not isinstance(prefs, list) or not rows:
        raise ValueError("Invalid catalog or preference list")
    for vid, item in src.items():
        if item["kind"] == "article":
            alias, sections = item["alias"], item["sections"]
            if (not re.fullmatch(r"A[0-9]+", alias) or alias in aliases or not item["author"].strip()
                    or not re.fullmatch(r"https://developers\.openai\.com/blog/[a-z0-9-]+", item["url"])
                    or not isinstance(sections, dict) or not sections
                    or not all(re.fullmatch(r"[a-z0-9-]+", k) and v.strip() for k, v in sections.items())):
                raise ValueError(f"Invalid article {vid}")
            aliases.add(alias)
            continue
        dy = item["kind"] == "screen"
        prefix = "https://www.douyin.com/video/" if dy else "https://www.youtube.com/watch?v="
        match = r"[0-9]{19}" if dy else r"[A-Za-z0-9_-]{11}"
        duration, alias = item["seconds"], item["alias"]
        if (item["kind"] not in {"screen", "transcript"} or not re.fullmatch(match, vid)
                or item["url"] != prefix + vid or alias in aliases or not item["author"].strip()
                or not re.fullmatch(r"D[0-9]+" if dy else r"[BMSF][0-9]+", alias)
                or type(duration) not in (int, float) or not math.isfinite(duration) or duration <= 0):
            raise ValueError(f"Invalid source {vid}")
        aliases.add(alias)
    if not set(data["legacy"].values()) <= aliases:
        raise ValueError("Bad legacy aliases")

    def check_anchors(row):
        if not row["anchors"]:
            raise ValueError("Expected references")
        for vid, times in row["anchors"].items():
            if vid not in src or not isinstance(times, list) or not times:
                raise ValueError(f"Bad evidence for {row['key']} at {vid}")
            if src[vid]["kind"] == "article":
                valid = all(isinstance(k, str) and k in src[vid]["sections"] for k in times)
            else:
                valid = all(type(n) is int and 0 <= n < src[vid]["seconds"] for n in times)
            if not valid or times != sorted(set(times)):
                raise ValueError(f"Bad evidence for {row['key']} at {vid}")
            used.add(vid)

    rules = {}
    for row in rows:
        key = row["key"]
        if key in rules or not re.fullmatch(r"[RP][1-9]\d*", key):
            raise ValueError("Bad or duplicate rule ID")
        if not all(isinstance(row.get(f), str) and row[f].strip() for f in FIELDS):
            raise ValueError(f"Missing fields for {key}")
        if not theory.get(row["principle"]):
            raise ValueError(f"Missing principle for {key}")
        if key.startswith("R") and int(key[1:]) >= 13 and not row.get("basis", "").strip():
            raise ValueError(f"Missing observed basis for {key}")
        check_anchors(row)
        rules[key] = row
    for item in data["corroboration"]:
        if item["key"] not in rules or not item["note"].strip():
            raise ValueError("Bad supporting evidence")
        check_anchors(item)
    if used != set(src):
        raise ValueError("Unreferenced sources")
    routed = set()
    for scene, keys in scenes.items():
        if not keys or not set(keys) <= rules.keys() or len(keys) != len(set(keys)):
            raise ValueError(f"Bad route for {scene}")
        routed.update(keys)
    if routed != set(rules) or not (ANTICIPATION | TONAL | LOCK_SAFE) <= rules.keys():
        raise ValueError("Check routes and constraints")
    return rules, theory, scenes, prefs, data


def select(rules, scenes, ids, scene, feeling, voice=False, surprise=False, no_tonal=False, lock_music=False):
    if scene and scene not in scenes:
        raise ValueError("Unknown scene. See --list")
    if ids and not set(ids) <= rules.keys():
        raise ValueError("Unknown ID. See --list")
    keys = list(dict.fromkeys(ids or scenes.get(scene, list(rules))))
    safe = LOCK_SAFE | EXTRA_LOCK_SAFE
    if lock_music and not ids and not safe.intersection(keys):
        return []
    if voice and not ids and scene not in {"配音对齐", "人声修复", "配音录制", "配乐初选", "图卡压字"}:
        keys = list(dict.fromkeys(["R24", *[k for k in keys if k in {"R12", "P1", "R40", "R25"}], *keys]))
    blocked = (ANTICIPATION if surprise else set()) | (TONAL if no_tonal else set())
    if surprise or no_tonal:
        blocked.update({"R62", "R68"})
    if lock_music:
        blocked.update(rules.keys() - safe)
    if ids and blocked.intersection(ids):
        raise ValueError("Explicit IDs contradict constraints: " + ", ".join(sorted(blocked.intersection(ids))))
    return [k for k in keys if k not in blocked and (not feeling or feeling in rules[k]["feeling"])]


def adapt(card, voice, lock_music, no_tonal):
    # Specialize only the proposed transfer. Source observations stay intact.
    if voice and card["key"] == "R12":
        card["do"] = "保留原话与停顿，让可动的伴奏在关键词前退开，末字后再恢复。"
    if card["key"] == "R35" and (lock_music or no_tonal):
        card["do"] = "两段配乐起止不动，保持原处理，只在已有空档试一条独立且无明确音高的当前环境声。"
        card["avoid"] = "没有空档、没有独立环境层，或剧情需要断开时，跳过桥接，保留原混。"
        card["check"] = "只开关环境层，比较衔接是否自然，确认没有提前暴露下一场。"
    if not lock_music:
        return
    if card["key"] == "R24":
        card["do"] = "只压低可编辑的环境或音效铺底，句后恢复。没有独立层就标出遮挡处，保留原混。"
        card["check"] = "保持配乐和原话完全相同，只旁通这条环境或音效的音量线，复述专名。"
    elif card["key"] == "R2":
        card["do"] = "保持原配乐连续，在下一声之前只收掉可编辑的前景效果，试一次局部留白。"
        card["avoid"] = "效果没有独立轨或收掉后听不清动作时，沿用原混。"
        card["check"] = "下一声与配乐都不动，只比较有无前景效果时的注意力。"


def citations(key, row, data):
    refs = []
    for item in [row, *[v for v in data["corroboration"] if v["key"] == key]]:
        for vid, times in item["anchors"].items():
            s = data["sources"][vid]
            if s["kind"] == "article":
                for section in times:
                    refs.append(dict(alias=s["alias"], author=s["author"], kind="article",
                                     section=s["sections"][section], link=s["url"] + "#" + section,
                                     note=item.get("note", "")))
                continue
            link = s["url"] if s["kind"] == "screen" else s["url"] + f"&t={times[0]}s"
            refs.append(dict(alias=s["alias"], author=s["author"], kind=s["kind"],
                             seconds=times, link=link, note=item.get("note", "")))
    return refs


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("scene", "feeling"):
        p.add_argument("--" + name)
    p.add_argument("--ids", nargs="+")
    p.add_argument("--limit", type=int, help="Maximum cards. --brief defaults to three")
    for flag in ("list", "check", "sources", "brief", "json", "voice", "surprise", "no-tonal"):
        p.add_argument("--" + flag, action="store_true")
    p.add_argument("--lock-music", action="store_true",
                   help="Preserve the existing score, including its edits, timing and levels")
    a = p.parse_args()
    rules, theory, scenes, prefs, data = catalog()
    if a.check:
        links = [*rules.values(), *data["corroboration"]]
        uniq = {(v, t) for r in links for v, ts in r["anchors"].items() for t in ts if type(t) is int}
        stats = dict(rules=len(rules), principles=len(theory), scenes=len(scenes),
                     sources=len(data["sources"]), distinct_source_seconds=len(uniq),
                     anchors=sum(len(t) for r in links for t in r["anchors"].values()))
        print(json.dumps(stats) if a.json else " ".join(f"{k} {v}" for k, v in stats.items()))
        return
    if a.list:
        if a.json:
            print(json.dumps(dict(scenes=scenes, titles={k: r["title"] for k, r in rules.items()}),
                             ensure_ascii=False))
        else:
            print("场景", "、".join(scenes))
            for k, r in rules.items():
                print(k, r["title"], r["feeling"])
        return
    if not (a.scene or a.ids or a.feeling) or (a.limit is not None and a.limit < 1):
        p.error("Specify --scene, --ids, --feeling, --list or --check. Limits must be positive")
    keys = select(rules, scenes, a.ids, a.scene, a.feeling, a.voice, a.surprise, a.no_tonal, a.lock_music)
    if not keys:
        if a.lock_music:
            p.error("No matching rule under --lock-music. Keep the score unchanged. See --list")
        p.error("No matching rule. See --list")
    n = a.limit or (3 if a.brief else len(keys))
    matched, keys = len(keys), keys[:n]
    prefs = [r for r in prefs if isinstance(r, dict) and r.get("status") == "confirmed"
             and r.get("scope") and r.get("scope") in ("all", a.scene)
             and all(isinstance(r.get(k), str) and r[k].strip()
                     for k in ("decision", "exception", "confirmation", "date"))]
    preferences = [{k: r[k] for k in ("scope", "decision", "exception")} for r in prefs]
    principles = {} if a.brief else {rules[k]["principle"]: theory[rules[k]["principle"]] for k in keys}
    cards = []
    for k in keys:
        r = rules[k]
        fields = ("key", "title", "when", "do", "avoid", "check") if a.brief else ("key", *FIELDS, "basis")
        card = {f: r[f] for f in fields if f in r}
        adapt(card, a.voice, a.lock_music, a.no_tonal)
        if a.sources:
            card["sources"] = citations(k, r, data)
        cards.append(card)
    guards = []
    if a.voice:
        guards.append("原话锁定，重音避开词尾")
    if a.surprise:
        guards.append("揭示前不预告")
    if a.no_tonal:
        guards.append("避开调性与音高提示")
    if a.lock_music:
        guards.append("配乐锁定，剪点、音量与处理保持原样。只动独立可编辑层，无法分开时标出冲突")
    if a.json:
        print(json.dumps(dict(matched=matched, constraints=guards, preferences=preferences,
                              principles=principles, cards=cards), ensure_ascii=False, separators=(",", ":")))
        return
    if not a.brief:
        print("材料来自字幕、画面或文章。应用条件与检验为归纳，需结合项目试听。")
    if guards:
        print(" · ".join(guards))
    for pref in preferences:
        print("已确认偏好", pref["scope"], pref["decision"], "例外", pref["exception"])
    for code, rule in principles.items():
        print(code, rule)
    for card in cards:
        k = card["key"]
        if a.brief:
            print(k, card["title"], "｜", card["when"], "→", card["do"], card["avoid"], "复听", card["check"])
        else:
            print(f"\n{k} {card['title']} · {card['principle']} · {card['range']}")
            for label, field in zip(("材料", "场景", "做法", "关系", "感受", "边界", "检验"),
                                    ("basis", "when", "do", "relation", "feeling", "avoid", "check")):
                if field in card:
                    print(label, card[field])
        for s in card.get("sources", []):
            if s["kind"] == "article":
                print(s["alias"], "文章", s["section"], s["link"], s["note"])
                continue
            print(s["alias"], "画面" if s["kind"] == "screen" else "字幕",
                  s["link"], "定位秒", ",".join(map(str, s["seconds"])), s["note"])


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
        sys.exit(f"Invalid selection or catalog: {exc}")
