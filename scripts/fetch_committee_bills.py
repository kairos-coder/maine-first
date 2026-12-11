#!/usr/bin/env python3
"""Committee bill previews from primary legislature Breeze API -> warroom."""
import json, re, html, urllib.request, pathlib, time
ROOT = pathlib.Path(__file__).resolve().parent.parent
LEG = 132
def get(path):
    req = urllib.request.Request("https://legislature.maine.gov/backend/breeze/data/" + path,
        headers={"User-Agent": "MaineFirst/1.0 (kairos-coder.github.io/maine-first)"})
    return json.load(urllib.request.urlopen(req, timeout=60))
comms = get(f"getCommittees?legislature={LEG}")
out = {}
for c in comms:
    bills = get(f"getCommitteeBills?legislature={LEG}&committeeCode={c['CommitteeCode']}")
    bills=[b for b in bills if b.get("Request_LDNumber")]; bills.sort(key=lambda b: b.get("Request_LatestCommitteeActionDate") or "", reverse=True)
    out[c["CommitteeName"]] = {"code": c["CommitteeCode"], "total": len(bills), "bills": [
        {"ld": b["Request_LDNumber"], "title": b["Request_Title"],
         "status": b.get("Request_LatestCommitteeActionDetail") or "In committee",
         "action_date": (b.get("Request_LatestCommitteeActionDate") or "")[:10],
         "sponsor": f"{b.get('Sponsor_Position','')} {b.get('Sponsor_FirstName','')} {b.get('Sponsor_LastName','')} {b.get('Sponsor_From','')}".strip(),
         "url": f"https://legislature.maine.gov/legis/bills/display_ps.asp?LD={b['Request_LDNumber']}&snum={LEG}"}
        for b in bills[:6]]}
    print(c["CommitteeCode"], len(bills)); time.sleep(0.4)
(ROOT / "data/committee-bills.json").write_text(json.dumps(
    {"legislature": LEG, "source": "https://legislature.maine.gov/committee/", "committees": out}, indent=1))
# inject into warroom committee details
w = (ROOT / "warroom.html").read_text()
def norm(s): return re.sub(r"[^a-z]", "", s.lower().replace("committee", ""))
by_norm = {norm(k): v for k, v in out.items()}
def bills_html(name):
    v = by_norm.get(norm(name))
    if not v: return ""
    items = "".join(
        f'<li><a href="{b["url"]}">LD {b["ld"]}</a> — {html.escape(b["title"])} '
        f'<span class="note">[{html.escape(b["status"])} · {b["action_date"]} · {html.escape(b["sponsor"])}]</span></li>'
        for b in v["bills"])
    return (f'<!--bills--><details class="committee-bills"><summary>Recent bills worked on '
            f'({LEG}nd, {v["total"]} total)</summary><ul>{items}</ul></details><!--/bills-->')
# strip old injections
w = re.sub(r"<!--bills-->.*?<!--/bills-->", "", w, flags=re.S)
def repl(m):
    return m.group(0) + bills_html(m.group(1))
w, n = re.subn(r'<details class="committee-detail" id="committee-[^"]+"><summary>([^<]+?) — \d+ House members[^<]*</summary><ul>.*?</ul></details>',
               lambda m: m.group(0)[:-len("</details>")] + bills_html(m.group(1)) + "</details>", w, flags=re.S)
(ROOT / "warroom.html").write_text(w)
print("injected", n, "committees", len(out))
