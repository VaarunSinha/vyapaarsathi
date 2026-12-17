"""Search fields: step 3 of the pipeline (transliterate, Param embed, search fields, re-rank, rules, answer).

Each official schedule line is stored as small records with separate fields, and a query is scored
against every field:
  legal   - chapter name + HSN + full official description (index/vectors.npy)
  item    - short item phrases cut from the description by plain code
            ("Nutmeg, mace and cardamoms" -> "Nutmeg", "mace", "cardamoms")
  chapter - the HS chapter name of the line (kept in the index; used by the evaluation comparisons)
  hsn     - the cleaned GST portal HSN master list (index/hsn_clean_field.*)
  name    - the 322 everyday names in data/autocomplete/everyday_names.json (Hindi, Hinglish, English,
            Tamil, Bengali), written for this project, not official text

rank_live() fuses legal + item + clean HSN + names with reciprocal rank fusion (RRF). The older field
combinations compared in evaluation/results.md live in scripts/eval_ranking.py, not here.
Build the field index with scripts/build_fields.py."""
import json, re, unicodedata
import numpy as np
from . import config
from .param_client import embed_documents

FIELDS_DIR = config.INDEX_DIR
RRF_K = 60

# ---------- cutting short item phrases from a legal line ----------
_LEAD = re.compile(r"^(?:including|includes|other than|such as|whether or not|excluding|except|"
                   r"commonly known as|known as|of|and|or|the|all|other|any|in the form of|put up in|"
                   r"for|with|without|used|being|that is|i\.e\.?|e\.g\.?)\s+", re.I)
_JUNK = re.compile(r"^(?:other|others|the like|and the like|pre-packaged and labelled|pre-packaged|labelled|"
                   r"whether or not.*|n\.e\.c\.?|nes|etc\.?|parts thereof|parts|articles thereof|"
                   r"in any form|of any kind|not elsewhere specified.*|thereof|similar articles|"
                   r"fresh|chilled|frozen|dried|whole|ground|crushed|or|and)$", re.I)

_SKIP = re.compile(r"^(?:other than|excluding|except|not |in the form of|put up|for |with |without|used|of a kind|"
                   r"being|whether|when |if |subject to|having|containing|intended)", re.I)

def item_phrases(desc, cap=14):
    """Plain code, no model: split an official description into short item phrases."""
    d = re.sub(r"\s+", " ", desc)
    pieces = re.split(r"[;,:()\[\]]|\s-\s|\.\s", d)
    out = []
    def add(p):
        p = p.strip(" .-'\"")
        for _ in range(3):
            p2 = _LEAD.sub("", p).strip()
            if p2 == p: break
            p = p2
        words = p.split()
        if not p or len(p) < 3 or len(words) > 8 or _JUNK.match(p):
            return
        if p.lower() not in (x.lower() for x in out):
            out.append(p)
    for piece in pieces:
        if _SKIP.match(piece.strip()):        # "other than industrial soap", "in the form of bars": not the item
            continue
        add(piece)
        subs = re.split(r"\s+(?:and|or|&)\s+", piece)
        if len(subs) > 1:                      # "mace and cardamoms" -> "mace", "cardamoms"
            for sub in subs:
                add(sub)
    return out[:cap] or [d[:80]]

# ---------- building the records ----------
def _chapter_name(row, chapters):
    h = row["hsn"].strip()[:2]
    return chapters.get(h, "") if h.isdigit() else ""

def build(with_names: bool = True) -> dict:
    """Embed every field once. with_names only adds the optional name records."""
    from . import index
    rows = index.load_rows()
    chapters = json.loads((config.DATA / "hs_chapters.json").read_text(encoding="utf-8"))
    recs = []
    for i, r in enumerate(rows):
        for p in item_phrases(r["description"]):
            recs.append({"row": i, "field": "item", "text": p})
    chap_names = sorted({c for c in (_chapter_name(r, chapters) for r in rows) if c})
    for c in chap_names:
        recs.append({"row": -1, "field": "chapter", "text": c})
    if with_names:
        ids = {r["id"]: i for i, r in enumerate(rows)}
        langs = ["hi", "hinglish", "en", "ta", "bn"]
        seen = set()
        for e in json.loads((config.DATA / "autocomplete" / "everyday_names.json").read_text(encoding="utf-8")):
            if e["id"] not in ids: continue
            for lang, n in zip(langs, e["n"]):
                n = n.strip()
                key = (e["id"], n.lower())
                if n and key not in seen:
                    seen.add(key)
                    recs.append({"row": ids[e["id"]], "field": "name", "lang": lang, "text": n})
    # reuse vectors for texts embedded before (same model), so a rebuild costs nothing extra
    cache = {}
    old = FIELDS_DIR / "fields.json"
    if old.exists() and (FIELDS_DIR / "fields.npy").exists():
        om = json.loads(old.read_text(encoding="utf-8"))
        if om.get("model") == config.model_tag():
            ov = np.load(FIELDS_DIR / "fields.npy")
            for rec, v in zip(om["records"], ov):
                cache[rec["text"]] = v
    texts = [r["text"] for r in recs]
    todo = sorted({t for t in texts if t not in cache})
    print(f"field records: {len(recs)} ({sum(r['field']=='item' for r in recs)} item, {len(chap_names)} chapter, "
          f"{sum(r['field']=='name' for r in recs)} name); new texts to embed: {len(todo)}", flush=True)
    if todo:
        vecs = embed_documents(todo)
        for t, v in zip(todo, vecs):
            cache[t] = v
    P = np.stack([cache[t] for t in texts]).astype(np.float32)
    np.save(FIELDS_DIR / "fields.npy", P)
    (FIELDS_DIR / "fields.json").write_text(json.dumps(
        {"model": config.model_tag(), "n_rows": len(rows), "chapters": chap_names, "records": recs},
        ensure_ascii=False), encoding="utf-8")
    return {"records": len(recs), "embedded_now": len(todo)}

