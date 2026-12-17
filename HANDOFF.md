# HANDOFF: Vyapar Saathi for the BharatGen Embeddathon

Notes for anyone picking up this repo. The Param 2 API key comes from the environment variable `BHARATGEN_API_KEY` or a repo-root `.env` (gitignored).

## 1. What this is

Vyapar Saathi is a GST rate finder for small Indian shopkeepers. They type an item in Hindi, Hinglish, Tamil, Bengali or English and get the GST rate, HSN code and the exact line of the official schedule. Story: Meena runs a kirana and chappal shop; the landing page tells it in 7 illustrations (`extra/story-images/`).

## 2. Rules to keep

1. **Param 2 Embedding is the only AI model.** Every model call goes through `src/app/param_client.py`. Don't add another model, LLM, translation API or speech model. If you add a call, list it in the README's "Every model call" table.
2. **The key never enters the repo.** Code reads it only from `BHARATGEN_API_KEY`. Don't print it, log it or write it to any file.
3. **Never cache `/api`.** The service worker (`src/app/static/app/sw.js`) caches only the static shell. Bump its cache name if you change shell files.
4. **Honest numbers.** Lead with the held-out result (74 / 83 / 83). Say that 58 of the 91 eval queries appear in the everyday-names list, so the full-set 84 / 89 / 89 is inflated. Report the schedule-only number next to it.
5. **Label hand-written rules.** `src/data/manual_additions.json` holds only the services and rent phrase list and the petrol or diesel car rule. Keep them labelled, and don't add item-specific answers.
6. **Clean HSN data keeps every row.** `src/scripts/clean_hsn.py` must not delete rows or codes.
7. **Don't change the frontend's look** unless something is broken.

## 3. File map

```
README.md            what it does, how to run, every model call, results
HANDOFF.md           this file
.env.example         variable names only
requirements.txt     numpy, openpyxl
src/
  app/
    config.py         settings; loads repo-root .env
    param_client.py   the only place that calls Param 2: embed_documents(), embed_query(); batching, retry, cache
    index.py          embeds each schedule row (legal field)
    fields.py         search fields (legal, item, chapter, clean HSN, names); rank_live() fuses legal + item + clean HSN + names
    hsn.py            reads the HSN master list, maps HSN codes to rate rows by longest prefix
    translit.py       Hinglish to Devanagari, fixed word list
    rerank.py         deterministic re-ranker over the top 10
    ambiguity.py      general ambiguity rule
    manual.py         labelled scope rules from data/manual_additions.json
    rules.py          price and engine-size rules, query cleaning, bill parsing, decide()
    search.py         Engine: the pipeline from query to answer; fixed live setup
    baseline.py       keyword search (the comparison baseline)
    server.py         python -m app.server (run from src/): / landing, /app/ PWA, /compare.html, /api/search, /api/health
    static/           index.html (landing), app/ (PWA), img/, fonts/, compare.html
  scripts/
    check_param.py    API check (--quick for steps 1 to 4 only)
    build_index.py    embeds schedule rows into src/index/
    build_fields.py   embeds item, chapter and everyday-names fields (--no-names leaves names out)
    clean_hsn.py      HSN_SAC.xlsx to src/data/hsn_clean.csv (no model calls)
    build_hsn_clean.py embeds the clean HSN field (--workers, default 4)
    run_eval.py       scores comparison configs vs keyword, writes evaluation/results.md (--hsn adds HSN configs)
    eval_by_lang.py   per-language table (--out evaluation/by_language.md)
    eval_ranking.py   comparison ranker used only by the evaluation
    build_dataset.py, parse_notification_pdf.py, build_names.py   data preparation (already run)
  tests/test_translit.py   7 unit tests
  data/              schedule.json/csv (815 rows), hs_chapters.json, hsn_clean.csv, hsn_clean_report.md, manual_additions.json, autocomplete/, raw/
  index/             built by the scripts, gitignored
evaluation/          queries.jsonl (93 queries, 5 languages), results.md, by_language.md, EXPERIMENTS.md, param-run-prepatch.md
extra/               docs/, story-images/ (Meena 1 to 7), app-screens/
```

