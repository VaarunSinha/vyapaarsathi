"""Clean the GST portal HSN master (HSN_SAC.xlsx, sheet HSN_MSTR) without dropping any row.

Cleaning fixes text only: every source row is written out once, with its code kept.
Writes src/data/hsn_clean.csv and src/data/hsn_clean_report.md.
    python src/scripts/clean_hsn.py /workspace/gst/HSN_SAC.xlsx
No model calls."""
import csv, re, sys, pathlib, collections
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import openpyxl
from app import hsn, index

SRC = sys.argv[1] if len(sys.argv) > 1 else "/workspace/gst/HSN_SAC.xlsx"
OUT = pathlib.Path(__file__).resolve().parent.parent / "data"
rows = list(openpyxl.load_workbook(SRC, read_only=True)["HSN_MSTR"].iter_rows(values_only=True))[1:]

_ART = re.compile(r"_x000D_|\r|\n|\xa0")
_QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'})
_GENERIC = re.compile(r"^[\s\-]*(others?)\s*[:.,]*$", re.I)
_EMPTY = re.compile(r"^[\s\-:.,]*$")
_COMP = re.compile(r"\b(man|non|pre|semi|self|sub|hand|ready|cross|hot|di|o|p|n|d)\s*-\s*(?=\w)", re.I)
def _compound(t):
    """Protect hyphens inside compound words ('man - made', 'non - plasticised') before splitting a path."""
    return _COMP.sub(lambda m: m.group(1) + "\x00", t)

_DASH = re.compile(r"\s+-\s+|-\s+-")
_QUAL = re.compile(r"^(?:of|in|for|with|without|not|neither|other than|containing|whether|put up|weighing|exceeding|having)\b", re.I)

def tidy(s, flags):
    s0 = s
    s = _ART.sub(" ", s)
    if s != s0: flags.add("artifact_removed")
    s1 = s.translate(_QUOTES)
    if s1 != s: flags.add("quotes_normalised")
    s = re.sub(r"\s+", " ", s1).strip()
    return s

def strip_edges(s):
    return re.sub(r"^[\s\-:]+", "", s).strip(" :;.")