class Fields:
    def __init__(self, rows, legal_vecs):
        meta = json.loads((FIELDS_DIR / "fields.json").read_text(encoding="utf-8"))
        if meta["model"] != config.model_tag() or meta["n_rows"] != len(rows):
            raise RuntimeError("Field index is out of date. Run: python scripts/build_fields.py")
        self.rows, self.legal = rows, legal_vecs
        self.P = np.load(FIELDS_DIR / "fields.npy")
        self.recs = meta["records"]
        f = np.array([r["field"] for r in self.recs])
        self.rowidx = np.array([r["row"] for r in self.recs])
        self.lang = np.array([r.get("lang", "") for r in self.recs])
        self.is_item, self.is_chap, self.is_name = f == "item", f == "chapter", f == "name"
        chapters = json.loads((config.DATA / "hs_chapters.json").read_text(encoding="utf-8"))
        cpos = {c: k for k, c in enumerate(meta["chapters"])}
        chap_rec = np.where(self.is_chap)[0]
        self.row_chap = np.array([chap_rec[cpos[c]] if (c := _chapter_name(r, chapters)) in cpos else -1 for r in rows])
        self.has_names = bool(self.is_name.any())
        self.has_hsn = False
        hj, hn = config.INDEX_DIR / "hsn_clean_field.json", config.INDEX_DIR / "hsn_clean_field.npy"
        self.hsn_penalty = 0.01   # many-codes penalty: 0.01 * log1p(HSN records per line)
        if not (hj.exists() and hn.exists()):
            raise SystemExit("No clean HSN field in src/index. Build it: python src/scripts/clean_hsn.py "
                             "path/to/HSN_SAC.xlsx && python src/scripts/build_hsn_clean.py")
        hm = json.loads(hj.read_text(encoding="utf-8"))
        if hm.get("model") == config.model_tag() and hm.get("n_rows") == len(rows):
            self.hsn_P = np.load(hn)
            pairs = [(k, i) for k, rec in enumerate(hm["records"]) for i in rec["rows"]]
            self.hsn_rec = np.array([k for k, _ in pairs], dtype=np.int64)
            self.hsn_row = np.array([i for _, i in pairs], dtype=np.int64)
            self.has_hsn = len(pairs) > 0
            self.hsn_records = hm["records"]
            self.hsn_nrec = np.bincount(self.hsn_row, minlength=len(rows)).astype(np.float32)
        else:
            raise RuntimeError("Clean HSN field was built with another model or schedule. "
                               "Run scripts/build_hsn_clean.py again.")

    def scores(self, qv, name_langs=None):
        """Per-row cosine for each field. name_langs limits which name languages count (held-out eval)."""
        n = len(self.rows)
        s = self.P @ qv
        out = {"legal": self.legal @ qv}
        item = np.full(n, -1.0, dtype=np.float32)
        np.maximum.at(item, self.rowidx[self.is_item], s[self.is_item])
        out["item"] = item
        out["chapter"] = np.where(self.row_chap >= 0, s[np.maximum(self.row_chap, 0)], -1.0)
        if self.has_hsn:
            hs = self.hsn_P @ qv
            hv = np.full(n, -1.0, dtype=np.float32)
            np.maximum.at(hv, self.hsn_row, hs[self.hsn_rec])
            if self.hsn_penalty:
                # lines covering many HSN codes win by chance; subtract a small log penalty (ranking only)
                hv = np.where(hv > -1, hv - self.hsn_penalty * np.log1p(self.hsn_nrec), hv)
            out["hsn"] = hv
        if self.has_names:
            m = self.is_name if name_langs is None else (self.is_name & np.isin(self.lang, list(name_langs)))
            nm = np.full(n, -1.0, dtype=np.float32)
            if m.any():
                np.maximum.at(nm, self.rowidx[m], s[m])
            out["name"] = nm
        return out

    def best_hsn(self, qvs, row):
        """The HSN master entry (official GST portal text) under this rate line that is closest to the
        query vectors. Shown with the answer so the user sees which HSN description matched."""
        if not self.has_hsn:
            return None
        recs = np.unique(self.hsn_rec[self.hsn_row == row])
        if not len(recs):
            return None
        sims = np.max(np.stack([self.hsn_P[recs] @ q for q in qvs]), axis=0)
        k = int(recs[int(np.argmax(sims))])
        r = self.hsn_records[k]
        return {"codes": r["codes"][:3], "text": r["text"], "score": round(float(sims.max()), 3), "rows": list(r["rows"])}

    def exact_name_rows(self, query, name_langs=None):
        """Rows whose everyday name appears as whole words in the query (names layer only)."""
        q = " " + _norm(query) + " "
        hits = set()
        for k in np.where(self.is_name)[0]:
            if name_langs is not None and self.lang[k] not in name_langs: continue
            t = _norm(self.recs[k]["text"])
            if len(t) >= 2 and (" " + t + " ") in q:
                hits.add(int(self.rowidx[k]))
        return hits

