#!/usr/bin/env python3
"""Wire manifest/summary, Iapetus pattern. Event-collapse dedupe:
one row per event, other coverage in also_covered_by[].
Pending items (no usable URL) render greyed, never dead links."""
import json, re, hashlib, html
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
ROOT = Path(__file__).resolve().parent.parent
STOP = set("the a an and or of to in for on at by with from as is are was were be after over under maine".split())
SECTIONS = [("Budget & Taxes", r"budget|tax|spending|revenue"),
 ("Energy", r"cmp|electric|energy|solar|utility|power"),
 ("Legislature", r"legislat|governor|mills|pingree|augusta|bill|senate|house"),
 ("Towns", r"town|select board|council|school board|recall"),
 ("Courts & Crime", r"court|crime|police|arrest|fraud|lawsuit"),
 ("Health", r"mainecare|health|hospital"),
 ("Land & Sea", r"lobster|ferry|forest|land|housing")]
def toks(t):
    return {w for w in re.findall(r"[a-z0-9]+", t.lower()) if w not in STOP and len(w) > 2}
def section(t):
    for n, pat in SECTIONS:
        if re.search(pat, t, re.I):
            return n
    return "Maine"
def main():
    feed = json.loads((ROOT / "feed.json").read_text())
    raw = ([feed["splash"]] if feed.get("splash") else []) + feed.get("items", [])
    events = []
    for it in raw:
        if not it or not it.get("title"):
            continue
        tk = toks(it["title"]); placed = None
        for ev in events:
            inter = len(tk & ev["_toks"]); union = len(tk | ev["_toks"]) or 1
            if inter >= 3 and inter / union >= 0.20:
                placed = ev; break
        entry = {"source": it.get("source", ""), "title": it["title"],
                 "url": it.get("url"), "published": it.get("published")}
        if placed:
            if entry["url"] != placed["url"]:
                placed["also_covered_by"].append(entry)
        else:
            key = hashlib.sha1(" ".join(sorted(tk)).encode()).hexdigest()[:12]
            events.append({"dedupe_key": key, "title": it["title"],
                "source": it.get("source", ""), "section": section(it["title"]),
                "published": it.get("published"), "url": it.get("url"),
                "also_covered_by": [], "_toks": tk})
    pending = sum(1 for e in events if not e["url"])
    for e in events:
        e.pop("_toks")
    built = feed.get("updated") or datetime.now(timezone.utc).isoformat(timespec="seconds")
    status = (f"Wire updated {built} · {len(events)} events from {len(raw)} items"
              f" · {pending} pending link check · curated by hand and by rule")
    manifest = {"built": built, "status": status, "total_events": len(events),
        "total_items": len(raw), "pending": pending,
        "curation": "Curated by hand and by rule · sources listed in config.json",
        "events": events}
    eds = []
    for p in sorted((ROOT / "editorials").glob("*.html")):
        m = re.search(r"<title>(.*?)</title>", p.read_text(errors="ignore"), re.S)
        title = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() if m else p.stem
        eds.append({"title": title, "url": "editorials/" + p.name})
    summary = {"built": built, "status": status, "total_events": len(events),
        "sources": dict(Counter(e["source"] for e in events)),
        "sections": dict(Counter(e["section"] for e in events)),
        "editorials": eds, "manifest": "manifest.json"}
    w = ROOT / "wire"; w.mkdir(exist_ok=True)
    (w / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    (w / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
    rows = []
    for e in events:
        also = ""
        for a in e["also_covered_by"]:
            if a["url"]:
                also += f' · also: <a href="{html.escape(a["url"])}">{html.escape(a["source"])}</a>'
            else:
                also += f' · also: <span class="pending">{html.escape(a["source"])} (pending)</span>'
        if e["url"]:
            head = f'<a href="{html.escape(e["url"])}">{html.escape(e["title"])}</a>'
        else:
            head = f'<span class="pending">{html.escape(e["title"])}<span class="badge">pending link check</span></span>'
        rows.append(f'<li>{html.escape(e["source"])} · {html.escape(e["section"])} · '
                    f'{html.escape(e["published"] or "")} · {head}{also}</li>')
    page = ("<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\">"
      "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
      "<title>The Wire — Maine First</title><style>body{font-family:Georgia,serif;"
      "max-width:760px;margin:2rem auto;padding:0 1rem;background:#fcfbf9;color:#0d0c0c}"
      "a{color:#cb1414}.pending{color:#8a8a8a}.badge{font-size:.78em;border:1px solid #999;"
      "border-radius:3px;padding:0 .35em;margin-left:.4em}li{margin:.7em 0}</style></head>"
      f"<body><h1>The Wire</h1><p>{html.escape(status)}</p>"
      "<p><a href=\"manifest.json\">manifest.json</a> · <a href=\"summary.json\">summary.json</a>"
      " · <a href=\"../\">Maine First</a></p><ol>" + "\n".join(rows) + "</ol></body></html>\n")
    (w / "index.html").write_text(page)
    print(status)
if __name__ == "__main__":
    main()
