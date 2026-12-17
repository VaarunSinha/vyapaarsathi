"""One script to check that Vyapar Saathi works end to end with Param 2.

    export BHARATGEN_API_KEY=...            # your key; never commit it
    python3 scripts/check_param.py      # about 2-4 minutes

Steps (each prints PASS / FAIL / WARN):
  1. Settings      - API URL, model name, key present (the key itself is never printed)
  2. Connection    - embeds two texts; checks size and that vectors are not all zero
  3. Instruction   - checks whether the API uses the query instruction, and which way to send it
  4. Languages     - honey in Hindi, Tamil and Bengali should sit nearer "Natural honey" than "cement"
  5. Index         - rebuilds data/schedule.json and embeds every row (skip with --skip-index)
  6. Demo queries  - top-3 rows and the final answer for the demo items
  6b. Shop names   - everyday names in Hindi, Tamil and Bengali from the autocomplete list:
                     how often Param's top 1 and top 3 land on the line the list ties them to
  7. Eval          - runs scripts/run_eval.py --sweep and compares Param with keyword search

Options: --skip-index (reuse index/), --skip-eval, --quick (steps 1-4 only),
         --names N (items for step 6b, default 30; 0 skips it).
"""
import sys, os, time, json, subprocess, pathlib, argparse
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--skip-index", action="store_true")
ap.add_argument("--skip-eval", action="store_true")
ap.add_argument("--quick", action="store_true")
ap.add_argument("--names", type=int, default=30)
args = ap.parse_args()

from app import config
from app import param_client as pc

results = []
def report(step, ok, msg):
    tag = {True: "PASS", False: "FAIL", None: "WARN"}[ok]
    results.append((step, tag))
    print(f"[{tag}] {step}: {msg}", flush=True)

def stop():
    print("\nStopped early. Fix the FAIL above and run again.")
    summary(); sys.exit(1)

def summary():
    print("\n==== Summary ====")
    for s, t in results:
        print(f"  {t:4}  {s}")
    fails = [s for s, t in results if t == "FAIL"]
    print("\nRESULT:", "FAIL" if fails else "PASS", flush=True)

print("== Vyapar Saathi: Param 2 check ==\n")

# 1. Settings
key = "set" if config.PARAM_API_KEY else "MISSING"
ok = bool(config.PARAM_API_KEY) or "localhost" in config.PARAM_BASE_URL or "127.0.0.1" in config.PARAM_BASE_URL
report("Settings", ok, f"URL {config.PARAM_BASE_URL}, model '{config.PARAM_MODEL}', key {key}, "
       f"instruction mode '{config.INSTRUCTION_MODE}', dimensions {config.PARAM_DIMENSIONS or 'full'}")
if not ok:
    print("       Set it with: export BHARATGEN_API_KEY=<your key>   (or put BHARATGEN_API_KEY=... in .env)")
    stop()

def cos(a, b): return float(np.dot(a, b))

# 2. Connection
try:
    t0 = time.time()
    m = pc.embed_documents(["Natural honey, pre-packaged and labelled", "Portland cement"])
    dt = time.time() - t0
    ok = m.shape[0] == 2 and m.shape[1] >= 256 and np.isfinite(m).all() and abs(np.linalg.norm(m[0]) - 1) < 1e-3
    report("Connection", ok, f"2 texts -> {m.shape[1]} numbers each, {dt:.1f}s")
    if m.shape[1] not in (2048, 1024, 512, 256):
        report("Connection", None, f"size {m.shape[1]} is not one the model card lists (2048/1024/512/256); check the model name")
except pc.ParamError as e:
    report("Connection", False, str(e))
    print("       Check PARAM_BASE_URL and PARAM_MODEL against the API page in your BharatGen portal.")
    stop()

# 3. Instruction handling
q = "शहद"
honey = pc.embed_documents(["Natural honey, pre-packaged and labelled"])[0]
bare = pc.embed_query_raw(q, "none")
prefix = pc.embed_query_raw(q, "prefix")
field_ok, field = True, None
try:
    field = pc.embed_query_raw(q, "field")
