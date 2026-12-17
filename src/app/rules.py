"""Rules: step 5 of the pipeline. Everything after retrieval is plain code, no model.

Pipeline: transliterate (translit) -> Param 2 embed (param_client) -> search fields (fields) -> re-rank (rerank) -> rules (rules) -> answer (search).
- reads a price or engine size from the query (Latin or Devanagari digits)
- applies a row's price condition (e.g. footwear up to Rs 2,500 per pair: 5%, above: 18%)
- flags rows that apply only when pre-packaged and labelled
- decides match / ask_price / not_sure and writes the citation"""
import re
from . import config

_DEV = str.maketrans("०१२३४५६७८९", "0123456789")

def extract_number(query, unit=None):
    q = query.translate(_DEV).lower().replace(",", "")
    if unit == "cc":
        m = re.search(r"(\d{2,4})\s*cc", q)
        return float(m.group(1)) if m else None
    # price: "₹800", "rs 800", "800 ki", "800 rupaye", "800 wala"; ignore "5 kg", "150cc"
    m = re.search(r"(?:₹|rs\.?\s*|inr\s*)(\d+(?:\.\d+)?)", q)
    if m:
        return float(m.group(1))
    for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-zऀ-ॿ]*)", q):
        unit_word = m.group(2)
        if unit_word in ("kg", "g", "gm", "gram", "l", "ltr", "litre", "ml", "cc", "inch", "pcs"):
            continue
        return float(m.group(1))
    return None

_PRICE_WORDS = r"(?:₹|rs\.?|inr|rupaye|rupees?|रुपये|रुपए|ki|ka|ke|wala|wale|wali|vala|vale|ka\s+hai)"

def clean_query(query: str) -> str:
    """Strip the price or engine size before embedding, so the number doesn't pull the search.
    'chappal 800 ki' -> 'chappal'; 'motorcycle 150cc' -> 'motorcycle'. Keeps the original if nothing is left."""
    q = query.translate(_DEV)
    q2 = re.sub(r"\d+(?:[.,]\d+)*\s*cc\b", " ", q, flags=re.I)
    q2 = re.sub(r"(?:₹|rs\.?\s*|inr\s*)?\d+(?:[.,]\d+)*(?:\s+" + _PRICE_WORDS + r")?\b", " ", q2, flags=re.I)
    q2 = re.sub(r"\s+", " ", q2).strip()
    return q2 or query

COND = {
    "price_per_pair": ("price", "per pair"),
    "price_per_piece": ("price", "per piece"),
    "engine_cc": ("cc", "engine size"),
}

def apply_condition(row, query, price_override=None):
    """Return (rate, explanation, needs) for a row; needs is None or 'price'/'cc'."""
    ctype = row.get("condition_type") or ""
    if not ctype:
        return row["rate"], "", None
    kind, label = COND[ctype]
    value = price_override if price_override is not None else extract_number(query, "cc" if kind == "cc" else None)
    if value is None:
        return None, f"The rate depends on the {label}.", kind
    thr = float(row["threshold"])
    if value <= thr:
        return row["rate"], f"{value:g} is up to {thr:g} {label}, so {row['rate']:g}%.", None
    return float(row["rate_above"]), f"{value:g} is above {thr:g} {label}, so {float(row['rate_above']):g}%.", None

def _eff_rate(row, query, price_override):
    rate, _, _ = apply_condition(row, query, price_override)
    return float(rate if rate is not None else row["rate"])

def decide(scored, query, price_override=None, floor=None, margin=None, sure=False):
    """scored: list of (confidence, row) in ranked order. Returns the answer dict.
    floor: below this best cosine, say not sure. margin: if the top two are this close and their
    rates differ, show both and ask which one (status not_sure with choose=True)."""
    floor = config.NO_MATCH_THRESHOLD if floor is None else floor
    best_score, best = scored[0]
    alts = [{"score": round(s, 3), **_brief(r)} for s, r in scored[1:4]]
    if not sure and margin and len(scored) > 1:
        s2, r2 = scored[1]
        if abs(best_score - s2) < margin and _eff_rate(best, query, price_override) != _eff_rate(r2, query, price_override):
            return {"status": "not_sure", "choose": True, "message": "Two lines fit with different rates. Which one do you mean?",
                    "score": round(best_score, 3), "alternatives": [{"score": round(best_score, 3), **_brief(best)}] + alts}
    if not sure and best_score < floor:
        return {"status": "not_sure", "message": "I couldn't find a sure match in the rate schedule. Check with your CA.",
                "score": round(best_score, 3), "alternatives": [{"score": round(best_score, 3), **_brief(best)}] + alts}
    rate, why, needs = apply_condition(best, query, price_override)
    out = {"score": round(best_score, 3), "row": _brief(best), "alternatives": alts,
           "citation": _citation(best), "explanation": why}
    if needs:
        out.update(status="ask_price", ask=("What is the selling price per piece or pair, in rupees?" if needs == "price"
                                             else "What is the engine size in cc?"))
        return out
    out.update(status="match", rate=rate)
    if best.get("packaged_only") in (True, "True"):
        out["warning"] = "This rate is for pre-packaged and labelled goods. Loose goods may be exempt."
    # ambiguity: second line almost as close but different rate
    if margin is None and len(scored) > 1:
        s2, r2 = scored[1]
        if best_score - s2 < config.AMBIGUITY_MARGIN and float(r2["rate"]) != float(best["rate"]):
            out["warning"] = (out.get("warning", "") + " Two lines are close with different rates. Check the second one too.").strip()
    return out

def _brief(r):
    return {"id": r["id"], "hsn": r["hsn"], "description": r["description"], "rate": r["rate"],
            "schedule": r["schedule"], "sno": r["sno"], "verified": r["verified"],
            "condition_type": r.get("condition_type") or "", "threshold": r.get("threshold"),
            "rate_above": r.get("rate_above"), "packaged_only": r.get("packaged_only")}

def _citation(r):
    if r["verified"] == "notification_text":
        return f"{config.CITATION}, Schedule {r['schedule']}, S. No. {r['sno']}"
    return f"Not yet checked against the notification (source: {r['source']})"
