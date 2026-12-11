#!/usr/bin/env python3
"""Maine First profile enrichment build run — all 190 politician pages.

Primary sources only (legislature.maine.gov):
- Breeze API getCommitteeMembers (both bodies) + getCommitteeBills (all bills,
  deduped by LD, sponsor-matched to the 133rd roster) for the 132nd, since
  133rd committee assignments/bills are not yet posted (verified empty).
- House "Towns in Each District" table: House district towns/counties and the
  overlapping Senate district(s) per town.
- Senate district_towns already in roster.json.

Writes data/profile-enrichment.json and rewrites the Committees/Record
sections of every politicians/*.html between <!--enrich--> markers
(idempotent). Cross-links: committee anchors + colleagues, sponsored LDs,
overlapping chamber members, neighbouring districts, same-residence members,
legislative war room / local / index doors.

Usage: enrich_profiles.py [--batch senate|house-a|house-b|all] [--no-fetch]
Batches: senate = 35 Senate pages; house-a = House districts 1-75 (+tribal);
house-b = House districts 76-151. Data fetch always runs unless --no-fetch
and data/profile-enrichment.json exists.
"""
import argparse, html, json, re, time, urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEG = 132
UA = {"User-Agent": "MaineFirst/1.0 (+https://kairos-coder.github.io/maine-first/)"}

def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
def clean(s): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()
def get_json(path):
    req = urllib.request.Request("https://legislature.maine.gov/backend/breeze/data/" + path, headers=UA)
    return json.load(urllib.request.urlopen(req, timeout=60))