except pc.ParamError as e:
    field_ok = False
    report("Instruction", None, f"the API refused the 'instruction' field ({str(e)[:120]})")
scores = {"none": cos(bare, honey), "prefix": cos(prefix, honey)}
if field_ok:
    same_as_bare = cos(field, bare) > 0.9999
    scores["field"] = cos(field, honey)
    if same_as_bare:
        report("Instruction", None, "the API ignores the 'instruction' field (same vector as no instruction)")
        field_ok = False
best = "field" if field_ok and config.INSTRUCTION_MODE == "field" else "prefix"
print("       similarity of शहद to 'Natural honey': " + ", ".join(f"{k} {v:.3f}" for k, v in scores.items()))
if best != config.INSTRUCTION_MODE:
    report("Instruction", None, f"set PARAM_INSTRUCTION_MODE={best} (in .env or your shell), then run this again. "
           "This run continues with that setting.")
    config.INSTRUCTION_MODE = best
else:
    report("Instruction", True, f"mode '{best}' works")

# 4. Languages
docs = pc.embed_documents(["Natural honey, pre-packaged and labelled", "Portland cement, aluminous cement, slag cement"])
ok_all = True
for word in ["शहद", "தேன்", "মধু", "shahad"]:
    v = pc.embed_query_raw(word)
    h, c = cos(v, docs[0]), cos(v, docs[1])
    good = h > c
    ok_all &= good
    print(f"       {word:8} honey {h:.3f}  cement {c:.3f}  {'ok' if good else 'WRONG'}")
report("Languages", ok_all, "honey query lands nearer honey than cement in all four" if ok_all else "some languages land on the wrong row")

if args.quick:
    summary(); sys.exit(0)

# 5. Index
env = dict(os.environ, PARAM_INSTRUCTION_MODE=config.INSTRUCTION_MODE)
def run(cmd):
    print("       $", " ".join(cmd), flush=True)
    return subprocess.run([sys.executable] + cmd, cwd=ROOT, env=env, capture_output=True, text=True)

if args.skip_index:
    report("Index", None, "skipped (--skip-index); using index/ as it is")
else:
    r = run(["scripts/build_dataset.py"])
    if r.returncode:
        report("Index", False, "build_dataset.py failed:\n" + r.stderr[-800:]); stop()
    print("       " + r.stdout.strip().splitlines()[-1])
    t0 = time.time()
    r = run(["scripts/build_index.py"])
    if r.returncode:
        report("Index", False, "build_index.py failed:\n" + r.stderr[-800:]); stop()
    t1 = time.time()
    r2 = run(["scripts/build_fields.py"])
    if r2.returncode:
        report("Index", False, "build_fields.py failed:\n" + r2.stderr[-800:]); stop()
    report("Index", True, f"{r.stdout.strip()} in {t1-t0:.0f}s; fields: {r2.stdout.strip().splitlines()[-1]}")

# 6. Demo queries
from app.search import Engine
try:
    eng = Engine()
except Exception as e:
    report("Demo", False, str(e)); stop()
