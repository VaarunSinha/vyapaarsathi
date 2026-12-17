# Search fields

Each of the 815 rate lines is stored as small records with separate fields. A query is scored against each field, and the rankings are fused with reciprocal rank fusion (RRF).

## Fields
- **legal**: chapter name, HSN and full official description (`src/index/vectors.npy`)
- **item**: short item phrases cut from that description by plain code ("Nutmeg, mace and cardamoms" gives "Nutmeg", "mace", "cardamoms")
- **chapter**: the HS chapter name of the line (kept in the index, used only by the evaluation comparisons)
- **hsn**: the cleaned GST portal HSN master list (`src/index/hsn_clean_field.*`, see HSN.md)
- **name**: the 322 everyday names in `src/data/autocomplete/everyday_names.json` (Hindi, Hinglish, English, Tamil, Bengali), written for this project, not official text

## What the app uses
`fields.rank_live` in `src/app/fields.py` fuses legal + item + clean HSN + names. The setup is fixed in `src/app/search.py` (config "LIH", with the names layer and re-ranker on). There is no config file and no switch.

An exact everyday-name hit is ranked first. The name comparison keeps the vowel signs and other combining marks of Tamil, Bengali and Hindi, and ignores only the nukta.

The older field combinations compared in `evaluation/results.md` live in `src/scripts/eval_ranking.py`, which is used only by the evaluation.

## Build
```
python src/scripts/build_index.py     # legal field
python src/scripts/build_fields.py    # item, chapter and everyday-names fields (--no-names leaves the names out)
python src/scripts/build_hsn_clean.py # clean HSN field
```
The app needs all three. `python src/scripts/check_param.py --skip-index` reuses an existing index.

## Not sure and choices
- Below the floor (best score under 0.60) the app says "not sure".
- If the top two lines are within 0.03 and have different rates, it shows a choice.
- The general ambiguity rule shows a choice when the matched HSN entry covers lines with different rates and the query does not pick one (see architecture.md).

## Honest numbers for judges
Lead with the held-out result: 74 / 83 / 83 (top-1 / top-3 / top-5). 58 of the 91 eval queries appear in the everyday-names list, so the full-set 84 / 89 / 89 is inflated. See `evaluation/README.md`.
