"""Helpers for the GST portal's HSN master list (HSN_SAC.xlsx, the file behind its "Search HSN" tool).

Reads the master list and maps an HSN code to the rate line(s) whose HSN covers it (longest-prefix
match). scripts/clean_hsn.py and scripts/build_hsn_clean.py use these to build the clean HSN field
(index/hsn_clean_field.*), and app/rerank.py uses them to attach HSN descriptions to rate lines."""
import csv, re
from pathlib import Path

_CODE = re.compile(r"\d{2}(?:\s?\d{2}){0,3}")
_RANGE = re.compile(r"(\d{4})\s*(?:to|-|–)\s*(\d{4})", re.I)

# ---------- schedule side: which HSN prefixes does each rate line cover? ----------
def parse_row_hsn(h):
    """'0401 [other than 0401 10]' -> (['0401'], ['040110']). 'Any chapter' -> ([], [])."""
    h = (h or "").replace("\u00a0", " ")
    parts = re.split(r"(?i)\b(?:other than|except|excluding)\b", h, maxsplit=1)
    inc, exc = parts[0], (parts[1] if len(parts) > 1 else "")
    codes = []
    for a, b in _RANGE.findall(inc):
        a, b = int(a), int(b)
        if 0 <= b - a <= 200:
            codes += [f"{x:04d}" for x in range(a, b + 1)]
    codes += [c.replace(" ", "") for c in _CODE.findall(_RANGE.sub(" ", inc))]
    return sorted(set(codes)), sorted({c.replace(" ", "") for c in _CODE.findall(exc)})

def build_prefix_table(rows):
    """{prefix: [(row index, excludes), ...]} for fast longest-prefix lookup."""
    table = {}
    for i, r in enumerate(rows):
        inc, exc = parse_row_hsn(r.get("hsn", ""))
        for p in inc:
            table.setdefault(p, []).append((i, exc))
    return table

def map_code(code, table):
    """Longest-prefix match. Returns the row indices tied at the longest prefix (may be several)."""
    for n in range(len(code), 1, -1):
        hit = [i for i, exc in table.get(code[:n], ()) if not any(code.startswith(e) for e in exc)]
        if hit:
            return sorted(set(hit))
    return []

# ---------- master-list side: read HSN_SAC.xlsx (or a CSV saved from it) ----------
def norm_code(v):
    if v is None:
        return None
    if isinstance(v, float):
        if v != v:                              # NaN
            return None
        v = int(v)
    s = re.sub(r"\D", "", str(v))
    if not s:
        return None
    if len(s) % 2:                              # Excel drops the leading zero: 1012100 -> 01012100
        s = "0" + s
    return s if 2 <= len(s) <= 8 else None

def _find_header(cells):
    low = [str(c).strip().lower() if c is not None else "" for c in cells]
    di = next((i for i, c in enumerate(low) if "desc" in c), None)
    ci = next((i for i, c in enumerate(low) if re.search(r"hsn|sac|code", c) and "desc" not in c), None)
    if ci is None or di is None:
        return None
    kind = "sac" if any("sac" in c for c in low) and not any("hsn" in c for c in low) else "hsn"
    return ci, di, kind

def _rows_from(sheet_name, it, report):
    head = None
    for k, row in enumerate(it):
        row = list(row)
        if head is None:
            head = _find_header(row)
            if head is None and k > 25:
                report.append(f"sheet '{sheet_name}': no code/description header in the first 25 rows, skipped")
                return
            continue
        ci, di, kind = head
        if kind == "sac" or "sac" in sheet_name.lower():
            report.append(f"sheet '{sheet_name}': services (SAC), skipped")
            return
        code = norm_code(row[ci] if ci < len(row) else None)
        desc = row[di] if di < len(row) else None
        if code and desc and str(desc).strip():
            yield code, re.sub(r"\s+", " ", str(desc)).strip()
    if head is None:
        report.append(f"sheet '{sheet_name}': no code/description header found, skipped")

def read_master(path):
    """Returns ({code: description} for goods, [notes]). Reads .xlsx/.xlsm or .csv."""
    path = Path(path)
    report, out = [], {}
    suf = path.suffix.lower()
    if suf in (".xlsx", ".xlsm"):
        import openpyxl
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        sheets = [(ws.title, ws.iter_rows(values_only=True)) for ws in wb.worksheets]
    elif suf == ".csv":
        f = open(path, newline="", encoding="utf-8-sig")
        sheets = [(path.stem, csv.reader(f))]
    elif suf == ".xls":
        raise SystemExit("This is an old .xls file. Open it in Excel, LibreOffice or Google Sheets and save it as .xlsx (or CSV), then run again.")
    else:
        raise SystemExit(f"Unknown file type {suf}. Give the HSN_SAC.xlsx file, or a CSV saved from it.")
    for name, it in sheets:
        n0 = len(out)
        for code, desc in _rows_from(name, it, report):
            if code.startswith("99"):           # chapter 99 is services (SAC), not goods
                continue
            out.setdefault(code, desc)
        if len(out) > n0:
            report.append(f"sheet '{name}': {len(out) - n0} goods codes")
    return out, report

