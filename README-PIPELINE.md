# Maine First — daily scrape pipeline

Existing estate (found 2026-12-11, not created new):
- Site: `~/mainefirst/maine-first-dev/` on the OptiPlex — "Maine news, picked
  by hand and by rule. Every headline links to the original source."
  RSS scorer (`scripts/fetch_feeds.py`, 7 Maine outlets, boosts/mutes in
  `config.json`) → `feed.json` → static wall (`index.html`).
- Scaffold: `~/maine-first/` — entities/counties/politicians/web dirs,
  scraper requirements, never committed, no remote.
- Facebook Page: **Maine First** — https://www.facebook.com/mainegroyper/
  (URL confirmed by Matthew 2026-12-12; site nav/footer link there).
- No `maine-first` repo under github.com/kairos-coder yet. Creating one and
  pushing is Matthew's tap, not assumed.

## Daily flow

1. **Fetch** — `scripts/daily_scrape.py` runs the RSS scorer, then reads
   signals off today's headlines (town hits: Bucksport/Bangor/Ellsworth…;
   topic hits: tax/CMP/MaineCare/lobster…).
2. **Trends** — live Google Trends via trendsmcp when `TRENDSMCP_API_KEY`
   is set (free tier 100 req/month; daily pull ≈ 30/month). Until then,
   seeded published-analysis signals, labeled as such in every queue.
3. **Draft queue** — `drafts/queue-YYYY-MM-DD.{json,md}`, up to 12 drafts,
   deduped against all previous queues. Draft = headline + source +
   question + link.
4. **Publish behind tap** — nothing auto-posts. Matthew picks/edits, then
   the draft goes to the Maine First FB page. Opportunistic politics:
   surface what Maine is already talking about; no manufactured opinion
   cadence, no invented framing in his voice.

## Run

```sh
cd ~/mainefirst/maine-first-dev
python3 scripts/daily_scrape.py
```

Scheduled daily 07:00 EST via systemd user timer `maine-first-daily`
(service + timer in `~/.config/systemd/user/` on the station).

## Doors

- FB page: Maine First (drafts target)
- Site wall: `index.html` (feed.json)
- Sister coverage link already in footer: maine-politics.github.io/home

## Hit counter (2026-12-12)

Nav shows public page hits (Abacus counter API, namespace
`kairos-coder-maine-first`, key `hits`; no account, in `nav.js`).
Local hosts — localhost, LAN `192.168.*`, tailnet `100.*`, `file://` —
read the number without incrementing it, so testing never inflates it.
Matthew's own browser on the public site: visit any page once with
`?nocount=1` to opt out (`?count=1` undoes). Counts are public and
ornamental, not analytics; a separate GoatCounter site is the upgrade
if referrers/per-page stats are wanted (the existing
`kairos-coder.goatcounter.com` is Divination's — do not mix totals).
