<div align="center">

<img src="src/app/static/app/icons/icon-192.png" width="96" alt="Vyapar Saathi logo">

# Vyapar Saathi &nbsp;·&nbsp; व्यापार साथी

### Find the right GST rate for any item, typed the way you say it.

Hindi · Hinglish · Tamil · Bengali · English

![PWA](https://img.shields.io/badge/PWA-installable-0c3fc5?logo=pwa&logoColor=white) ![Languages](https://img.shields.io/badge/languages-5-0c3fc5) ![Model](https://img.shields.io/badge/AI-Param%202%20Embedding-0c3fc5)

[**Live app**](https://vyapaarsathi.useyukti.com) &nbsp;|&nbsp; [How it works](#-how-it-works) &nbsp;|&nbsp; [Run it](#-run-it-locally) &nbsp;|&nbsp; [Deploy](#-deploy-to-aws) &nbsp;|&nbsp; [Results](#-results)

<br>

<img src="extra/story-images/meena-1.jpg" alt="Meena, a shopkeeper, holds a jar of honey and her phone, puzzled about its GST rate." width="760">

<sub>Meet Meena. She runs a kirana and chappal shop, and every bill needs an HSN code and a GST rate.</sub>

</div>

---

## ✨ What it does

A small shopkeeper types an item the way they say it, for example `शहद`, `chappal 800 ki`, `தேன்` or `মধু`. The app returns:

- the **GST rate**,
- the **HSN code**,
- the **exact line of the official rate schedule** it comes from, with a citation to the notification.

It also knows what it doesn't know:

| Situation | What the app does |
|---|---|
| The rate depends on price (`chappal 800 ki` vs `joote 3000 wale`) | Reads the price and applies the rule: 5% here, 18% there |
| The item is ambiguous (`sabun`: bath soap 5% or other soap 18%?) | **Asks which one** instead of guessing |
| It is a service or rent (`ghar ka kiraya`) | Says plainly it is not in the goods schedule |
| A whole messy bill | **Poora bill** works out the GST line by line |

**Who it's for:** India's 1.51 crore GST-registered sellers, most of them small shops, who today look up rates in English-only HSN search tools, ask a CA, or guess.

> Built for the **BharatGen Embeddathon**.

## 📱 See it

<div align="center">
<table>
<tr>
<td align="center"><img src="extra/app-screens/screen-result.jpg" width="240" alt="Result screen: Tamil query for honey returns 5% GST"><br><b>Any language, one answer</b><br><sub>தேன் → 5%, HSN 0409, Schedule I S.No 10</sub></td>
<td align="center"><img src="extra/app-screens/screen-sabun.jpg" width="240" alt="Which soap question screen"><br><b>Asks when unsure</b><br><sub>sabun → bath soap 5% or other soap 18%?</sub></td>
<td align="center"><img src="extra/app-screens/screen-bill.jpg" width="240" alt="Whole bill screen"><br><b>Whole bill at once</b><br><sub>Poora bill → GST line by line</sub></td>
</tr>
</table>
</div>

### 📲 It's a PWA: install it on your phone

Vyapar Saathi is a **Progressive Web App**. There is nothing to download from a store.

- **Android / Chrome:** open the app and tap **Install karein** on the prompt (or the browser menu, then *Install app*).
- **iPhone / Safari:** tap **Share**, then **Add to Home Screen**. The app shows these steps itself.
- Works full screen from the home screen, and the app shell and the 322 everyday-name suggestions work offline. Searching all 815 rate lines needs internet.

Pages: `/` landing, `/app/` the app, `/compare.html` side by side with keyword search.

### New in the app

- **Tap the citation** (*Notification ka asli text dekhein*) to see the exact row of the notification the answer comes from: schedule, S.No, HSN and the full official wording.
- **Poora bill** now has **Dobara try karein** (run the same bill again) and **Bill saaf karein** (clear it and start fresh).

## 📖 The story

<div align="center">
<table>
<tr>
<td><img src="extra/story-images/meena-2.jpg" width="380" alt="Meena serving customers in her busy shop"></td>
<td><img src="extra/story-images/meena-3.jpg" width="380" alt="Meena at night, frustrated by an error screen"></td>
</tr>
<tr>
<td align="center"><sub><b>A busy shop.</b> Hundreds of items, rates that changed in Sept 2025.</sub></td>
<td align="center"><sub><b>The portal says no.</b> The GST portal's search only reads 0-9 and A-Z.</sub></td>
</tr>
<tr>
<td><img src="extra/story-images/meena-4.jpg" width="380" alt="Meena holding an official notice, worried"></td>
<td><img src="extra/story-images/meena-5.jpg" width="380" alt="Meena speaks into her phone and a card with the answer rises"></td>
</tr>
<tr>
<td align="center"><sub><b>A wrong guess is costly.</b> Shortfall plus interest, or a penalty.</sub></td>
<td align="center"><sub><b>Say it your way.</b> The answer comes back with its source.</sub></td>
</tr>
<tr>
<td><img src="extra/story-images/meena-6.jpg" width="380" alt="A crumpled bill turns into neat blue cards"></td>
<td><img src="extra/story-images/meena-7.jpg" width="380" alt="Meena smiling at golden hour handing a customer a bag"></td>
</tr>
<tr>
<td align="center"><sub><b>A messy bill, sorted.</b></sub></td>
<td align="center"><sub><b>Back to selling.</b></sub></td>
</tr>
</table>
</div>

The full demo story and a 30-second script are in [`extra/docs/demo.md`](extra/docs/demo.md).

---

## 🧠 Only one AI model

The only AI model this product calls is **BharatGen's Param 2 Embedding** (`param2-embedding` on the event API). Everything else is plain, deterministic code: transliteration, rank fusion, the re-ranker, price and engine rules, the ambiguity rule and the citation. No LLM, nothing made up.

The API key is read only from the environment variable `BHARATGEN_API_KEY` (or a repo-root `.env` file, which is gitignored). See `.env.example`. **Never commit the key.**

<details>
<summary><b>Every model call</b> (click to expand)</summary>

<br>

All calls go through `src/app/param_client.py` and nothing else talks to a model.

| # | Where it's called | What is embedded | When |
|---|---|---|---|
| 1 | `src/app/index.py` | each schedule row (chapter title + HSN + legal description) | once, `build_index.py` |
| 2 | `src/app/fields.py` | short fields per row: item phrases cut from the legal line, chapter names, and the everyday-names list | once, `build_fields.py` |
| 3 | `src/scripts/build_hsn_clean.py` | the cleaned descriptions from the official HSN master list, each pointing to its rate line | once, `build_hsn_clean.py` |
| 4 | `src/app/search.py` | the shopkeeper's query, prices stripped, with the instruction "Retrieve text based on user query."; plus its Devanagari form when the query has Hindi words in Roman letters | once per new search (cached in `src/index/query_cache.json`) |
| 5 | `src/scripts/run_eval.py`, `eval_by_lang.py` | each test query | evaluation only |
| 6 | `src/scripts/check_param.py` | a few fixed test strings | connection check only |

Read-aloud on `/compare.html` uses the phone's built-in text-to-speech, which the rules allow for accessibility.

</details>

## ⚙️ How it works

```mermaid
flowchart LR
    Q["Shopkeeper types<br/>शहद · chappal 800 ki"] --> T["Transliterate<br/>Hinglish → Devanagari<br/>(word list, no model)"]
    T --> E["Param 2<br/>embeds the query"]
    E --> S["Score 3 search fields<br/>+ everyday names"]
    S --> F["Fuse rankings<br/>(reciprocal rank fusion)"]
    F --> R["Re-rank<br/>phonetic + price rules"]
    R --> A{"Ambiguous<br/>or out of scope?"}
    A -- no --> OK["Rate + HSN + schedule line<br/>+ citation"]
    A -- yes --> ASK["Ask which one,<br/>or say 'not sure'"]
```

1. **Data.** The GST rate notification (Notification 9/2025-Central Tax (Rate): all of Schedule I and Schedule II rows 1 to 269) plus a few everyday and electronics rows from secondary sources, 815 rows in all, is in `src/data/schedule.json`. Secondary rows are marked and the app says they are not yet checked.
2. **Clean HSN data.** The GST portal's HSN master list (`HSN_SAC.xlsx`, about 21,900 rows) is cleaned by `src/scripts/clean_hsn.py` into `src/data/hsn_clean.csv`. Cleaning fixes text only: no row or code is deleted. `src/scripts/build_hsn_clean.py` embeds it into the clean HSN field.
3. **Transliterate.** Hindi words typed in Roman letters are converted to Devanagari by a fixed word list (`src/app/translit.py`, Hindi only, no model). The converted text is an extra query, never a replacement, so English queries are not changed.
4. **Embed.** Param 2 embeds the query.
5. **Search fields.** The query is scored against the legal text and item phrases of each schedule line, the clean HSN field, and the everyday-names layer (322 everyday names in 5 languages, written for this project, not official text). The rankings are fused with reciprocal rank fusion. An exact everyday-name hit is ranked first.
6. **Re-rank.** A deterministic re-ranker reorders the top 10 using a phonetic match on Roman letters and the price or engine condition.
7. **Rules.** Plain code applies price and engine-size conditions, flags packaged-only rows, and asks for a choice when the top two lines are close with different rates.
8. **General ambiguity rule.** If the best clean-HSN entry under the top line maps to several rate lines with different rates, and the query has no cue that picks one (an exact everyday name, a price or engine size, or a word found in only one of the lines), the app shows those lines as a choice. This is how "sabun" asks bath soap 5% or other soap 18%.
9. **Scope rules (labelled).** `src/data/manual_additions.json` holds two hand-written rules: a phrase list for services and rent ("ghar ka kiraya"), and a rule for petrol or diesel cars, which are not in this rate schedule. Both answer "not sure" with a reason.
10. **Answer.** The answer carries the rate, HSN, schedule line and a citation to the notification. When the answer is "not sure" with no choices, the page shows the server's reason.

More in [`extra/docs/architecture.md`](extra/docs/architecture.md).

---

## 🚀 Run it locally

The built search index is already in the repo (`src/index/`), so you do **not** need to rebuild it or call the API just to run the app.

```bash
# 1. Set up
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt

# 2. Add your key (only needed for queries not already cached)
cp .env.example .env          # then put your key in BHARATGEN_API_KEY

# 3. Start the app
cd src && python -m app.server
```

Open **http://localhost:8080** (set `PORT=8081` to change it).

<details>
<summary><b>Rebuilding the index from scratch</b> (optional)</summary>

<br>

```bash
export BHARATGEN_API_KEY=...                      # or use .env
python src/scripts/check_param.py --quick         # is the API reachable?
python src/scripts/build_index.py                 # legal field, 815 rows
python src/scripts/build_fields.py                # item, chapter and everyday-names fields
python src/scripts/clean_hsn.py src/data/raw/HSN_SAC.xlsx   # writes src/data/hsn_clean.csv (already included)
python src/scripts/build_hsn_clean.py             # clean HSN field
```

`HSN_SAC.xlsx` is the GST portal's HSN list (see [`extra/docs/HSN.md`](extra/docs/HSN.md)). `src/data/hsn_clean.csv` is included, so `clean_hsn.py` only needs to run again if you start from a new download.

</details>

## ☁️ Deploy to AWS

The static pages are served by **AWS Amplify Hosting**. The search API (`src/lambda_handler.py`) runs on **AWS Lambda** behind a Function URL, with the index packaged inside it. Amplify rewrites `/api/*` to the Lambda, so the browser only talks to one domain.

```mermaid
flowchart LR
    U["Browser<br/>vyapaarsathi.useyukti.com"] --> AMP["Amplify Hosting<br/>static pages"]
    U -- "/api/*" --> AMP
    AMP -- "rewrite (200)" --> LAM["Lambda Function URL<br/>Python 3.13 · numpy · index"]
    LAM --> P["Param 2 API<br/>(only for new queries)"]
```

| Part | Where | Notes |
|---|---|---|
| Frontend | Amplify app `vyapaarsathi` | Files from `src/app/static`, zipped and deployed |
| API | Lambda `vyapaarsathi-api` (arm64, 1 GB) | `BHARATGEN_API_KEY` set as an environment variable |
| Rewrite | Amplify custom rule | `/api/<*>` → Lambda Function URL `/api/<*>` (status 200) |
| Domain | `vyapaarsathi.useyukti.com` | Two CNAME records (certificate validation and the site) |

The key lives only in the Lambda and Amplify environment variables. It is never committed.

## 🧪 Evaluation

```bash
python src/scripts/run_eval.py --hsn               # writes evaluation/results.md (config comparison)
python src/scripts/eval_by_lang.py --out evaluation/by_language.md
cd src && python -m unittest discover -s tests     # 7 transliteration tests
```

## 📊 Results

91 in-scope test queries in 5 languages, real Param 2 run, app path (top-1 / top-3 / top-5):

| Set | Top-1 | Top-3 | Top-5 |
|---|---|---|---|
| **Held out** (headline number) | **74** | **83** | **83** |
| Full set (inflated, see note) | 84 | 89 | 89 |

- **Held out:** only Hindi, Hinglish and English everyday names are indexed, so the Tamil and Bengali queries are a fair test of the names layer.
- **Why the full set is inflated:** 58 of the 91 eval queries appear word for word in the everyday-names list.
- **Schedule only, without the names layer:** 46% top-1, 67% top-3 (42 and 61 of 91). **Keyword search: 10% top-1.**
- **Answer level:** 81 right, 4 wrong, 4 shown as a choice (the right line is in the list each time), 2 asking for the price, and both out-of-scope queries refused.
- **Unit tests:** 7 of 7 pass. Median search latency about 0.03 s.

Experiments that did not work, and the steps that led here, are in [`evaluation/EXPERIMENTS.md`](evaluation/EXPERIMENTS.md).

## 🗂️ Repo map

```
src/
  app/            server, search engine, re-ranker, rules, static frontend
  scripts/        index builders, HSN cleaning, evaluation
  data/           rate schedule, clean HSN list, everyday names, raw notification
  index/          built search index (vectors and query cache)
  lambda_handler.py   AWS Lambda entry point
evaluation/       test queries, results, experiments
extra/            docs, app screens, story illustrations
```

Docs: [architecture](extra/docs/architecture.md) · [search fields](extra/docs/search-fields.md) · [HSN data](extra/docs/HSN.md) · [interface](extra/docs/interface.md) · [demo](extra/docs/demo.md) · [handoff notes](HANDOFF.md)

## 🌐 Languages tested

Hindi, Hinglish (Hindi in Latin letters), Tamil, Bengali, English.

## ⚠️ Known gaps

- Schedule II from row 270, Schedules III to VII and the nil-rated list are not in the data yet.
- Electronics and the other C-rows come from secondary summaries and are not checked against the notification.
- The Tamil and Bengali everyday names have not been checked by a native speaker.
- "sarson ka tel" returns sunflower oil first and mustard oil second (both 5%).
- The services and rent check and the car rule are hand-written phrase lists, labelled in `src/data/manual_additions.json`.
- Rates are guidance from the notification text, not legal or tax advice. Check with your CA.

## 🙏 Credits

- **Model:** BharatGen Param 2 Embedding.
- **Data:** Notification 9/2025-Central Tax (Rate), 17 Sep 2025; everyday and electronics rows (C06 to C38) from the GST Council FAQ, ClearTax and PIB summaries, marked as secondary; HSN master list from the GST portal.
- **Illustrations of Meena:** made for this project.
- **Design:** Yukti's visual style.
