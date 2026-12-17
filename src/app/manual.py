"""Labelled scope rules (data/manual_additions.json).

Plain rules, not model output, kept separate from the official data:
  not_goods   - services and rent: answer not sure, this finder covers goods only
  not_covered - petrol or diesel cars: answer not sure, cars are not in this rate schedule
"""
import json, re
from . import config

_PATH = config.DATA / "manual_additions.json"
DATA = json.loads(_PATH.read_text(encoding="utf-8")) if _PATH.exists() else {}

def norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", s.lower())).strip()

def _has(query: str, phrase: str) -> bool:
    return (" " + norm(phrase) + " ") in (" " + norm(query) + " ")

def scope_message(query: str) -> str | None:
    """A not-sure message when the query asks about a service, rent, or a car that is not in the schedule."""
    ng = DATA.get("not_goods") or {}
    if any(_has(query, p) for p in ng.get("phrases", [])):
        return ng["message"]
    nc = DATA.get("not_covered") or {}
    if any(_has(query, w) for w in nc.get("words", [])) and not any(_has(query, w) for w in nc.get("unless", [])):
        return nc["message"]
    return None
