"""General ambiguity rule: one HSN entry, several rate lines with different rates.

After ranking, the best clean-HSN entry under the top rate line is looked up (app/fields.best_hsn).
If that official entry maps to two or more rate lines whose rates differ for this query, the query
is ambiguous unless it carries a deterministic cue:
  - an exact everyday-name hit on one line, or
  - a price or engine size, when the tied lines have a condition on it, or
  - a word (also in its Devanagari form) that appears in only one of the tied lines' descriptions.
Otherwise the app shows the tied lines as a choice. No model, no item-specific lists.
"""
import re
from . import fields, rules, translit

def _words(s: str) -> set:
    out = set()
    for t in fields._norm(s).split():
        if len(t) > 1:
            out.add(t[:-1] if len(t) > 3 and t.endswith("s") and t.isascii() else t)   # chargers = charger
    return out

def cue_rows(query: str, tied: list, rows: list) -> list:
    """Tied rows whose description shares a query word that no other tied row has."""
    qt = _words(query) | _words(translit.transliterate(query) or "")
    desc = {r: _words(rows[r]["description"]) for r in tied}
    hits = []
    for r in tied:
        others = set().union(*[desc[o] for o in tied if o != r]) if len(tied) > 1 else set()
        if (qt & desc[r]) - others:
            hits.append(r)
    return hits

def condition_given(query: str, tied: list, rows: list, price=None) -> bool:
    """True when a tied line's rate depends on a price or engine size and the query gives it."""
    for r in tied:
        ct = rows[r].get("condition_type") or ""
        if ct in ("price_per_pair", "price_per_piece") and (price is not None or rules.extract_number(query) is not None):
            return True
        if ct == "engine_cc" and rules.extract_number(query, "cc") is not None:
            return True
    return False

def tied_lines(hm, top: int, rows: list, query: str, price=None) -> list:
    """The tied rows (top first) when the matched HSN entry covers lines with different rates, else []."""
    if not hm or len(hm["rows"]) < 2:
        return []
    tied = list(dict.fromkeys([top] + list(hm["rows"])))
    if len({rules._eff_rate(rows[r], query, price) for r in tied}) < 2:
        return []
    return tied
