"""Construccion de queries para twscrape a partir del YAML de configuracion."""
from __future__ import annotations
from typing import Any, Dict, Iterable, List


def _date_filter(start: str, end: str) -> str:
    return f"since:{start} until:{end}"


def build_hashtag_queries(cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Genera una query por hashtag, con filtro de idioma y ventana temporal."""
    queries = []
    start = cfg["time_window"]["start_date"]
    end = cfg["time_window"]["end_date"]
    lang = cfg["filters"].get("lang", "es")
    for h in cfg["hashtags"]:
        q = f"#{h} lang:{lang} {_date_filter(start, end)}"
        queries.append({"type": "hashtag", "label": h, "query": q})
    return queries


def build_keyword_queries(cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Genera queries por palabra clave (frases entre comillas)."""
    queries = []
    start = cfg["time_window"]["start_date"]
    end = cfg["time_window"]["end_date"]
    lang = cfg["filters"].get("lang", "es")
    for k in cfg["keywords"]:
        phrase = f'"{k}"' if " " in k else k
        q = f"{phrase} lang:{lang} {_date_filter(start, end)}"
        queries.append({"type": "keyword", "label": k, "query": q})
    return queries


def build_account_queries(cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Genera queries por handle (from:USERNAME)."""
    queries = []
    start = cfg["time_window"]["start_date"]
    end = cfg["time_window"]["end_date"]
    for cand in cfg["candidates"]:
        for handle in cand["handles"]:
            q = f"from:{handle} {_date_filter(start, end)}"
            queries.append({
                "type": "account",
                "label": handle,
                "candidate": cand["id"],
                "query": q,
            })
    return queries


def build_all_queries(cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Concatena hashtag, keyword y account queries."""
    return (
        build_hashtag_queries(cfg)
        + build_keyword_queries(cfg)
        + build_account_queries(cfg)
    )


__all__ = [
    "build_hashtag_queries",
    "build_keyword_queries",
    "build_account_queries",
    "build_all_queries",
]
