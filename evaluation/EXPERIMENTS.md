# Experiment notes

These are notes on what we tried, what failed and what we learned. Every model run below used real Param 2 Embedding through the BharatGen API, on 93 test queries (91 in scope, 2 out of scope) in Hindi, Hinglish, Bengali, Tamil and English.

## 1. Baseline: keyword search
Plain keyword matching got the right rate line first for only 10% of queries (9/91). For Hindi, Bengali and Tamil script it got 0%. Exact words aren't enough for multilingual shop-floor queries, which is why we use embeddings.

## 2. Legal schedule text only
The first Param run embedded only the legal text of the GST rate schedule. The very first run got 33% top-1 and 52% top-3 (see `param-run-prepatch.md`), and the re-run in the config sweep got 34% and 52%. The legal wording is long and clause-heavy, so it doesn't look much like how a shopkeeper describes an item.

## 2b. Similarity floor alone didn't work
On the first run, a plain similarity cut-off didn't separate in-scope from out-of-scope queries below 0.50. So the app also uses a margin rule: when the top two results are close and their rates differ, it shows 3 choices instead of one answer. The price and engine-size rules were right on 5 of 5 cases.

## 3. Field combinations on the schedule
We tried embedding different fields of each rate line and fusing the scores:

| Config | Fields | Top-1 | Top-3 |
|---|---|---|---|
| legal | legal text | 34% | 52% |
| item | item phrases cut from the legal text | 38% | 49% |
| LI | legal + item (fused) | 43% | 65% |
| LIC | legal + item + chapter | 26% | 49% |
| LIK | legal + item + keyword | 42% | 63% |
| LICK | legal + item + chapter + keyword | 30% | 56% |

Lesson: adding the chapter title hurt badly. Chapter names are broad ("Dairy produce; birds' eggs; natural honey...") and pull unrelated items together.

## 4. Hindi transliteration for Hinglish
Queries typed in Roman-script Hindi ("shahad", "agarbatti") matched poorly. We added deterministic transliteration that applies only to Hindi words, so English words are never touched. Hinglish top-3 went from 56% to 62%.

## 5. The official HSN master list (failed first attempt)
We downloaded the GST portal's HSN master Excel (21,936 goods codes) to search through the government's own item names. It's an easier place to search than the legal schedule text.

| Config | Top-1 | Top-3 |
|---|---|---|
| H (HSN list only) | 18% | 31% |
| LIH | 38% | 63% |
| LIKH | 41% | 63% |

On the first attempt it didn't help. When we looked at the data, we found out why:
- Many rows contain the whole chapter-to-item path joined with `~`. One example is a milk powder row whose text begins "DAIRY PRODUCE; BIRDS' EGGS; NATURAL HONEY...". That's why a milk powder code came up for a honey search.
- The text contains spreadsheet artifacts (`_x000D_`, line breaks), with ALL CAPS mixed with sentence case.
- Some codes lost their leading zero (`40210` next to `040210`).
- Many leaves just say "Other", which means nothing without their parent.

So the noise was in the data, not the model.

## 6. Cleaning the HSN data
We cleaned every row of the HSN master and deleted none: 21,935 rows went in and 21,935 came out (`src/scripts/clean_hsn.py`, output `src/data/hsn_clean.csv`, report `src/data/hsn_clean_report.md`). The original text of each row is kept next to its clean name.

| Fix | Rows |
|---|---|
| ALL CAPS changed to sentence case | 20,414 |
| "Other" leaves given their parent's text | 4,052 |
| Qualifier leaves ("Of cotton") given their heading's text | 2,162 |
| "HEADING - OTHER - LEAF" text split, keeping the leaf as the name | 1,233 |
| Spreadsheet artifacts removed | 35 |
| Parent paths joined with `~` split into their own field | 28 |
| Blank "-" text filled from the parent | 20 |
| Duplicate codes flagged (kept) | 14 |
| Missing leading zeros restored | 5 |

