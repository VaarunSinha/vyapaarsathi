# Vyapar Saathi: architecture

One model, BharatGen's Param 2 Embedding, does all the matching. Everything after that is plain, checkable code.

```
shopkeeper types   clean_query()        translit.variant()        Param 2 embed       search fields
"chappal 800 ki" > strip price, cc   >  Hindi in Roman letters >  query (+ Devanagari > legal + item + clean HSN
                                        to Devanagari              form if any)         + everyday names, RRF
                                                                                             |
answer card  <  scope rules  <  general ambiguity rule  <  rules.decide()  <  re-ranker (top 10)
rate, HSN, S.No, citation       labelled phrase lists     choice instead of guess   floor 0.6, margin 0.03
```

## The pipeline, step by step (`src/app/search.py`)

1. **Clean.** `rules.clean_query` strips prices and engine sizes (`800 ki`, `₹2,999`, `150cc`, Devanagari digits) before embedding. Input is trimmed to 200 characters. Blank input returns "empty"; input with no letters returns "not sure" asking for an item name.
2. **Transliterate.** `translit.variant` turns Hindi words in Roman letters into Devanagari with a fixed word list (Hindi only, no model). If it produces something different, that text is embedded too and fused as an extra query.
3. **Embed.** Param 2 embeds the query, with the instruction "Retrieve text based on user query."
4. **Search fields.** `fields.rank_live` scores the query against the legal text and item phrases of each schedule line, the clean HSN field (with a small length penalty), and the everyday-names layer, and fuses the rankings with reciprocal rank fusion. An exact everyday-name hit is ranked first. If one everyday word hits several lines with different rates, the app shows them as a choice.
5. **Re-rank.** `rerank.py` reorders the top 10 with a phonetic match on Roman letters and the price or engine condition. No model.
6. **Rules.** `rules.decide` applies price and engine-size conditions, flags packaged-only rows, says "not sure" when the best score is below the floor (0.60), and asks for a choice when the top two lines are within the margin (0.03) and have different rates. These constants are fixed in `search.py`.
7. **General ambiguity rule.** `ambiguity.py` looks at the best clean-HSN entry under the top line. If that entry maps to rate lines with different rates, and the query has no cue that picks one (an exact everyday name on one line, a price or engine size when a tied line has a condition, or a word found in only one tied line's description), the app shows the tied lines as a choice. Plain "sabun", "साबुन", "சோப்பு", "সাবান" and "soap" get the choice between toilet soap 5% and other soap 18%. "nahane ka sabun" and "kapde ka sabun" are exact everyday names, so they get one answer.
8. **Scope rules, labelled.** `manual.py` reads `src/data/manual_additions.json`, which holds only two hand-written rules: a phrase list for services and rent (`not_goods`), and a rule for petrol or diesel cars (`not_covered`). Both answer "not sure" with a reason.
9. **Answer.** The answer carries the rate, HSN, schedule line, S. No. and a citation to the notification. Secondary rows say they are not yet checked. When the answer is "not sure" with no choices, the page shows the server's reason (for example "This looks like a service or rent, not goods.").

## Where Param 2 is called

| # | Where | What is embedded | When |
|---|---|---|---|
| 1 | `app/index.py` | each schedule row: chapter title, HSN, official description | once, `build_index.py` |
| 2 | `app/fields.py` | item phrases, chapter names, everyday names | once, `build_fields.py` |
| 3 | `scripts/build_hsn_clean.py` | cleaned HSN descriptions from `data/hsn_clean.csv` | once, `build_hsn_clean.py` |
| 4 | `app/search.py` | the cleaned query, plus its Devanagari form for Hinglish | once per new search, cached in `src/index/query_cache.json` |
| 5 | `scripts/run_eval.py`, `eval_by_lang.py`, `check_param.py` | test queries and fixed test strings | evaluation and checks only |

There are no other model calls. No LLM, no translation API, no OCR. Read-aloud on `/compare.html` uses the phone's own text-to-speech.

## Data

- `src/data/schedule.json` (815 rows): `id, schedule, sno, hsn, description, rate, condition_type, threshold, rate_above, packaged_only, truncated, source, verified, note`.
  - `S1-001` to `S1-516`: all of Schedule I (5%) of Notification 9/2025-Central Tax (Rate).
  - `S2-001` to `S2-269`: Schedule II (18%) up to row 269.
  - Rows `C06` to `C38`: everyday and electronics rows from secondary summaries (GST Council FAQ, ClearTax, PIB). Marked as not checked against the notification.
- `src/data/hsn_clean.csv`: the cleaned GST portal HSN master list, 21,935 rows, no rows or codes deleted. See `HSN.md`.
- `src/data/autocomplete/everyday_names.json`: 322 everyday names in Hindi, Hinglish, English, Tamil and Bengali, written for this project, not official text.
- `src/data/manual_additions.json`: the two labelled scope rules.
- `src/data/hs_chapters.json`: HS chapter titles added to each row.

## Index (built by the scripts, gitignored)

Plain numpy in `src/index/`: `vectors.npy`, `passages.json`, `meta.json` (legal field), `fields.json` and `fields.npy` (item, chapter and names fields), `hsn_clean_field.json` and `.npy` (clean HSN field), and `query_cache.json`. No vector database is needed.

## Serving

`python -m app.server` from `src/` serves the landing page, the app at `/app/`, `/compare.html`, `/api/search` and `/api/health`. The port comes from `PORT` (default 8080). `/api` responses are sent with `Cache-Control: no-store`, and the service worker caches only the static shell. The API key is read only from `BHARATGEN_API_KEY` (or a repo-root `.env`).