def to_sentence(s, flags):
    letters = [c for c in s if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.8:
        low = s.lower()
        m = re.search(r"[a-z]", low)
        if m: low = low[:m.start()] + low[m.start()].upper() + low[m.start() + 1:]
        if low != s:
            flags.add("case_normalised")
        return low
    return s

# ---- pass 1: codes ----
recs = []
for i, (c, d) in enumerate(rows):
    flags = set()
    orig = str(c)
    digits = re.sub(r"\D", "", orig)
    if digits != orig: flags.add("code_space_removed")
    if len(digits) % 2:
        digits = "0" + digits; flags.add("leading_zero_added")
    recs.append({"row": i + 2, "code": digits, "original_code": orig, "raw": str(d), "flags": flags})

by_code = collections.defaultdict(list)
for r in recs: by_code[r["code"]].append(r)
for code, group in by_code.items():
    if len(group) > 1:
        for r in group: r["flags"].add("duplicate_code")

# ---- pass 2: own text and parent path ----
for r in recs:
    f = r["flags"]
    t = tidy(r["raw"], f)
    if "~" in t:
        segs = [strip_edges(x) for x in t.split("~")]
        segs = [x for x in segs if x]
        own, parents = (segs[-1], segs[:-1]) if segs else ("", [])
        f.add("path_split")
    elif "-" in t and len(_DASH.split(_compound(t))) > 1:
        # "HEADING TEXT - OTHER - LEAF" style: the last segment is the row's own text
        segs = [strip_edges(x) for x in _DASH.split(_compound(t))]
        segs = [x for x in segs if x]
        own, parents = (segs[-1], segs[:-1]) if segs else (strip_edges(t), [])
        if own != strip_edges(t): f.add("dash_path_split")
        else: parents = []
        own = own.replace("\x00", "-")
        parents = [x.replace("\x00", "-") for x in parents]
    else:
        own, parents = strip_edges(t), []
    r["own"], r["parents_in_text"] = own, parents

# index of the best text per code, preferring a non-duplicate row that is not generic
text_of = {}
for code, group in by_code.items():
    pick = sorted(group, key=lambda r: ("leading_zero_added" in r["flags"], bool(_GENERIC.match(r["own"]) or _EMPTY.match(r["own"]))))[0]
    text_of[code] = pick

def ancestors(code):
    out = []
    for n in range(len(code) - 2, 1, -2):
        p = code[:n]
        if p in text_of: out.append(p)
    return out

def meaningful(s):
    return bool(s) and not _GENERIC.match(s) and not _EMPTY.match(s)

# ---- pass 3: clean name ----
for r in recs:
    f, own, code = r["flags"], r["own"], r["code"]
    parents = list(r["parents_in_text"])
    if not parents:
        for p in reversed(ancestors(code)):
            a = text_of[p]
            if a["parents_in_text"]:
                parents = a["parents_in_text"] + [a["own"]]
            else:
                parents.append(a["own"])
        parents = [p for p in parents if p]
    r["parent_path"] = " > ".join(to_sentence(p, set()) for p in parents)
    name = own
    generic = bool(_GENERIC.match(own))
    empty = bool(_EMPTY.match(own))
    if generic or empty:
        ctx = [p for p in reversed(parents) if meaningful(p) and not _QUAL.match(p)]
        if not ctx:
            ctx = [p for p in reversed(parents) if meaningful(p)]
        if not ctx:
            for p in ancestors(code):
                a = text_of[p]["own"]
                if meaningful(a): ctx.append(a)
        if ctx:
            lead = own.rstrip(" :.") if generic else ""
            name = f"{lead}: {ctx[0]}" if lead else ctx[0]
            f.add("generic_enriched" if generic else "empty_text_filled_from_parent")
    elif len(code) > 4 and _QUAL.match(own):
        # a leaf that only qualifies its heading ("Not decaffeinated", "Of wood") gets the heading's words
        ctx = [p for p in reversed(parents) if meaningful(p)]
        if ctx and ctx[0].lower() not in own.lower():
            name = f"{ctx[0]}: {own}"
            f.add("qualifier_context_added")
    r["clean_name"] = to_sentence(name, f)
    r["level"] = {2: "chapter", 4: "heading", 6: "subheading", 8: "tariff_item"}.get(len(code), str(len(code)))
    r["changed"] = r["clean_name"] != r["raw"]

assert len(recs) == len(rows)
OUT.mkdir(exist_ok=True)
with open(OUT / "hsn_clean.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["source_row", "code", "original_code", "original_description", "clean_name", "parent_path", "level", "flags"])
    for r in recs:
        w.writerow([r["row"], r["code"], r["original_code"], r["raw"], r["clean_name"], r["parent_path"], r["level"],
                    ";".join(sorted(r["flags"]))])

# ---- coverage against the 815 rate lines ----
sched = index.load_rows()
table = hsn.build_prefix_table(sched)
reach_before, reach_after = set(), set()
mapped_codes = 0
for r in recs:
    hit = hsn.map_code(r["code"], table)
    if hit: mapped_codes += 1
    reach_after.update(hit)
master_old, _ = hsn.read_master(SRC)
for c in master_old:
    reach_before.update(hsn.map_code(c, table))
missing_after = [x for i, x in enumerate(sched) if i not in reach_after]
missing_before = [x for i, x in enumerate(sched) if i not in reach_before]

fc = collections.Counter(fl for r in recs for fl in r["flags"])
L = ["# HSN master cleanup report\n",
     f"Source: {SRC}, sheet HSN_MSTR. The sheet has 21,936 rows including the header, so 21,935 data rows.\n",
     f"- Rows in: {len(rows)}", f"- Rows out: {len(recs)} (equal: {len(recs) == len(rows)})",
     f"- Distinct normalised codes: {len(by_code)}",
     f"- Codes that map to at least one rate line: {mapped_codes} of {len(recs)} rows",
     f"- Rows changed (clean_name differs from the original text): {sum(r['changed'] for r in recs)}",
     f"- Rate lines reachable before cleanup (existing reader, {len(master_old)} distinct codes): {len(reach_before)}/{len(sched)}",
     f"- Rate lines reachable after cleanup: {len(reach_after)}/{len(sched)}\n",
     "## Rows touched by each fix\n", "| Flag | Rows |", "|---|---|"]
L += [f"| {k} | {v} |" for k, v in sorted(fc.items())]
L += ["\n## Duplicate codes after normalisation (kept, flagged)\n"]
for code, g in sorted(by_code.items()):
    if len(g) > 1:
        L.append(f"- {code}: " + "; ".join(f"row {x['row']} '{x['original_code']}'" for x in g))
L += [f"\n## Rate lines not reachable after cleanup ({len(missing_after)})\n"]
L += [f"- {x['id']}: HSN {x['hsn'] or '(none)'}: {x['description'][:90]}" for x in missing_after]
L += [f"\n## Rate lines not reachable before cleanup ({len(missing_before)})\n"]
L += [f"- {x['id']}: HSN {x['hsn'] or '(none)'}: {x['description'][:90]}" for x in missing_before]
(OUT / "hsn_clean_report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