Coverage after cleaning: 812 of 815 rate lines can be reached from an HSN code. The 3 left over (S1-472, S1-515, S1-516) say "Any chapter" in the schedule, so no single HSN code maps to them.

Re-embedding and re-testing on the cleaned names comes next.

## Sample misses we are tracking
- `shahad ka packet` (Hinglish, honey): not in the top 3
- `शहद` (Hindi, honey): ranked 2nd
- `মধু` (Bengali, honey): not in the top 3
- `घी` (Hindi, ghee): ranked 2nd
- `agarbatti`, `अगरबत्ती`: ranked 2nd and 3rd
- `ধূপকাঠি` (Bengali, agarbatti): not in the top 3

## Weakest language
Tamil is the weakest, at 27% top-1 and 40% top-3.

## 7. Clean HSN re-embed

Real Param 2 run, stand-in off, 91 in-scope queries, 17 Dec 2026.
The cleaned HSN master (src/data/hsn_clean.csv, no rows dropped) was embedded using clean_name only, for codes of 4 or more digits that map to a rate line, deduplicated by text: 11,987 texts in 198 s with 8 parallel workers.
That field was fused (RRF) with the LI schedule search. The Hinglish query and its Devanagari transliteration are both embedded, and the transliterated lists get weight 2.

| Setup | Top-1 | Top-3 | hi | hinglish | ta | bn | en |
|---|---|---|---|---|---|---|---|
| LI baseline (no HSN) | 43% (39) | 65% (59) | 48% / 79% | 44% / 62% | 27% / 40% | 38% / 62% | 67% / 67% |
| LI + clean HSN, weight 1 | 43% (39) | 64% (58) | 45% / 67% | 47% / 66% | 20% / 47% | 50% / 75% | 67% / 67% |
| LI + clean HSN, weight 2 | 38% (35) | 60% (55) | 42% / 64% | 41% / 59% | 20% / 47% | 38% / 75% | 67% / 67% |
| LI + clean HSN, weight 1, penalty 0.01 x log(1 + HSN records per line) | 45% (41) | 65% (59) | 45% / 73% | 50% / 66% | 27% / 40% | 62% / 75% | 33% / 67% |

Language cells are top-1 / top-3.
The penalty row was picked from 8 settings tried on these same queries, so its 2 extra top-1 hits are within tuning noise.
Clean HSN helps Hinglish and Bengali but costs Hindi, mostly because rate lines that cover many HSN codes win by chance (the penalty is an attempt to correct that).
Decision: the app config was not switched. The gain is too small and was tuned on the test set.

## 8. Checkpoint 2 ideas (real Param 2, 91 in scope queries)

Halves A and B split each language in two. Split check: tune on one half, report the other.

| Idea | Top-1 | Top-3 | Note |
|---|---|---|---|
| LI baseline | 43% | 65% | halves A 45/64, B 41/66 |
| 1. Hierarchy voting, 4 digit heading | 40% | 57% | failed |
| 1. Hierarchy voting, 6 digit | 41% | 60% | failed |
| 2. clean_name plus parent context as second field | 44% | 65% | no real gain |
| Clean HSN max, weight 1, penalty 0.01 (now in the app) | 45% | 65% | small gain, tuned on these queries |
| 3. Query without the retrieval instruction, LI | 34% | 52% | clearly failed; the instruction helps |
| 4. Multi query with lowercased and normalised variants, LI | 43% | 65% | no change (lowercasing rarely changes the text) |
| LI without transliteration | 41% | 64% | transliteration helps a little |

Demo trio, clean HSN setup: शहद gives Natural honey first; घी gives ghee (S1-007) first; agarbatti gives S1-250 first.

## 9. Deterministic re-ranker (no model)

Param retrieves the top 10 rate lines; rules re-rank them: BM25 token overlap, trigram free fuzzy ratio (Levenshtein), a simple phonetic key for Roman tokens, 4 digit heading voting among the top 10, and the price or engine condition as a tie breaker. Score = normalised Param fused score + weighted features, features min max normalised within the 10.

