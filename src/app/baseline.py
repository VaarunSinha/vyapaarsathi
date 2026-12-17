"""Keyword baseline: plain word overlap with the official description, no model.

Shown as the "before" column in the compare view (the server adds it to each answer) and used as
the keyword row of the evaluation."""
import re
_tok = lambda s: set(re.findall(r"[a-z0-9]+", s.lower()))
STOP = {"of", "and", "the", "or", "other", "than", "whether", "not", "in", "for", "ka", "ki", "ke", "a", "all", "goods"}

def keyword_search(query: str, rows: list, k: int = 3) -> list:
    q = _tok(query) - STOP
    if not q:
        return []
    scored = []
    for r in rows:
        overlap = len(q & (_tok(r["description"] + " " + r["hsn"]) - STOP))
        if overlap:
            scored.append((overlap, r))
    scored.sort(key=lambda x: -x[0])
    return [{"id": r["id"], "hsn": r["hsn"], "description": r["description"], "rate": r["rate"]} for _, r in scored[:k]]
