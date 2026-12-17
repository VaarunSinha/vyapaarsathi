"""Compare search configs on eval/queries.jsonl and pick the best one that uses only the official schedule.
Writes evaluation/results.md.
Usage: python src/scripts/run_eval.py [--hsn]
  --hsn  also score configs with the HSN master list field (built with scripts/clean_hsn.py and scripts/build_hsn_clean.py)

Honesty notes printed in the report:
- The main result uses only fields cut from the official schedule (legal text, item phrases, chapter, keyword).
- The everyday-names layer is reported separately. Many eval queries also appear in that list, so its
  full number is inflated; the held-out line indexes only Hindi, Hinglish and English names and scores
  Tamil and Bengali queries, which that layer never saw.
- The config is picked on these same 93 queries, so treat the winner's number as slightly optimistic."""
import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import numpy as np
from app.search import Engine
from app.param_client import embed_query
from eval_ranking import rank_rows
from app import rules, config, translit

ROOT = pathlib.Path(__file__).resolve().parent.parent
qs = [json.loads(l) for l in (config.EVAL_DIR / "queries.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
eng = Engine()
F, rows = eng.F, eng.rows
ids = [r["id"] for r in rows]
names_vocab = set()
if F.has_names:
    names_vocab = {F.recs[k]["text"].strip().lower() for k in np.where(F.is_name)[0]}

SCHEDULE_CONFIGS = ["legal", "item", "max", "LI", "LIC", "LIK", "LICK"]
HSN_CONFIGS = ["H", "LIH", "LIKH", "LICKH"]
if "--hsn" in sys.argv:
    if not F.has_hsn:
        raise SystemExit("No HSN field found. Build it first: python src/scripts/clean_hsn.py path/to/HSN_SAC.xlsx, then python src/scripts/build_hsn_clean.py")
    SCHEDULE_CONFIGS = SCHEDULE_CONFIGS + HSN_CONFIGS
pos = [q for q in qs if q["gold"] != "NONE"]
neg = [q for q in qs if q["gold"] == "NONE"]

cache = {}
def scores(q):
    if q["q"] not in cache:
        cache[q["q"]] = F.scores(embed_query(rules.clean_query(q["q"])))
    return cache[q["q"]]
vcache = {}
def var_scores(q, name_langs=None):
    """Scores for the Devanagari variant of a Hinglish query (app/translit.py), or None."""
    v = translit.variant(rules.clean_query(q["q"]))
    if not v: return None
    key = (v, tuple(sorted(name_langs)) if name_langs else None)
    if key not in vcache:
        vcache[key] = F.scores(embed_query(v), name_langs)
    return vcache[key]

def run(cfg, use_names=False, name_langs=None, subset=None):
    out = []
    for q in (subset or qs):
        sc = scores(q) if name_langs is None else F.scores(embed_query(rules.clean_query(q["q"])), name_langs)
        order, conf, exact = rank_rows(F, sc, q["q"], cfg, use_names, name_langs, var_scores(q, name_langs))
        top = [ids[i] for i in order[:3]]
        golds = {q["gold"], *q.get("alt_gold", [])}
        c = [float(conf[i]) for i in order[:2]] + [0.0, 0.0]
        rec = {"q": q["q"], "lang": q["lang"], "gold": q["gold"], "top": top, "c1": c[0], "c2": c[1],
               "exact": bool(order) and order[0] in exact,
               "rates_differ": len(order) > 1 and float(rows[order[0]]["rate"]) != float(rows[order[1]]["rate"])}
        if q["gold"] != "NONE":
            rec["p1"] = bool(top) and top[0] in golds
            rec["p3"] = bool(golds & set(top))
        out.append(rec)
    return out

def pct(xs):
    xs = [x for x in xs if x is not None]
    return f"{100*sum(xs)/len(xs):.0f}% ({sum(xs)}/{len(xs)})" if xs else "-"
def acc(res, key): return sum(r[key] for r in res if key in r) / max(1, sum(key in r for r in res))

L = [f"# Evaluation\n\nModel: **{eng.meta['model']}**  ·  rows: {eng.meta['n']}  ·  queries: {len(qs)} "
     f"·  Hinglish transliteration: on "
     f"({len(pos)} in scope, {len(neg)} out of scope)\n"]

# 1. schedule-only configs
L.append("## Main result: official schedule only (no everyday-names list)\n")
L.append("| Config | Fields used | Top-1 | Top-3 |\n|---|---|---|---|")
desc = {"legal": "legal text (first run)", "item": "item phrases cut from the legal text", "max": "best of legal and item",
        "LI": "legal + item (fused)", "LIC": "legal + item + chapter", "LIK": "legal + item + keyword",
        "LICK": "legal + item + chapter + keyword", "H": "HSN master list only",
        "LIH": "legal + item + HSN list", "LIKH": "legal + item + keyword + HSN list",
        "LICKH": "legal + item + chapter + keyword + HSN list"}
results = {}
for cfg in SCHEDULE_CONFIGS:
    res = run(cfg, subset=pos)
    results[cfg] = res
    L.append(f"| {cfg} | {desc[cfg]} | {pct([r['p1'] for r in res])} | {pct([r['p3'] for r in res])} |")
best = max(SCHEDULE_CONFIGS, key=lambda c: (acc(results[c], "p3"), acc(results[c], "p1")))
if "--hsn" in sys.argv:
    b0 = max([c for c in SCHEDULE_CONFIGS if "H" not in c], key=lambda c: (acc(results[c], "p3"), acc(results[c], "p1")))
    b1 = max(HSN_CONFIGS, key=lambda c: (acc(results[c], "p3"), acc(results[c], "p1")))
    L.append(f"\nWithout the HSN list, best is **{b0}**: top-1 {pct([r['p1'] for r in results[b0]])}, top-3 {pct([r['p3'] for r in results[b0]])}. "
             f"With it, best is **{b1}**: top-1 {pct([r['p1'] for r in results[b1]])}, top-3 {pct([r['p3'] for r in results[b1]])}. "
             "The HSN list is the GST portal's own official text, so it counts as schedule-only.")
L.append(f"\nPicked **{best}** (best top-3, then top-1). It was picked on these same queries, so its number is slightly optimistic.\n")

# per-language table for the picked config, in the old format (check_param.py reads the **all** row)
res = results[best]
kwres = {}
for q in pos:
    kw = [r["id"] for r in eng.keyword(q["q"])]
    kwres[q["q"]] = bool(kw) and kw[0] in {q["gold"], *q.get("alt_gold", [])}
L.append("| Language | Embedding top-1 | Embedding top-3 | Keyword top-1 |\n|---|---|---|---|")
for lang in sorted({r["lang"] for r in res}):
    sub = [r for r in res if r["lang"] == lang]
    L.append(f"| {lang} | {pct([r['p1'] for r in sub])} | {pct([r['p3'] for r in sub])} | {pct([kwres[r['q']] for r in sub])} |")
L.append(f"| **all** | **{pct([r['p1'] for r in res])}** | **{pct([r['p3'] for r in res])}** | **{pct([kwres[r['q']] for r in res])}** |\n")

# 2. floor and margin for the picked config
full = run(best)
P_, N_ = [r for r in full if r["gold"] != "NONE"], [r for r in full if r["gold"] == "NONE"]
L.append("## When to say not sure, and when to show choices\n")
L.append("Floor: below this best cosine, the app says not sure. Margin: if the top two are this close and their rates differ, "
         "the app shows 3 choices instead of one answer. A choice list counts as right if the right line is in it.\n")
L.append("| Floor | Out-of-scope refused | In-scope wrongly refused |\n|---|---|---|")
floors = np.round(np.arange(0.0, 0.81, 0.05), 2)
for t in floors:
    L.append(f"| {t:.2f} | {sum(r['c1'] < t for r in N_)}/{len(N_)} | {sum(r['c1'] < t for r in P_)}/{len(P_)} |")
ok_floors = [t for t in floors if sum(r["c1"] < t for r in P_) <= max(1, len(P_) // 50)]
floor = float(max(ok_floors)) if ok_floors else 0.0
L.append(f"\nPicked floor **{floor:.2f}**: the highest that wrongly refuses at most 2% of in-scope queries. "
         f"With only {len(N_)} out-of-scope queries, the refusal number is a weak signal.\n")
L.append("| Margin | Right answer shown first | Shown as 3 choices, right one in them | Wrong |\n|---|---|---|---|")
best_m, best_val = 0.0, -1
for m in (0.0, 0.005, 0.01, 0.015, 0.02, 0.03, 0.05):
    direct = choose = wrong = 0
    for r in P_:
        if r["c1"] < floor and not r["exact"]:
            wrong += 1; continue
        if not r["exact"] and r["rates_differ"] and abs(r["c1"] - r["c2"]) < m:
            if r["p3"]: choose += 1
            else: wrong += 1
        elif r["p1"]: direct += 1
        else: wrong += 1
    L.append(f"| {m:.3f} | {direct} | {choose} | {wrong} |")
    val = direct + choose - 0.25 * choose        # a choice list is good, a direct answer is better
    if val > best_val + 1e-9:
        best_m, best_val = m, val
L.append(f"\nPicked margin **{best_m:.3f}**.\n")

# 3. optional names layer
if F.has_names:
    L.append("## Optional product layer: everyday-names list (not official text)\n")
    overlap = sum(q["q"].strip().lower() in names_vocab for q in pos)
    nfull = run(best, use_names=True, subset=pos)
    L.append(f"{overlap} of {len(pos)} eval queries appear word for word in the names list, so this full number is inflated.\n")
    L.append("| Setup | Queries | Top-1 | Top-3 |\n|---|---|---|---|")
    L.append(f"| {best} + all names | all {len(pos)} | {pct([r['p1'] for r in nfull])} | {pct([r['p3'] for r in nfull])} |")
    tb = [q for q in pos if q["lang"] in ("ta", "bn")]
    base_tb = run(best, subset=tb)
    ho = run(best, use_names=True, name_langs={"hi", "hinglish", "en"}, subset=tb)
    L.append(f"| {best}, schedule only | Tamil + Bengali ({len(tb)}) | {pct([r['p1'] for r in base_tb])} | {pct([r['p3'] for r in base_tb])} |")
    L.append(f"| {best} + Hindi/Hinglish/English names only (held out) | Tamil + Bengali ({len(tb)}) | {pct([r['p1'] for r in ho])} | {pct([r['p3'] for r in ho])} |")
    L.append("\nThe held-out line is the honest test of the names layer: the Tamil and Bengali words were never indexed.\n")

L.append("## Misses (picked config, schedule only)\n")
for r in results[best]:
    if not r["p1"]:
        L.append(f"- `{r['q']}` ({r['lang']}): gold {r['gold']}, got {r['top']}")

setting = {"config": best, "floor": floor, "margin": best_m, "use_names": False}
if "--write-config" in sys.argv:
    L.append("\n--write-config was given, but the app no longer reads index/search_config.json; it always uses the live setup.")
else:
    L.append(f"\nBest schedule-only setting on this run: {setting}. The app itself always uses the live setup "
             "(legal + item + clean HSN, names layer, re-ranker).")
(config.EVAL_DIR / "results.md").write_text("\n".join(L), encoding="utf-8")
print("\n".join(L[:40]))
