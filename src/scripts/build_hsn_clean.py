"""Embed the cleaned HSN master (data/hsn_clean.csv, made by scripts/clean_hsn.py) as the HSN search field.

    python src/scripts/clean_hsn.py path/to/HSN_SAC.xlsx      # once: writes data/hsn_clean.csv (no model calls)
    python src/scripts/build_hsn_clean.py [--workers 8]        # embeds clean_name for codes that map to a rate line

Writes index/hsn_clean_field.json and .npy. Parts are saved in index/hsn_clean_parts/ so a stopped run resumes.
The app always uses this field."""
import csv, json, sys, time, pathlib, argparse, concurrent.futures as cf
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import numpy as np
from app import config, hsn, index
from app.param_client import embed_documents

ap = argparse.ArgumentParser()
ap.add_argument("--workers", type=int, default=4)
a = ap.parse_args()
src = config.DATA / "hsn_clean.csv"
if not src.exists():
    raise SystemExit("data/hsn_clean.csv not found. Run: python src/scripts/clean_hsn.py path/to/HSN_SAC.xlsx")
rows = index.load_rows()
table = hsn.build_prefix_table(rows)
recs = {}
for r in csv.DictReader(open(src, encoding="utf-8")):
    if len(r["code"]) < 4:
        continue
    hit = hsn.map_code(r["code"], table)
    if not hit:
        continue
    t = r["clean_name"][:300]
    e = recs.setdefault(t, {"text": t, "codes": [], "rows": set()})
    e["codes"].append(r["code"])
    e["rows"].update(hit)
texts = list(recs)
tag = config.model_tag()
parts = config.INDEX_DIR / "hsn_clean_parts"
parts.mkdir(parents=True, exist_ok=True)
cache = {}
for pj in parts.glob("*.json"):
    pm = json.loads(pj.read_text(encoding="utf-8"))
    if pm.get("model") == tag and pj.with_suffix(".npy").exists():
        cache.update(zip(pm["texts"], np.load(pj.with_suffix(".npy"))))
todo = [t for t in texts if t not in cache]
print(f"records {len(texts)}, already embedded {len(texts) - len(todo)}, to embed {len(todo)}", flush=True)
CH = config.PARAM_BATCH * 10
chunks = [todo[i:i + CH] for i in range(0, len(todo), CH)]
stamp = int(time.time())

def run(k, tx):
    v = embed_documents(tx)
    np.save(parts / f"p{stamp}_{k:04d}.npy", v.astype(np.float32))
    (parts / f"p{stamp}_{k:04d}.json").write_text(json.dumps({"model": tag, "texts": tx}, ensure_ascii=False), encoding="utf-8")
    return tx, v

t0, n = time.time(), 0
with cf.ThreadPoolExecutor(max(1, a.workers)) as ex:
    for tx, v in ex.map(lambda kv: run(*kv), enumerate(chunks)):
        cache.update(zip(tx, v))
        n += len(tx)
        print(f"  embedded {n}/{len(todo)} ({time.time() - t0:.0f}s)", flush=True)
P = np.stack([cache[t] for t in texts]).astype(np.float32)
np.save(config.INDEX_DIR / "hsn_clean_field.npy", P)
(config.INDEX_DIR / "hsn_clean_field.json").write_text(json.dumps({
    "model": tag, "n_rows": len(rows), "source": "hsn_clean.csv",
    "records": [{"text": t, "codes": recs[t]["codes"][:12], "rows": sorted(recs[t]["rows"])} for t in texts]},
    ensure_ascii=False), encoding="utf-8")
print(f"Saved index/hsn_clean_field.json and .npy: {len(texts)} records.")
