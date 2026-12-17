"""HTTP layer: serves the static app and /api/search, /api/health. Answers are never cached.

    cd src && python -m app.server        # http://localhost:8080 (PORT=... to change)

Pipeline: transliterate (translit) -> Param 2 embed (param_client) -> search fields (fields) -> re-rank (rerank) -> rules (rules) -> answer (search).
Each query is cut to 200 characters; blank input returns "empty" and input without letters returns
"not sure". Errors are returned as JSON so the page stays up."""
import json, os, urllib.parse
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from .search import Engine
from .source import get_source

ENGINE = Engine()
STATIC = os.path.join(os.path.dirname(__file__), "static")

class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=STATIC, **kw)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == "/api/search":
            p = urllib.parse.parse_qs(u.query)
            q = (p.get("q") or [""])[0].strip()[:200]
            price = p.get("price", [None])[0]
            if not q:
                return self._json({"status": "empty"})
            if not any(ch.isalpha() for ch in q):
                # only digits, emoji or symbols: nothing to search for, so don't guess
                return self._json({"status": "not_sure", "alternatives": [], "query": q,
                                   "message": "Please type the item name, for example शहद or chappal."})
            try:
                ans = ENGINE.search(q, float(price) if price else None)
            except Exception as e:  # keep the page alive in a demo
                return self._json({"status": "error", "message": str(e)}, 500)
            ans["keyword"] = ENGINE.keyword(q)
            return self._json(ans)
        if u.path == "/api/source":
            rid = (urllib.parse.parse_qs(u.query).get("id") or [""])[0].strip()[:20]
            src = get_source(rid)
            return self._json(src if src else {"error": "unknown id"}, 200 if src else 404)
        if u.path == "/api/health":
            return self._json({"ok": True, "model": ENGINE.meta["model"], "rows": ENGINE.meta["n"]})
        return super().do_GET()

    def _json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")      # never cache /api answers
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    print(f"Vyapar Saathi on http://localhost:{port}  (model: {ENGINE.meta['model']})")
    ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()
