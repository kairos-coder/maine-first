#!/usr/bin/env python3
"""Maine First SEO push: titles, meta descriptions, canonicals, robots,
JSON-LD structured data, breadcrumb/internal-link footer, sitemap.xml,
robots.txt. Idempotent: own blocks are marker-wrapped and replaced on rerun.
OG/Twitter tags are owned by a separate pass and are never touched here.
Run from repo root: python3 scripts/seo_push.py
"""
import html, json, re, sys
from datetime import date
from pathlib import Path

BASE = "https://kairos-coder.github.io/maine-first/"
ROOT = Path(__file__).resolve().parent.parent if (Path(__file__).parent.name == "scripts") else Path.cwd()
TODAY = date.today().isoformat()
NOINDEX = {"preview.html", "headers.html"}
PARTY = {"R": "Republican", "D": "Democrat", "I": "Independent", "T": "Tribal Representative"}

def clean(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    return re.sub(r"\s+", " ", html.unescape(s)).strip()

def trunc(s, n):
    return s if len(s) <= n else s[: n - 1].rsplit(" ", 1)[0] + "…"

def esc(s):
    return html.escape(s, quote=True)

def first(pat, text, flags=re.S | re.I):
    m = re.search(pat, text, flags)
    return clean(m.group(1)) if m else ""

def page_info(rel, text):
    """Return dict: title, description, jsonld(list), crumbs[(name,url)], priority, freq"""
    url = BASE + ("" if rel == "index.html" else rel)
    h1 = first(r"<h1[^>]*>(.*?)</h1>", text)
    title_tag = first(r"<title>(.*?)</title>", text)
    crumbs = [("Maine First", BASE)]
    ld = []
    if rel == "index.html":
        title = "Maine First — Maine News, Legislature, Bills & Towns"
        desc = ("Maine news picked by hand and by rule: editorials, the live wire, "
                "the Legislative War Room, every Maine legislator, bill and town — "
                "cross-linked from primary sources. Maine first, Augusta last.")
        ld = [
            {"@context": "https://schema.org", "@type": "WebSite", "name": "Maine First",
             "url": BASE, "description": desc,
             "publisher": {"@type": "Organization", "name": "Maine First", "url": BASE}},
            {"@context": "https://schema.org", "@type": "NewsMediaOrganization",
             "name": "Maine First", "url": BASE,
             "slogan": "Maine first, Augusta last.",
             "sameAs": ["https://www.facebook.com/mainegroyper/"],
             "areaServed": {"@type": "State", "name": "Maine"}},
        ]
        return dict(url=url, title=title, desc=desc, ld=ld, crumbs=crumbs, pri="1.0", freq="daily")
    if rel == "warroom.html":
        title = "Maine Legislative War Room — House, Senate, Committees & Bills | Maine First"
        desc = ("The Maine Legislature in one room: all 35 senators and 155 representatives "
                "with photos, party, district maps, committees and the bills each committee "
                "has worked on. Red = Republican, blue = Democrat.")
        crumbs.append(("Legislative War Room", url))
        ld = [{"@context": "https://schema.org", "@type": "CollectionPage",
               "name": "Maine Legislative War Room", "url": url, "description": desc}]
        return dict(url=url, title=title, desc=desc, ld=ld, crumbs=crumbs, pri="0.9", freq="daily")
    if rel == "local.html":
        title = "Maine Local Government — Town Councils, County Commissioners & County Parties | Maine First"
        desc = ("Maine local power, linked: town councils and committees, all 16 counties' "
                "commissioners, county parties and state party leadership — the government "
                "closest to home.")
        crumbs.append(("Local", url))
        ld = [{"@context": "https://schema.org", "@type": "CollectionPage",
               "name": "Maine Local Government", "url": url, "description": desc}]
        return dict(url=url, title=title, desc=desc, ld=ld, crumbs=crumbs, pri="0.8", freq="weekly")
    if rel.startswith("editorials/"):
        head = h1 or title_tag.replace(" — Maine First", "")
        title = trunc(head, 62) + " | Maine First Opinion"
        # first substantive paragraph as description
        paras = [clean(p) for p in re.findall(r"<p[^>]*>(.*?)</p>", text, re.S)]
        body = next((p for p in paras if len(p) > 80 and "By Maine First" not in p), "")
        desc = trunc(body or head, 158)
        date_m = re.search(r"(January|February|March|April|May|June|July|August|September|October|November|December) (\d{1,2}), (\d{4})", text)
        months = {m: i + 1 for i, m in enumerate(
            ["January","February","March","April","May","June","July","August","September","October","November","December"])}
        published = (f"{date_m.group(3)}-{months[date_m.group(1)]:02d}-{int(date_m.group(2)):02d}"
                     if date_m else TODAY)
        crumbs += [("Opinion", BASE + "#wire"), (head, url)]
        ld = [{"@context": "https://schema.org", "@type": "OpinionNewsArticle",
               "headline": head, "description": desc, "url": url,
               "datePublished": published, "dateModified": published,
               "author": {"@type": "Organization", "name": "Maine First", "url": BASE},
               "publisher": {"@type": "NewsMediaOrganization", "name": "Maine First", "url": BASE},
               "mainEntityOfPage": url, "inLanguage": "en-US"}]
        return dict(url=url, title=title, desc=desc, ld=ld, crumbs=crumbs, pri="0.9", freq="monthly")
    if rel.startswith("politicians/") and rel != "politicians/index.html":
        kicker = first(r'class="ed-kicker">(.*?)</p>', text)  # House · District 42 · D
        name = h1.title() if h1.isupper() else h1
        # fix title-casing damage on Mc/Mac/O' names from roster if present in title tag
        name = title_tag.split(" — ")[0] or name
        m = re.match(r"(House|Senate)(?: · District (\d+))?(?: · ([RDIT]))?", kicker)
        chamber, district, party = (m.group(1), m.group(2), m.group(3)) if m else ("", "", "")
        town_m = re.search(r"</h1><p>(.*?)</p>", text, re.S)
        town = clean(town_m.group(1)) if town_m else ""
        seat = f"Maine {chamber}" + (f" District {district}" if district else "")
        party_name = PARTY.get(party, "")
        title = f"{name} — {seat}" + (f" ({party_name}" + (f", {town}" if town else "") + ")" if party_name else "") + " | Maine First"
        desc = trunc(f"{name}, {party_name + ' ' if party_name else ''}{seat}"
                     + (f" from {town}" if town else "")
                     + ": committees, bills sponsored, district towns and map, "
                       "cross-linked in the Maine First Legislative War Room.", 158)
        img = re.search(r'<img src="(\.\./assets/members/[^"]+)"', text)
        official = re.search(r'href="(https://legislature\.maine\.gov/[^"]+)"[^>]*>Official profile', text)
        person = {"@context": "https://schema.org", "@type": "Person", "name": name, "url": url,
                  "jobTitle": ("Maine State Senator" if chamber == "Senate" else "Maine State Representative"),
                  "description": desc}
        if party_name:
            person["affiliation"] = {"@type": "PoliticalParty", "name": party_name}
        if town:
            person["homeLocation"] = {"@type": "Place", "name": f"{town}, Maine"}
        if img:
            person["image"] = BASE + img.group(1).replace("../", "")
        if official:
            person["sameAs"] = [official.group(1)]
        crumbs += [("Politicians", BASE + "politicians/index.html"), (name, url)]
        return dict(url=url, title=trunc(title, 95), desc=desc, ld=[person], crumbs=crumbs, pri="0.7", freq="weekly")
    if rel.startswith("bills/") and rel != "bills/index.html":
        ld_num = h1 or title_tag.split(" — ")[0]
        bill_title = first(r"</h1><p>(.*?)</p>", text)
        sponsor = first(r"Sponsor:\s*(.*?)</p>", text)
        title = trunc(f"{ld_num}: {bill_title}", 78) + " | Maine First"
        desc = trunc(f"Maine {ld_num} — {bill_title}."
                     + (f" Sponsor: {sponsor}." if sponsor else "")
                     + " Status, committee and official text, cross-linked by Maine First.", 158)
        official = re.search(r'href="(https://legislature\.maine\.gov/legis/bills/[^"]+)"', text)
        leg = {"@context": "https://schema.org", "@type": "Legislation",
               "name": f"{ld_num} — {bill_title}", "legislationIdentifier": ld_num,
               "url": url, "description": desc,
               "jurisdiction": {"@type": "State", "name": "Maine"}}
        if official:
            leg["sameAs"] = [html.unescape(official.group(1))]
        crumbs += [("Bills", BASE + "bills/index.html"), (ld_num, url)]
        return dict(url=url, title=title, desc=desc, ld=[leg], crumbs=crumbs, pri="0.6", freq="weekly")
    if rel.startswith("towns/") and rel != "towns/index.html":
        town = (title_tag.split(" — ")[0] or h1.title()).removesuffix(", Maine")
        title = f"{town}, Maine — Representatives, District & Local Links | Maine First"
        desc = trunc(f"{town}, Maine: who represents it in Augusta, its House and Senate "
                     "districts, and local government resources — cross-linked by Maine First.", 158)
        place = {"@context": "https://schema.org", "@type": "AdministrativeArea",
                 "name": f"{town}, Maine", "url": url, "description": desc,
                 "containedInPlace": {"@type": "State", "name": "Maine"}}
        crumbs += [("Towns", BASE + "towns/index.html"), (town, url)]
        return dict(url=url, title=title, desc=desc, ld=[place], crumbs=crumbs, pri="0.6", freq="monthly")
    # section indexes + anything else
    section = {"politicians/index.html": ("Maine Legislators — All 190 Senators & Representatives",
               "Every Maine senator and representative: photo, party, district, town, committees and bills sponsored. The Maine First Legislative War Room roster."),
               "bills/index.html": ("Maine Bills — LD Index",
               "Maine legislation tracked by Maine First: LD number, title, sponsor, committee and status, each linked to the official text at legislature.maine.gov."),
               "towns/index.html": ("Maine Towns — 367 Towns, Their Districts & Representatives",
               "Every Maine town linked to its House and Senate districts and the legislators who represent it in Augusta.")}
    head, desc = section.get(rel, (title_tag.replace(" — Maine First", "") or "Maine First",
                                  "Maine news, legislature, bills and towns — picked by hand and by rule."))
    title = head + " | Maine First"
    crumbs.append((head.split(" — ")[0], url))
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage",
           "name": head, "url": url, "description": desc}]
    return dict(url=url, title=title, desc=desc, ld=ld, crumbs=crumbs, pri="0.8", freq="weekly")

