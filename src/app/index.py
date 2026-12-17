"""Legal field index: builds and loads the Param 2 vectors of the official schedule rows.

passage_text() makes the legal passage for each row (chapter name + HSN + description).
build() embeds all rows once (scripts/build_index.py) into index/vectors.npy + meta.json.
load() reads them back and checks that the model and the schedule still match.
Plain numpy, no vector database."""
import json
import numpy as np
from . import config
from .param_client import embed_documents

def passage_text(row, chapters):
    """What gets embedded for each row: chapter name + HSN + description (+ condition words)."""
    hsn = row["hsn"]
    ch = chapters.get(hsn.strip()[:2], "") if hsn.strip()[:2].isdigit() else ""
    parts = [f"Chapter: {ch}" if ch else "", f"HSN {hsn}", row["description"]]
    return ". ".join(p for p in parts if p)

def load_rows() -> list:
    return json.loads((config.DATA / "schedule.json").read_text(encoding="utf-8"))

def build() -> dict:
    rows = load_rows()
    chapters = json.loads((config.DATA / "hs_chapters.json").read_text(encoding="utf-8"))
    texts = [passage_text(r, chapters) for r in rows]
    vecs = embed_documents(texts)
    config.INDEX_DIR.mkdir(exist_ok=True)
    np.save(config.INDEX_DIR / "vectors.npy", vecs)
    meta = {"model": config.model_tag(), "n": len(rows), "dim": int(vecs.shape[1])}
    (config.INDEX_DIR / "meta.json").write_text(json.dumps(meta, indent=1))
    (config.INDEX_DIR / "passages.json").write_text(json.dumps(texts, ensure_ascii=False, indent=0), encoding="utf-8")
    return meta

def load():
    rows = load_rows()
    if not (config.INDEX_DIR / "vectors.npy").exists():
        raise SystemExit("No index found in src/index. Build it first: python scripts/build_index.py "
                         "(see README). It needs BHARATGEN_API_KEY.")
    vecs = np.load(config.INDEX_DIR / "vectors.npy")
    meta = json.loads((config.INDEX_DIR / "meta.json").read_text())
    if meta["n"] != len(rows):
        raise RuntimeError("Index is out of date with data/schedule.json. Run scripts/build_index.py.")
    if meta["model"] != config.model_tag():
        raise RuntimeError(f"Index was built with {meta['model']}, but the settings now say {config.model_tag()}. "
                           "Run scripts/build_index.py again.")
    return rows, vecs, meta
