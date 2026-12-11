#!/usr/bin/env python3
"""Maine First primary-source fetch: run BrowserBowser recipes, aggregate sources/latest.json.

Primary sources only: Legislature, Governor, PUC, DAFS budget, Bucksport minutes.
No bypass: a blocked source is recorded as blocked, never circumvented.
Bowser location: $BOWSER_DIR or ~/browserBowser/scraper.
"""
import json, os, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECIPES = sorted((ROOT / "sources" / "recipes").glob("*.json"))
BOWSER = Path(os.environ.get("BOWSER_DIR", Path.home() / "browserBowser" / "scraper"))

def main():
    if not BOWSER.exists():
        print(f"BrowserBowser not found at {BOWSER}; recipes only, no fetch", file=sys.stderr)
        return 2
    py = BOWSER / ".venv" / "bin" / "python"
    out = {"generated_at": datetime.now(timezone.utc).isoformat(), "sources": []}
    for recipe in RECIPES:
        tmp = ROOT / "sources" / f".{recipe.stem}.tmp.json"
        r = subprocess.run([str(py), str(BOWSER / "bowser_scrape.py"), "run", str(recipe),
                            "--out", str(tmp)], capture_output=True, text=True, timeout=300)
        entry = {"recipe": recipe.stem, "status": "error", "count": 0, "items": [], "errors": []}
        if tmp.exists():
            data = json.loads(tmp.read_text()); tmp.unlink()
            entry.update(count=data.get("count", 0), items=data.get("items", []),
                         errors=data.get("errors", []), urls=data.get("urls", []))
            entry["status"] = "ok" if entry["count"] else ("blocked" if entry["errors"] else "empty_or_blocked")
        else:
            entry["errors"] = [{"error": (r.stdout + r.stderr)[-500:]}]
        print(recipe.stem, entry["status"], entry["count"])
        out["sources"].append(entry)
    dest = ROOT / "sources" / "latest.json"
    dest.write_text(json.dumps(out, indent=2) + "\n")
    print("wrote", dest)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
