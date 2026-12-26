"""Select time-coded teaching evidence offline. Does not generate or install skills."""
import argparse, html, json, math, re
from pathlib import Path

def seconds(stamp):
    if not re.fullmatch(r"(?:\d+:)?[0-5]?\d:[0-5]\d(?:[,.]\d{1,3})?", stamp):
        raise ValueError(f"Invalid subtitle time: {stamp!r}")
    n = 0
    for s in stamp.replace(",", ".").split(":"):
        n = n * 60 + float(s)
    return n

def load(path):
    raw = path.read_text(encoding="utf-8-sig").replace("\r", "")
    if path.suffix.lower() in {".vtt", ".srt"}:
        rows = []
        for part in re.split(r"\n[ \t]*\n", raw):
            lines = part.strip().splitlines()
            if not lines or lines[0].startswith(("NOTE", "STYLE", "REGION")):
                continue
            marks = [j for j, line in enumerate(lines) if "-->" in line]
            if not marks:
                continue
            if len(marks) != 1:
                raise ValueError("Expected a blank line between subtitle cues")
            j = marks[0]
            begin, end = lines[j].strip().split("-->", 1)
            start = seconds(begin.strip())
            if not end.strip() or seconds(end.strip().split()[0]) <= start:
                raise ValueError("Cue end must follow cue start")
            rows.append((start, html.unescape(re.sub("<[^>]+>", "", " ".join(lines[j+1:])))))
        return path.stem, [], rows
    if path.suffix.lower() not in {".json", ".json3"}:
        raise ValueError("Use UTF-8 JSON, JSON3, SRT or VTT")
    d = json.loads(raw)
    if isinstance(d, list):
        d = {"rows": d}
    if not isinstance(d, dict):
        raise ValueError("Expected an object or list of captions")
    if "events" in d:
        if any(type(e.get("tStartMs")) not in (int, float) for e in d["events"] if e.get("segs")):
            raise ValueError("Bad JSON3 time")
        rows = [(e["tStartMs"]/1000, "".join(s.get("utf8","") for s in e["segs"]))
                for e in d["events"] if e.get("segs")]
    else:
        if any(type(e.get("start")) not in (int, float) for e in d["rows"]):
            raise ValueError("Expected a number of seconds")
        rows = [(float(e["start"]), e["text"]) for e in d["rows"]]
    return str(d.get("id",path.stem)), d.get("chapters",[]), rows

def clean(rows):
    out, prev, last = [], "", -1.0
    for t, raw in rows:
        if not math.isfinite(t) or t < 0 or t < last:
            raise ValueError("Unordered or invalid timestamp")
        last = t
        if not isinstance(raw, str):
            raise ValueError("Caption must be text")
        if re.search("[♪♫]",raw):
            continue
        s = " ".join(re.sub(r"(?i)\[(music|applause|laughter|silence|noise|音乐)\]|>>", " ", raw).split())
        if not s or (s == prev and out and t-out[-1][0] <= 12):
            continue
        # VTT rolling captions repeat the previous line.
        full = s
        for k in range(min(len(prev),len(s)), 7, -1):
            if out and t-out[-1][0] <= 12 and prev[-k:] == s[:k]:
                s = s[k:].strip()
                break
        prev = full
        if s:
            out.append((t,s))
    if not out:
        raise ValueError("No usable captions")
    return out

def choose(rows, chapters, terms, budget, count):
    stamps = [seconds(m[1]) for c in chapters if (m:=re.match(r"^(\d+:\d+(?::\d+)?)",c))]
    def group(t):
        if stamps:
            return sum(t >= x for x in stamps)
        return int(t//75)
    cues = re.compile(r"\b(because|instead|if|avoid|control|before|after|want|helps?|makes?|why|without|rather|need|then|cut|add|bring|layer|create|build|change|start|end|use)\b|因为|所以|不要|为了|应该|避免|先|然后",re.I)
    promo = re.compile(r"subscribe|sponsor|discount|link (in|below)|free (pack|kit)|promo code|订阅|优惠码",re.I)
    priority = []
    for i,(t,s) in enumerate(rows):
        low = s.casefold()
        hits = sum(term in low for term in terms)
        if (terms and not hits) or promo.search(s):
            continue
        score = hits*2 + min(3,len(cues.findall(s))) + (len(s)>40)
        priority.append((score,i))
    chosen, groups = set(), {}
    def render(indices):
        return "\n".join(f"{int(rows[i][0])} {rows[i][1]}" for i in sorted(indices))
    while priority:
        pair = max(priority,key=lambda x:(x[0]/(1+groups.get(group(rows[x[1]][0]),0)), -x[1]))
        priority.remove(pair)
        score,i = pair
        if i in chosen:
            continue
        t,s = rows[i]
        # Adjacent context only for fragments. Don't bridge long demonstrations.
        context = {i}
        if i and not promo.search(rows[i-1][1]) and s[0].islower() and t-rows[i-1][0] <= 12:
            context.add(i-1)
        if i+1<len(rows) and not promo.search(rows[i+1][1]) and s[-1] not in ".!?。！？" and rows[i+1][0]-t <= 12:
            context.add(i+1)
        for w in (context,{i}):
            if count(render(chosen | w)) <= budget:
                chosen.update(w)
                groups[group(t)] = groups.get(group(t),0)+1
                break
        if count(render(chosen)) >= budget:
            break
    return render(chosen)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs", nargs="+", type=Path)
    p.add_argument("--terms",default="",help="comma-separated topic terms")
    p.add_argument("--budget",type=int,default=850,help="per source, excluding ID")
    p.add_argument("--encoding",default="o200k_base",choices=["o200k_base","cl100k_base","chars"])
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    if a.budget < 1:
        p.error("Budget must be positive")
    count=len
    if a.encoding!="chars":
        import tiktoken
        count=tiktoken.get_encoding(a.encoding).encode_ordinary
        encode=count
        count=lambda text:len(encode(text))
    terms={s.strip().casefold() for s in a.terms.split(",") if s.strip()}
    data={}
    for path in a.inputs:
        key, chapters, raw=load(path)
        if key in data or not re.fullmatch(r"[\w .-]{1,160}",key):
            p.error("Duplicate or invalid source ID: "+key)
        rows=clean(raw)
        picked=choose(rows,chapters,terms,a.budget,count)
        def size(lines):
            return count("\n".join(f"{int(t)} {s}" for t,s in lines))
        data[key]=dict(cues=len(raw),raw=size(raw),clean=size(rows),selected=count(picked),
                       evidence=picked,needs_review=not bool(picked))
    with a.out.open("x",encoding="utf-8") as f:
        json.dump(dict(unit=a.encoding,sources=data),f,ensure_ascii=False,indent=2)
    for key,d in data.items():
        print(key,a.encoding,d["raw"],d["clean"],d["selected"],"REVIEW" if d["needs_review"] else "OK")

if __name__=="__main__":
    main()
