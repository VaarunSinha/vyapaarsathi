"""Settings for the whole app: paths, Param 2 connection, query cache and the notification citation.

Pipeline: transliterate (translit) -> Param 2 embed (param_client) -> search fields (fields) -> re-rank (rerank) -> rules (rules) -> answer (search).
Values can be overridden with environment variables or a .env file in the project folder
(KEY=value per line). Never commit .env: it holds the API key."""
import os, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
INDEX_DIR = ROOT / "index"
# evaluation/ sits beside src/ in the submission repo
EVAL_DIR = ROOT.parent / "evaluation" if (ROOT.parent / "evaluation").exists() else ROOT / "eval"

# Load .env if present (does not override variables already set in the shell).
for _env in (ROOT.parent / ".env", ROOT / ".env"):
  if _env.exists():
      for _line in _env.read_text(encoding="utf-8").splitlines():
          _line = _line.strip()
          if _line and not _line.startswith("#") and "=" in _line:
              _k, _v = _line.split("=", 1)
              os.environ.setdefault(_k.strip(), _v.strip().strip('"').strip("'"))

# --- Param 2 Embedding: the ONLY model in the product ---
# Event API (until 6 PM IST Dec 17). The default host and model name are the ones two public
# Embeddathon repos use; check them against the API page in your BharatGen portal.
# Self-hosted alternative: BharatGen's vLLM image (param2-embedding-serve) at http://<host>:8000/v1,
# with PARAM_MODEL set to whatever that server reports at /v1/models.
PARAM_BASE_URL = os.environ.get("PARAM_BASE_URL", "https://api-3cf4b59f.bharatgen.com/v1")
PARAM_API_KEY = os.environ.get("BHARATGEN_API_KEY") or os.environ.get("PARAM_API_KEY", "")
PARAM_MODEL = os.environ.get("PARAM_MODEL", "param2-embedding")

# Query instruction, from the model card: queries get a task instruction, documents get none.
# The model sees BOS + "<instruction>: " + text. How we pass it:
#   field  - send {"instruction": ...} in the request (what BharatGen's own server takes)  [default]
#   prefix - put "<instruction>: " in front of the query text ourselves
#   none   - send the query bare
# scripts/check_param.py tests which one the API honours and tells you what to set.
QUERY_INSTRUCTION = os.environ.get("PARAM_QUERY_INSTRUCTION", "Retrieve text based on user query.")
INSTRUCTION_MODE = os.environ.get("PARAM_INSTRUCTION_MODE", "field").lower()

# Optional output size: 2048 (full), or 1024 / 512 / 256 (the model card says these lose little).
# Empty = whatever the API returns (2048).
PARAM_DIMENSIONS = int(os.environ["PARAM_DIMENSIONS"]) if os.environ.get("PARAM_DIMENSIONS") else None

PARAM_BATCH = int(os.environ.get("PARAM_BATCH", "32"))          # texts per request
PARAM_MAX_RETRIES = int(os.environ.get("PARAM_MAX_RETRIES", "6"))
PARAM_TIMEOUT = float(os.environ.get("PARAM_TIMEOUT", "60"))

# Cache of query vectors (index/query_cache.json), so the demo and eval keep working
# after the shared API stops at 6 PM. Set PARAM_QUERY_CACHE=0 to turn it off.
QUERY_CACHE = os.environ.get("PARAM_QUERY_CACHE", "1") == "1"

# "Not sure" threshold on cosine similarity. Tune it with scripts/run_eval.py --sweep.
NO_MATCH_THRESHOLD = float(os.environ.get("NO_MATCH_THRESHOLD", "0.45"))
# If the top two lines are closer than this and have different rates, show both.
AMBIGUITY_MARGIN = float(os.environ.get("AMBIGUITY_MARGIN", "0.02"))

CITATION = "Notification No. 9/2025-Central Tax (Rate), dated 17 Sep 2025, in force from 22 Sep 2025"

def model_tag() -> str:
    """What the index and cache are keyed on: model, instruction mode and size."""
    return f"{PARAM_MODEL}|{INSTRUCTION_MODE}|{PARAM_DIMENSIONS or 'full'}"
