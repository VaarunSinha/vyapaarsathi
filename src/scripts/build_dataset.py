"""Build data/schedule.csv and data/schedule.json from the raw files.

Raw files: data/raw/sched<N>_*.txt, one row per line, "S.No | HSN | description".
Source of each file is listed in SOURCES. Descriptions ending in '...' were cut when read;
replace them with the full text from the official PDF (scripts/parse_notification_pdf.py).

Curated everyday rows (data/raw/curated_everyday.csv) come from secondary sources and are
marked so. They cover what is not yet in the raw files (nil-rated goods, parts of Schedule II
after S.No 269, Schedule III).
"""
import csv, json, re, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
ROMAN = {"1": "I", "2": "II", "3": "III", "4": "IV", "5": "V", "6": "VI", "7": "VII"}
# total GST = CGST + SGST (the notification states the CGST half: 2.5, 9, 20, 1.5, 0.125, 0.75, 14)
SCHEDULE_RATE = {"I": 5, "II": 18, "III": 40, "IV": 3, "V": 0.25, "VI": 1.5, "VII": 28}
NOTIF = "Notification 9/2025-CT(Rate)"
SOURCES = {
    "sched1_001_110.txt": f"{NOTIF} text via taxcode.in copy",
    "sched1_111_220.txt": f"{NOTIF} text via taxcode.in copy",
    "sched1_221_313.txt": f"{NOTIF} text via taxcode.in copy",
    "sched1_314_386.txt": f"{NOTIF} text via taxcode.in copy",
    "sched1_387_516.txt": f"{NOTIF} PDF copy (gstlaw mirror)",
    "sched2_001_269.txt": f"{NOTIF} PDF copy (gstlaw mirror)",
}

# Price conditions written in the notification itself: the 5% line says "not exceeding Rs 2500",
# the 18% line says "exceeding Rs 2500". Both lines carry the rule, so whichever one the search
# lands on gives the right rate.
CONDITIONS = {
    # footwear: S1-392 (64, up to 2500 per pair) / S2-202..206 (6401-6405, above 2500)
    **{k: ("price_per_pair", 2500, 5, 18, "S1-392 and S2-202 to S2-206")
       for k in ["S1-392", "S2-202", "S2-203", "S2-204", "S2-205", "S2-206"]},
    # apparel and made-up textiles: S1-388/389/390 (up to 2500 per piece) / S2-197/198/199 (above)
    **{k: ("price_per_piece", 2500, 5, 18, "S1-388 to S1-390 and S2-197 to S2-199")
       for k in ["S1-388", "S1-389", "S1-390", "S2-197", "S2-198", "S2-199"]},
}

def schedule_rows():
    rows = []
    for f in sorted(RAW.glob("sched*_*.txt")):
        num = re.match(r"sched(\d)", f.name).group(1)
        sch = ROMAN[num]
        for line in f.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            sno, hsn, desc = [p.strip() for p in line.split("|", 2)]
            rid = f"S{num}-{int(sno):03d}"
            r = {
                "id": rid, "schedule": sch, "sno": sno, "hsn": hsn, "description": desc,
                "rate": SCHEDULE_RATE[sch], "condition_type": "", "threshold": "", "rate_above": "",
                "packaged_only": "pre-packaged and labelled" in desc.lower(),
                "truncated": desc.endswith("...") or desc.endswith("…"),
                "source": SOURCES.get(f.name, f"{NOTIF}, Schedule {sch}"),
                "verified": "notification_text",
                "note": "HSN inferred from sequence" if rid == "S1-314" else "",
            }
            if rid in CONDITIONS:
                ctype, thr, below, above, pair = CONDITIONS[rid]
                r.update(condition_type=ctype, threshold=thr, rate=below, rate_above=above,
                         note=f"Rate set by sale value; the notification splits it across {pair}.")
            rows.append(r)
    return rows

def curated_rows():
    rows = []
    with open(RAW / "curated_everyday.csv", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            r["sno"] = ""
            r["rate"] = float(r["rate"])
            r["threshold"] = float(r["threshold"]) if r["threshold"] else ""
            r["rate_above"] = float(r["rate_above"]) if r["rate_above"] else ""
            r["packaged_only"] = False
            r["truncated"] = False
            rows.append(r)
    return rows

def main():
    rows = schedule_rows() + curated_rows()
    fields = ["id", "schedule", "sno", "hsn", "description", "rate", "condition_type",
              "threshold", "rate_above", "packaged_only", "truncated", "source", "verified", "note"]
    with open(ROOT / "data" / "schedule.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})
    (ROOT / "data" / "schedule.json").write_text(
        json.dumps([{k: r.get(k, "") for k in fields} for r in rows], ensure_ascii=False, indent=1),
        encoding="utf-8")
    from collections import Counter
    c = Counter(r["schedule"] if r["verified"] == "notification_text" else "curated" for r in rows)
    print(f"{len(rows)} rows:", dict(c))

if __name__ == "__main__":
    main()