def get_text(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode("utf-8", "replace")

NICK = {"jim":"james","bob":"robert","bill":"william","billy":"william","will":"william",
 "dick":"richard","rick":"richard","tom":"thomas","tommy":"thomas","mike":"michael",
 "joe":"joseph","joey":"joseph","ben":"benjamin","sam":"samuel","chris":"christopher",
 "matt":"matthew","dave":"david","steve":"stephen","larry":"lawrence","ron":"ronald",
 "don":"donald","ken":"kenneth","kenny":"kenneth","nick":"nicholas","pat":"patrick",
 "sue":"susan","cathy":"catherine","kathy":"kathleen","liz":"elizabeth","beth":"elizabeth",
 "peggy":"margaret","jack":"john","ted":"edward","ed":"edward","fred":"frederick",
 "greg":"gregory","jeff":"jeffrey","jon":"jonathan","josh":"joshua","zach":"zachary",
 "alex":"alexander","dan":"daniel","danny":"daniel","tim":"timothy","timmy":"timothy",
 "andy":"andrew","tony":"anthony","phil":"philip","doug":"douglas","russ":"russell",
 "walt":"walter","hank":"henry","chuck":"charles","charlie":"charles","jerry":"gerald",
 "terry":"terrence","barry":"barry","larry":"lawrence","ray":"raymond","roy":"roy",
 "gene":"eugene","frank":"francis","hank":"henry","joe":"joseph","al":"alan",
 "art":"arthur","burt":"burton","cal":"calvin","cam":"cameron","casey":"casey",
 "cindy":"cynthia","debbie":"deborah","deb":"deborah","denny":"dennis","doug":"douglas",
 "earl":"earl","ellen":"ellen","eric":"eric","gary":"gary","glen":"glenn","glenn":"glenn",
 "greg":"gregory","harry":"harold","jay":"james","jeff":"jeffrey","jerry":"gerald",
 "jess":"jesse","jill":"jillian","joan":"joan","joel":"joel","johnny":"john",
 "judy":"judith","karen":"karen","kate":"katherine","kathie":"katherine","kathy":"katherine",
 "keith":"keith","kelly":"kelly","ken":"kenneth","kevin":"kevin","kim":"kimberly",
 "kirk":"kirk","kris":"kristin","kristen":"kristin","kurt":"kurt","kyle":"kyle",
 "laura":"laura","laurie":"laurie","lee":"lee","len":"leonard","leo":"leonard",
 "leroy":"leroy","les":"leslie","lester":"lester","lew":"lewis","linda":"linda",
 "lisa":"lisa","liz":"elizabeth","lloyd":"lloyd","lonnie":"lonnie","lori":"lori",
 "lorna":"lorna","lorraine":"lorraine","lou":"louis","louise":"louise","lucas":"lucas",
 "lucille":"lucille","lucy":"lucy","luke":"lucas","lula":"lula","luther":"luther",
 "lydia":"lydia","lyle":"lyle","lyman":"lyman","lynda":"linda","lynn":"lynn",
 "mabel":"mabel","mack":"mack","madeleine":"madeleine","madeline":"madeline",
 "mae":"mae","magdalena":"magdalena","maggie":"margaret","mamie":"mamie",
 "mandy":"amanda","manuel":"manuel","mara":"mara","marc":"marc","marcel":"marcel",
 "marcia":"marcia","marcus":"marcus","margaret":"margaret","margarita":"margarita",
 "marge":"margaret","margie":"margaret","marguerite":"marguerite","mari":"mari",
 "maria":"maria","marian":"marian","marianne":"marianne","marie":"marie",
 "marilyn":"marilyn","marina":"marina","marion":"marion","marisa":"marisa",
 "marisol":"marisol","marissa":"marissa","marjorie":"marjorie","mark":"mark",
 "marla":"marla","marlene":"marlene","marlon":"marlon","marlyn":"marlyn",
 "marnie":"marnie","marquis":"marquis","marquita":"marquita","marsha":"marsha",
 "marshal":"marshal","marshall":"marshall","martha":"martha","martin":"martin",
 "martina":"martina","marty":"martin","marva":"marva","marvin":"marvin",
 "mary":"mary","maryann":"maryann","maryanne":"maryanne","marybeth":"marybeth",
 "maryellen":"maryellen","maryjane":"maryjane","marylou":"marylou","mason":"mason",
 "mathew":"matthew","matilda":"matilda","matteo":"matteo","matthew":"matthew",
 "mattie":"mattie","maureen":"maureen","maurice":"maurice","mauricio":"mauricio",
 "maurine":"maurine","mavis":"mavis","max":"max","maxie":"maxie","maxim":"maxim",
 "maxima":"maxima","maxime":"maxime","maximo":"maximo","maximilian":"maximilian",
 "maximiliano":"maximiliano","maximus":"maximus","maxine":"maxine","maxwell":"maxwell"}
def first_key(f):
    f = re.sub(r"[^a-z]", "", (f or "").lower())
    return NICK.get(f, f)
def name_parts(name):
    p = [x for x in re.sub(r"[^a-z ]", " ", (name or "").lower()).split() if len(x) > 1]
    while p and p[-1] in ("jr", "sr", "ii", "iii", "iv", "v"): p.pop()
    return (first_key(p[0]), p[-1]) if len(p) >= 2 else (first_key(p[0]), "") if p else ("", "")

roster = json.loads((ROOT / "data/roster.json").read_text())
members = roster["house"] + roster["senate"]
for m in members:
    m["page"] = f"politicians/{m['chamber']}-{slug(m['name'])}.html"
by_key = {}
for m in members:
    by_key.setdefault((m["chamber"],) + name_parts(m["name"]), []).append(m)
    by_key.setdefault(("any",) + name_parts(m["name"]), []).append(m)
    # quoted nickname + middle names as first-name alternates (e.g. Harold "Trey" Stewart)
    last = name_parts(m["name"])[1]
    alts = re.findall(r'"([^"]+)"', m["name"]) + re.sub(r"[^a-z ]", " ", m["name"].lower()).split()[1:-1]
    for alt in alts:
        if len(alt) > 1:
            by_key.setdefault((m["chamber"], first_key(alt), last), []).append(m)

def match_member(chamber, first, last, frm=""):
    """Match a 132nd name to a 133rd roster member; chamber 'house'/'senate'/None."""
    last = re.sub(r"[^a-z ]", "", (last or "").lower()).strip()
    fk = first_key(first)
    cands = []
    for ch in ([chamber] if chamber else ["house", "senate"]):
        cands += by_key.get((ch, fk, last.split()[-1] if last else ""), [])
    if not cands and chamber:  # chamber movers: Rep in 132nd, Senator in 133rd (or reverse)
        other = "senate" if chamber == "house" else "house"
        cands = by_key.get((other, fk, last.split()[-1] if last else ""), [])
    if not cands:  # last name + residence/county fallback, unique only
        frm_clean = re.sub(r"^of\s+", "", (frm or "").lower()).strip()
        pool = [m for m in members if name_parts(m["name"])[1] == (last.split()[-1] if last else "")]
        if frm_clean:
            hit = [m for m in pool if frm_clean in ((m.get("town") or "") + " " + (m.get("county") or "")).lower()]
            if len(hit) == 1: return hit[0]
        if len(pool) == 1: return pool[0]
        return None
    if len(cands) == 1: return cands[0]
    frm_clean = re.sub(r"^of\s+", "", (frm or "").lower()).strip()
    if frm_clean:
        hit = [m for m in cands if frm_clean in ((m.get("town") or "") + " " + (m.get("county") or "")).lower()]
        if len(hit) == 1: return hit[0]
    return cands[0]

def fetch_data():
    comms = get_json(f"getCommittees?legislature={LEG}")
    committees, sponsored, bills_by_ld = [], defaultdict(list), {}
    unmatched_sponsors = defaultdict(int)
    for c in comms:
        code, name = c["CommitteeCode"], c["CommitteeName"]
        mem = get_json(f"getCommitteeMembers?legislature={LEG}&committeeCode={code}")
        mrows = []
        for x in mem:
            if x.get("Inactive"): continue
            last, _, first = (x.get("Name") or "").partition(",")
            ch = "senate" if x.get("Body") == "S" else "house"
            hit = match_member(ch, first.strip(), last.strip())
            mrows.append({"name": f"{first.strip()} {last.strip()}".strip(), "body": x.get("Body"),
                          "chair": bool(x.get("Chair")),
                          "page": hit["page"] if hit else None,
                          "party": hit.get("party") if hit else None})
        bills = get_json(f"getCommitteeBills?legislature={LEG}&committeeCode={code}")
        nb = 0
        for b in bills:
            ld = b.get("Request_LDNumber")
            if not ld: continue
            nb += 1
            if ld in bills_by_ld:
                bills_by_ld[ld].setdefault("committees", [])
                if name not in bills_by_ld[ld]["committees"]: bills_by_ld[ld]["committees"].append(name)
                continue
            pos = (b.get("Sponsor_Position") or "").strip()
            ch = "senate" if pos.lower().startswith(("sen", "president")) else "house" if pos.lower().startswith(("rep", "speaker")) else None
            hit = match_member(ch, b.get("Sponsor_FirstName"), b.get("Sponsor_LastName"), b.get("Sponsor_From"))
            bill = {"ld": ld, "title": b.get("Request_Title") or "",
                    "status": b.get("Request_LatestCommitteeActionDetail") or "In committee",
                    "action_date": (b.get("Request_LatestCommitteeActionDate") or "")[:10],
                    "sponsor": f"{pos} {b.get('Sponsor_FirstName','')} {b.get('Sponsor_LastName','')} {b.get('Sponsor_From','')}".strip(),
                    "sponsor_page": hit["page"] if hit else None,
                    "committees": [name],
                    "url": f"https://legislature.maine.gov/legis/bills/display_ps.asp?LD={ld}&snum={LEG}"}
            bills_by_ld[ld] = bill
            if hit: sponsored[hit["page"]].append(bill)
            else: unmatched_sponsors[bill["sponsor"]] += 1
        committees.append({"name": name, "code": code, "members": mrows, "bills_total": nb})
        print(code, "members", len(mrows), "bills", nb); time.sleep(0.3)
    # House district towns
    s = get_text("https://legislature.maine.gov/house/MemberProfiles/ListDistrictTowns")
    house_towns = {}
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", s, re.S):
        cells = [clean(x) for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
        if len(cells) >= 4 and cells[0].isdigit():
            d = house_towns.setdefault(cells[0], {"towns": [], "counties": [], "senate_districts": []})
            if cells[1] not in d["towns"]: d["towns"].append(cells[1])
            if cells[2] not in d["counties"]: d["counties"].append(cells[2])
            if cells[3].isdigit() and int(cells[3]) not in d["senate_districts"]:
                d["senate_districts"].append(int(cells[3]))
    for d in house_towns.values():
        d["towns"].sort(); d["senate_districts"].sort()
    data = {"legislature_bills_committees": LEG,
            "note": "133rd committee assignments and bills not yet posted (Breeze API empty for 133); committee seats and sponsored bills shown are 132nd, sponsor/member names matched to the 133rd roster.",
            "sources": ["https://legislature.maine.gov/backend/breeze/data/getCommitteeMembers",
                        "https://legislature.maine.gov/backend/breeze/data/getCommitteeBills",
                        "https://legislature.maine.gov/house/MemberProfiles/ListDistrictTowns"],
            "committees": committees,
            "sponsored": {k: sorted(v, key=lambda b: b["action_date"], reverse=True) for k, v in sponsored.items()},
            "house_towns": house_towns,
            "unmatched_sponsors": dict(sorted(unmatched_sponsors.items(), key=lambda x: -x[1]))}
    (ROOT / "data/profile-enrichment.json").write_text(json.dumps(data, indent=1))
    print(f"committees={len(committees)} sponsored_pages={len(sponsored)} "
          f"sponsored_bills={sum(len(v) for v in sponsored.values())} bills_total={len(bills_by_ld)} "
          f"house_towns_districts={len(house_towns)} unmatched_sponsor_names={len(unmatched_sponsors)}")
    return data

def senate_towns(m):
    t = m.get("district_towns") or ""
    towns = []
    for seg in re.findall(r":\s*([^.]+)\.", t):
        for x in seg.split(";"):
            x = re.sub(r"^and\s+", "", x.strip())
            if x: towns.append(x)
    return towns

def build_pages(data, batch):
    comm_of = defaultdict(list)
    for c in data["committees"]:
        for x in c["members"]:
            if x["page"]: comm_of[x["page"]].append((c, x))
    cbills = {}
    p = ROOT / "data/committee-bills.json"
    if p.exists():
        cb = json.loads(p.read_text())
        cbills = {re.sub(r"[^a-z]", "", k.lower().replace("committee", "")): v for k, v in cb["committees"].items()}
    by_dist = {(m["chamber"], m["district"]): m for m in members if isinstance(m.get("district"), int)}
    town_to_house = defaultdict(set)
    for d, info in data["house_towns"].items():
        for t in info["towns"]: town_to_house[t.lower()].add(int(d))
    def link(m, label=None):
        return f'<a href="{m["page"].split("/",1)[1]}">{html.escape(label or m["name"])}</a>'
    def party_dot(p):
        col = "#cb1414" if p == "R" else "#2456a6" if p == "D" else "#b8860b" if p == "T" else "#747474"
        return f'<span style="color:{col}">■</span>'
    sel = []
    for m in members:
        d = m.get("district")
        if batch == "all": sel.append(m)
        elif batch == "senate" and m["chamber"] == "senate": sel.append(m)
        elif batch == "house-a" and m["chamber"] == "house" and (d is None or d <= 75): sel.append(m)
        elif batch == "house-b" and m["chamber"] == "house" and isinstance(d, int) and d > 75: sel.append(m)
    for m in sel:
        name = html.escape(m["name"]); ch = m["chamber"].title(); dist = m.get("district")
        # committees + colleagues + recent committee bills
        my = comm_of.get(m["page"], [])
        if my:
            items = []
            for c, x in my:
                colleagues = [y for y in c["members"] if y["page"] and y["page"] != m["page"]]
                coll = " · ".join(f'{party_dot(y["party"])} <a href="{y["page"].split("/",1)[1]}">{html.escape(y["name"])}</a>' for y in colleagues[:14])
                key = re.sub(r"[^a-z]", "", c["name"].lower().replace("committee", ""))
                recent = cbills.get(key, {}).get("bills", [])[:3]
                rb = "".join(f'<li><a href="{b["url"]}">LD {b["ld"]}</a> — {html.escape(b["title"])} <span class="note">[{html.escape(b["status"])} · {b["action_date"]}]</span></li>' for b in recent)
                items.append(f'<li><a href="../warroom.html#committee-{slug(c["name"])}">{html.escape(c["name"])}</a>'
                             f'{" — <strong>Chair</strong>" if x["chair"] else ""} <span class="note">(132nd; 133rd assignments pending)</span>'
                             + (f'<br><span class="note">Colleagues: {coll}</span>' if coll else "")
                             + (f'<details class="committee-bills"><summary>Recent bills worked on</summary><ul>{rb}</ul></details>' if rb else "")
                             + "</li>")
            comm_html = "<ul>" + "".join(items) + "</ul>"
        else:
            comm_html = '<p class="note">No 132nd joint committee seat matched on record. 133rd assignments pending.</p>'
        # sponsored bills
        bills = data["sponsored"].get(m["page"], [])
        if bills:
            bl = "".join(f'<li><a href="{b["url"]}">LD {b["ld"]}</a> — {html.escape(b["title"])} '
                         f'<span class="note">[{html.escape(b["status"])} · {b["action_date"]}'
                         + (f' · {html.escape(", ".join(b["committees"]))}' if b["committees"] else "") + "]</span></li>"
                         for b in bills[:10])
            bills_html = (f'<p><strong>{len(bills)}</strong> bill{"s" if len(bills)!=1 else ""} sponsored in the 132nd Legislature'
                          f'{" (most recent 10 shown)" if len(bills) > 10 else ""}:</p><ul>{bl}</ul>')
        else:
            bills_html = '<p class="note">No 132nd sponsored bills matched on record.</p>'
        # district towns + overlap cross-links
        towns, overlap = [], []
        if m["chamber"] == "house" and isinstance(dist, int):
            info = data["house_towns"].get(str(dist), {})
            towns = info.get("towns", [])
            counties = ", ".join(info.get("counties", []))
            for sd in info.get("senate_districts", []):
                o = by_dist.get(("senate", sd))
                if o:
                    lbl = "Senate District %d: %s" % (sd, o["name"])
                    overlap.append(party_dot(o.get("party")) + " " + link(o, lbl))
            towns_html = (f'<p><strong>{len(towns)} towns</strong> in House District {dist}'
                          + (f' ({html.escape(counties)} County)' if counties else "") + f': {html.escape(", ".join(towns))}.</p>'
                          + (f'<p class="note">Overlapping Senate district{"s" if len(overlap)!=1 else ""}: {" · ".join(overlap)}</p>' if overlap else ""))
        elif m["chamber"] == "senate" and isinstance(dist, int):
            towns = senate_towns(m)
            hd = sorted({d for t in towns for d in town_to_house.get(t.lower(), set())})
            for d in hd:
                o = by_dist.get(("house", d))
                if o:
                    lbl = "House District %d: %s" % (d, o["name"])
                    overlap.append(party_dot(o.get("party")) + " " + link(o, lbl))
            towns_html = (f'<p>{html.escape(m.get("district_towns") or "District towns at the official source.")}</p>'
                          + (f'<p class="note">House districts sharing these towns: {" · ".join(overlap)}</p>' if overlap else ""))
        else:
            towns_html = f'<p class="note">{html.escape(m.get("role") or ch)} — {html.escape(m.get("town") or "")}. No numbered district.</p>'
        # cross-links
        cross = []
        if isinstance(dist, int):
            for dd, arrow in [(dist - 1, "←"), (dist + 1, "→")]:
                o = by_dist.get((m["chamber"], dd))
                if o:
                    lbl = "District %d: %s" % (dd, o["name"])
                    cross.append(arrow + " " + link(o, lbl))
        same_town = [o for o in members if o is not m and m.get("town") and o.get("town") == m["town"]]
        for o in same_town[:6]:
            cross.append(f'Same residence ({html.escape(m["town"])}): {link(o)}')
        cross += ['<a href="../warroom.html#committees">Committees in the Legislative War Room</a>',
                  '<a href="../warroom.html#bills">Bills in the Legislative War Room</a>',
                  '<a href="../local.html">Local: towns, counties, parties</a>',
                  '<a href="index.html">All politicians</a>']
        section = (f'<!--enrich--><section id="committees"><h2>Committees</h2>{comm_html}</section>\n'
                   f'<section id="bills-sponsored"><h2>Bills Sponsored</h2>{bills_html}</section>\n'
                   f'<section id="district-towns"><h2>District Towns</h2>{towns_html}</section>\n'
                   f'<section id="cross-links"><h2>Cross-Links</h2><p class="note">{" · ".join(cross)}</p>'
                   f'<p class="note">Committee seats and sponsored bills are 132nd Legislature primary records '
                   f'(legislature.maine.gov); 133rd assignments not yet posted. Red = Republican · Blue = Democrat.</p></section><!--/enrich-->')
        path = ROOT / m["page"]
        if not path.exists():
            print("MISSING PAGE", m["page"]); continue
        s = path.read_text()
        if "<!--enrich-->" in s:
            s = re.sub(r"<!--enrich-->.*?<!--/enrich-->", lambda _: section, s, flags=re.S)
        else:
            s = re.sub(r'<section id="committees">.*?</section>\s*<section><h2>Record</h2>.*?</section>',
                       lambda _: section, s, flags=re.S)
            if "<!--enrich-->" not in s:
                s = s.replace("</main>", section + "</main>", 1)
        path.write_text(s)
    print(f"batch={batch} pages_enriched={len(sel)}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", default="all", choices=["all", "senate", "house-a", "house-b"])
    ap.add_argument("--no-fetch", action="store_true")
    a = ap.parse_args()
    cache = ROOT / "data/profile-enrichment.json"
    data = json.loads(cache.read_text()) if a.no_fetch and cache.exists() else fetch_data()
    build_pages(data, a.batch)

if __name__ == "__main__":
    main()
