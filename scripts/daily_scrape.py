#!/usr/bin/env python3
"""Maine First daily scrape: news feeds + trend/search signals -> draft queue.

Publish law: NOTHING posts automatically. Output is a draft queue for the
Maine First Facebook page; Matthew taps, then it posts. Opportunistic
politics: drafts surface what Maine is already talking about, framed as
headline + source + question. No manufactured cadence of opinion.

Stages:
 1. fetch_feeds.py  -> feed.json (existing RSS scorer, 7 Maine outlets)
 2. signals         -> keyword/town counts from today's headlines, plus
                       trendsmcp live trends IF TRENDSMCP_API_KEY is set;
                       otherwise seeded published-analysis signals, labeled.
 3. draft queue     -> drafts/queue-YYYY-MM-DD.json + .md, deduped against
                       every previous queue, status=awaiting_tap.
"""
import json, os, re, subprocess, sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DRAFTS = ROOT / "drafts"

TOWNS = ["Bucksport", "Bangor", "Ellsworth", "Brewer", "Belfast", "Bar Harbor",
         "Castine", "Blue Hill", "Orono", "Augusta", "Portland", "Lewiston",
         "Auburn", "Waterville", "Rockland", "Camden", "Hancock", "Penobscot"]
TOPICS = ["tax", "budget", "CMP", "electric", "energy", "immigration", "asylum",
          "ranked-choice", "MaineCare", "fraud", "crime", "school board",
          "lawsuit", "governor", "Legislature", "lobster", "housing", "rent",
          "homeless", "fentanyl", "wind", "solar", "ferry", "bridge", "mill"]

# Seeded signals: published analyses, NOT live trend data. Labeled as such
# in every output until a trendsmcp key replaces them with live pulls.
SEED_SIGNALS = [
    {"term": "doomscrolling", "note": "Maine #2 nationally (EarthLink study, Dec 2026)",
     "kind": "published_analysis"},
    {"term": "Bangor pronunciation", "note": "Maine's most-mispronounced word",
     "kind": "published_analysis"},
    {"term": "christmas market / festive", "note": "Maine top-ten festive holiday searches",
     "kind": "published_analysis"},
    {"term": "winterization", "note": "seasonal hypothesis, unverified live",
     "kind": "seasonal_hypothesis"},
]


def load(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def trends_live():
    """Live trends via trendsmcp if a key exists; else None (seed mode)."""
    key = os.environ.get("TRENDSMCP_API_KEY", "").strip()
    if not key:
        return None
    try:
        import urllib.request
        req = urllib.request.Request(
            "https://api.trendsmcp.ai/api",
            data=json.dumps({"tool": "get_top_trends",
                             "arguments": {"type": "Google Trends", "limit": 10}}).encode(),
            headers={"Authorization": f"Bearer {key}",
                     "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read())
    except Exception as e:  # never sink the daily run on trends
        print(f"trends live pull failed, seed mode: {e}", file=sys.stderr)
        return None


def main():
    today = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d")
    # Stage 1: news
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "fetch_feeds.py")],
                       capture_output=True, text=True)
    print(r.stdout, end=""); print(r.stderr, end="", file=sys.stderr)
    feed = load(ROOT / "feed.json", {"items": [], "splash": None})
    items = ([feed["splash"]] if feed.get("splash") else []) + feed.get("items", [])

    # Stage 2: signals from today's headlines
    town_hits, topic_hits = Counter(), Counter()
    for it in items:
        t = it["title"]
        for town in TOWNS:
            if re.search(r"(?<!\w)" + re.escape(town) + r"(?!\w)", t, re.I):
                town_hits[town] += 1
        for topic in TOPICS:
            if re.search(r"(?<!\w)" + re.escape(topic) + r"(?!\w)", t, re.I):
                topic_hits[topic] += 1
    live = trends_live()
    signals = {
        "date": today,
        "headlines_scanned": len(items),
        "town_hits": town_hits.most_common(),
        "topic_hits": topic_hits.most_common(),
        "trends_mode": "live" if live else "seed",
        "trends_live": live,
        "seed_signals": [] if live else SEED_SIGNALS,
    }

    # Stage 3: draft queue, deduped against all previous queues
    DRAFTS.mkdir(exist_ok=True)
    seen = set()
    for q in DRAFTS.glob("queue-*.json"):
        for d in load(q, {}).get("drafts", []):
            seen.add(d["url"])
    drafts = []
    per_source = {}
    for it in items:
        # Rebalance 2026-12-11: Maine Public cherry-picked and upweighted
        # (cap 5 of 12); The Maine Wire capped hardest (2), others 2.
        cap = 5 if it["source"] == "Maine Public" else 2
        if per_source.get(it["source"], 0) >= cap:
            continue
        if it["url"] in seen:
            continue
        towns = [t for t in TOWNS if re.search(re.escape(t), it["title"], re.I)]
        topics = [t for t in TOPICS if re.search(re.escape(t), it["title"], re.I)]
        per_source[it["source"]] = per_source.get(it["source"], 0) + 1
        drafts.append({
            "status": "awaiting_tap",
            "page": "Maine First (Facebook)",
            "headline": it["title"], "url": it["url"], "source": it["source"],
            "published": it.get("published"),
            "towns": towns, "topics": topics,
            "draft_post": f"{it['title']}\n\n{it['source']} reports. "
                          f"What do you make of it, Maine?\n{it['url']}",
            "framing_note": "Headline + source + question. Add Matthew's line "
                            "before posting if he wants one; never auto-post.",
        })
        if len(drafts) >= 12:
            break

    queue = {"date": today, "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "signals": signals, "drafts": drafts,
             "publish_law": "awaiting_tap: nothing posts without Matthew's tap"}
    (DRAFTS / f"queue-{today}.json").write_text(
        json.dumps(queue, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md = [f"# Maine First draft queue — {today}", "",
          f"Headlines scanned: {len(items)} · trends mode: {signals['trends_mode']} · "
          f"drafts: {len(drafts)} (all awaiting tap)", "",
          "## Signals", f"- Towns: {signals['town_hits'] or 'none in headlines'}",
          f"- Topics: {signals['topic_hits'] or 'none in headlines'}"]
    for s in signals["seed_signals"]:
        md.append(f"- Seed ({s['kind']}): {s['term']} — {s['note']}")
    md += ["", "## Drafts (tap to post, edit freely)"]
    for i, d in enumerate(drafts, 1):
        md += [f"### {i}. {d['headline']}", f"_{d['source']} · {d['url']}_", "",
               "```", d["draft_post"], "```", ""]
    (DRAFTS / f"queue-{today}.md").write_text("\n".join(md), encoding="utf-8")
    print(f"queue-{today}: {len(drafts)} drafts awaiting tap, "
          f"{len(items)} headlines, trends={signals['trends_mode']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
