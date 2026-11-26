"""Offline search over Hisn's Markdown SOC runbooks."""

from __future__ import annotations

import math
import re
from pathlib import Path
from collections import Counter

RUNBOOK_DIR = Path(__file__).resolve().parent / "data" / "runbooks"
_TOKEN_RE = re.compile(r"[a-z0-9]+|[\u0600-\u06ff]+", re.IGNORECASE)

# Small, deterministic stop-word list; no network or external model is used.
_STOP = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "in", "is", "it", "of", "on", "or", "the", "to", "with", "when",
    "after", "before", "if", "this", "that", "same", "any", "has",
    "have", "been", "into", "your", "their", "then",
}

def _tokens(text: str) -> list[str]:
    return [t.lower() for t in _TOKEN_RE.findall(text) if t.lower() not in _STOP]

def _load_runbooks() -> list[dict]:
    docs = []
    if not RUNBOOK_DIR.exists():
        return docs
    for path in sorted(RUNBOOK_DIR.glob("RB-*.md")):
        raw = path.read_text(encoding="utf-8")
        runbook_id = path.stem
        title = path.stem
        body = raw
        if raw.startswith("---"):
            parts = raw.split("---", 2)
            if len(parts) == 3:
                front, body = parts[1], parts[2]
                for line in front.splitlines():
                    if ":" in line:
                        key, value = line.split(":", 1)
                        if key.strip() == "id":
                            runbook_id = value.strip().strip("'\"")
                        elif key.strip() == "title":
                            title = value.strip().strip("'\"")
        body = re.sub(r"(?m)^#+\s*", "", body).strip()
        docs.append({
            "id": runbook_id,
            "title": title,
            "body": body,
            "tokens": _tokens(title + " " + body),
        })
    return docs

_RUNBOOKS = _load_runbooks()

def search_runbooks(query: str, k: int = 3) -> list[dict]:
    """Return the best matching runbooks using a deterministic BM25-style ranker."""
    if not isinstance(query, str) or not query.strip():
        return []
    try:
        limit = max(1, min(10, int(k)))
    except (TypeError, ValueError, OverflowError):
        limit = 1

    q_tokens = _tokens(query)
    if not q_tokens or not _RUNBOOKS:
        return []

    n_docs = len(_RUNBOOKS)
    avg_len = sum(len(d["tokens"]) for d in _RUNBOOKS) / max(n_docs, 1)
    doc_freq = Counter()
    term_freqs = []
    for doc in _RUNBOOKS:
        tf = Counter(doc["tokens"])
        term_freqs.append(tf)
        doc_freq.update(set(doc["tokens"]))

    scored = []
    for doc, tf in zip(_RUNBOOKS, term_freqs):
        length = len(doc["tokens"])
        score = 0.0
        for term in q_tokens:
            freq = tf.get(term, 0)
            if not freq:
                continue
            df = doc_freq[term]
            idf = math.log(1 + (n_docs - df + 0.5) / (df + 0.5))
            denom = freq + 1.5 * (1 - 0.75 + 0.75 * length / max(avg_len, 1))
            score += idf * (freq * 2.5) / denom
        # Exact phrase/word overlap gives short, clear queries a useful signal.
        title_tokens = set(_tokens(doc["title"]))
        score += 0.35 * sum(1 for t in set(q_tokens) if t in title_tokens)
        if score > 0:
            snippet = doc["body"][:500].strip()
            scored.append({
                "id": doc["id"],
                "title": doc["title"],
                "snippet": snippet,
                "score": float(score),
            })

    scored.sort(key=lambda item: (-item["score"], item["id"]))
    return scored[:limit]