| Retrieval | Top-10 recall (ceiling) | Before: top-1 / top-3 | Re-ranked, held-out halves | Re-ranked, best on all (optimistic) |
|---|---|---|---|---|
| LI | 73/91 (80%) | 39 / 59 | tune A test B: 20/44 and 30/44 (before 18, 29); tune B test A: 22/47 and 31/47 (before 21, 30) | 42 / 61 |
| LI + clean HSN | 77/91 (85%) | 41 / 59 | tune A test B: 21/44 and 30/44 (before 21, 32); tune B test A: 20/47 and 27/47 (before 20, 27) | 42 / 63 |

The re-ranker adds about 2 to 3 queries at best, and on clean HSN one held-out half got worse on top-3.
Even a perfect re-ranker of the top 10 could reach only 80% top-3 with LI and 85% with clean HSN, so 80 to 90% top-3 needs better retrieval, not only re-ranking.
Not wired into the app.

## 10. Checkpoint 3 options (real Param 2, 91 in scope queries)

Numbers are top-1 / top-3 / top-5 in percent. The names layer embeddings are kept in a separate copy; the app index was restored unchanged.
58 of 91 eval queries appear word for word in the everyday names list, and 75 of 91 contain their gold row's everyday name in their own language, so the full names numbers are inflated.
The honest held-out test indexes only Hindi, Hinglish and English names and is judged on the Tamil and Bengali queries.

| Setup | All 91 | Tamil + Bengali (23) | hi | hinglish |
|---|---|---|---|---|
| Current app: LI + clean HSN (schedule only) | 45 / 65 / 74 | 39 / 52 / 61 | 45 / 73 / 85 | 50 / 66 / 72 |
| Current + re-ranker (phonetic + condition) | 46 / 67 / 75 | 39 / 52 / 61 | 45 / 73 / 85 | 50 / 72 / 75 |
| + names layer, all names (labelled, inflated) | 89 / 96 / 98 | 83 / 96 / 100 | 91 / 97 / 97 | 91 / 94 / 97 |
| + names layer, held out (hi/hinglish/en names only) | 81 / 90 / 91 | 52 / 74 / 74 | 91 / 97 / 97 | 91 / 94 / 97 |
| names + clean HSN + re-ranker (inflated) | 91 / 97 / 98 | 83 / 96 / 100 | 91 / 97 / 97 | 97 / 97 / 97 |
| held-out names + clean HSN + re-ranker | 84 / 91 / 91 | 52 / 74 / 74 | 91 / 97 / 97 | 97 / 97 / 97 |

Per category, current app: groceries and staples 34 queries 53 / 71 / 76; packaged or labelled goods 12 queries 50 / 58 / 67; household and other 45 queries 38 / 62 / 73.
The app config was not changed.

Live since 17 Dec 2026, 19:32 IST: names layer (all names) + LI + clean HSN + deterministic re-ranker (phonetic 0.5, condition 0.2). App path on 91 queries: top-1 82, top-3 88, top-5 89. Previous LIH clean setup is backed up in /workspace/param-project/backup_before_names_1931 (copy search_config.json, fields.json, fields.npy, search.py, fields.py back to restore).

## 11. General ambiguity rule, scope rules and judge test (17 Dec 2026, 20:00 to 20:25 IST)

At 8:00 PM IST four judge misses were fixed with labelled manual names (soap in five languages, and "sarson ka tel"). At 8:12 PM IST Vaarun asked that soap not be hardcoded. The item-specific manual names were removed. src/data/manual_additions.json now holds only two scope rules.

General ambiguity rule (src/app/ambiguity.py, no model, no item lists):
- After ranking, take the best clean-HSN entry under the top rate line (the official GST portal text).
- If that entry maps to two or more rate lines whose rates differ for this query, the query is ambiguous, unless it has a deterministic cue:
  - an exact everyday-name hit on one line (so "nahane ka sabun" stays 5% and "kapde ka sabun" stays 18%);
  - a price or engine size, when a tied line has a condition on it;
  - a word, also in its Devanagari form, that appears in only one tied line's description (English plural s ignored, so chargers equals charger).
