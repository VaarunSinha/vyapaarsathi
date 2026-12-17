# Vyapar Saathi (व्यापार साथी)

**Find the right GST rate for any item, typed the way you say it.**

A small shopkeeper types an item in Hindi, Hinglish, Tamil, Bengali or English ("शहद", "chappal 800 ki", "தேன்", "மধু") and gets the GST rate, the HSN code and the exact line of the official rate schedule it comes from. If the rate depends on price, it asks for the price. If the item is ambiguous ("sabun": bath soap 5% or other soap 18%?), it asks instead of guessing. "Poora bill" takes a whole messy bill and works out the GST line by line.

**Who it's for:** India's 1.51 crore GST-registered sellers, most of them small shops, who today look up rates in English-only HSN search tools, ask a CA, or guess.

Built for the BharatGen Embeddathon.

## Only one AI model

The only AI model this product calls is **BharatGen's Param 2 Embedding** (`param2-embedding` on the event API). Everything else is plain, deterministic code: transliteration, rank fusion, the re-ranker, price and engine rules, the ambiguity rule and the citation.

The API key is read only from the environment variable `BHARATGEN_API_KEY` (or a repo-root `.env` file, which is gitignored). See `.env.example`. Never commit the key.

### Every model call

All calls go through `src/app/param_client.py` and nothing else talks to a model.

| # | Where it's called | What is embedded | When |
|---|---|---|---|
| 1 | `src/app/index.py` | each schedule row (chapter title + HSN + legal description) | once, `build_index.py` |
| 2 | `src/app/fields.py` | short fields per row: item phrases cut from the legal line, chapter names, and the everyday-names list | once, `build_fields.py` |
| 3 | `src/scripts/build_hsn_clean.py` | the cleaned descriptions from the official HSN master list, each pointing to its rate line | once, `build_hsn_clean.py` |
| 4 | `src/app/search.py` | the shopkeeper's query, prices stripped, with the instruction "Retrieve text based on user query."; plus its Devanagari form when the query has Hindi words in Roman letters | once per new search (cached in `src/index/query_cache.json`) |
| 5 | `src/scripts/run_eval.py`, `eval_by_lang.py` | each test query | evaluation only |
| 6 | `src/scripts/check_param.py` | a few fixed test strings | connection check only |

Read-aloud on `/compare.html` uses the phone's built-in text-to-speech, which the rules allow for accessibility.

## How it works

1. **Data.** The GST rate notification (Notification 9/2025-Central Tax (Rate): all of Schedule I and Schedule II rows 1 to 269) plus a few everyday and electronics rows from secondary sources, 815 rows in all, is in `src/data/schedule.json`. Secondary rows are marked and the app says they are not yet checked.
2. **Clean HSN data.** The GST portal's HSN master list (`HSN_SAC.xlsx`, about 21,900 rows) is cleaned by `src/scripts/clean_hsn.py` into `src/data/hsn_clean.csv`. Cleaning fixes text only: no row or code is deleted. `src/scripts/build_hsn_clean.py` embeds it into the clean HSN field.
3. **Transliterate.** Hindi words typed in Roman letters are converted to Devanagari by a fixed word list (`src/app/translit.py`, Hindi only, no model). The converted text is an extra query, never a replacement, so English queries are not changed.
4. **Embed.** Param 2 embeds the query.
5. **Search fields.** The query is scored against the legal text and item phrases of each schedule line, the clean HSN field, and the everyday-names layer (322 everyday names in 5 languages, written for this project, not official text). The rankings are fused with reciprocal rank fusion. An exact everyday-name hit is ranked first.
6. **Re-rank.** A deterministic re-ranker reorders the top 10 using a phonetic match on Roman letters and the price or engine condition.
7. **Rules.** Plain code applies price and engine-size conditions, flags packaged-only rows, and asks for a choice when the top two lines are close with different rates.
8. **General ambiguity rule.** If the best clean-HSN entry under the top line maps to several rate lines with different rates, and the query has no cue that picks one (an exact everyday name, a price or engine size, or a word found in only one of the lines), the app shows those lines as a choice. This is how "sabun" asks bath soap 5% or other soap 18%.
9. **Scope rules (labelled).** `src/data/manual_additions.json` holds two hand-written rules: a phrase list for services and rent ("ghar ka kiraya"), and a rule for petrol or diesel cars, which are not in this rate schedule. Both answer "not sure" with a reason.
10. **Answer.** The answer carries the rate, HSN, schedule line and a citation to the notification. When the answer is "not sure" with no choices, the page shows the server's reason.

