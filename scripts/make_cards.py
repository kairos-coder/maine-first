#!/usr/bin/env python3
"""Maine First share cards: top drafts -> 1200x630 PNGs + cards/index.json.

Palette = matched preview variant (PALETTE.md): black #101010 ground,
cream #f5eee5 ink, red #cb1414 accent, mono labels. Headline/source/town
only -- no opinion text is generated. Every card stays awaiting_tap;
posting is Matthew's act.

Usage: python3 scripts/make_cards.py [--top 6] [--queue drafts/queue-YYYY-MM-DD.json]
Requires Pillow (pip install pillow); fonts fall back DejaVu -> Liberation.
"""
import argparse, json, re, sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BLACK, CREAM, RED, MUTED = (16, 16, 16), (245, 238, 229), (203, 20, 20), (163, 163, 163)
W, H, MARGIN = 1200, 630, 64
FONT_DIRS = ["/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/truetype/liberation"]
BOLD = ["DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"]
MONO = ["DejaVuSansMono.ttf", "LiberationMono-Regular.ttf"]
MONO_B = ["DejaVuSansMono-Bold.ttf", "LiberationMono-Bold.ttf"]


def font(names, size):
    from PIL import ImageFont
    for d in FONT_DIRS:
        for n in names:
            p = Path(d) / n
            if p.exists():
                return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def wrap(draw, text, fnt, max_w):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if draw.textlength(trial, font=fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur); cur = word
    if cur:
        lines.append(cur)
    return lines


def slug(text, n=48):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:n].rstrip("-") or "card"


def draw_card(draft, day):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (W, H), BLACK)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 10], fill=RED)
    # Wordmark: MAINE cream, FIRST red (preview masthead pattern)
    wm = font(BOLD, 44)
    d.text((MARGIN, 44), "MAINE ", font=wm, fill=CREAM)
    x = MARGIN + d.textlength("MAINE ", font=wm)
    d.text((x, 44), "FIRST", font=wm, fill=RED)
    label = " · ".join([*(draft.get("towns") or []), *(draft.get("topics") or [])]).upper() or "MAINE"
    lf = font(MONO_B, 24)
    d.text((W - MARGIN - d.textlength(label, font=lf), 58), label, font=lf, fill=MUTED)
    d.line([MARGIN, 122, W - MARGIN, 122], fill=RED, width=4)
    # Headline, auto-fit
    headline = draft["headline"].strip()
    for size in range(64, 30, -4):
        hf = font(BOLD, size)
        lines = wrap(d, headline, hf, W - 2 * MARGIN)
        if len(lines) * (size * 1.18) <= 300:
            break
    y = 156
    for line in lines:
        d.text((MARGIN, y), line, font=hf, fill=CREAM)
        y += size * 1.18
    # Source + date, question, door
    sf = font(MONO, 26)
    src = f"{draft.get('source','').upper()}  ·  {day}"
    d.text((MARGIN, H - 128), src, font=sf, fill=MUTED)
    qf = font(BOLD, 32)
    d.text((MARGIN, H - 88), "What do you make of it, Maine?", font=qf, fill=CREAM)
    df = font(MONO, 22)
    door = "kairos-coder.github.io/maine-first"
    d.text((W - MARGIN - d.textlength(door, font=df), H - 80), door, font=df, fill=RED)
    return img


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
    out = ROOT / "cards" / day
    out.mkdir(parents=True, exist_ok=True)
    cards = []
    for i, draft in enumerate(data["drafts"][: a.top], 1):
        name = f"{i:02d}-{slug(draft['headline'])}.png"
        draw_card(draft, day).save(out / name, optimize=True)
        cards.append({
            "file": f"cards/{day}/{name}", "headline": draft["headline"],
            "source": draft.get("source"), "url": draft.get("url"),
            "towns": draft.get("towns") or [], "topics": draft.get("topics") or [],
            "date": day, "status": "awaiting_tap",
        })
    index = {"date": day, "status": "awaiting_tap", "cards": cards,
             "editorial_queue": f"editorials/queue-{day}.md"}
    (ROOT / "cards" / "index.json").write_text(json.dumps(index, indent=2), encoding="utf-8")
    print(f"cards/{day}: {len(cards)} share cards awaiting tap")


if __name__ == "__main__":
    main()