- Otherwise the app shows the tied lines as a choice with their rates.
- This generalises the earlier tied-HSN rule, which also required the HSN score to be at least the top line's confidence. That extra condition stopped plain soap from asking.

Result: sabun, साबुन, சோப்பு, সাবান and soap all show the choice between toilet soap 5% (S1-251) and other soap 18% (S2-066).

sarson ka tel: without its manual name it returns sunflower oil (S1-089) first and mustard oil (S1-091) second. Both are 5%. No general fix was added.

Scope rules kept and labelled (not item answers):
- Services and rent: a phrase list (kiraya, किराया, rent, insurance, haircut, recharge and similar) answers not sure, "This looks like a service or rent, not goods."
- Cars: "car", "cars", "motor car" answer not sure, "Cars with petrol or diesel engines are not in this rate schedule." Queries that say electric, fuel cell, toy, parts and similar are not caught.

App path, 91 in-scope queries, top-1 / top-3 / top-5:

| Setup | All 91 | Tamil + Bengali (23) | Held out all 91 | Held out Tamil + Bengali |
|---|---|---|---|---|
| Before (live since 19:32) | 82 / 88 / 89 | 19 / 22 / 23 | 74 / 83 / 83 | 12 / 17 / 17 |
| Normaliser fix + labelled manual names | 88 / 89 / 89 | 23 / 23 / 23 | 78 / 83 / 83 | 14 / 17 / 17 |
| Normaliser fix + general ambiguity rule, no manual names (now live) | 84 / 89 / 89 | 21 / 23 / 23 | 74 / 83 / 83 | 12 / 17 / 17 |

The top-1 drop is mostly the three soap queries, which are now a choice with the gold line in the list, plus sarson ka tel. Answer level now: 81 right matches, 4 wrong matches, 4 eval queries shown as a choice with the gold line in the list (साबुन, சோப்பு, সাবান, basmati chawal 5 kg packet), 2 footwear queries asking for the price, and both out-of-scope queries refused.

The page now shows the server's explanation when the answer is not sure with no choices (services, cars, input without letters).

## 12. Services check from the SAC services list (tried, not shipped) and constants

Tried at 8:18 PM IST: replace the labelled services and rent phrase list with the GST portal services list (HSN_SAC.xlsx, sheet SAC_MSTR, 681 rows). The sheet was cleaned like the HSN master and embedded with Param 2 into a separate index. Rule: if the best SAC match beats the best goods match (legal, item, clean HSN and names), say it looks like a service.

Best SAC score minus best goods score:

| Query | Difference |
|---|---|
| car insurance premium | +0.179 |
| haircut service | +0.131 |
| rent | +0.127 |
| insurance | +0.103 |
| ghar ka kiraya | +0.052 |
| kiraya | +0.025 |
| doctor fees | +0.010 |
| doctor ki fees | -0.011 |
| mobile recharge | -0.015 (also -0.083 against the best goods match including names) |
| haircut | -0.097 |
| car 1500cc | -0.096 |
| closest goods query: रसोई गैस सिलेंडर | -0.002 |

A margin of 0 catches ghar ka kiraya but not mobile recharge, one of the two out-of-scope eval queries. Any margin low enough to catch mobile recharge also flags the goods query रसोई गैस सिलेंडर as a service. So the simple SAC comparison does not keep the services examples refused without false flags, and the labelled phrase list stays. The SAC files and build script were moved to /workspace/param-project/removed_from_repo/.

The car rule stays as the labelled rule: car 1500cc matches services text worse than goods (difference -0.096), and it matches motorcycles above the 0.6 floor.

Constants (hsn penalty 0.01, re-ranker 0.5 / 0.2, floor 0.6, margin 0.03) are unchanged, as Vaarun said at 8:20 PM IST that tuning numbers are fine. The split check was skipped.

App path now, 91 in-scope queries: top-1 / top-3 / top-5 84 / 89 / 89, held out 74 / 83 / 83. 4 eval queries are shown as a choice. No goods query is flagged as a service.
