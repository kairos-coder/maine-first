#!/usr/bin/env python3
"""War room builder: Highcharts comp fix + committees detailed + politician pages.
133rd committee assignments not yet made (official Senate notice); detailed
member lists are 132nd House-side, labeled as such, linked to 133rd
politician pages where the member still serves."""
import html, json, re, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "MaineFirstResearch/1.0 (+https://kairos-coder.github.io/maine-first/)"}
def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
def norm(name):
    p = [x for x in re.sub(r"[^a-z ]", " ", name.lower()).split() if len(x) > 1]
    return (p[0], p[-1]) if len(p) >= 2 else tuple(p)
def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode("utf-8", "replace")
def clean(s): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()

roster = json.loads((ROOT / "data/roster.json").read_text())
members = roster["house"] + roster["senate"]
by_norm = {}
for m in members:
    m["page"] = f"politicians/{m['chamber']}-{slug(m['name'])}.html"
    by_norm.setdefault(norm(m["name"]), m)

# --- committees: 132nd joint (House side), check 133rd status ---
def parse_joint(leg):
    s = fetch(f"https://legislature.maine.gov/house/Committees/CommitteeMembersJoint?Legislature={leg}")
    comms, cur = [], None
    # token walk: h3 committee title, h6 member card
    for tok in re.finditer(r'<h3 class="h5 mb-0">(.*?)</h3>|<h6 class="card-title mb-1">(.*?)</h6>(.*?)(?=<h6 class="card-title|<h3 class="h5|\Z)', s, re.S):
        if tok.group(1) is not None:
            title = clean(tok.group(1))
            title = re.sub(r"\s*\d+ Members.*$", "", title).strip()
            if title and "Joint Committee" not in title:
                cur = {"name": title, "members": []}; comms.append(cur)
        elif cur is not None:
            name = clean(tok.group(2)); body = tok.group(3) or ""
            lines = [clean(x) for x in re.findall(r">([^<]+)<", body)]
            lines = [l for l in lines if l and l != "View Profile"]
            role = "Chair" if "Chair" in lines else "Ranking Member" if "Ranking Member" in lines else None
            party = next((l for l in lines if l in ("R", "D", "I", "U", "T")), None)
            town = next((l for l in lines if l not in ("R", "D", "I", "U", "T", "Chair", "Ranking Member")), None)
            prof = re.search(r'href="([^"]*MemberProfiles[^"]*)"', body)
            match = by_norm.get(norm(name))
            cur["members"].append({"name": name, "role": role, "party": party, "town": town,
                "official_profile": ("https://legislature.maine.gov" + prof.group(1)) if prof and prof.group(1).startswith("/") else (prof.group(1) if prof else None),
                "politician_page": match["page"] if match else None,
                "still_serving_133": bool(match)})
    return [c for c in comms if c["members"]]

c133 = parse_joint(133)
comms = c133 or parse_joint(132)
leg_label = "133rd" if c133 else "132nd"
(ROOT / "data/committees.json").write_text(json.dumps(
    {"legislature_shown": leg_label, "note_133": "133rd assignments not yet made per official Senate notice" if not c133 else "133rd assignments posted",
     "source": "https://legislature.maine.gov/house/Committees/CommitteeMembersJoint", "committees": comms}, indent=1))
linked = sum(1 for c in comms for m in c["members"] if m["politician_page"])
total_m = sum(len(c["members"]) for c in comms)
print(f"committees={len(comms)} members={total_m} linked={linked} leg={leg_label}")

# --- politician pages (all) ---
def party_color(p): return "#cb1414" if p == "R" else "#2456a6" if p == "D" else "#747474"
out = ROOT / "politicians"; out.mkdir(exist_ok=True)
comm_of = {}
for c in comms:
    for m in c["members"]:
        if m["politician_page"]: comm_of.setdefault(m["politician_page"], []).append((c["name"], m["role"]))
