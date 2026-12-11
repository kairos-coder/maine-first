#!/usr/bin/env python3
"""Apply the shared Maine First nav component to every page.

Single source: nav.js renders the nav into <div data-mf-nav ...>.
This script replaces any hardcoded mf-nav / doors nav with that placeholder
and ensures nav.css + nav.js are included. Idempotent; rerun after any
generator that still emits old markup.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# page -> (root prefix, active key)
PAGES = {
    "warroom.html": ("", "warroom"),
    "local.html": ("", "local"),
    "preview.html": ("", ""),
    "headers.html": ("", ""),
}
for p in sorted((ROOT / "editorials").glob("*.html")):
    PAGES[f"editorials/{p.name}"] = ("../", "editorials")
for p in sorted((ROOT / "politicians").glob("*.html")):
    PAGES[f"politicians/{p.name}"] = ("../", "politicians")

MF_NAV = re.compile(r'<nav class="mf-nav".*?</nav>', re.S)
DOORS_NAV = re.compile(r'<nav class="doors">.*?</nav>', re.S)


def placeholder(root, active):
    return (f'<div data-mf-nav data-root="{root}" data-active="{active}"></div>'
            f'<noscript><nav class="doors" aria-label="Maine First">'
            f'<a href="{root}index.html">Maine First</a>'
            f'<a href="{root}warroom.html">Legislative War Room</a>'
            f'<a href="{root}politicians/index.html">Politicians</a>'
            f'<a href="{root}local.html">Local</a></nav></noscript>')


def ensure_assets(html, root):
    css = f'<link rel="stylesheet" href="{root}nav.css?v=nav2">'
    js = f'<script src="{root}nav.js?v=nav3" defer></script>'
    html = re.sub(r'<link rel="stylesheet" href="(?:\.\./)?nav\.css[^"]*">', "", html)
    html = re.sub(r'<script src="(?:\.\./)?nav\.js[^"]*"[^>]*></script>', "", html)
    if "</head>" in html:
        html = html.replace("</head>", css + "</head>", 1)
    if "</body>" in html:
        html = html.replace("</body>", js + "</body>", 1)
    else:
        html += js
    return html


changed = []
for rel, (root, active) in PAGES.items():
    path = ROOT / rel
    if not path.exists():
        continue
    html = path.read_text()
    orig = html
    if "data-mf-nav" in html:
        html = re.sub(r'<div data-mf-nav[^>]*></div>(?:<noscript>.*?</noscript>)?',
                      placeholder(root, active), html, count=1, flags=re.S)
    elif MF_NAV.search(html):
        html = MF_NAV.sub(placeholder(root, active), html, count=1)
    elif DOORS_NAV.search(html):
        # Keep page-specific doors (Committees / District / All Politicians)
        # as a secondary bar under the shared nav.
        m = DOORS_NAV.search(html)
        sub = m.group(0).replace('class="doors"', 'class="doors sub-doors"', 1)
        html = DOORS_NAV.sub(placeholder(root, active) + sub, html, count=1)
    elif "<body" in html:
        html = re.sub(r'(<body[^>]*>)', r'\1' + placeholder(root, active), html, count=1)
    html = ensure_assets(html, root)
    if html != orig:
        path.write_text(html)
        changed.append(rel)

print(f"nav applied: {len(changed)} pages changed, {len(PAGES)} total")
for rel in changed[:10]:
    print(" ", rel)
if len(changed) > 10:
    print(f"  ... and {len(changed) - 10} more")
