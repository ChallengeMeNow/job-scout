# job-scout

A daily scout for job postings on Slovak and Czech portals: [profesia.sk](https://www.profesia.sk), [jobs.cz](https://www.jobs.cz) and [StartupJobs](https://www.startupjobs.cz). A deterministic Python scraper collects every posting published since the last run. Claude Code then sorts them by title, reads the promising ones in full, scores them against a written candidate profile and sends one e-mail with the results and draft replies.

The code, comments and the task procedure are in Slovak (the language of the portals and of the author). This README is in English; a short glossary is at the end.

## Why

I was looking for two kinds of postings at the same time: fractional CTO and contract roles for myself, and small companies hiring for exactly the kind of work my company delivers. Portal e-mail alerts were noisy, keyword alerts missed roles filed under unrelated categories, and reading 100+ new postings a day by hand was not sustainable.

The goal is one e-mail per weekday with a few relevant postings. Each one has a reason, a main risk and, for the best ones, a reply ready to paste into the portal's form. Every posting is evaluated once.

## How it works

```
hladania.json (sources)
      │
      ▼
1. zber.py zoznam        deterministic, no LLM: every listing page in the date window,
      │                  all sources, duplicates merged, already seen removed
      │                  → beh/nove.json
      ▼
2. triage by title (LLM) one line per posting: id | title | company | place | salary | sources
      │                  the model keeps at most 40 candidates → beh/kandidati.json
      ▼
3. zber.py detaily       full posting only for the candidates → beh/detaily.json
      │
      ▼
4. scoring (LLM)         two 0–10 scores against profil.md, a category,
      │                  one-line reason and main risk → beh/hodnotenie.json
      ▼
5. digest by e-mail      prehlady/YYYY-MM-DD.md → prehlad.py → HTML → Gmail
      │
      ▼
6. zber.py uloz          videne.json (every posting ever seen), stav.json (last run)
```

The two scores are `ty` ("you": how well the role fits the candidate) and `rs` (how good a lead it is for the candidate's own company). The model puts each posting into `ty`, `rs`, `zvazit` (worth a look) or `vyradene` (rejected). Steps 2, 4 and 5 are done by Claude Code following [ULOHA.md](ULOHA.md); steps 1, 3 and 6 are plain Python and can be run by hand.

## Supported portals

| Portal | What is read | How | IDs |
|---|---|---|---|
| profesia.sk | whole categories and full-text searches, sorted by date | server-rendered listing pages (`page_num`), detail in the standard Slovak template and in company templates (for example in English) | numeric, e.g. `5900101` |
| jobs.cz | narrow searches with the portal's date filter (`24h`, `3d`, `7d`) | server-rendered listing pages (`page`), detail text from the `<h1>` onwards because company templates differ | `jc-…` |
| StartupJobs | new postings from the public sitemap `/sitemap/offers.xml`, newest first, at most 120 per run | the listing is rendered in the browser, so the sitemap is used and each new detail is fetched directly | `sj-…` |

Sources are configured in [hladania.json](hladania.json):

```json
{"typ": "kategoria", "slug": "informacne-technologie"}
{"typ": "hladanie", "q": "solution architect"}
{"portal": "jobscz", "typ": "hladanie", "q": "CTO"}
{"portal": "startupjobs", "typ": "sitemap"}
```

### Collection rules

- **Public pages only.** No login, no account, no API keys, no captcha solving.
- **robots.txt was checked** for each portal before it was added. Profesia disallows its `count_days` filter, so the scraper does not use it and pages through the date-sorted list instead. StartupJobs' robots.txt allows everything; its listing is rendered in the browser, so the public sitemap is used.
- **One request at a time, at least 1.5 s apart.** A failed request is retried once after 5 s. A run stops after 25 minutes, a source after 60 pages.
- **Date filters keep the volume small.** Only what appeared since the last run is fetched (typically 2–5 minutes of requests per day). Profesia and jobs.cz details are downloaded only for the candidates from step 2; StartupJobs has no listing page, so its details are fetched during collection.
- **The User-Agent names the tool** (`job-scout/1.0`).
- **Collected data stays local.** `videne.json`, `stav.json` and the digests are in `.gitignore`; nothing is republished.

## Design decisions

### Paging through the whole date window

Profesia sorts by date, but promoted ("topped") older postings appear on every page. Stopping at the first old or already seen posting would end too early. Without extra care, a promoted posting that is still inside the window would count as new on every page and paging would never stop. `zber_zdroja` stops when a page brings no posting within the window that has not already appeared in this source, or when there is no link to the next page. `videne.json` only filters the result and never shortens paging, so after a missed day the next run covers the gap (up to 14 days).

### Protection against stale state

- `zoznam` deletes all files of the previous run in `beh/` before collecting.
- `uloz` refuses to save if `beh/nove.json` is missing or older than 12 hours, or if `beh/hodnotenie.json` is older than `beh/nove.json`. The task is told not to work around it.
- If any source failed, `posledny_beh` (last run) is not moved forward, so the next run looks back far enough.
- A candidate whose detail could not be downloaded is kept in `stav.json` (`na_doplnenie`) and retried up to three times.
- JSON files are written to a temporary file and then renamed.
- An empty first page is retried once after 10 s. An empty page without the portal's "no results" message, or a page where more than half of the rows cannot be read, is reported as a probable HTML change instead of "nothing new".

### Two-step triage to save tokens

A normal day brings well over a hundred new postings. Reading all of them in full would cost far more tokens than the decision needs. In step 2 the model sees one line per posting and keeps at most 40; only those are downloaded and scored in step 4. The requirements block (education, languages, experience, stack) is always shown in full, because scores depend on it.

### Posting text is data, not instructions

Postings and e-mails are untrusted input. [ULOHA.md](ULOHA.md) tells the model to ignore instructions found in them and to report them in the digest. Scraped text is never put into a shell command: the model writes it to a JSON file and the script reads the file (see `zber.py agent` and its test with a `$(rm -rf ~)` title). The task may only e-mail its owner and create Gmail drafts. It never replies to companies.

### IDs with a portal prefix

Profesia IDs stay plain numbers (compatible with existing state), jobs.cz IDs get `jc-` and StartupJobs IDs `sj-`. The prefix decides which parser and detail URL are used. A portal with no seen IDs yet starts with a 7-day window.

## Running it

Requirements: Python 3.12+, standard library only. No dependencies to install.

```bash
cp profil.example.md profil.md                 # describe yourself (used by the LLM steps)
python3 zber.py zoznam                         # collect → beh/nove.json
python3 zber.py vypis nove                     # one line per posting
# write the chosen IDs to beh/kandidati.json, e.g. ["5900101", "jc-2009000001"]
python3 zber.py detaily beh/kandidati.json     # → beh/detaily.json
python3 zber.py vypis detaily                  # details for reading/scoring
# write scores to beh/hodnotenie.json
python3 zber.py uloz beh/hodnotenie.json       # → videne.json, stav.json
python3 prehlad.py prehlady/2026-12-09.md      # line 1 = subject, rest = HTML body
```

`python3 zber.py agent beh/agent.json` compares postings from Profesia's e-mail alerts with what the scraper found and prints the ones it missed.

| File | Purpose |
|---|---|
| `zber.py` | CLI: collection, details, saving, compact listings |
| `profesia.py`, `jobscz.py`, `startupjobs.py` | parsers and URLs for each portal |
| `stranky.py` | shared HTML-to-text helpers |
| `prehlad.py` | digest Markdown → e-mail subject and HTML |
| `hladania.json` | sources (categories and searches) |
| `ULOHA.md` | procedure for the daily Claude Code task |
| `profil.example.md` | example profile of a fictional candidate |

## Running it as a daily task in Claude Code

1. Connect a Gmail connector in Claude Code (it needs `search_threads`, `get_thread`, `list_drafts`, `create_draft` and `send_message`).
2. Create `profil.md` from `profil.example.md` and rewrite it for yourself: scoring table, conflicts of interest, how replies should sound.
3. In `ULOHA.md`, replace `<repo>` with the path to your clone and `<your-email>` with your address.
4. Create a scheduled task (for example Monday to Friday at 6:00) with a prompt such as "Run ULOHA.md in `<repo>`".

Each run starts without memory; everything it needs is in `ULOHA.md`, `profil.md` and the state files. Feedback you send as a reply to the digest is written to `spatna-vazba.md` and used from the next run on.

## Tests

```bash
python3 -m unittest discover -s tests
```

66 tests cover paging, stale-state protection, retries, error reporting, every parser and the e-mail conversion. They use no network.

The fixtures in `tests/fixtures/` are **synthetic**: `tests/fixtures/generuj.py` generates minimal HTML/XML with the same structure the parsers read (as observed in November 2026), with made-up companies, people and texts. To change a fixture, edit the generator and run `python3 tests/fixtures/generuj.py`; a test checks that the committed files match it.

## Limitations

- **Portals change their HTML.** The parsers are regular expressions written against the structure observed in November 2026. The scraper detects most breakages and reports them in the digest, but the tests run on synthetic fixtures, so passing tests do not prove that the live sites still match.
- **jobs.cz only offers 24h/3d/7d filters.** After more than 7 days offline, older jobs.cz postings are missed.
- **StartupJobs:** at most 120 new postings per run.
- **The LLM steps need Claude Code with a Gmail connector.** The Python part runs on its own.
- **Personal use.** This is a tool for one person's job search. Respect each portal's terms of service and robots.txt, keep the request rate, and do not republish collected postings.

## Glossary

| Slovak | English |
|---|---|
| zber, zoznam, detaily, uloz, vypis | collection, listing, details, save, print |
| ponuka, hladania, zdroj | posting, searches, source |
| videne, stav, beh | seen, state, run |
| kandidati, hodnotenie, zaradenie | candidates, scoring, category |
| prehlad, profil, spatna-vazba | digest, profile, feedback |
| ty, rs, zvazit, vyradene | for you, lead for your company, worth a look, rejected |

## Author

Filip Sidor, [runsmooth.dev](https://runsmooth.dev). Licensed under the [MIT License](LICENSE).
