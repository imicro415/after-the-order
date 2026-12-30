# After the Order

How the "divisive concepts" language of Executive Order 13950 (September 2020) moved into state law in 2021–2022.

**Live site:** https://main.d2fq6vfnwz121d.amplifyapp.com/

Final project for POLSC 31723, *The Politics of Rage: Conservatism, Populism, Fascism in Contemporary US Politics* (Hunter College, CUNY, Fall 2026). It's a single-page essay with interactive evidence:

- **Timeline** of the executive order, 12 state laws and 6 model bills, linked wherever two texts share a passage.
- **Version tracing** that follows one typo from a Texas bill into a national model bill and back out to other states.
- **Side-by-side comparisons** that highlight the order's wording inside each state law.
- **Map** of the 14 states examined, showing which enacted the order's "feeling" clause.

## How it works

Plain HTML, CSS and JavaScript, with no framework or build step. `site/` is the deployable site. It runs from any static host and also opens straight from the folder.

The data comes from a Python pipeline (standard library only, plus the `pdftotext` command from Poppler):

| File | Role |
|---|---|
| `pipeline/legiscan.py` | LegiScan API client. Every response is cached on disk, with a hard cap on total queries. |
| `pipeline/collect.py` | Pulls every version of each candidate law and writes `data/laws.json`. |
| `pipeline/extract.py` | Converts PDF and HTML bills to plain text. |
| `pipeline/normalize.py` | Strips page headers and boilerplate, and collapses protected-class lists ("race or sex" / "race, color, sex…"). |
| `pipeline/reuse.py` | Reuse measure: the share of the order's five-word sequences found in a text. |
| `pipeline/build_site.py` | Builds `site/data.js`. Every quotation shown on the page is checked against its source text, and the build stops if one doesn't match. |

A control bill on an unrelated topic (Texas HB 4545) scores zero against the order. Methods and caveats are explained at the end of the site.

## Rebuilding the data

```sh
python3 -m venv .venv
cp .env.example .env          # add a LegiScan API key
.venv/bin/python pipeline/collect.py
.venv/bin/python pipeline/build_site.py
```

The repository includes the executive order and the derived `data/laws.json`, but not the raw source files: LegiScan responses, saved bill versions, model-bill texts from the publishing organizations, and Wayback Machine snapshots. `collect.py` re-fetches the bill texts. The model bills and archived pages must be downloaded from the sources listed in the site's works cited.

## Sources

Bill texts come from LegiScan and the state legislatures. The executive order comes from the Federal Register. Model bills come from the National Association of Scholars, Citizens for Renewing America, the Manhattan Institute, the Goldwater Institute and ALEC, plus Internet Archive snapshots of Kurtz's model bill.
