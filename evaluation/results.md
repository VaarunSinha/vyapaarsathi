# Evaluation

Model: **param2-embedding|field|full**  ·  rows: 815  ·  queries: 93 ·  Hinglish transliteration: on (91 in scope, 2 out of scope)

## Main result: official schedule only (no everyday-names list)

| Config | Fields used | Top-1 | Top-3 |
|---|---|---|---|
| legal | legal text (first run) | 34% (31/91) | 52% (47/91) |
| item | item phrases cut from the legal text | 38% (35/91) | 49% (45/91) |
| max | best of legal and item | 38% (35/91) | 49% (45/91) |
| LI | legal + item (fused) | 43% (39/91) | 65% (59/91) |
| LIC | legal + item + chapter | 26% (24/91) | 49% (45/91) |
| LIK | legal + item + keyword | 42% (38/91) | 63% (57/91) |
| LICK | legal + item + chapter + keyword | 30% (27/91) | 56% (51/91) |
| H | HSN master list only | 27% (25/91) | 42% (38/91) |
| LIH | legal + item + HSN list | 45% (41/91) | 65% (59/91) |
| LIKH | legal + item + keyword + HSN list | 45% (41/91) | 65% (59/91) |
| LICKH | legal + item + chapter + keyword + HSN list | 34% (31/91) | 60% (55/91) |

Without the HSN list, best is **LI**: top-1 43% (39/91), top-3 65% (59/91). With it, best is **LIH**: top-1 45% (41/91), top-3 65% (59/91). The HSN list is the GST portal's own official text, so it counts as schedule-only.

Picked **LIH** (best top-3, then top-1). It was picked on these same queries, so its number is slightly optimistic.

| Language | Embedding top-1 | Embedding top-3 | Keyword top-1 |
|---|---|---|---|
| bn | 62% (5/8) | 75% (6/8) | 0% (0/8) |
| en | 33% (1/3) | 67% (2/3) | 33% (1/3) |
| hi | 45% (15/33) | 73% (24/33) | 0% (0/33) |
| hinglish | 50% (16/32) | 66% (21/32) | 25% (8/32) |
| ta | 27% (4/15) | 40% (6/15) | 0% (0/15) |
| **all** | **45% (41/91)** | **65% (59/91)** | **10% (9/91)** |

## When to say not sure, and when to show choices

Floor: below this best cosine, the app says not sure. Margin: if the top two are this close and their rates differ, the app shows 3 choices instead of one answer. A choice list counts as right if the right line is in it.

| Floor | Out-of-scope refused | In-scope wrongly refused |
|---|---|---|
| 0.00 | 0/2 | 0/91 |
| 0.05 | 0/2 | 0/91 |
| 0.10 | 0/2 | 0/91 |
| 0.15 | 0/2 | 0/91 |
| 0.20 | 0/2 | 0/91 |
| 0.25 | 0/2 | 0/91 |
| 0.30 | 0/2 | 0/91 |
| 0.35 | 0/2 | 0/91 |
| 0.40 | 0/2 | 0/91 |
| 0.45 | 0/2 | 0/91 |
| 0.50 | 0/2 | 0/91 |
| 0.55 | 0/2 | 0/91 |
| 0.60 | 0/2 | 0/91 |
| 0.65 | 1/2 | 1/91 |
| 0.70 | 1/2 | 21/91 |
| 0.75 | 2/2 | 43/91 |
| 0.80 | 2/2 | 67/91 |

Picked floor **0.65**: the highest that wrongly refuses at most 2% of in-scope queries. With only 2 out-of-scope queries, the refusal number is a weak signal.

| Margin | Right answer shown first | Shown as 3 choices, right one in them | Wrong |
|---|---|---|---|
| 0.000 | 41 | 0 | 50 |
| 0.005 | 39 | 2 | 50 |
| 0.010 | 39 | 2 | 50 |
| 0.015 | 39 | 3 | 49 |
| 0.020 | 39 | 3 | 49 |
| 0.030 | 39 | 3 | 49 |
| 0.050 | 38 | 5 | 48 |

Picked margin **0.050**.

## Optional product layer: everyday-names list (not official text)

58 of 91 eval queries appear word for word in the names list, so this full number is inflated.

| Setup | Queries | Top-1 | Top-3 |
|---|---|---|---|
| LIH + all names | all 91 | 90% (82/91) | 97% (88/91) |
| LIH, schedule only | Tamil + Bengali (23) | 39% (9/23) | 52% (12/23) |
| LIH + Hindi/Hinglish/English names only (held out) | Tamil + Bengali (23) | 52% (12/23) | 74% (17/23) |

The held-out line is the honest test of the names layer: the Tamil and Bengali words were never indexed.

## Misses (picked config, schedule only)

