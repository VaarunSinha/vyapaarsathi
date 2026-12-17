"""Evaluation only: score any field combination, to reproduce the comparison tables in evaluation/results.md.

The app itself (app/fields.py, rank_live) runs only the live pipeline: legal + item + clean HSN,
plus the everyday-names layer. This module keeps the other combinations that were compared
(legal, item, max, LI, LIC, LIK, LICK, H, LIH, LIKH, LICKH) with exactly the same code as before,
so scripts/run_eval.py reproduces the reported numbers. Letters: L legal, I item, C chapter,
K keyword, H clean HSN field.
"""
import numpy as np
from app.baseline import keyword_search
from app.fields import RRF_K

def _rank(arr, valid=None):
    order = np.argsort(-arr, kind="stable")
    if valid is not None:
        order = [i for i in order if valid[i]]
    r = {}
    for k, i in enumerate(order[:200]):
        r[int(i)] = k
    return r

VARIANT_WEIGHT = 2

def rank_rows(F, sc, query, cfg, use_names=False, name_langs=None, sc_var=None):
    """Return (ordered row indices, confidence per row, exact-hit rows). Confidence = best cosine over fields used."""
    L, I = sc["legal"], sc["item"]
    conf = np.maximum(L, I)
    lists = []
    if cfg == "legal":
        conf = L; lists = [_rank(L)]
    elif cfg == "item":
        conf = I; lists = [_rank(I)]
    elif cfg == "max":
        lists = [_rank(conf)]
    else:
        if "L" in cfg: lists.append(_rank(L))
        if "I" in cfg: lists.append(_rank(I))
        if "C" in cfg: lists.append(_rank(sc["chapter"] + 0.01 * conf))
        if "K" in cfg:
            kw = keyword_search(query, F.rows, k=30)
            pos = {r["id"]: k for k, r in enumerate(kw)}
            lists.append({i: pos[r["id"]] for i, r in enumerate(F.rows) if r["id"] in pos})
        if "H" in cfg and "hsn" in sc:
            H = sc["hsn"]
            lists.append(_rank(H, valid=H > -1))
            conf = np.maximum(conf, H)
    if sc_var is not None and cfg not in ("legal", "item", "max"):
        # Hinglish words converted to Devanagari (app/translit.py): an extra query, fused, never a replacement
        # Weight 2 (each list added twice): when a Hindi word was written in Roman script, Param's
        # vectors for the Roman spelling are mostly noise, so the Devanagari form should lead.
        # English tokens are kept in the variant, and the original query's lists stay in the fusion.
        for _ in range(VARIANT_WEIGHT):
            if "L" in cfg: lists.append(_rank(sc_var["legal"]))
            if "I" in cfg: lists.append(_rank(sc_var["item"]))
            if "C" in cfg: lists.append(_rank(sc_var["chapter"] + 0.01 * np.maximum(sc_var["legal"], sc_var["item"])))
            if "H" in cfg and "hsn" in sc_var:
                lists.append(_rank(sc_var["hsn"], valid=sc_var["hsn"] > -1))
        conf = np.maximum(conf, np.maximum(sc_var["legal"], sc_var["item"]))
        if "H" in cfg and "hsn" in sc_var:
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
        fused[i] += 10.0           # an exact everyday-name hit can't lose (names layer only)
    order = [int(i) for i in np.argsort(-fused, kind="stable") if fused[i] > 0]
    F.last_fused = fused
    return order, conf, exact