DEMO = [  # query, expected status, expected rate, expected rows (any of), note
    ("पीतल के बर्तन", "match", 5, {"S1-417"}, "hero item: brass utensils"),
    ("chappal 800 ki", "match", 5, {"S1-392", "S2-202", "S2-203", "S2-204", "S2-205", "S2-206"}, "price rule, up to ₹2,500"),
    ("joote 3000 wale", "match", 18, {"S1-392", "S2-202", "S2-203", "S2-204", "S2-205", "S2-206"}, "price rule, above ₹2,500"),
    ("தேன்", "match", 5, {"S1-010"}, "Tamil: honey"),
    ("মধু", "match", 5, {"S1-010"}, "Bengali: honey"),
    ("शहद", "match", 5, {"S1-010"}, "Hindi: honey"),
    ("ghar ka kiraya", "not_sure", None, None, "house rent, a service: should say not sure"),
    ("पीतल के दीये", None, None, None, "brass diyas: heading unsettled, kept out of the demo"),
]
demo_ok = True
for q, want_status, want_rate, want_ids, note in DEMO:
    a = eng.search(q)
    cands = ([dict(a["row"], score=a["score"])] if a.get("row") else []) + a.get("alternatives", [])
    top = ", ".join(f"{c['id']} {c['score']:.2f}" for c in cands[:3])
    got = f"{a['status']}" + (f" {a.get('rate')}%" if a.get("rate") is not None else "")
    good = (want_status is None or a["status"] == want_status) and (want_rate is None or (a.get("rate") is not None and float(a["rate"]) == want_rate)) \
           and (want_ids is None or (a.get("row") or {}).get("id") in want_ids)
    if want_status is not None:
        demo_ok &= good
    mark = "ok " if good else "BAD"
    if want_status is None: mark = "-- "
    print(f"   {mark} {q:16} -> {got:14} top: {top}   ({note})")
report("Demo", demo_ok, "all demo items give the expected answer" if demo_ok else
       "some demo items are off: swap them or tune NO_MATCH_THRESHOLD before recording")

# 6b. Everyday names from the autocomplete list (the page answers these from the list;
# this checks that Param alone would find the same line, which is what judges' own words rely on)
if args.names > 0:
    items = [it for it in json.loads((ROOT / "data" / "autocomplete" / "everyday_names.json").read_text(encoding="utf-8"))
             if it.get("chk") == "checked"][: args.names]
    by_lang = {"Hindi": [0, 0, 0], "Tamil": [0, 0, 0], "Bengali": [0, 0, 0]}   # top1, top3, total
    misses = []
    for it in items:
        for lang, li in (("Hindi", 0), ("Tamil", 3), ("Bengali", 4)):
            name = it["n"][li]
            a = eng.search(name)
            ids = ([a["row"]["id"]] if a.get("row") else []) + [x["id"] for x in a.get("alternatives", [])]
            b = by_lang[lang]; b[2] += 1
            if ids[:1] == [it["id"]]: b[0] += 1
            if it["id"] in ids[:3]: b[1] += 1
            elif len(misses) < 10:
                misses.append(f"{name} ({it['en']}) wanted {it['id']}, got {ids[:1] or ['not sure']}")
    tot1 = sum(b[0] for b in by_lang.values()); tot3 = sum(b[1] for b in by_lang.values()); n = sum(b[2] for b in by_lang.values())
    for lang, b in by_lang.items():
        print(f"       {lang:8} top-1 {b[0]}/{b[2]}   top-3 {b[1]}/{b[2]}")
    for m in misses:
        print("       miss: " + m)
    report("Shop names", True if tot3 >= 0.7 * n else None,
           f"top-1 {tot1}/{n} ({100*tot1//max(n,1)}%), top-3 {tot3}/{n} ({100*tot3//max(n,1)}%). "
           "Names the page answers from its list don't depend on this; it shows how Param does on its own.")
else:
    report("Shop names", None, "skipped (--names 0)")

# 7. Eval
if args.skip_eval:
    report("Eval", None, "skipped")
else:
    r = run(["scripts/run_eval.py", "--sweep"])
    if r.returncode:
        report("Eval", False, "run_eval.py failed:\n" + r.stderr[-800:])
    else:
        txt = (config.EVAL_DIR / "results.md").read_text(encoding="utf-8")
        allrow = [l for l in txt.splitlines() if l.startswith("| **all**")]
        print("\n".join("       " + l for l in txt.splitlines()[2:30]))
        import re
        nums = re.findall(r"(\d+)% \(", allrow[0]) if allrow else []
        if len(nums) >= 3:
            emb, kw = int(nums[0]), int(nums[2])
            report("Eval", emb > kw, f"Param top-1 {emb}% vs keyword {kw}%. Full table and threshold sweep in eval/results.md")
        else:
            report("Eval", None, "could not read the table; open eval/results.md")

summary()
sys.exit(1 if any(t == "FAIL" for _, t in results) else 0)