def breadcrumb_ld(crumbs):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": u}
                                for i, (n, u) in enumerate(crumbs)]}

FOOTER_LINKS = [("Maine First home", ""), ("Legislative War Room", "warroom.html"),
                ("All politicians", "politicians/index.html"), ("Bills", "bills/index.html"),
                ("Towns", "towns/index.html"), ("Local government", "local.html")]

def process(path):
    rel = str(path.relative_to(ROOT))
    text = path.read_text(encoding="utf-8", errors="replace")
    orig = text
    # strip prior own blocks + superseded head tags (never og:/twitter:)
    text = re.sub(r"<!--seo-->.*?<!--/seo-->", "", text, flags=re.S)
    text = re.sub(r"<!--seo-links-->.*?<!--/seo-links-->", "", text, flags=re.S)
    text = re.sub(r'<meta name="(?:description|robots)"[^>]*>', "", text)
    text = re.sub(r'<link rel="canonical"[^>]*>', "", text)
    if rel in NOINDEX:
        block = ('<!--seo--><meta name="robots" content="noindex,nofollow">'
                 f'<link rel="canonical" href="{BASE}"><!--/seo-->')
        text = text.replace("</head>", block + "</head>", 1)
        if text != orig:
            path.write_text(text, encoding="utf-8")
        return None
    info = page_info(rel, text)
    text = re.sub(r"<title>.*?</title>", f"<title>{esc(info['title'])}</title>", text, count=1, flags=re.S)
    lds = info["ld"] + [breadcrumb_ld(info["crumbs"])]
    ld_html = "".join(
        '<script type="application/ld+json">'
        + json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        + "</script>" for d in lds)
    block = ("<!--seo-->"
             f'<meta name="description" content="{esc(info["desc"])}">'
             '<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1">'
             f'<link rel="canonical" href="{info["url"]}">'
             f'<link rel="alternate" type="application/feed+json" title="Maine First feed" href="{BASE}feed.json">'
             + ld_html + "<!--/seo-->")
    text = text.replace("</head>", block + "</head>", 1)
    depth = rel.count("/")
    prefix = "../" * depth
    crumb_html = " › ".join(
        f'<a href="{prefix}{u[len(BASE):] or "index.html"}">{esc(n)}</a>' if u != info["url"] else esc(n)
        for n, u in info["crumbs"])
    links = " · ".join(f'<a href="{prefix}{href or "index.html"}">{name}</a>' for name, href in FOOTER_LINKS)
    footer = (f'<!--seo-links--><nav aria-label="Breadcrumb" class="note">{crumb_html}</nav>'
              f'<p class="note">{links}</p><!--/seo-links-->')
    if "</body>" in text:
        text = text.replace("</body>", footer + "</body>", 1)
    if text != orig:
        path.write_text(text, encoding="utf-8")
    return info

def main():
    pages = sorted(p for p in ROOT.rglob("*.html") if ".git" not in p.parts)
    infos = [i for i in (process(p) for p in pages) if i]
    urls = "".join(
        f"  <url><loc>{esc(i['url'])}</loc><lastmod>{TODAY}</lastmod>"
        f"<changefreq>{i['freq']}</changefreq><priority>{i['pri']}</priority></url>\n"
        for i in infos)
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + urls + "</urlset>\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(
        "# Maine First — Maine first, Augusta last.\n"
        "User-agent: *\nAllow: /\n"
        "Disallow: /preview.html\nDisallow: /headers.html\n"
        f"Sitemap: {BASE}sitemap.xml\n", encoding="utf-8")
    print(f"seo: {len(infos)} indexable pages, sitemap.xml + robots.txt written")

if __name__ == "__main__":
    main()
