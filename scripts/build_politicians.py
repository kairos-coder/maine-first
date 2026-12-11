#!/usr/bin/env python3
"""Maine First politician page generator — batches.
Reads roster JSON (members.json/roster.json/assets/members/*.json) if present,
else derives entries from assets/members/{house,senate}/*.jpg filenames.
Each page: photo, party (red=R good, blue=D bad), district, town,
district map image/link tied in, official profile link.
Usage: build_politicians.py [--batch N --size 35] [--all] [--chamber senate]
"""
import argparse, html, json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "politicians"; OUT.mkdir(exist_ok=True)

def slug(s): return re.sub(r"[^a-z0-9]+","-",s.lower()).strip("-")
def load_roster():
    for p in [ROOT/"members.json",ROOT/"roster.json",ROOT/"assets/members/members.json",ROOT/"assets/members/roster.json",ROOT/"data/members.json"]:
        if p.exists():
            d=json.loads(p.read_text()); return d if isinstance(d,list) else d.get("members",[])
    rows=[]
    for chamber in ("senate","house"):
        for f in sorted((ROOT/"assets/members"/chamber).glob("*.jpg")):
            name=f.stem.replace("-"," ").title()
            if len(name)>60: continue  # scrape artifact filenames
            rows.append({"name":name,"chamber":chamber,"photo":f"assets/members/{chamber}/{f.name}"})
    return rows

def party_color(p):
    p=(p or "").lower()
    return "#cb1414" if p.startswith("r") else "#2456a6" if p.startswith("d") else "#747474"

def page(m):
    name=html.escape(m.get("name","Unknown")); chamber=html.escape(str(m.get("chamber","")).title())
    party=html.escape(m.get("party","")); district=html.escape(str(m.get("district","")))
    town=html.escape(m.get("town",m.get("residence","")))
    photo=m.get("photo",""); photo="../"+photo if photo and not photo.startswith(("http","/","../")) else photo
    mapimg=m.get("district_map") or m.get("map_image") or m.get("map") or ""
    if mapimg and not mapimg.startswith(("http","/","../")): mapimg="../"+mapimg
    maplink=m.get("map_url") or m.get("district_map_url") or "https://legislature.maine.gov/"
    profile=m.get("profile_url") or m.get("url") or "https://legislature.maine.gov/"
    color=party_color(party)
    map_block=(f'<img class="district-map" src="{html.escape(mapimg)}" alt="District {district} map">'
               if mapimg else f'<p class="map-pending">District map pending scrape — <a href="{html.escape(maplink)}">official district map at legislature.maine.gov →</a></p>')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{name} — Maine First Legislative War Room</title><link rel="stylesheet" href="../style.css"><link rel="stylesheet" href="../warroom.css"><link rel="stylesheet" href="../nav.css?v=nav4"></head><body>
<div data-mf-nav data-root="../" data-active="politicians"></div><nav class="doors sub-doors"><a href="../index.html">Maine First</a><a href="../warroom.html">Legislative War Room</a><a href="index.html">All Politicians</a></nav>
<header class="war-head" style="border-top:8px solid {color}"><p class="ed-kicker">{chamber} · District {district} · {party}</p><h1>{name.upper()}</h1><p>{town}</p></header>
<main class="war"><section class="chambers">
<article class="chamber"><h2>Profile</h2>{f'<img src="{html.escape(photo)}" alt="{name}" style="max-width:100%">' if photo else ''}
<p>{chamber} District {district} · {party} · {town}</p><p><a href="{html.escape(profile)}">Official profile at legislature.maine.gov →</a></p></article>
<article class="chamber"><h2>District Map</h2>{map_block}<p><a href="{html.escape(maplink)}">District {district} map — official source →</a></p></article>
</section><section><h2>Record</h2><p>Bills, votes and committee assignments wire in from primary sources. Red = Republican · Blue = Democrat.</p></section></main><script src="../nav.js?v=nav4" defer></script></body></html>"""

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--batch",type=int,default=1); ap.add_argument("--size",type=int,default=35)
    ap.add_argument("--all",action="store_true"); ap.add_argument("--chamber",default="")
    a=ap.parse_args(); rows=load_roster()
    if a.chamber: rows=[r for r in rows if r.get("chamber")==a.chamber]
    rows.sort(key=lambda r:(r.get("chamber",""),r.get("name","")))
    sel=rows if a.all else rows[(a.batch-1)*a.size:a.batch*a.size]
    for m in sel: (OUT/f"{slug(m['name'])}.html").write_text(page(m))
    links="\n".join(f'<li><a href="{slug(m["name"])}.html">{html.escape(m["name"])}</a> — {html.escape(str(m.get("chamber","")).title())} {html.escape(str(m.get("district","")))} {html.escape(m.get("party",""))}</li>' for m in rows)
    (OUT/"index.html").write_text(f'<!doctype html><html><head><meta charset="utf-8"><title>Politicians — Maine First</title><link rel="stylesheet" href="../style.css"><link rel="stylesheet" href="../warroom.css"><link rel="stylesheet" href="../nav.css?v=nav4"></head><body><div data-mf-nav data-root="../" data-active="politicians"></div><nav class="doors sub-doors"><a href="../warroom.html">Legislative War Room</a></nav><main class="war"><h1>Politicians ({len(rows)})</h1><ul>{links}</ul></main><script src="../nav.js?v=nav4" defer></script></body></html>')
    print(f"roster={len(rows)} generated={len(sel)} batch={a.batch}")
if __name__=="__main__": main()
