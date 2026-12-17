"""AWS Lambda entry point (Function URL) for /api/search and /api/health.

The static pages are served by Amplify Hosting; Amplify proxies /api/* here.
BHARATGEN_API_KEY comes from the Lambda environment. The package ships the built index,
so no model call is needed except for queries not already in query_cache.json."""
import json, os, shutil, pathlib

from app import config, param_client

# Lambda's code dir is read-only: keep the query cache in /tmp (seeded from the shipped one).
_TMP = pathlib.Path("/tmp/query_cache.json")
_SEED = config.INDEX_DIR / "query_cache.json"
if not _TMP.exists() and _SEED.exists():
    shutil.copy(_SEED, _TMP)
param_client._cache_path = lambda: _TMP

from app.search import Engine  # noqa: E402  (after the cache patch)
from app.source import get_source  # noqa: E402

ENGINE = Engine()


def _resp(obj, code=200):
    return {
        "statusCode": code,
        "headers": {"Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store"},
        "body": json.dumps(obj, ensure_ascii=False),
    }


def handler(event, context):
    path = event.get("rawPath", "")
    qs = event.get("queryStringParameters") or {}
    if path == "/api/health":
        return _resp({"ok": True, "model": ENGINE.meta["model"], "rows": ENGINE.meta["n"]})
    if path == "/api/source":
        src = get_source((qs.get("id") or "").strip()[:20])
        return _resp(src, 200) if src else _resp({"error": "unknown id"}, 404)
    if path == "/api/search":
        q = (qs.get("q") or "").strip()[:200]
        price = qs.get("price")
        if not q:
            return _resp({"status": "empty"})
        if not any(ch.isalpha() for ch in q):
            return _resp({"status": "not_sure", "alternatives": [], "query": q,
                          "message": "Please type the item name, for example शहद or chappal."})
        try:
            ans = ENGINE.search(q, float(price) if price else None)
        except Exception as e:
            return _resp({"status": "error", "message": str(e)}, 500)
        ans["keyword"] = ENGINE.keyword(q)
        return _resp(ans)
    return _resp({"error": "not found"}, 404)
