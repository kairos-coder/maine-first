#!/usr/bin/env python3
"""Maine First OG / Twitter cards for every page.

Why: X/Facebook show no link preview without og:* tags. This script
1. generates 1200x630 share images in assets/og/ (section cards + per
   politician / bill / town / editorial cards), skipping existing ones
   unless --force;
2. injects a marker-wrapped OG/Twitter/canonical/description block into
   every .html page, derived from the page title + data/registry.json.

Idempotent: rerun after any page build (build_warroom, build_registry,
enrich_profiles...) so new pages get cards and nothing duplicates.
Palette only carries party meaning: red rim = Republican, blue = Democrat.
"""
import html as htmlmod
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://kairos-coder.github.io/maine-first/"
OGDIR = ROOT / "assets" / "og"
W, H = 1200, 630
BLACK, CREAM, PAPER, RED, BLUE, GOLD, GRAY = (
    (10, 10, 10), (245, 238, 229), (252, 251, 249),
    (203, 20, 20), (36, 86, 166), (176, 141, 42), (99, 97, 93))
PARTY = {"R": ("Republican", RED), "D": ("Democrat", BLUE),
         "I": ("Independent", GRAY), "T": ("Tribal Representative", GOLD)}
FORCE = "--force" in sys.argv

# ---------- fonts / drawing helpers ----------
def font(bold=True, size=40, mono=False):
    from PIL import ImageFont
    names = (["DejaVuSansMono-Bold.ttf", "LiberationMono-Bold.ttf"] if mono
             else ["DejaVuSansCondensed-Bold.ttf", "LiberationSans-Bold.ttf",
                   "DejaVuSans-Bold.ttf"] if bold
             else ["DejaVuSansCondensed.ttf", "LiberationSans-Regular.ttf",
                   "DejaVuSans.ttf"])
    for d in ("/usr/share/fonts/truetype/dejavu",
              "/usr/share/fonts/truetype/liberation"):
        for n in names:
            p = Path(d) / n
            if p.exists():
                return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()

def wrap(draw, text, fnt, max_w, max_lines=4):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if draw.textlength(trial, font=fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur); cur = w
            if len(lines) == max_lines:
                break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    if lines and len(" ".join(lines)) < len(text):
        lines[-1] = lines[-1].rstrip(".,") + "…"
    return lines

def fit(draw, text, max_w, start, mono=False, min_size=28):
    size = start
    while size > min_size and draw.textlength(text, font=font(True, size, mono)) > max_w:
        size -= 4
    return font(True, size, mono)

def cover(path, dark=0.45):
    """Photo cropped to 1200x630 with a black scrim for text."""
    from PIL import Image, ImageEnhance
    im = Image.open(path).convert("RGB")
    scale = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * scale), round(im.height * scale)))
    x, y = (im.width - W) // 2, (im.height - H) // 2
    im = im.crop((x, y, x + W, y + H))
    if dark:
        im = ImageEnhance.Brightness(im).enhance(1 - dark)
    return im

def wordmark(draw, x=64, y=48, size=40, color=CREAM):
    draw.text((x, y), "MAINE ", font=font(True, size), fill=color)
    w = draw.textlength("MAINE ", font=font(True, size))
    draw.text((x + w, y), "FIRST", font=font(True, size), fill=RED)
    draw.rectangle([x, y + size + 14, x + 120, y + size + 20], fill=RED)

def save(im, name):
    OGDIR.mkdir(parents=True, exist_ok=True)
    out = OGDIR / name
    if out.exists() and not FORCE:
        return out
    im.save(out, "JPEG", quality=68, optimize=True)
    return out

def section_card(name, bg, kicker, headline, sub):
    if (OGDIR / name).exists() and not FORCE:
        return
    from PIL import ImageDraw
    im = cover(ROOT / bg, dark=0.5)
    d = ImageDraw.Draw(im)
    wordmark(d)
    d.text((64, 300), kicker, font=font(True, 30, mono=True), fill=CREAM)
    f = fit(d, headline, W - 128, 110)
    d.text((62, 345), headline, font=f, fill=CREAM)
    d.text((64, 345 + f.size + 24), sub, font=font(False, 34), fill=CREAM)
    save(im, name)

