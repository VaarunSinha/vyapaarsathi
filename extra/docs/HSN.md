# The clean HSN field

The GST portal's HSN master list (`HSN_SAC.xlsx`, the file behind its "Search HSN" tool) is one of the search fields. Each short HSN description ("Natural honey", "Agarbatti and other odoriferous preparations", "Battery chargers") points to the rate line whose HSN code covers it. It is official text.

The live app always uses the cleaned version of this list.

## 1. Get the file (no key needed)
On gst.gov.in, open **Services > User Services > Search HSN Code**. Under the chapter search box, click **Download HSN Directory in Excel Format**. Save it, for example to ~/Downloads/HSN_SAC.xlsx. Excel files are gitignored.

## 2. Clean it (no Param calls)
```
pip install -r requirements.txt                         # includes openpyxl, which reads the Excel file
python src/scripts/clean_hsn.py ~/Downloads/HSN_SAC.xlsx
```
This writes `src/data/hsn_clean.csv` and `src/data/hsn_clean_report.md`. The file is already in the repo, so this step is only needed for a new download.

Cleaning fixes text only:
- normalises case, and fixes codes that lost a leading zero or have a space in them;
- splits descriptions that are paths, so a short leaf description keeps its parent context;
- fills empty descriptions from the parent row;
- enriches very generic descriptions ("Other") with the parent text.

No row or code is deleted: 21,935 rows in, 21,935 rows out. The report lists how many rows each fix touched.

## 3. Embed it (uses Param 2, key from BHARATGEN_API_KEY)
```
python src/scripts/build_hsn_clean.py            # --workers 4 by default
```
It embeds the cleaned names for codes that map to a rate line and writes `src/index/hsn_clean_field.json` and `.npy`. Parts are saved as it goes, so a stopped run carries on when you run the same command again.

## 4. Check
```
python src/scripts/run_eval.py --hsn
cd src && python -m app.server
```
`run_eval.py --hsn` also scores the comparison configs that include the HSN field.

## How it is used
- **Search.** The clean HSN field is fused with the legal and item fields and the everyday-names layer.
- **Ambiguity.** Where one HSN entry sits under rate lines with different rates (soap at 5% and 18%), the general ambiguity rule shows the choice instead of guessing, unless the query has a cue that picks one.