## 4. Commands, in order

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
export BHARATGEN_API_KEY=...             # or copy .env.example to .env and fill it in

python src/scripts/check_param.py --quick
python src/scripts/build_index.py
python src/scripts/build_fields.py
python src/scripts/clean_hsn.py /path/to/HSN_SAC.xlsx   # only if rebuilding; src/data/hsn_clean.csv is included
python src/scripts/build_hsn_clean.py

python src/scripts/run_eval.py --hsn
python src/scripts/eval_by_lang.py --out evaluation/by_language.md
cd src && python -m unittest discover -s tests
cd src && python -m app.server           # http://localhost:8080 ; PORT=xxxx to change
```

Check `/api/health` shows `param2-embedding`. Try: शहद, chappal 800 ki, chappal 3200, தேன், sabun, nahane ka sabun, ghar ka kiraya, car 1500cc, and a whole bill like "शहद 250, chappal 3200 wali".

## 5. Where things stand

- Held out: 74 / 83 / 83 (top-1 / top-3 / top-5). Full set: 84 / 89 / 89, inflated because 58 of 91 eval queries appear in the names list.
- Answer level: 81 right, 4 wrong, 4 choices with the right line in the list, 2 price asks, 2 out-of-scope refused.
- Unit tests: 7 of 7. Median latency about 0.03 s.
- Failed experiments and the steps that led here: `evaluation/EXPERIMENTS.md`.
- Known gaps: Schedule II from row 270, Schedules III to VII and the nil-rated list are not in the data. The C-rows come from secondary summaries and are unverified. Tamil and Bengali everyday names are not checked by a native speaker. "sarson ka tel" returns sunflower oil first and mustard oil second (both 5%).

## 6. If you change the search

- Re-run the app-path evaluation and the unit tests, and report held-out numbers, not only the full set.
- Don't tune on single queries, edit the gold labels to match outputs, or drop hard queries.
- If you add a hand-written rule, put it in `src/data/manual_additions.json` and label it.

## 7. Submission checklist (from bharatgen.com/events/embeddathon/submissions)

Repo
- [ ] Public GitHub repo with this layout: README.md, .env.example, .gitignore (lists .env), requirements.txt, src/, evaluation/, extra/.
- [ ] No `.env`, no key, no `src/index/`, no `.xlsx` in the repo. Search the history for the key before pushing.
- [ ] README: what it does and for whom, how to run, every model call, results, languages tested, credits.
- [ ] evaluation/: queries, results from a real Param 2 run, keyword comparison.
- [ ] extra/: deck PDF or link, story images, app screens; optional demo video.

Live demo (optional but preferred)
- [ ] Deployed with the key set as a server environment variable, never in the code.
- [ ] Opens in a private browser window. /api/health shows the real model.
- [ ] Note: the shared event API may stop after the event. Say in the README how long the demo will work.

Presentation
- [ ] Deck link (Google Slides or Drive) set to "Anyone with the link", or a PPT/PDF in the repo. Deck source: https://claude.ai/artifact/V7XgKdktZnRaHokS3hu1sU

Form fields (Vaarun fills these in himself; do not fill or submit the form)
- Project name: Vyapar Saathi. Use case with an example. What it does in 2 to 3 lines. Who it's for. Future vision (plastic-ban and ISI-mark checks, more schedules, voice input when allowed).
- GitHub link, languages tested (Hindi, Hinglish, Tamil, Bengali, English), live demo link, presentation link.
- The API key used, solo or team details, Techfest IDs, names, contact details, background, in person or online, age.
- Two declarations: that Param 2 Embedding is the only AI model and the README lists every call, and that BharatGen's judging decision is final. These are his to tick.
