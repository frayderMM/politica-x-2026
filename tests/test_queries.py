"""Tests de construccion de queries."""
from src.collection.queries import (
    build_hashtag_queries, build_keyword_queries, build_account_queries,
)

CFG = {
    "time_window": {"start_date": "2026-04-01", "end_date": "2026-04-15"},
    "filters": {"lang": "es"},
    "hashtags": ["Peru2026"],
    "keywords": ["Keiko Fujimori"],
    "candidates": [
        {"id": "keiko", "name": "Keiko F.", "handles": ["KeikoFujimori"]},
    ],
}


def test_hashtag_queries():
    qs = build_hashtag_queries(CFG)
    assert len(qs) == 1
    assert qs[0]["query"].startswith("#Peru2026")
    assert "lang:es" in qs[0]["query"]


def test_keyword_queries():
    qs = build_keyword_queries(CFG)
    assert any('"Keiko Fujimori"' in q["query"] for q in qs)


def test_account_queries():
    qs = build_account_queries(CFG)
    assert qs[0]["query"].startswith("from:KeikoFujimori")
    assert qs[0]["candidate"] == "keiko"
