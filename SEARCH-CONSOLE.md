# Maine First — Search Console / indexing prep

Site: https://kairos-coder.github.io/maine-first/
Sitemap: https://kairos-coder.github.io/maine-first/sitemap.xml
Robots: https://kairos-coder.github.io/maine-first/robots.txt
(Note: on a github.io *project* site, crawlers read robots.txt at the domain
root — kairos-coder.github.io/robots.txt — so our robots.txt only takes full
effect on a custom domain. The sitemap still works: submit it directly, and
every page carries canonical + robots meta. On maine-first.com both go live
as-is; only BASE in scripts/seo_push.py changes, then rerun.)

## What's already wired (scripts/seo_push.py, idempotent)
- Unique keyword title + meta description on every indexable page
  (politicians: name/seat/party/town; bills: LD + title; towns: town + reps)
- Absolute canonical per page; robots index,follow,max-image-preview:large
- preview.html / headers.html: noindex + canonical to home
- JSON-LD: WebSite + NewsMediaOrganization (home), OpinionNewsArticle
  (editorials), Person (190 politicians, party/town/photo/official sameAs),
  Legislation (bills), AdministrativeArea (towns), BreadcrumbList (all)
- Visible breadcrumb + internal-link footer on every page
- sitemap.xml (all indexable URLs, priority/changefreq by type), robots.txt
- Daily workflow reruns seo_push.py so new pages get tagged automatically

## Matthew's taps (accounts only he can make)
1. **Google Search Console** — https://search.google.com/search-console
   Add property → URL prefix → `https://kairos-coder.github.io/maine-first/`
   Verify by HTML file (download googleXXXX.html, hand it to Clio to commit)
   or HTML tag (paste the meta tag to Clio; it goes in index.html head).
   Then Sitemaps → submit `sitemap.xml`. Request indexing on: home,
   warroom.html, the 3 editorials, politicians/index.html.
2. **Bing Webmaster Tools** — https://www.bing.com/webmasters
   Import from Search Console (one click) or add + verify the same way,
   submit the same sitemap. Bing feeds DuckDuckGo/Yahoo too.
3. **Domain** — maine-first.com (~$11.17/yr Cloudflare, checked 2026-12-11).
   On registration: point at GitHub Pages (CNAME file + DNS), change BASE in
   seo_push.py, rerun, resubmit sitemap under the new property. Rankings and
   canonicals move with it; do this early, before links accumulate.
4. **Google News** (later, once publishing cadence is real): Publisher Center
   application needs a custom domain, contact/about pages, and original
   reporting volume. Editorials + daily wire are the seed.

## IndexNow (Bing/Yandex instant indexing)
Key file lives at repo root (`<key>.txt`, key = filename). After a push that
adds pages, ping:
`curl "https://api.indexnow.org/indexnow?url=<page-url>&key=<key>"`
or POST a urlList per https://www.indexnow.org/documentation.
Only ping URLs already live on Pages (key file must resolve first).

## Ranking levers that matter here
- 190 politician + 367 town + 102 bill pages = long-tail "[name] Maine",
  "[town] representative", "LD ####" searches nobody else cross-links.
- Fresh daily wire + original editorials; internal links from every page.
- Share links with previews (OG cards) — Facebook/X traffic is the seed
  signal while search warms up. Town pages are the share unit.
