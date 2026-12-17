"""Search engine: ties the pipeline together for one shopkeeper query.

Pipeline: clean the query (rules.clean_query) -> transliterate Hinglish (translit) -> Param 2 embed
(param_client) -> score the search fields (fields) -> fuse and rank (fields.rank_live) -> labelled
manual additions (manual) -> deterministic re-rank (rerank) -> general ambiguity rule (ambiguity)
-> price/engine rules and the answer (rules.decide). The HTTP layer is server.py."""
import threading
from . import index, rules
from .param_client import embed_query
from .baseline import keyword_search
from .fields import Fields, rank_live
from . import translit, rerank, manual, ambiguity

# Live setup: legal + item + clean HSN field fused with RRF, everyday-names layer and re-ranker on.
# The "search" label in answers names the fused fields. Floor and margin were tuned with run_eval.
CONFIG, FLOOR, MARGIN = "LIH", 0.60, 0.03

class Engine:
    def __init__(self):
        self.rows, self.vecs, self.meta = index.load()
        self.F = Fields(self.rows, self.vecs)
        self._lock = threading.Lock()

    def ranked(self, query, use_names=None, name_langs=None):
        """Fused ranking for one query. One Param 2 call per new query (cached after)."""
        cq = rules.clean_query(query)
        qv = embed_query(cq)
        sc = self.F.scores(qv, name_langs)
        v = translit.variant(cq)          # Hindi words in Roman script -> Devanagari (lexicon, no model)
        sc_var = self.F.scores(embed_query(v), name_langs) if v else None
        with self._lock:      # rank_live leaves its fused scores on F; the server is threaded
            order, conf, exact = rank_live(self.F, sc, query,
                             True if use_names is None else use_names, name_langs, sc_var)
            fused = self.F.last_fused
        if len(order) > 1:
            new_order = rerank.rerank(self.rows, order, fused, query)
            # exact everyday-name hits keep their place at the front, in fused order
            ex = [i for i in order if i in exact]
            order = ex + [i for i in new_order if i not in set(ex)]
        return order, conf, exact

    def search(self, query, price=None, k=5):
        msg = manual.scope_message(query)          # labelled manual rule: services, rent, petrol cars
        if msg:
            return {"status": "not_sure", "message": msg, "alternatives": [], "query": query,
                    "model": self.meta["model"], "manual_rule": True}
        order, conf, exact = self.ranked(query)
        scored = [(float(conf[i]), self.rows[i]) for i in order[:k]]
        if not scored:
            return {"status": "not_sure", "message": "I couldn't find a sure match in the rate schedule. Check with your CA.",
                    "alternatives": [], "query": query, "model": self.meta["model"]}
        sure = order[0] in exact
        if len(exact) > 1 and len({float(self.rows[i]["rate"]) for i in exact}) > 1:
            # one everyday word, several lines with different rates (e.g. sabun): show them, don't guess
            ex = [i for i in order if i in exact][:3]
            return {"status": "not_sure", "choose": True, "message": "This word fits lines with different rates. Which one do you mean?",
                    "alternatives": [{"score": round(float(conf[i]), 3), **rules._brief(self.rows[i])} for i in ex],
                    "query": query, "model": self.meta["model"], "search": CONFIG + "+names"}
        hm = None
        if self.F.has_hsn:
            cq = rules.clean_query(query)
            qvs = [embed_query(cq)] + ([embed_query(v)] if (v := translit.variant(cq)) else [])
            hm = self.F.best_hsn(qvs, order[0])
        tied = ambiguity.tied_lines(hm, order[0], self.rows, query, price)
        if tied and not sure and not ambiguity.condition_given(query, tied, self.rows, price) \
                and len(ambiguity.cue_rows(query, tied, self.rows)) != 1:
            # General rule: the matched official HSN entry covers rate lines with different rates and the
            # query has no cue that picks one, so ask which one instead of guessing.
            return {"status": "not_sure", "choose": True,
                    "message": "This HSN code covers lines with different rates. Which one do you mean?",
                    "alternatives": [{"score": round(float(conf[i]), 3), **rules._brief(self.rows[i])} for i in tied[:3]],
                    "hsn_match": {k: hm[k] for k in ("codes", "text", "score")},
                    "query": query, "model": self.meta["model"], "search": CONFIG}
        ans = rules.decide(scored, query, price, floor=FLOOR, margin=MARGIN, sure=sure)
        ans["query"] = query
        ans["model"] = self.meta["model"]
        ans["search"] = CONFIG + "+names"
        if hm and ans.get("row"):
            ans["hsn_match"] = {k: hm[k] for k in ("codes", "text", "score")}   # official HSN directory entry that matched
        return ans

    def keyword(self, query):
        return keyword_search(query, self.rows)
