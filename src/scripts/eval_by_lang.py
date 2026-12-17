"""Per-language top-1 / top-3 for keyword, schedule-only, and the optional names layer (plus its held-out line).
Uses the live app setup.
Usage: python src/scripts/eval_by_lang.py [--out evaluation/by_language.md]
"""
import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app.search import Engine
from app import search
from app import config

qs = [json.loads(l) for l in (config.EVAL_DIR / "queries.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
pos = [q for q in qs if q["gold"] != "NONE"]
eng = Engine()
ids = [r["id"] for r in eng.rows]
cfg = search.CONFIG
langs = sorted({q["lang"] for q in pos})

def hits(q, top):
    g = {q["gold"], *q.get("alt_gold", [])}
    return (bool(top) and top[0] in g, bool(g & set(top[:3])), bool(g & set(top[:5])))

def score(fn):
    out = {}
    for q in pos:
        out[q["q"]] = hits(q, fn(q))
    return out

setups = {
    "Keyword": score(lambda q: [r["id"] for r in eng.keyword(q["q"])]),
    f"Param {cfg}, schedule only": score(lambda q: [ids[i] for i in eng.ranked(q["q"], use_names=False)[0][:5]]),
}
if eng.F.has_names:
    setups[f"Param {cfg} + names layer"] = score(lambda q: [ids[i] for i in eng.ranked(q["q"], use_names=True)[0][:5]])
    setups[f"Param {cfg} + hi/hinglish/en names (held out for ta, bn)"] = score(
        lambda q: [ids[i] for i in eng.ranked(q["q"], use_names=True, name_langs={"hi", "hinglish", "en"})[0][:5]])

def cell(res, lang, k):
    sub = [res[q["q"]][k] for q in pos if lang in (None, q["lang"])]
    return f"{100*sum(sub)/len(sub):.0f}% ({sum(sub)}/{len(sub)})"

L = [f"Model {eng.meta['model']} · config {cfg} · clean HSN · re-ranker on · Hinglish transliteration on · {len(pos)} in-scope queries\n",
     "| Setup | " + " | ".join(f"{l} top-1 / 3 / 5" for l in langs) + " | all top-1 / 3 / 5 |",
     "|---|" + "---|" * (len(langs) + 1)]
for name, res in setups.items():
    L.append(f"| {name} | " + " | ".join(f"{cell(res,l,0)} / {cell(res,l,1)} / {cell(res,l,2)}" for l in langs) + f" | {cell(res,None,0)} / {cell(res,None,1)} / {cell(res,None,2)} |")
L.append("\nHeld-out line: only its ta and bn columns are a fair test (those names were never indexed).")
txt = "\n".join(L)
print(txt)
if "--out" in sys.argv:
    pathlib.Path(sys.argv[sys.argv.index("--out") + 1]).write_text(txt + "\n", encoding="utf-8")
