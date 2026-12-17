"""Re-ranker: step 4 of the pipeline. Deterministic, no model.

Pipeline: transliterate (translit) -> Param 2 embed (param_client) -> search fields (fields) -> re-rank (rerank) -> rules (rules) -> answer (search).
Re-orders the top 10 fused candidates with a phonetic match on Roman tokens and the price/engine
condition as a tie breaker:
score = min-max normalised fused score + 0.5 * phonetic + 0.2 * condition.
Rows with an exact everyday-name hit are put back in front by search.py."""
import csv, json, re, collections, unicodedata
import numpy as np
from . import config, rules, fields, hsn

W_PHON, W_COND, K = 0.5, 0.2, 10
_docs = None

def _toks(s):
    s = unicodedata.normalize('NFKC', s.lower())
    return [t for t in re.findall(r"[\w\u0900-\u097F]+", s) if len(t) > 1 and not t.isdigit()]

def _phon(w):
    w = w.lower()
    for a, b in (('ph', 'f'), ('sh', 's'), ('ch', 'c'), ('kh', 'k'), ('gh', 'g'), ('th', 't'), ('dh', 'd'), ('bh', 'b'),
                 ('z', 'j'), ('w', 'v'), ('ee', 'i'), ('oo', 'u'), ('aa', 'a')):
        w = w.replace(a, b)
    w = re.sub(r'(.)\1+', r'\1', w)
    return w[0] + re.sub(r'[aeiouy]', '', w[1:]) if w else w

def _build(rows):
    table = hsn.build_prefix_table(rows)
    by_row = collections.defaultdict(list)
    p = config.DATA / 'hsn_clean.csv'
    if p.exists():
        for r in csv.DictReader(open(p, encoding='utf-8')):
            if len(r['code']) < 4: continue
            for i in hsn.map_code(r['code'], table):
                by_row[i].append(r['clean_name'] + ' ' + r['parent_path'])
    chapters = json.loads((config.DATA / 'hs_chapters.json').read_text(encoding='utf-8'))
    docs = []
    for i, r in enumerate(rows):
        t = r['description'] + ' ' + ' '.join(fields.item_phrases(r['description'])) + ' ' + (fields._chapter_name(r, chapters) or '')
        t += ' ' + ' '.join(by_row[i][:60])
        docs.append(_toks(t))
    return docs

def rerank(rows: list, order: list, fused, query: str) -> list:
    """Returns the re-ordered list."""
    global _docs
    if len(order) < 2:
        return order
    if _docs is None or len(_docs) != len(rows):
        _docs = _build(rows)
    cand = order[:K]
    roman = _toks(rules.clean_query(query))
    fr = np.array([fused[i] for i in cand], dtype=float); fr = (fr - fr.min()) / (np.ptp(fr) + 1e-9)
    ph = []
    for i in cand:
        ds = {_phon(x) for x in _docs[i] if x.isascii()}
        ph.append(sum(1 for x in roman if x.isascii() and _phon(x) in ds) / len(roman) if roman else 0.0)
    ph = np.array(ph); ph = (ph - ph.min()) / (np.ptp(ph) + 1e-9) if np.ptp(ph) > 0 else ph * 0
    sc = []
    for n, i in enumerate(cand):
        cd = 0.0
        if rows[i].get('condition_type'):
            try:
                _, _, needs = rules.apply_condition(rows[i], query, None); cd = 0.0 if needs else 1.0
            except Exception:
                pass
        sc.append(fr[n] + W_PHON * ph[n] + W_COND * cd)
    o = sorted(range(len(cand)), key=lambda n: -sc[n])
    return [cand[n] for n in o] + order[K:]
