#!/usr/bin/env python3
"""Maine First: official contact details for every legislator profile.

Fetches each member's official legislature.maine.gov profile (the
profile_url already in data/roster.json), extracts the public contact
block the Legislature itself publishes — state email, office/mailing
address, State House phone, cell/home phone where listed, website,
legislative service — writes data/contacts.json with provenance, and
injects a Contact section into each built politicians/*.html page
between <!--contact--> markers (idempotent; enrich/registry sections
untouched). Also stamps each roster member with their built `page`
path so War Room faces/cards link explicitly, not by slug guess.

Usage: fetch_contacts.py [--no-fetch]   (--no-fetch reuses contacts.json)
Polite: single thread, delay between requests, identifying UA.
"""
import argparse, hashlib, html, json, os, re, sys, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "MaineFirst/1.0 (+https://kairos-coder.github.io/maine-first/)"}
DELAY = 0.25

LABELS = {
    "email", "cell phone", "home phone", "office phone", "business phone",
    "state house", "phone", "home address", "office address",
    "mailing address", "website", "legislative service", "seat",
    "last updated",
}
STOP = {"about us", "overview", "committees", "legislation", "contact",
        "district information", "contact details"}

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

def page_of(m):
    if m.get("photo"):
        stem = m["photo"].split("/")[-1].rsplit(".", 1)[0]
    else:
        stem = slug(m["name"])
    return f"politicians/{m['chamber']}-{stem}.html"

def tokens(page_html):
    t = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", page_html, flags=re.S | re.I)
    t = re.sub(r"<br\s*/?>", " | ", t, flags=re.I)
    t = re.sub(r"</(p|div|li|tr|td|th|h\d|span|a|strong|b)>", " | ", t, flags=re.I)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return [re.sub(r"\s+", " ", x).strip() for x in t.split("|") if x.strip()]

def parse(page_html):
    toks = tokens(page_html)
    fields = {}
    for i, tok in enumerate(toks):
        label = tok.rstrip(":").strip().lower()
        if label not in LABELS or label in fields:
            continue
        vals = []
        for nxt in toks[i + 1:i + 5]:
            nl = nxt.rstrip(":").strip().lower()
            if nl in LABELS or nl in STOP or nl.startswith("last updated"):
                break
            vals.append(nxt.lstrip(": ").strip())
            if label == "legislative service":
                if len(vals) >= 2 or (any(ch.isdigit() for ch in vals[0])
                                      and vals[0].endswith(".")):
                    break
            elif label not in ("home address", "office address", "mailing address"):
                break
        if vals:
            fields[label] = (" " if label == "legislative service" else ", ").join(vals)
    # Email: prefer the labelled value; fall back to first non-webmaster
    # legislature address on the page.
    email = fields.get("email", "")
    m = re.search(r"[A-Za-z0-9._%+-]+@legislature\.maine\.gov", email, re.I)
    if not m:
        cands = [e for e in re.findall(r"[A-Za-z0-9._%+-]+@legislature\.maine\.gov", page_html, re.I)
                 if not e.lower().startswith("webmaster")]
        email = cands[0] if cands else ""
    else:
        email = m.group(0)
    out = {}
    if email:
        local, _, dom = email.partition("@")
        out["email"] = local + "@" + dom.lower()
    for src, dst in [("office address", "office_address"),
                     ("mailing address", "mailing_address"),
                     ("home address", "home_address"),
                     ("website", "website"),
                     ("legislative service", "legislative_service"),
                     ("seat", "seat"),
                     ("last updated", "profile_last_updated")]:
        v = fields.get(src, "").rstrip(".")
        if dst == "legislative_service":
            v = re.split(r"Committee Assignments|Personal Information", v)[0].strip(" .")
        if v and not v.lower().startswith("no office address") and not v.endswith(":"):
            out[dst] = v
    phones = {}
    for src, dst in [("state house", "state_house"), ("office phone", "office"),
                     ("cell phone", "cell"), ("home phone", "home"),
                     ("business phone", "business"), ("phone", "phone")]:
        v = fields.get(src, "")
        pm = re.search(r"\(?\d{3}\)?[-. ]\d{3}[-.]\d{4}", v)
        if pm:
            phones[dst] = pm.group(0)
    if phones:
        out["phones"] = phones
    return out

CACHE = Path("/tmp/mf-contact-cache")
def fetch(url):
    # Raw-page cache so parser fixes don't re-hammer the Legislature.
    # CONTACT_REFRESH=1 forces a fresh polite fetch.
    cache_file = CACHE / (hashlib.sha256(url.encode()).hexdigest() + ".html")
    if cache_file.exists() and not os.environ.get("CONTACT_REFRESH"):
        return cache_file.read_text()
    time.sleep(DELAY)
    req = urllib.request.Request(url, headers=UA)
    text = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    CACHE.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(text)
    return text