def flat_card(name, kicker, headline, sub, accent=RED, headline_size=92):
    if (OGDIR / name).exists() and not FORCE:
        return
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (W, H), BLACK)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 18, H], fill=accent)
    wordmark(d, x=72)
    d.text((72, 210), kicker, font=font(True, 30, mono=True), fill=accent)
    while headline_size > 30 and any(
            d.textlength(w, font=font(True, headline_size)) > W - 160
            for w in headline.upper().split()):
        headline_size -= 6
    lines = wrap(d, headline.upper(), font(True, headline_size), W - 160, 3)
    y = 258
    for ln in lines:
        d.text((70, y), ln, font=font(True, headline_size), fill=CREAM)
        y += headline_size + 8
    if sub:
        for ln in wrap(d, sub, font(False, 34), W - 160, 2):
            d.text((72, y + 14), ln, font=font(False, 34), fill=CREAM)
            y += 44
    save(im, name)

def politician_card(ent):
    name = f"pol-{ent['id'].split(':', 1)[1]}.jpg"
    if (OGDIR / name).exists() and not FORCE:
        return name
    from PIL import Image, ImageDraw
    party_name, accent = PARTY.get(ent.get("party", ""), ("", GRAY))
    chamber = ent.get("chamber", "")
    role = "Senator" if chamber == "senate" else "Representative"
    if ent.get("party") == "T":
        role = "Tribal Representative"
    dist = ent.get("district")
    im = Image.new("RGB", (W, H), BLACK)
    d = ImageDraw.Draw(im)
    photo = ROOT / ent["photo"] if ent.get("photo") else None
    if photo and photo.exists():
        ph = cover(photo, dark=0)  # center crop; then take left panel
        ph = Image.open(photo).convert("RGB")
        scale = H / ph.height
        ph = ph.resize((round(ph.width * scale), H))
        if ph.width > 480:
            x = (ph.width - 480) // 2
            ph = ph.crop((x, 0, x + 480, H))
        im.paste(ph, (0, 0))
        d.rectangle([ph.width, 0, ph.width + 14, H], fill=accent)
        tx = ph.width + 56
    else:
        d.rectangle([0, 0, 480, H], fill=accent)
        initials = "".join(w[0] for w in ent["name"].split()[:2]).upper()
        d.text((240, H // 2), initials, font=font(True, 170), fill=CREAM,
               anchor="mm")
        tx = 536
    wordmark(d, x=tx, y=52, size=34)
    kicker = role.upper() + (f" · DISTRICT {dist}" if dist else "")
    d.text((tx, 220), kicker, font=font(True, 28, mono=True), fill=accent)
    lines = wrap(d, ent["name"].upper(), font(True, 84), W - tx - 48, 3)
    y = 266
    for ln in lines:
        d.text((tx - 2, y), ln, font=font(True, 84), fill=CREAM)
        y += 90
    sub = " · ".join(x for x in [party_name, ent.get("town", "")] if x)
    d.text((tx, y + 16), sub, font=font(False, 36), fill=CREAM)
    d.text((tx, H - 64), "LEGISLATIVE WAR ROOM",
           font=font(True, 24, mono=True), fill=GRAY)
    save(im, name)
    return name

# ---------- page metadata ----------
def esc(s):
    return htmlmod.escape(s, quote=True)

def clean_title(raw):
    t = htmlmod.unescape(re.sub(r"<[^>]+>", "", raw)).strip()
    return re.sub(r"\s+", " ", t)

def main():
    reg = {}
    regfile = ROOT / "data" / "registry.json"
    if regfile.exists():
        for e in json.loads(regfile.read_text())["entities"]:
            if e.get("url"):
                reg[e["url"].split("#")[0]] = e

    # section images
    section_card("default.jpg", "assets/bg/coast-flag.jpg",
                 "BUCKSPORT, MAINE · PICKED BY HAND AND BY RULE",
                 "MAINE FIRST", "Maine news. Every headline links to the source.")
    section_card("warroom.jpg", "assets/capitol-house.jpg",
                 "HOUSE · SENATE · AUGUSTA", "LEGISLATIVE WAR ROOM",
                 "Bills, committees and every member — primary sources only.")
    section_card("local.jpg", "assets/bg/pine-cathedral.jpg",
                 "TOWNS · COUNTIES · HOME RULE", "LOCAL",
                 "Town councils, county commissioners and county parties.")
    section_card("politicians.jpg", "assets/capitol-senate.jpg",
                 "133RD LEGISLATURE", "POLITICIANS",
                 "Every representative and senator, district by district.")
    section_card("editorials.jpg", "assets/bg/editorial-desk.jpg",
                 "OPINION · MAINE FIRST", "EDITORIALS",
                 "Our own editorials. Maine First, Augusta last.")
    flat_card("bills.jpg", "LEGISLATIVE WAR ROOM", "BILLS",
              "Recent bills worked on in committee, linked to the official text.")
    flat_card("towns.jpg", "LOCAL", "TOWNS",
              "Every Maine town, its district and who represents it.")

    editorial_desc = {
        "augusta-grew-the-budget":
            "Seventeen agencies, $925.9 million in cuts on paper. Augusta grew "
            "the budget; Augusta can shrink it.",
        "the-light-bill-is-a-tax-bill":
            "The typical CMP bill went from about $91 to $157. The light bill "
            "is a tax bill, and Augusta wrote it.",
        "towns-are-not-branch-offices":
            "Home rule, unfunded mandates and the 90% rule. Towns are not "
            "branch offices of Augusta.",
    }

    pages = sorted(p for p in ROOT.rglob("*.html")
                   if ".git" not in p.parts)
    done = 0
    for page in pages:
        rel = page.relative_to(ROOT).as_posix()
        src = page.read_text(errors="replace")
        m = re.search(r"<title>(.*?)</title>", src, re.S | re.I)
        if not m:
            continue
        title = clean_title(m.group(1))
        ent = reg.get(rel)
        og_type, image, desc = "website", "default.jpg", None

        if rel == "index.html":
            title = "Maine First"
            desc = ("Maine news, picked by hand and by rule. Editorials, the "
                    "live wire, the Legislative War Room and every town — "
                    "every headline links to the original source.")
        elif rel == "warroom.html":
            image = "warroom.jpg"
            desc = ("The Maine Legislature in one room: House and Senate "
                    "composition, all 19 committees, recent bills and every "
                    "member's profile. Primary sources only.")
        elif rel == "local.html":
            image = "local.jpg"
            desc = ("Town councils, committees, all 16 county commissions "
                    "and county parties — where Maine is actually governed.")
        elif rel.startswith("editorials/") and rel != "editorials/index.html":
            slug = Path(rel).stem
            og_type = "article"
            head = title.split(" — ")[0]
            image = f"ed-{slug}.jpg"
            flat_card(image, "OPINION · MAINE FIRST", head,
                      "Maine First, Augusta last.", headline_size=76)
            desc = editorial_desc.get(
                slug, f"{head}. An editorial from Maine First.")
        elif rel == "politicians/index.html":
            image = "politicians.jpg"
            desc = ("All 190 members of the 133rd Maine Legislature — "
                    "photo, party, district, committees and sponsored bills.")
        elif ent and ent["kind"] == "politician":
            image = politician_card(ent)
            party_name, _ = PARTY.get(ent.get("party", ""), ("", GRAY))
            chamber = "Senate" if ent.get("chamber") == "senate" else "House"
            dist = ent.get("district")
            where = f"{chamber} District {dist}" if dist else chamber
            if ent["name"] == "Vacant":
                desc = (f"{where} is vacant. District map, towns and the "
                        "seat's record in the Legislative War Room.")
                title = f"{where} (Vacant) — Maine First"
                image = politician_card(ent)
                url = BASE + rel
                # fall through with desc/title set; skip generic desc below
                desc = desc
            desc = desc if ent["name"] == "Vacant" else (f"{ent['name']} — {party_name}, {where}"
                    + (f", {ent['town']}" if ent.get("town") else "")
                    + ". Committees, sponsored bills, district map and towns.")
            if ent["name"] != "Vacant":
                title = f"{ent['name']} — Maine First"
        elif rel == "bills/index.html":
            image = "bills.jpg"
            desc = ("Recent Maine bills worked on in committee — LD number, "
                    "title, status, sponsor and the official text.")
        elif ent and ent["kind"] == "bill":
            image = f"bill-{Path(rel).stem}.jpg"
            flat_card(image, f"{ent['name']} · MAINE LEGISLATURE",
                      ent.get("title", ent["name"]),
                      f"Status: {ent.get('status', '')} · "
                      f"Sponsor: {ent.get('sponsor', '')}",
                      headline_size=54)
            desc = (f"{ent['name']}: {ent.get('title', '')} "
                    f"Status {ent.get('status', '')}, sponsor "
                    f"{ent.get('sponsor', '')}. Official text linked.")
            title = f"{ent['name']} — Maine First"
        elif rel == "towns/index.html":
            image = "towns.jpg"
            desc = ("Every Maine town linked to its legislative district, "
                    "its representative and senator, and local resources.")
        elif ent and ent["kind"] == "town":
            image = f"town-{Path(rel).stem}.jpg"
            flat_card(image, "TOWN · MAINE", ent["name"],
                      "Its district, its representative, its senator. "
                      "What is Augusta doing to your town?",
                      headline_size=110)
            desc = (f"{ent['name']}, Maine — legislative district, "
                    "representative and senator, town and county resources. "
                    "Maine First, Augusta last.")
            title = f"{ent['name']} — Maine First"
        elif rel in ("preview.html", "headers.html"):
            desc = "Maine First design preview."
        if desc is None:
            desc = ("Maine news, picked by hand and by rule. "
                    "Maine First, Augusta last.")
        desc = desc[:300]

        url = BASE + ("" if rel == "index.html" else rel)
        img_url = BASE + "assets/og/" + image
        block = (
            "<!-- mf-og -->\n"
            f'<meta name="description" content="{esc(desc)}">\n'
            f'<link rel="canonical" href="{url}">\n'
            f'<meta property="og:type" content="{og_type}">\n'
            '<meta property="og:site_name" content="Maine First">\n'
            '<meta property="og:locale" content="en_US">\n'
            f'<meta property="og:title" content="{esc(title)}">\n'
            f'<meta property="og:description" content="{esc(desc)}">\n'
            f'<meta property="og:url" content="{url}">\n'
            f'<meta property="og:image" content="{img_url}">\n'
            '<meta property="og:image:width" content="1200">\n'
            '<meta property="og:image:height" content="630">\n'
            f'<meta property="og:image:alt" content="{esc(title)}">\n'
            '<meta name="twitter:card" content="summary_large_image">\n'
            f'<meta name="twitter:title" content="{esc(title)}">\n'
            f'<meta name="twitter:description" content="{esc(desc)}">\n'
            f'<meta name="twitter:image" content="{img_url}">\n'
            "<!-- /mf-og -->"
        )
        # drop any previous block + stray description, then insert after title
        src = re.sub(r"<!-- mf-og -->.*?<!-- /mf-og -->", "", src, flags=re.S)
        src = re.sub(r'\s*<meta name="description"[^>]*>', "", src, count=1)
        src = re.sub(r"(<title>.*?</title>)", r"\1\n" + block.replace("\\", "\\\\"),
                     src, count=1, flags=re.S | re.I)
        page.write_text(src)
        done += 1
    imgs = list(OGDIR.glob("*.jpg"))
    print(f"pages tagged: {done}; og images: {len(imgs)} "
          f"({sum(p.stat().st_size for p in imgs) / 1e6:.1f} MB)")

if __name__ == "__main__":
    main()
