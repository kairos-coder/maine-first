#!/usr/bin/env python3
"""Render individual Maine House district maps (SVG) from the authoritative
Maine GIS / Secretary of State ArcGIS layer (2021 apportionment, 151 districts).
Each map: neighboring districts faint, the district filled, Maine inset locator.
Output: assets/maps/house-district-<n>.svg ; updates data/roster.json map_url.
"""
import json, math, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ("https://services1.arcgis.com/RbMX0mRVOFNTdLzd/ArcGIS/rest/services/"
       "MaineVotingDistricts2021House/FeatureServer/0/query?where=1%3D1"
       "&outFields=DISTRICT&returnGeometry=true&f=geojson&resultRecordCount=200")
UA = {"User-Agent": "MaineFirstResearch/1.0 (+https://kairos-coder.github.io/maine-first/)"}

def fetch():
    req = urllib.request.Request(SRC, headers=UA)
    return json.loads(urllib.request.urlopen(req, timeout=60).read())

def rings(geom):
    if geom["type"] == "Polygon":
        return geom["coordinates"]
    return [r for poly in geom["coordinates"] for r in poly]

def simplify(ring, tol=0.003):
    # radial-distance decimation, keeps shape honest at map scale
    out = [ring[0]]
    for p in ring[1:-1]:
        dx, dy = p[0] - out[-1][0], p[1] - out[-1][1]
        if dx * dx + dy * dy >= tol * tol:
            out.append(p)
    out.append(ring[-1])
    return out

def main():
    data = fetch()
    feats = {int(f["properties"]["DISTRICT"]): f for f in data["features"]}
    assert sorted(feats) == list(range(1, 152)), f"districts={sorted(feats)}"
    # pre-simplify all rings once
    simp = {d: [simplify(r) for r in rings(f["geometry"])] for d, f in feats.items()}
    coarse = {d: [simplify(r, 0.007) for r in rings(f["geometry"])] for d, f in feats.items()}
    inset_simp = {d: [simplify(r, 0.08) for r in rings(f["geometry"])] for d, f in feats.items()}
    bbox = {d: (min(p[0] for r in simp[d] for p in r), min(p[1] for r in simp[d] for p in r),
                max(p[0] for r in simp[d] for p in r), max(p[1] for r in simp[d] for p in r)) for d in feats}
    allpts = [p for rs in simp.values() for r in rs for p in r]
    state_bbox = (min(p[0] for p in allpts), min(p[1] for p in allpts),
                  max(p[0] for p in allpts), max(p[1] for p in allpts))
    roster = json.loads((ROOT / "data/roster.json").read_text())
    party = {m["district"]: m.get("party") for m in roster["house"] if m.get("district")}
    outdir = ROOT / "assets/maps"; outdir.mkdir(parents=True, exist_ok=True)

    def path(rs, proj):
        parts = []
        for r in rs:
            pts = [proj(x, y) for x, y in r]
            parts.append("M" + "L".join(f"{a:.1f},{b:.1f}" for a, b in pts) + "Z")
        return "".join(parts)

    for d in range(1, 152):
        pts = [p for r in simp[d] for p in r]
        minx, miny = min(p[0] for p in pts), min(p[1] for p in pts)
        maxx, maxy = max(p[0] for p in pts), max(p[1] for p in pts)
        pad = max(maxx - minx, maxy - miny) * 0.55 + 0.02
        minx, miny, maxx, maxy = minx - pad, miny - pad, maxx + pad, maxy + pad
        W, H = 640, 520
        kx = math.cos(math.radians((miny + maxy) / 2))
        scale = min(W / ((maxx - minx) * kx), H / (maxy - miny))
        ox = (W - (maxx - minx) * kx * scale) / 2
        oy = (H - (maxy - miny) * scale) / 2
        proj = lambda x, y: (ox + (x - minx) * kx * scale, H - oy - (y - miny) * scale)
        fill = "#cb1414" if party.get(d) == "R" else "#2456a6" if party.get(d) == "D" else "#747474"
        neigh = "".join(f'<path d="{path(coarse[o], proj)}" fill="#e9e2d2" stroke="#b9ae94" stroke-width="0.7"/>'
                        for o in range(1, 152) if o != d and bbox[o][0] < maxx and bbox[o][2] > minx and bbox[o][1] < maxy and bbox[o][3] > miny)
        # Maine inset (top-right): whole state faint, district filled
        sx0, sy0, sx1, sy1 = state_bbox
        iw, ih, ix, iy = 110, 130, W - 122, 12
        isk = min(iw / ((sx1 - sx0) * 0.72), ih / (sy1 - sy0))
        iproj = lambda x, y: (ix + (x - sx0) * 0.72 * isk, iy + ih - (y - sy0) * isk)
        inset = "".join(f'<path d="{path(inset_simp[o], iproj)}" fill="#ddd3ba" stroke="none"/>'
                        for o in range(1, 152) if o != d)
        inset += f'<path d="{path(inset_simp[d], iproj)}" fill="{fill}" stroke="#101010" stroke-width="0.8"/>'
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="Maine House District {d} map">
<rect width="{W}" height="{H}" fill="#fcfbf9"/>
{neigh}
<path d="{path(simp[d], proj)}" fill="{fill}" fill-opacity="0.88" stroke="#101010" stroke-width="1.6"/>
<rect x="{ix-6}" y="{iy-6}" width="{iw+12}" height="{ih+12}" fill="#fcfbf9" fill-opacity="0.85" stroke="#101010" stroke-width="1"/>
{inset}
<text x="16" y="{H-16}" font-family="Archivo, Arial, sans-serif" font-size="21" font-weight="900" fill="#101010">HOUSE DISTRICT {d}</text>
<text x="{W-16}" y="{H-16}" text-anchor="end" font-family="monospace" font-size="11" fill="#63615d">Maine GIS / SOS 2021 apportionment</text>
</svg>'''
        (outdir / f"house-district-{d}.svg").write_text(svg)

    for m in roster["house"]:
        if m.get("district"):
            m["map_url"] = f"assets/maps/house-district-{m['district']}.svg"
            m["map_source"] = SRC.split("/query")[0]
    roster["counts"]["house_maps"] = 151
    (ROOT / "data/roster.json").write_text(json.dumps(roster, indent=1))
    sizes = [p.stat().st_size for p in outdir.glob("house-district-*.svg")]
    print(f"house maps={len(sizes)} total_kb={sum(sizes)//1024} max_kb={max(sizes)//1024}")

if __name__ == "__main__":
    main()
