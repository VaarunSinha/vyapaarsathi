# HSN master cleanup report

Source: /workspace/gst/HSN_SAC.xlsx, sheet HSN_MSTR. The sheet has 21,936 rows including the header, so 21,935 data rows.

- Rows in: 21935
- Rows out: 21935 (equal: True)
- Distinct normalised codes: 21928
- Codes that map to at least one rate line: 18895 of 21935 rows
- Rows changed (clean_name differs from the original text): 20685
- Rate lines reachable before cleanup (existing reader, 21928 distinct codes): 812/815
- Rate lines reachable after cleanup: 812/815

## Rows touched by each fix

| Flag | Rows |
|---|---|
| artifact_removed | 35 |
| case_normalised | 20414 |
| code_space_removed | 2 |
| dash_path_split | 1233 |
| duplicate_code | 14 |
| empty_text_filled_from_parent | 20 |
| generic_enriched | 4052 |
| leading_zero_added | 5 |
| path_split | 28 |
| qualifier_context_added | 2162 |
| quotes_normalised | 1 |

## Duplicate codes after normalisation (kept, flagged)

- 030559: row 678 '030559'; row 6592 '30559'
- 03074330: row 794 '03074330'; row 6601 '3074330'
- 040210: row 896 '040210'; row 8951 '40210'
- 05119110: row 1076 '05119110'; row 10512 '5119110'
- 090121: row 1574 '090121'; row 20559 '90121'
- 230700: row 3193 '2307 00'; row 3194 '230700'
- 251400: row 3394 '2514 00'; row 3395 '251400'

## Rate lines not reachable after cleanup (3)

- S1-472: HSN Any chapter: Parts of goods of headings 8901, 8902, 8904, 8905, 8906, 8907
- S1-515: HSN Any chapter: Rosaries, prayer beads or Hawan samagri
- S1-516: HSN Any chapter: Biomass briquettes or solid bio fuel pellets

## Rate lines not reachable before cleanup (3)

- S1-472: HSN Any chapter: Parts of goods of headings 8901, 8902, 8904, 8905, 8906, 8907
- S1-515: HSN Any chapter: Rosaries, prayer beads or Hawan samagri
- S1-516: HSN Any chapter: Biomass briquettes or solid bio fuel pellets
