# First real Param 2 run (17 Dec 2026, before field search)

Model: param2-embedding · instruction mode: field · dims: full · rows: 815 · queries: 93.
Search was plain cosine over each row's full legal text.

| Language | Embedding top-1 | Embedding top-3 | Keyword top-1 |
|---|---|---|---|
| bn | 38% (3/8) | 50% (4/8) | 0% (0/8) |
| en | 67% (2/3) | 67% (2/3) | 33% (1/3) |
| hi | 36% (12/33) | 67% (22/33) | 0% (0/33) |
| hinglish | 31% (10/32) | 44% (14/32) | 25% (8/32) |
| ta | 20% (3/15) | 33% (5/15) | 0% (0/15) |
| **all** | **33% (30/91)** | **52% (47/91)** | **10% (9/91)** |

Price and engine-size rules: 100% (5/5).
An absolute similarity threshold did not separate in-scope from out-of-scope queries below 0.50, which is why the app now uses a top-1 vs top-2 margin rule.

What we learned: one-word everyday names (शहद, अगरबत्ती, laung) don't land on long legal wording. The fix was to embed several short fields per row (item phrase cut from the legal line, chapter name, legal text), score each row by its best field, and fuse with keyword search. Re-run `run_eval.py` to get the current numbers.
