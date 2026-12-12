#!/usr/bin/env python3
"""Maine First: scrape public Maine Legislature rosters (133rd).
House list + Senate district listing + Senate profiles + SOS district maps.
Public official info only: name, party, district, town/county, photo, map.
Polite: single thread, delay between requests, identifying UA.
Outputs data/roster.json and assets/members/{house,senate}/*.jpg
"""
import html, json, os, re, sys, time, urllib.request, urllib.parse
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DELAY = float(os.environ.get("SCRAPE_DELAY", "0.35"))
UA = "MaineFirstResearch/1.0 (+https://kairos-coder.github.io/maine-first/)"
HOUSE_LIST = "https://legislature.maine.gov/house/MemberProfiles/List?sort=seat"
SENATE_DISTRICTS = "https://legislature.maine.gov/senate/district-listing/9526"
SOS_APPORT = "https://www.maine.gov/sos/cec/elec/apport/index.html"

def fetch(url, binary=False):
    time.sleep(DELAY)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    return data if binary else data.decode("utf-8", "replace")

def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()

def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")

def save_photo(url, chamber, name):
    if not url or "NoPhotoHolder" in url:
        return None
    ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower() or ".jpg"
    if ext not in (".jpg", ".jpeg", ".png", ".gif", ".webp"):
        ext = ".jpg"
    rel = f"assets/members/{chamber}/{slug(name)}{ext}"
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path):
        try:
            data = fetch(url, binary=True)
            if len(data) > 500:
                open(path, "wb").write(data)
            else:
                return None
        except Exception as e:
            print(f"photo fail {name}: {e}", file=sys.stderr)
            return None
    return rel

def scrape_house():
    page = fetch(HOUSE_LIST)
    members = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S | re.I):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S | re.I)
        if len(cells) < 5:
            continue
        img = re.search(r'<img[^>]+src="([^"]+)"', cells[0], re.I)
        link = re.search(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', cells[1], re.S | re.I)
        if not link:
            continue
        name = clean(link.group(2))
        role = clean(cells[1])[len(name):].strip()
        party = clean(cells[2])
        district = clean(cells[3])
        town = clean(cells[4])
        photo_url = urllib.parse.urljoin(HOUSE_LIST, html.unescape(img.group(1))) if img else None
        members.append({
            "chamber": "house", "name": name, "role": role or None,
            "party": party or None,
            "district": int(district) if district.isdigit() else None,
            "town": town or None,
            "profile_url": urllib.parse.urljoin(HOUSE_LIST, html.unescape(link.group(1))),
            "photo_url": photo_url,
            "photo": save_photo(photo_url, "house", name),
            "page": f"politicians/house-{slug(name)}.html",
        })
    return members

def scrape_senate():
    page = fetch(SENATE_DISTRICTS)
    members = []
    starts = [(int(m.group(1)), m.start()) for m in re.finditer(r'District\s+(\d+)\b', page)]
    rows = []
    for i, (district, pos) in enumerate(starts):
        seg = page[pos: starts[i+1][1] if i+1 < len(starts) else pos+2000]
        links = re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', seg, re.S | re.I)
        if len(links) < 2:
            continue
        map_url, prof_url, raw_name = links[0][0], links[1][0], links[1][1]
        tail = clean(seg[:600])
        pm = re.search(r'\(([A-Z]\s*-\s*[^)]+|Cumberland)\)', tail)
        rows.append((district, map_url, prof_url, raw_name, pm.group(1) if pm else ""))
    for district, map_url, prof_url, raw_name, paren in rows:
        name = clean(raw_name)
        name = re.sub(r"^Senator\s+", "", name)
        m = re.match(r"\s*([A-Z])\s*-\s*(.+)", clean(paren))
        party = m.group(1) if m else None
        county = m.group(2).strip() if m else clean(paren) or None
        profile_url = urllib.parse.urljoin(SENATE_DISTRICTS, html.unescape(prof_url))
        entry = {
            "chamber": "senate", "name": name, "party": party,
            "district": int(district), "town": None, "county": county,
            "profile_url": profile_url,
            "map_url": urllib.parse.urljoin(SENATE_DISTRICTS, html.unescape(map_url)),
            "photo_url": None, "photo": None, "district_towns": None,
            "page": None if name.lower() == "vacant" else f"politicians/senate-{slug(name)}.html",
        }
        if name.lower() != "vacant":
            try:
                prof = fetch(profile_url)
                imgs = re.findall(r'<img[^>]+src="([^"]+)"', prof, re.I)
                cands = [i for i in imgs if "visual_edit" in i or "senator" in i.lower()]
                if cands:
                    entry["photo_url"] = urllib.parse.urljoin(profile_url, html.unescape(cands[0]))
                    entry["photo"] = save_photo(entry["photo_url"], "senate", name)
                towns = re.search(r"Senate District\s+\d+\s*</?\w*>?\s*:\s*(.*?)(?:</p>|<br|Mailing)", prof, re.S | re.I)
                if towns:
                    entry["district_towns"] = clean(towns.group(1)) or None
            except Exception as e:
                print(f"senate profile fail {name}: {e}", file=sys.stderr)
        members.append(entry)
    return members

HOUSE_MAPS = "https://www.maine.gov/sos/cec/elec/apport/redistricting22/housemaps2021.html"
def scrape_maps():
    try:
        page = fetch(SOS_APPORT)
    except Exception as e:
        return {"source": SOS_APPORT, "house_maps_index": HOUSE_MAPS,
                "error": f"SOS index fetch failed: {e}", "senate": [], "house": [], "statewide": []}
    maps = {"source": SOS_APPORT, "senate": [], "house": [], "statewide": []}
    for href, text in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', page, re.S | re.I):
        label = clean(text)
        url = urllib.parse.urljoin(SOS_APPORT, html.unescape(href))
        low = (label + " " + url).lower()
        if "map" not in low:
            continue
        item = {"label": label, "url": url}
        if "statewide" in low:
            maps["statewide"].append(item)
        elif "senate" in low:
            maps["senate"].append(item)
        elif "house" in low:
            maps["house"].append(item)
    return maps

def main():
    house = scrape_house()
    senate = scrape_senate()
    maps = scrape_maps()
    # attach house map links by district number when URL carries it
    for m in house:
        m["map_url"] = None
        m["maps_index_url"] = HOUSE_MAPS if m["district"] else None
        if m["district"]:
            for cand in maps["house"]:
                if re.search(rf"(?<!\d)0*{m['district']}(?!\d)", cand["url"]):
                    m["map_url"] = cand["url"]; break
    roster = {
        "legislature": "133rd",
        "scraped_at": datetime.now(timezone.utc).isoformat(),
        "sources": [HOUSE_LIST, SENATE_DISTRICTS, SOS_APPORT],
        "counts": {
            "house": len(house), "senate": len(senate),
            "house_photos": sum(1 for m in house if m["photo"]),
            "senate_photos": sum(1 for m in senate if m["photo"]),
            "senate_maps": sum(1 for m in senate if m.get("map_url")),
            "house_maps": sum(1 for m in house if m.get("map_url")),
        },
        "house": sorted(house, key=lambda m: (m["district"] is None, m["district"] or 0)),
        "senate": sorted(senate, key=lambda m: m["district"]),
        "maps": maps,
    }
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    out = os.path.join(ROOT, "data", "roster.json")
    json.dump(roster, open(out, "w"), indent=1, ensure_ascii=False)
    print(json.dumps(roster["counts"]))
    print("maps index:", {k: len(v) for k, v in maps.items() if isinstance(v, list)})

if __name__ == "__main__":
    main()
