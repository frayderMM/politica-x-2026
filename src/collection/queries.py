"""Construccion de queries de busqueda para X/Twitter.

Cada query es un dict con la informacion necesaria para:
  - armar la URL de busqueda en x.com
  - etiquetar los tweets recolectados con su origen

El formato es agnostico del motor (Playwright, API oficial, twscrape, etc.).
"""
from __future__ import annotations
from typing import Any, Dict, List
from urllib.parse import quote_plus


def _date_filter(start: str, end: str) -> str:
    """Filtro temporal de X: since:YYYY-MM-DD until:YYYY-MM-DD."""
    return f"since:{start} until:{end}"


def _build_query_url(raw_query: str) -> str:
    """Convierte una query de X en URL de busqueda 'Latest'."""
    return f"https://x.com/search?q={quote_plus(raw_query)}&src=typed_query&f=live"


def build_hashtag_queries(cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Una query por hashtag, con filtro de idioma y fechas."""
    out = []
    start = cfg["time_window"]["start_date"]
    end = cfg["time_window"]["end_date"]
    lang = cfg["filters"].get("lang", "es")
    for h in cfg["hashtags"]:
        q = f"#{h} lang:{lang} {_date_filter(start, end)}"
        out.append({
            "type": "hashtag",
            "label": h,
            "query": q,
            "url": _build_query_url(q),
            "candidate": None,
        })
    return out


def build_keyword_queries(cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Una query por palabra clave (frases entre comillas)."""
    out = []
    start = cfg["time_window"]["start_date"]
    end = cfg["time_window"]["end_date"]
    lang = cfg["filters"].get("lang", "es")
    for k in cfg["keywords"]:
        phrase = f'"{k}"' if " " in k else k
        q = f"{phrase} lang:{lang} {_date_filter(start, end)}"
        out.append({
            "type": "keyword",
            "label": k,
            "query": q,
            "url": _build_query_url(q),
            "candidate": None,
        })
    return out


def build_account_queries(cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Una query por cuenta oficial (from:USERNAME)."""
    out = []
    start = cfg["time_window"]["start_date"]
    end = cfg["time_window"]["end_date"]
    for cand in cfg["candidates"]:
        for handle in cand["handles"]:
            q = f"from:{handle} {_date_filter(start, end)}"
            out.append({
                "type": "account",
                "label": handle,
                "query": q,
                "url": _build_query_url(q),
                "candidate": cand["id"],
            })
    return out


def build_all_queries(cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Concatena hashtag + keyword + account."""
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
