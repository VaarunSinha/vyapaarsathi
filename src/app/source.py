"""Source lookup: the full official text behind one rate line, for the "view source" popup.

get_source(row_id) returns the row's metadata plus the exact excerpt of the notification
(src/data/raw/notification.txt) where that row sits. Rows that are not from the notification
(the secondary C-rows) say so and return no excerpt. Plain text parsing, no model."""
import json, re
from . import config

NOTIFICATION = "Notification No. 9/2025-Central Tax (Rate), dated 17 Sep 2025"
PDF_URL = "https://github.com/VaarunSinha/vyapaarsathi/blob/main/src/data/raw/notification.pdf"

_rows = None
_lines = None
_sections = None          # schedule -> (start_line, end_line)

_HEAD = re.compile(r"^\s*Schedule\s+([IVX]+)\s*[–-]\s*[\d.]+\s*%", re.I)
_ROWNO = re.compile(r"^\s{0,8}(\d{1,3})\.\s{2,}\S")


def _load():
    global _rows, _lines, _sections
    if _rows is not None:
        return
    _rows = {r["id"]: r for r in json.loads((config.DATA / "schedule.json").read_text(encoding="utf-8"))}
    p = config.DATA / "raw" / "notification.txt"
    _lines = p.read_text(encoding="utf-8", errors="replace").splitlines() if p.exists() else []
    heads = [(i, m.group(1).upper()) for i, l in enumerate(_lines) if (m := _HEAD.match(l))]
    _sections = {}
    for k, (i, name) in enumerate(heads):
        end = heads[k + 1][0] if k + 1 < len(heads) else len(_lines)
        _sections.setdefault(name, (i, end))


def _excerpt(schedule, sno):
    """Lines of the table row `sno` in the given schedule: from its number to just before the next row."""
    sec = _sections.get(schedule)
    if not sec or not sno:
        return None
    start = None
    for i in range(sec[0], sec[1]):
        m = _ROWNO.match(_lines[i])
        if m and m.group(1) == str(sno):
            start = i
            break
    if start is None:
        return None
    end = start + 1
    while end < sec[1] and end - start < 40:
        if _ROWNO.match(_lines[end]):
            break
        end += 1
    block = [l.rstrip() for l in _lines[start:end]]
    while block and not block[-1].strip():
        block.pop()
    # first line = "<S.No>.   <HSN column>     <description start>"; later lines = description only
    first = re.match(r"^\s*(\d+)\.\s+(.*)$", block[0])
    cols = re.split(r"\s{4,}", first.group(2).strip(), maxsplit=1)
    hsn, desc = (cols[0], cols[1]) if len(cols) == 2 else ("", cols[0])
    parts = [desc] + [l.strip() for l in block[1:] if l.strip()]
    text = re.sub(r"\s+", " ", " ".join(parts)).strip()
    return {"sno": first.group(1), "hsn": hsn.strip(), "text": text}


def get_source(row_id):
    _load()
    r = _rows.get(row_id)
    if not r:
        return None
    out = {
        "id": r["id"], "schedule": r["schedule"], "sno": r["sno"], "hsn": r["hsn"],
        "rate": r["rate"], "description": r["description"], "truncated": bool(r.get("truncated")),
        "verified": r["verified"], "source": r["source"], "note": r.get("note", ""),
        "notification": NOTIFICATION, "pdf": PDF_URL, "excerpt": None,
    }
    if r["verified"] == "notification_text":
        out["excerpt"] = _excerpt(r["schedule"], r["sno"])
    return out