- `shahad ka packet` (hinglish): gold S1-010, got ['S1-077', 'S1-024', 'S1-107']
- `अगरबत्ती` (hi): gold S1-250, got ['S1-253', 'S1-409', 'C34']
- `ধূপকাঠি` (bn): gold S1-250, got ['S1-253', 'S1-409', 'S2-259']
- `nahane ka sabun` (hinglish): gold S1-251, got ['S2-066', 'S1-251', 'S1-249']
- `साबुन` (hi): gold S1-251, got ['S2-066', 'S1-251', 'S1-245']
- `சோப்பு` (ta): gold S1-251, got ['S2-066', 'S1-251', 'S1-245']
- `সাবান` (bn): gold S1-251, got ['S2-066', 'S1-251', 'S1-245']
- `பற்பசை` (ta): gold S1-246, got ['S1-123', 'S1-172', 'S2-028']
- `dant manjan` (hinglish): gold S1-247, got ['S2-063', 'S1-504', 'S1-248']
- `baalon ka tel` (hinglish): gold S1-245, got ['S1-090', 'S1-249', 'S1-245']
- `शैम्पू` (hi): gold S1-245, got ['S1-249', 'S1-245', 'S2-062']
- `மெழுகுவர்த்தி` (ta): gold S1-253, got ['S1-184', 'S1-409', 'S2-259']
- `नमकीन` (hi): gold S1-143, got ['S1-213', 'S1-040', 'S1-215']
- `सेवइयां` (hi): gold S1-119, got ['S1-072', 'C20', 'S1-119']
- `poha` (hinglish): gold S1-121, got ['S1-119', 'S1-123', 'S1-121']
- `batasha mishri` (hinglish): gold S1-107, got ['S1-035', 'S1-121', 'S1-311']
- `வெல்லம்` (ta): gold S1-106, got ['S1-037', 'S1-043', 'S1-296']
- `ஏலக்காய்` (ta): gold S1-040, got ['S1-072', 'S1-041', 'S1-023']
- `laung` (hinglish): gold S1-039, got ['S1-082', 'S1-279', 'S1-064']
- `जीरा` (hi): gold S1-041, got ['S1-042', 'S1-041', 'S1-106']
- `basmati chawal 5 kg packet` (hinglish): gold S1-048, got ['S1-121', 'C19', 'S1-122']
- `गेहूं का आटा पैकेट` (hi): gold S1-051, got ['S1-059', 'S1-043', 'C19']
- `सूजी` (hi): gold S1-053, got ['C20', 'S1-106', 'S1-105']
- `अरहर दाल पैकेट` (hi): gold S1-020, got ['S1-023', 'S1-020', 'S1-025']
- `sarson ka tel` (hinglish): gold S1-091, got ['S1-089', 'S1-067', 'S2-027']
- `தேங்காய் எண்ணெய்` (ta): gold S1-090, got ['S1-086', 'S1-090', 'S1-088']
- `கடலை எண்ணெய்` (ta): gold S1-085, got ['S1-081', 'S1-088', 'S1-087']
- `முந்திரி` (ta): gold S1-022, got ['S1-027', 'S1-026', 'S1-025']
- `kishmish` (hinglish): gold S1-028, got ['S1-038', 'S1-040', 'S1-109']
- `tomato ketchup` (en): gold S1-139, got ['S1-126', 'S1-125', 'S1-008']
- `भगवान की मूर्ति` (hi): gold S1-293, got ['S1-510', 'S1-405', 'S1-401']
- `silai ka dhaga` (hinglish): gold S1-332, got ['S1-325', 'S1-326', 'S1-332']
- `कालीन` (hi): gold S1-358, got ['S1-361', 'S1-360', 'S1-359']
- `दवाई की गोली` (hi): gold S1-226, got ['S1-514', 'S1-225', 'S1-229']
- `पतंग` (hi): gold S1-323, got ['S1-399', 'S1-014', 'S1-011']
- `रसोई गैस सिलेंडर` (hi): gold S1-208, got ['S1-414', 'S1-206', 'S2-030']
- `chappal 800 ki` (hinglish): gold S1-392, got ['S2-204', 'S1-287', 'S2-154']
- `joote 3000 wale` (hinglish): gold S1-392, got ['S1-290', 'S2-206', 'S1-338']
- `செருப்பு` (ta): gold S1-392, got ['S2-206', 'S1-391', 'S2-141']
- `জুতো` (bn): gold S1-392, got ['S2-206', 'S2-204', 'S2-207']
- `pital ka lota` (hinglish): gold S1-417, got ['S2-260', 'S2-264', 'S1-416']
- `पीतल के दीये` (hi): gold S1-420, got ['S1-409', 'S2-259', 'C06']
- `मिट्टी के दीये` (hi): gold C06, got ['S1-409', 'C06', 'S2-259']
- `குடை` (ta): gold S1-395, got ['S2-258', 'S1-028', 'S1-033']
- `cement ki bori` (hinglish): gold S2-009, got ['S2-226', 'S2-009', 'S2-227']
- `bike 500cc` (hinglish): gold C15, got ['S1-456', 'S1-458', 'S2-139']
- `cold drink` (en): gold C16, got ['S1-150', 'C16', 'S1-148']
- `दूध` (hi): gold C17, got ['S1-004', 'S1-007', 'C17']
- `பால்` (ta): gold C17, got ['S1-004', 'C18', 'S1-148']
- `पीतल के बर्तन` (hi): gold S1-417, got ['S1-402', 'S1-417', 'S1-411']

Best schedule-only setting on this run: {'config': 'LIH', 'floor': 0.65, 'margin': 0.05, 'use_names': False}. The app itself always uses the live setup (legal + item + clean HSN, names layer, re-ranker).