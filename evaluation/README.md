# Evaluation

- `queries.jsonl`: 93 test queries in Hindi, Hinglish, Tamil, Bengali and English, each with the correct schedule row ("gold"), plus price-rule and out-of-scope cases. 91 are in scope.
- `results.md`: written by `python src/scripts/run_eval.py --hsn`. It compares the search configs against plain keyword search, by language, and shows the not-sure sweep and the misses. These are ranking comparisons, not the live app.
- `by_language.md`: written by `python src/scripts/eval_by_lang.py --out evaluation/by_language.md`. See the note below.
- `EXPERIMENTS.md`: the log of what was tried, including the experiments that failed or were not shipped. Judges: start here for the history.
- `param-run-prepatch.md`: the first real Param 2 run, before field search was added. Kept for honesty.

## Results of the live app (app path, 91 in-scope queries, top-1 / top-3 / top-5)

| Measure | Result |
|---|---|
| **Held out** (only Hindi, Hinglish and English names indexed) | **74 / 83 / 83** |
| Held out, Tamil + Bengali only (23) | 12 / 17 / 17 |
| Full set, all names | 84 / 89 / 89 (inflated, see below) |
| Full set, Tamil + Bengali (23) | 21 / 23 / 23 |

58 of the 91 eval queries appear in the everyday-names list, so the full-set number is inflated. The held-out number is the fair one.

Answer level: 81 right, 4 wrong (गेहूं का आटा पैकेट, sarson ka tel, रसोई गैस सिलेंडर, pital ka lota), 4 shown as a choice with the gold line in the list (साबुन, சோப்பு, সাবান, basmati chawal 5 kg packet), 2 footwear queries asking for the price, and both out-of-scope queries refused.

Unit tests: 7 of 7 pass. Median search latency about 0.03 s.

Note: `by_language.md` was written before the general ambiguity rule replaced the labelled manual names, so its names-layer lines (88 / 89 / 89, held out 78 / 83 / 83) are from that earlier setup. The current numbers are in `EXPERIMENTS.md`, sections 11 and 12.

## Rules for the numbers we quote

1. Lead with the held-out result, and say the full-set number is inflated.
2. Report the schedule-only number (no everyday-names list) next to it.
3. The tuning constants were picked on these same queries, so the numbers are slightly optimistic.
