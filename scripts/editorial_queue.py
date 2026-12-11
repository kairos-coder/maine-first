#!/usr/bin/env python3
"""Maine First editorial queue: draft queue -> editorials/queue-YYYY-MM-DD.md.

Scaffolding only. Each entry carries the headline, source link, and empty
sections for Matthew's hand. No opinion, summary, or framing is generated:
'What happened' is filled from the source by a human, 'Your line' is his.
Everything stays awaiting_tap; nothing auto-posts.

Usage: python3 scripts/editorial_queue.py [--top 6] [--queue drafts/queue-YYYY-MM-DD.json]
"""
import argparse, json, sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

ENTRY = """## {n}. {headline}

- **Source:** {source} — {url}
- **Towns/topics:** {tags}
- **Share card:** {card}
- **Status:** awaiting_tap

### What happened (from the source, verified by hand)
<!-- Facts only, checked against the linked story. Numbers, names, dates. -->

### Why Maine cares
<!-- Matthew's framing. Leave blank rather than manufacture one. -->

### The question for Maine
What do you make of it, Maine?

### Your line
<!-- One or two sentences in Matthew's voice. This is the editorial. -->

### Before posting
- [ ] Read the source story, not just the headline
- [ ] Numbers/names above match the source
- [ ] Card attached, source link in post
- [ ] Matthew's tap

---
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=6)
    ap.add_argument("--queue")
    a = ap.parse_args()
    queues = sorted((ROOT / "drafts").glob("queue-*.json"))
    qpath = Path(a.queue) if a.queue else (queues[-1] if queues else None)
    if not qpath or not qpath.exists():
        sys.exit("no draft queue found; run scripts/daily_scrape.py first")
    data = json.loads(qpath.read_text(encoding="utf-8"))
    day = data.get("date") or date.today().isoformat()
    cards = {}
    cindex = ROOT / "cards" / "index.json"
    if cindex.exists():
        for c in json.loads(cindex.read_text(encoding="utf-8")).get("cards", []):
            cards[c["headline"]] = c["file"]
    out = ROOT / "editorials"
    out.mkdir(exist_ok=True)
    parts = [f"# Maine First editorial queue — {day}\n",
             "Scaffolding from the RSS draft queue. No opinion is generated here;",
             "each editorial is finished by hand and posts only on Matthew's tap.\n"]
    for i, draft in enumerate(data["drafts"][: a.top], 1):
        tags = ", ".join([*(draft.get("towns") or []), *(draft.get("topics") or [])]) or "Maine"
        parts.append(ENTRY.format(
            n=i, headline=draft["headline"], source=draft.get("source", ""),
            url=draft.get("url", ""), tags=tags,
            card=cards.get(draft["headline"], "(run scripts/make_cards.py)")))
    (out / f"queue-{day}.md").write_text("\n".join(parts), encoding="utf-8")
    print(f"editorials/queue-{day}.md: {min(a.top, len(data['drafts']))} editorial scaffolds awaiting tap")


if __name__ == "__main__":
    main()
