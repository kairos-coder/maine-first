# Palette recon — America First sites → Maine First preview

Recon 2026-12-11 with BrowserBowser (`~/browserBowser/scraper`, recon + computed-style probe)
on four public sites. **Palette, fonts, and layout patterns only** — no logos, imagery, or copy taken.
Preview variant: `preview.html` + `style-preview.css`. Main `index.html`/`style.css` untouched.

## What each site actually uses (computed styles)

| Site | Ground | Ink | Accent | Muted | Fonts | Layout pattern |
|---|---|---|---|---|---|---|
| nicholasjfuentes.com | `#0a0a0a` near-black, full-bleed image | `#f8f8ff` ghost | — | `#a3a3a3` | system sans | minimal uppercase nav, one hero, footer policy links |
| americafirst.plus | `#fcfbf9` warm paper | `#0d0c0c` | `#dc2626` live red | `#63615d`, surface `#eeedeb` | Octave / Rotina / Roboto Variable | media card grid, scrims, muted meta text |
| americafirstfoundation.org | `#101010` brand black + `#f5eee5` cream sections | cream on black | `#cb1414` brand red (`#850e0e` dark) | surfaces `#111`/`#131313`/`#1a1a1a` | Archivo + Roboto Mono | uppercase display headings, mono nav labels w/ letter-spacing, red CTA blocks |
| fuentes.store | `#ffffff`, tiles `#f3f3f1` | `#101010` | — | `#747474` | mono catalog + Sharp Earth | product tile grid, mono uppercase labels |

## Matched Maine First variant

- Masthead: black `#101010`, cream `#f5eee5` wordmark, **FIRST** in red `#cb1414`, 6px red rule
- Top strip + source labels + stamp: Roboto Mono, uppercase, letter-spaced (store/foundation label pattern)
- Body ground: warm paper `#fcfbf9` (americafirst.plus), ink `#0d0c0c`, muted `#63615d`/`#747474`
- Splash headline: Archivo 800 uppercase red; wall links ink → red on hover, muted when visited
- Footer: cream `#f5eee5` with black rule
- Fonts loaded: Archivo + Roboto Mono (Google Fonts); Octave/Rotina/Sharp Earth are their licensed faces, not reused
- Kept Maine: wordmark, tagline, three-column headline wall, source links, Bucksport line

## Decision for Matthew

Preview only. If the match is right, swap `preview.html`/`style-preview.css` into
`index.html`/`style.css`; if too close to the source, keep the black/cream/red but
restore pine green as the accent. Nothing auto-published beyond this preview file.
