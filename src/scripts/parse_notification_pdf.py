"""Turn the official PDF of Notification 9/2025-Central Tax (Rate) into data/raw/ files.

Usage:
  1. Download the notification PDF in a normal browser (cbic-gst.gov.in or gstcouncil.gov.in).
  2. pdftotext -layout notification.pdf notification.txt      (poppler-utils)
  3. python3 scripts/parse_notification_pdf.py notification.txt --from-sched 2 --from-sno 270
  4. Open the new data/raw/sched*_pdf.txt files and check them by eye against the PDF:
     row counts per schedule, the first and last row of each, and any row printed as "CHECK".
  5. python3 scripts/build_dataset.py

Best effort: the PDF's table layout decides how clean this is. Rows already in data/raw/
(Schedule I 1-516, Schedule II 1-269) are skipped by default via --from-sched/--from-sno.
It also writes full (uncut) descriptions to data/raw/full_descriptions.tsv so you can replace
the rows that end in "..." (truncated) if you want.
"""
import re, argparse, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7}
HEAD = re.compile(r"^\s*SCHEDULE\s*[-–—]?\s*(VII|VI|V|IV|III|II|I)\b", re.I)
# a row starts with a serial number, then a tariff item / heading / chapter (digits, spaces, "or", commas)
ROW = re.compile(r"^\s*(\d{1,3})\.?\s{2,}((?:\d{2,4}(?:\s?\d{2}){0,3})(?:\s*(?:,|or|and)\s*\d{2,4}(?:\s?\d{2}){0,3})*|Any Chapter)\s{2,}(.*\S)\s*$")

def parse(text):
    sched, cur, rows = None, None, []
    for line in text.splitlines():
        m = HEAD.match(line)
        if m:
            sched = ROMAN[m.group(1).upper()]
            continue
        if sched is None:
            continue
        r = ROW.match(line)
        if r:
            cur = [sched, int(r.group(1)), re.sub(r"\s+", " ", r.group(2)).strip(), r.group(3).strip()]
            rows.append(cur)
        elif cur and line.strip() and not re.match(r"^\s*(S\.?\s*No|Chapter|\(\d\))", line):
            # continuation of the description column (wrapped text)
            tail = line.strip()
            if len(tail) < 300:
                cur[3] += " " + tail
    return rows

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("txt")
    ap.add_argument("--from-sched", type=int, default=2)
    ap.add_argument("--from-sno", type=int, default=270)
    a = ap.parse_args()
    rows = parse(pathlib.Path(a.txt).read_text(encoding="utf-8", errors="replace"))
    by = {}
    for s, n, h, d in rows:
        by.setdefault(s, []).append((n, h, re.sub(r"\s+", " ", d)))
    with open(RAW / "full_descriptions.tsv", "w", encoding="utf-8") as fh:
        for s in sorted(by):
            for n, h, d in by[s]:
                fh.write(f"S{s}-{n:03d}\t{h}\t{d}\n")
    for s in sorted(by):
        keep = [(n, h, d) for n, h, d in by[s] if (s, n) >= (a.from_sched, a.from_sno)]
        if not keep:
            continue
        # flag gaps and repeats so a human looks at them
        nums = [n for n, _, _ in keep]
        gaps = sorted(set(range(nums[0], nums[-1] + 1)) - set(nums))
        out = RAW / f"sched{s}_{keep[0][0]:03d}_{keep[-1][0]:03d}_pdf.txt"
        out.write_text("".join(f"{n} | {h} | {d}\n" for n, h, d in keep), encoding="utf-8")
        print(f"Schedule {s}: {len(keep)} rows ({keep[0][0]}-{keep[-1][0]}) -> {out.name}"
              + (f"  CHECK missing S.No {gaps[:15]}" if gaps else ""))
    print("Now check the files by eye, then run scripts/build_dataset.py")

if __name__ == "__main__":
    main()
