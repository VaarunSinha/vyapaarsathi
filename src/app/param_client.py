"""Param 2 client: step 2 of the pipeline, the only place the product calls a model.

Pipeline: transliterate (translit) -> Param 2 embed (param_client) -> search fields (fields) -> re-rank (rerank) -> rules (rules) -> answer (search).
embed_documents() embeds schedule rows, HSN texts and everyday names (no instruction).
embed_query() embeds one shopkeeper query with the retrieval instruction and caches the vector in
index/query_cache.json. Failures raise ParamError, which the server returns as an error answer."""
import json, time, threading, urllib.request, urllib.error
import numpy as np
from . import config

class ParamError(RuntimeError):
    pass

def _request(payload):
    if not config.PARAM_BASE_URL:
        raise ParamError("PARAM_BASE_URL is not set.")
    if not config.PARAM_API_KEY and "localhost" not in config.PARAM_BASE_URL and "127.0.0.1" not in config.PARAM_BASE_URL:
        raise ParamError("BHARATGEN_API_KEY is not set. Put it in your shell (export BHARATGEN_API_KEY=...) or in .env at the repo root.")
    url = config.PARAM_BASE_URL.rstrip("/") + "/embeddings"
    # Explicit User-Agent: the API sits behind Cloudflare, which refuses the default
    # "Python-urllib" agent with HTTP 403 (error code 1010).
    headers = {"Content-Type": "application/json", "User-Agent": "vyapar-saathi/1.0 (+embeddathon)"}
    if config.PARAM_API_KEY:
        headers["Authorization"] = f"Bearer {config.PARAM_API_KEY}"
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    delay = 1.0
    for attempt in range(1, config.PARAM_MAX_RETRIES + 1):
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=config.PARAM_TIMEOUT) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            detail = e.read()[:400].decode("utf-8", "replace")
            if e.code in (401, 403):
                raise ParamError(f"HTTP {e.code}: the API key was refused. Check BHARATGEN_API_KEY. ({detail})")
            if e.code == 429 or e.code >= 500:
                if attempt == config.PARAM_MAX_RETRIES:
                    raise ParamError(f"HTTP {e.code} after {attempt} tries (rate limit or server error): {detail}")
                wait = delay
                ra = e.headers.get("Retry-After") if e.headers else None
                if ra and ra.replace(".", "", 1).isdigit():
                    wait = max(wait, float(ra))
                time.sleep(min(wait, 60))
                delay = min(delay * 2, 30)
                continue
            raise ParamError(f"HTTP {e.code}: {detail}")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if attempt == config.PARAM_MAX_RETRIES:
                raise ParamError(f"Could not reach {url}: {e}")
            time.sleep(delay)
            delay = min(delay * 2, 30)

def _post_embeddings(texts, instruction=None):
    out = []
    for i in range(0, len(texts), config.PARAM_BATCH):
        chunk = texts[i:i + config.PARAM_BATCH]
        payload = {"model": config.PARAM_MODEL, "input": chunk}
        if config.PARAM_DIMENSIONS:
            payload["dimensions"] = config.PARAM_DIMENSIONS
        if instruction:
            payload["instruction"] = instruction
        data = _request(payload)
        items = data.get("data") if isinstance(data, dict) else None
        if not items or len(items) != len(chunk):
            raise ParamError(f"Unexpected response: {str(data)[:300]}")
        out.extend(d["embedding"] for d in sorted(items, key=lambda d: d.get("index", 0)))
    m = np.asarray(out, dtype=np.float32)
    if config.PARAM_DIMENSIONS and m.shape[1] > config.PARAM_DIMENSIONS:
        m = m[:, :config.PARAM_DIMENSIONS]          # model card: keep the first N values, re-normalise
    return m

def _normalize(m):
    return m / np.clip(np.linalg.norm(m, axis=1, keepdims=True), 1e-9, None)

# ---------------- query cache (keeps the demo alive after the API stops) ----------------
_cache_lock = threading.Lock()
_cache = None
def _cache_path():
    return config.INDEX_DIR / "query_cache.json"
def _cache_get(key):
    global _cache
    if not config.QUERY_CACHE:
        return None
    with _cache_lock:
        if _cache is None:
            p = _cache_path()
            _cache = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        v = _cache.get(key)
    return np.asarray(v, dtype=np.float32) if v is not None else None
def _cache_put(key, vec):
    global _cache
    if not config.QUERY_CACHE:
        return
    with _cache_lock:
        if _cache is None:
            _cache = {}
        _cache[key] = [round(float(x), 6) for x in vec]
        config.INDEX_DIR.mkdir(exist_ok=True)
        tmp = _cache_path().with_suffix(".tmp")
        tmp.write_text(json.dumps(_cache, ensure_ascii=False), encoding="utf-8")
        tmp.replace(_cache_path())

def embed_documents(texts):
    """PARAM 2 CALL #1: embed schedule rows (passages). No instruction, per the model card."""
    m = _post_embeddings(texts)
    return _normalize(m)

def embed_query_raw(query, mode=None):
    """Embed one query with a given instruction mode, no cache. Used by check_param.py."""
    mode = mode or config.INSTRUCTION_MODE
    ins = config.QUERY_INSTRUCTION
    if mode == "field":
        m = _post_embeddings([query], instruction=ins)
    elif mode == "prefix":
        m = _post_embeddings([f"{ins}: {query}"])
    else:
        m = _post_embeddings([query])
    return _normalize(m)[0]

def embed_query(query):
    """PARAM 2 CALL #2: embed one shopkeeper query, with the retrieval instruction."""
    key = config.model_tag() + "\t" + query
    v = _cache_get(key)
    if v is not None:
        return v
    v = embed_query_raw(query)
    _cache_put(key, v)
    return v