for m in members:
    name = html.escape(m["name"]); ch = m["chamber"].title(); party = m.get("party") or "—"
    dist = m.get("district") or "—"; town = html.escape(m.get("town") or m.get("county") or "")
    photo = ("../" + m["photo"]) if m.get("photo") else ""
    map_url = m.get("map_url") or m.get("maps_index_url") or "https://legislature.maine.gov/"
    local_map = f"../assets/maps/house-district-{dist}.svg" if m["chamber"] == "house" and isinstance(dist, int) else None
    map_block = (f'<a href="{local_map}"><img src="{local_map}" alt="House District {dist} map" style="max-width:100%"></a>'
                 if local_map else f'<a href="{html.escape(map_url)}"><img src="{html.escape(map_url)}" alt="Senate District {dist} map" style="max-width:100%"></a>'
                 if m.get("map_url") and m["chamber"] == "senate" else f'<p>District map: <a href="{html.escape(map_url)}">official source →</a></p>')
    my_comms = comm_of.get(m["page"], [])
    by_dist = {(x["chamber"], x.get("district")): x for x in members if isinstance(x.get("district"), int)}
    def dist_link(d, arrow):
        o = by_dist.get((m["chamber"], d))
        return f'<a href="{o["page"].split("/",1)[1]}">{arrow} District {d}: {html.escape(o["name"])}</a>' if o else ""
    dist_nav = " · ".join(x for x in [dist_link(dist-1, "←"), dist_link(dist+1, "→")] if x) if isinstance(dist, int) else ""
    towns = html.escape(m.get("district_towns") or "")
    district_info = (f'<p class="note">{towns}</p>' if towns else
                     f'<p class="note">Residence: {town}. District towns/map at the official source below.</p>' if town else "")
    comm_html = ("<ul>" + "".join(f'<li><a href="../warroom.html#committee-{slug(c)}">{html.escape(c)}</a>{(" — " + r) if r else ""} <span class="note">({leg_label})</span></li>' for c, r in my_comms) + "</ul>"
                 if my_comms else f'<p class="note">No {leg_label} joint committee seat on record. 133rd assignments pending.</p>')
    (ROOT / m["page"]).write_text(f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{name} — Maine First Legislative War Room</title><link rel="stylesheet" href="../style.css?v=ed1"><link rel="stylesheet" href="../warroom.css?v=war2"><link rel="stylesheet" href="../nav.css?v=nav2"></head><body>
<div data-mf-nav data-root="../" data-active="politicians"></div><nav class="doors sub-doors"><a href="../index.html">Maine First</a><a href="../warroom.html">Legislative War Room</a><a href="../warroom.html#committees">Committees</a><a href="#district">District {dist}</a><a href="index.html">All Politicians</a></nav>
<header class="war-head" style="border-top:8px solid {party_color(party)}"><p class="ed-kicker">{ch} · <a href="#district">District {dist}</a> · {party}</p><h1>{name.upper()}</h1><p>{town}</p></header>
<main class="war"><section class="chambers">
<article class="chamber"><h2>Profile</h2>{f'<img src="{html.escape(photo)}" alt="{name}" style="max-width:100%">' if photo else ''}
<p>{ch} <a href="#district">District {dist}</a> · {party} · {town}</p><p><a href="{html.escape(m.get('profile_url') or 'https://legislature.maine.gov/')}">Official profile at legislature.maine.gov →</a></p></article>
<article class="chamber" id="district"><h2>{ch} District {dist}</h2>{map_block}{district_info}<p><a href="{html.escape(map_url)}">District {dist} map — official source →</a></p>{f'<p class="note">{dist_nav}</p>' if dist_nav else ''}<p class="note"><a href="../warroom.html#committees">Committees in the Legislative War Room →</a> · <a href="index.html">All politicians →</a></p></article>
</section><section id="committees"><h2>Committees</h2>{comm_html}</section>
<section><h2>Record</h2><p>Bills and votes wire in from primary sources. Red = Republican · Blue = Democrat.</p></section></main>
<footer class="foot"><p>Maine First, Augusta last.</p></footer><script src="../nav.js?v=nav3" defer></script></body></html>""")
links = "\n".join(f'<li><span style="color:{party_color(m.get("party"))}">■</span> <a href="{m["page"].split("/",1)[1]}">{html.escape(m["name"])}</a> — {m["chamber"].title()} District {m.get("district") or "—"} {m.get("party") or ""} {html.escape(m.get("town") or m.get("county") or "")}</li>'
                  for m in sorted(members, key=lambda x: (x["chamber"], x.get("district") or 999)))
(out / "index.html").write_text(f'<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Politicians — Maine First</title><link rel="stylesheet" href="../style.css?v=ed1"><link rel="stylesheet" href="../warroom.css?v=war2"><link rel="stylesheet" href="../nav.css?v=nav2"></head><body><div data-mf-nav data-root="../" data-active="politicians"></div><nav class="doors sub-doors"><a href="../warroom.html">Legislative War Room</a></nav><main class="war"><h1>Politicians ({len(members)})</h1><p>133rd Legislature roster, primary source legislature.maine.gov. Red = Republican (R) · Blue = Democrat (D).</p><ul>{links}</ul></main><script src="../nav.js?v=nav3" defer></script></body></html>')
print(f"politician pages={len(members)}")

# --- comp charts: jsDelivr CDN (code.highcharts.com 403s), dark text on paper ---
if not (ROOT / "comp-charts.js").exists(): (ROOT / "comp-charts.js").write_text("""// Maine First chamber composition — Highcharts via jsDelivr (code.highcharts.com returns 403).
// Certified Nov 2026: Senate 11R/24D, House 61R/87D/3I. Red=good(R), Blue=bad(D).
(function(){
  var data={senate:[{name:'Republican',y:11,color:'#cb1414'},{name:'Democrat',y:24,color:'#2456a6'}],
            house:[{name:'Republican',y:61,color:'#cb1414'},{name:'Democrat',y:87,color:'#2456a6'},{name:'Independent',y:3,color:'#747474'}]};
  function draw(id,title,series,total){
    var el=document.getElementById(id); if(!el||!window.Highcharts) return;
    Highcharts.chart(id,{chart:{type:'bar',backgroundColor:'#fcfbf9',height:200,style:{fontFamily:'Archivo, sans-serif'}},
      title:{text:title,align:'left',style:{color:'#101010',fontWeight:'900',fontSize:'18px'}},
      xAxis:{categories:['Seats'],labels:{style:{color:'#101010'}}},
      yAxis:{min:0,max:total,title:{text:null},labels:{style:{color:'#63615d'}},gridLineColor:'#ddd6c8'},
      legend:{itemStyle:{color:'#101010'}},credits:{enabled:false},
      tooltip:{pointFormat:'<b>{point.y}</b> seats'},
      plotOptions:{series:{stacking:'normal',borderWidth:0,dataLabels:{enabled:true,color:'#ffffff',style:{textOutline:'none',fontWeight:'900'},format:'{point.y}'}}},
      series:series.map(function(s){return{name:s.name,data:[s.y],color:s.color}})});
  }
  draw('comp-senate','Senate — 35 seats',data.senate,35);
  draw('comp-house','House — 151 seats',data.house,151);
})();
""")

# --- warroom.html patches ---
w = (ROOT / "warroom.html").read_text()
w = w.replace('<script src="https://code.highcharts.com/highcharts.js"></script><script src="comp-charts.js?v=comp1"></script>',
              '<script src="https://cdn.jsdelivr.net/npm/highcharts@11/highcharts.js"></script><script src="comp-charts.js?v=comp2"></script>')
w = w.replace('warroom.css?v=war1', 'warroom.css?v=war2')
# composition section: give containers height/border, move above committees
comp = re.search(r'<section><h2>Chamber Composition</h2>.*?</section>', w, re.S)
if comp:
    block = comp.group(0)
    block = block.replace('<div id="comp-senate">', '<div id="comp-senate" class="comp-chart">')
    block = block.replace('<div id="comp-house">', '<div id="comp-house" class="comp-chart">')
    if '<section id="committees">' in w:
        w = w.replace(comp.group(0), "")
        w = w.replace('<section id="committees">', block + '\n<section id="committees">', 1)
# committees detailed
def member_li(m):
    label = html.escape(m["name"])
    if m["politician_page"]: label = f'<a href="{m["politician_page"]}">{label}</a>'
    elif m["official_profile"]: label = f'<a href="{html.escape(m["official_profile"])}">{label}</a>'
    bits = " · ".join(x for x in [m["role"], m["party"], m["town"]] if x)
    dot = party_color(m["party"])
    return f'<li><span style="color:{dot}">■</span> {label}' + (f' <span class="note">{html.escape(bits)}</span>' if bits else "") + "</li>"
detail = (f'<p class="note"><strong>133rd assignments not yet made</strong> (official Senate notice). '
          f'Member lists below are the {leg_label} House side (10 per committee; 3 Senate seats per committee unassigned for 133rd). '
          f'Names link to Maine First politician pages where the member still serves in the 133rd; others link to their official profile.</p>'
          + "".join(f'<details class="committee-detail" id="committee-{slug(c["name"])}"><summary>{html.escape(c["name"])} — {len(c["members"])} House members ({leg_label})</summary><ul>'
                    + "".join(member_li(m) for m in c["members"]) + "</ul></details>" for c in comms))
w2 = re.sub(r'(<section id="committees"><h2>Joint Standing Committees.*?</p>)(?:<ul class="committees">.*?</ul>|<p class="note">.*?(?=</section>))',
           lambda m: m.group(1) + detail, w, flags=re.S)
w = w2  # identical detail on rerun is fine
if "committee-open" not in w:
    w = w.replace("</body>", '<script id="committee-open">(function(){function o(){var e=location.hash&&document.querySelector(location.hash);if(e&&e.tagName==="DETAILS"){e.open=true;e.scrollIntoView();}}window.addEventListener("hashchange",o);o();})();</script></body>', 1)
(ROOT / "warroom.html").write_text(w)
css = (ROOT / "warroom.css").read_text()
if ".committee-detail:target" not in css:
    css += "\n.committee-detail:target{outline:3px solid #cb1414;outline-offset:2px;background:#fff8ec}\n"
if ".comp-chart" not in css:
    css += "\n.comp-chart{min-height:200px;border:2px solid #101010;background:#fcfbf9;margin:.6rem 0;padding:.4rem}\n.committee-detail{border-bottom:1px solid #ddd;padding:.45rem 0}.committee-detail summary{cursor:pointer;font-weight:700}.committee-detail ul{list-style:none;padding-left:.4rem}.committee-detail li{padding:.2rem 0}\n"
(ROOT / "warroom.css").write_text(css)
print("warroom patched")