More in `extra/docs/architecture.md`.

## How to run

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
export BHARATGEN_API_KEY=...                      # or copy .env.example to .env and fill it in
python src/scripts/check_param.py --quick         # is the API reachable?
cd src && python -m app.server                    # the built index is included, so this runs right away
```

To rebuild the index from scratch (only needed if the data changes):

```bash
python src/scripts/build_index.py                 # legal field, 815 rows
python src/scripts/build_fields.py                # item, chapter and everyday-names fields
python src/scripts/clean_hsn.py src/data/raw/HSN_SAC.xlsx   # writes src/data/hsn_clean.csv (already included)
python src/scripts/build_hsn_clean.py             # clean HSN field
cd src && python -m app.server                    # http://localhost:8080 (PORT=8081 to change)
```

The GST portal's HSN master list (`src/data/raw/HSN_SAC.xlsx`) and the rate notification (`src/data/raw/notification.pdf` and its text, `notification.txt`) are included. `src/data/hsn_clean.csv` is built from the Excel file and is also included, so `clean_hsn.py` only needs to run again if you start from a new download.

Evaluation:

```bash
python src/scripts/run_eval.py --hsn               # writes evaluation/results.md (config comparison)
python src/scripts/eval_by_lang.py --out evaluation/by_language.md
cd src && python -m unittest discover -s tests    # 7 transliteration tests
```

Pages: `/` landing, `/app/` the app (installable as a PWA on phones), `/compare.html` side by side with keyword search.

## Results

91 in-scope test queries in 5 languages, real Param 2 run, app path (top-1 / top-3 / top-5):

- **Held out: 74 / 83 / 83.** Only Hindi, Hinglish and English everyday names are indexed, so the Tamil and Bengali queries are a fair test of the names layer.
- Full set: 84 / 89 / 89. This is inflated, because 58 of the 91 eval queries appear word for word in the everyday-names list.
- Schedule only, without the names layer: 46% top-1, 67% top-3 (42 and 61 of 91). Keyword search: 10% top-1.
- Answer level: 81 right, 4 wrong, 4 shown as a choice (the right line is in the list each time), 2 asking for the price, and both out-of-scope queries refused.
- Unit tests: 7 of 7 pass. Median search latency about 0.03 s.

Experiments that did not work, and the steps that led here, are in `evaluation/EXPERIMENTS.md`.

## Languages tested

Hindi, Hinglish (Hindi in Latin letters), Tamil, Bengali, English.

## Credits

- Model: BharatGen Param 2 Embedding.
- Data: Notification 9/2025-Central Tax (Rate), 17 Sep 2025; everyday and electronics rows (C06 to C38) from the GST Council FAQ, ClearTax and PIB summaries, marked as secondary; HSN master list from the GST portal.

## Known gaps

- Schedule II from row 270, Schedules III to VII and the nil-rated list are not in the data yet.
- Electronics and the other C-rows come from secondary summaries and are not checked against the notification.
- The Tamil and Bengali everyday names have not been checked by a native speaker.
- "sarson ka tel" returns sunflower oil first and mustard oil second (both 5%).
- The services and rent check and the car rule are hand-written phrase lists, labelled in `src/data/manual_additions.json`.
- Illustrations of Meena: made for this project.
- Design: Yukti's visual style.