def contact_section(m, c):
    rows = []
    if c.get("email"):
        e = html.escape(c["email"])
        rows.append(f'<p><strong>State email:</strong> <a href="mailto:{e}">{e}</a></p>')
    if c.get("office_address"):
        rows.append(f'<p><strong>Office address:</strong> {html.escape(c["office_address"])}</p>')
    if c.get("mailing_address"):
        rows.append(f'<p><strong>Mailing address:</strong> {html.escape(c["mailing_address"])}</p>')
    # Home address only when it is the State House station address the
    # Legislature publishes as the contact address, never a residence.
    ha = c.get("home_address", "")
    if ha and "State House" in ha and not c.get("office_address"):
        rows.append(f'<p><strong>Mailing address:</strong> {html.escape(ha)}</p>')
    phones = c.get("phones", {})
    for key, label in [("state_house", "State House phone"), ("office", "Office phone"),
                       ("cell", "Cell phone"), ("business", "Business phone"),
                       ("home", "Home phone"), ("phone", "Phone")]:
        if phones.get(key):
            p = html.escape(phones[key])
            rows.append(f'<p><strong>{label}:</strong> <a href="tel:+1{re.sub(r"[^0-9]", "", p)}">{p}</a></p>')
    if c.get("website"):
        w = c["website"]
        href = w if w.startswith("http") else "https://" + w
        rows.append(f'<p><strong>Website:</strong> <a href="{html.escape(href)}">{html.escape(w)}</a></p>')
    if c.get("legislative_service"):
        rows.append(f'<p><strong>Legislative service:</strong> {html.escape(c["legislative_service"])}</p>')
    if c.get("seat"):
        rows.append(f'<p><strong>House seat:</strong> {html.escape(c["seat"])}</p>')
    rows.append(f'<p><a href="{html.escape(m["profile_url"])}">Official profile at legislature.maine.gov →</a></p>')
    upd = f' Official profile last updated {html.escape(c["profile_last_updated"])}.' if c.get("profile_last_updated") else ""
    return ('<!--contact--><section id="contact" style="overflow-wrap:anywhere"><h2>Contact</h2>' + "".join(rows) +
            f'<p class="note">Contact details as published on the official Legislature profile.{upd}</p>'
            '</section><!--/contact-->')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-fetch", action="store_true")
    a = ap.parse_args()
    roster = json.loads((ROOT / "data/roster.json").read_text())
    members = roster["senate"] + roster["house"]
    contacts_path = ROOT / "data/contacts.json"
    if a.no_fetch and contacts_path.exists():
        contacts = json.loads(contacts_path.read_text())["contacts"]
    else:
        contacts, fails = {}, []
        for m in members:
            if m["name"] == "Vacant":
                continue
            try:
                c = parse(fetch(m["profile_url"]))
            except Exception as e:
                fails.append((m["name"], str(e)))
                continue
            c.update({"name": m["name"], "chamber": m["chamber"],
                      "district": m.get("district"), "source": m["profile_url"]})
            contacts[page_of(m)] = c
        doc = {"scraped_at": datetime.now(timezone.utc).isoformat(),
               "source": "legislature.maine.gov official member profiles (profile_url per member)",
               "count": len(contacts), "contacts": contacts}
        contacts_path.write_text(json.dumps(doc, indent=1, ensure_ascii=False))
        print(f"fetched {len(contacts)} contacts, fails {len(fails)}")
        for f in fails:
            print("FAIL", f, file=sys.stderr)
    # Stamp built page path into roster.json (explicit face/card link).
    for m in members:
        m["page"] = None if m["name"] == "Vacant" else page_of(m)
    (ROOT / "data/roster.json").write_text(json.dumps(roster, indent=1, ensure_ascii=False))
    # Inject Contact sections.
    done, missing = 0, []
    for m in members:
        if m["name"] == "Vacant":
            continue
        page = ROOT / page_of(m)
        c = contacts.get(page_of(m))
        if not page.exists() or c is None:
            missing.append(m["name"])
            continue
        text = page.read_text()
        section = contact_section(m, c)
        if "<!--contact-->" in text:
            text = re.sub(r"<!--contact-->.*?<!--/contact-->", lambda _: section, text, flags=re.S)
        elif "<!--enrich-->" in text:
            text = text.replace("<!--enrich-->", section + "<!--enrich-->", 1)
        else:
            text = text.replace("</main>", section + "</main>", 1)
        page.write_text(text)
        done += 1
    print(f"contact sections injected: {done}, missing: {missing}")
    stats = {}
    for c in contacts.values():
        for k in ("email", "office_address", "mailing_address", "home_address", "website"):
            stats[k] = stats.get(k, 0) + (1 if c.get(k) else 0)
        for k in c.get("phones", {}):
            stats["phone_" + k] = stats.get("phone_" + k, 0) + 1
    print("coverage", stats, "of", len(contacts))

if __name__ == "__main__":
    main()