def _norm(s):
    # keep combining marks (Devanagari, Tamil and Bengali vowel signs), otherwise different words
    # collapse to the same consonants, e.g. Tamil soap and soup
    s = unicodedata.normalize("NFC", s.lower())
    s = s.replace("\u093c", "").replace("\u09bc", "")      # nukta: कालीन and क़ालीन are the same word
    s = "".join(ch if (ch.isalnum() or unicodedata.category(ch)[0] == "M" or ch.isspace()) else " " for ch in s)
    return re.sub(r"\s+", " ", s).strip()

def _rank(arr: np.ndarray, valid: np.ndarray | None = None) -> dict:
    """Row index -> rank position (0 = best), for the top 200 rows."""
    order = np.argsort(-arr, kind="stable")
    if valid is not None:
        order = [i for i in order if valid[i]]
    return {int(i): k for k, i in enumerate(order[:200])}

VARIANT_WEIGHT = 2     # the Devanagari form of a Hinglish query is fused twice
EXACT_NAME_BOOST = 10.0

def rank_live(F, sc: dict, query: str, use_names: bool = True, name_langs=None, sc_var: dict | None = None):
    """Rank schedule rows for the live pipeline: legal + item + clean HSN, fused with RRF.

    Returns (ordered row indices, confidence per row, rows hit by an exact everyday name).
    Confidence is the best cosine over the fields used; the rules layer uses it for "not sure".
    sc_var holds the scores of the Devanagari form of a Hinglish query (app/translit.py). It is an
    extra query fused with weight 2, never a replacement: Param's vectors for the Roman spelling of a
    Hindi word are mostly noise, so the Devanagari form should lead.
    """
    L, I = sc["legal"], sc["item"]
    conf = np.maximum(L, I)
    lists = [_rank(L), _rank(I)]
    if "hsn" in sc:
        H = sc["hsn"]
        lists.append(_rank(H, valid=H > -1))
        conf = np.maximum(conf, H)
    if sc_var is not None:
        for _ in range(VARIANT_WEIGHT):
            lists.append(_rank(sc_var["legal"]))
            lists.append(_rank(sc_var["item"]))
            if "hsn" in sc_var:
                lists.append(_rank(sc_var["hsn"], valid=sc_var["hsn"] > -1))
        conf = np.maximum(conf, np.maximum(sc_var["legal"], sc_var["item"]))
        if "hsn" in sc_var:
            conf = np.maximum(conf, sc_var["hsn"])
    exact = set()
    if use_names and "name" in sc:
        N = sc["name"]
        if sc_var is not None and "name" in sc_var:
            N = np.maximum(N, sc_var["name"])
        lists.append(_rank(N, valid=N > -1))
        conf = np.maximum(conf, N)
        exact = F.exact_name_rows(query, name_langs)
    fused = np.zeros(len(F.rows))
    for lst in lists:
        for i, k in lst.items():
            fused[i] += 1.0 / (RRF_K + k + 1)
    for i in exact:
        fused[i] += EXACT_NAME_BOOST
    order = [int(i) for i in np.argsort(-fused, kind="stable") if fused[i] > 0]
    F.last_fused = fused
    return order, conf, exact
