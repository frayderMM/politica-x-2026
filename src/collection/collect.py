"""Recoleccion de tweets con twscrape.

Uso:
    python -m src.collection.collect --config configs/collection.yaml

Requisitos previos:
    - Cuentas de X anadidas a twscrape (ver setup_accounts.md)
    - Variables de entorno o .env con credenciales si aplica
"""
from __future__ import annotations
import argparse
import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.utils.config import load_config
from src.utils.logger import setup_logger, logger
from src.collection.queries import build_all_queries

try:
    from twscrape import API, gather
    TWSCRAPE_AVAILABLE = True
except ImportError:
    TWSCRAPE_AVAILABLE = False


def _tweet_to_dict(t: Any, query_meta: Dict[str, Any]) -> Dict[str, Any]:
    """Normaliza un objeto Tweet de twscrape a un dict serializable."""
    return {
        "tweet_id": str(getattr(t, "id", "")),
        "user_id": str(getattr(getattr(t, "user", None), "id", "")),
        "username": getattr(getattr(t, "user", None), "username", ""),
        "user_displayname": getattr(getattr(t, "user", None), "displayname", ""),
        "user_followers": getattr(getattr(t, "user", None), "followersCount", 0),
        "user_verified": getattr(getattr(t, "user", None), "verified", False),
        "created_at": t.date.isoformat() if getattr(t, "date", None) else None,
        "text": getattr(t, "rawContent", "") or getattr(t, "content", ""),
        "lang": getattr(t, "lang", None),
        "retweets": getattr(t, "retweetCount", 0),
        "likes": getattr(t, "likeCount", 0),
        "replies": getattr(t, "replyCount", 0),
        "quotes": getattr(t, "quoteCount", 0),
        "views": getattr(t, "viewCount", 0),
        "hashtags": [h.text for h in (getattr(t, "hashtags", []) or [])],
        "mentions": [m.username for m in (getattr(t, "mentionedUsers", []) or [])],
        "urls": [u.url for u in (getattr(t, "links", []) or [])],
        "is_retweet": getattr(t, "retweetedTweet", None) is not None,
        "is_reply": getattr(t, "inReplyToTweetId", None) is not None,
        "source_query_type": query_meta.get("type"),
        "source_query_label": query_meta.get("label"),
        "candidate_target": query_meta.get("candidate"),
        "collected_at": datetime.now(timezone.utc).isoformat(),
    }


async def collect_query(api: "API", q: Dict[str, Any], limit: int) -> List[Dict[str, Any]]:
    """Recolecta tweets para una query individual."""
    logger.info(f"[{q['type']:8}] '{q['label']}' -> {q['query']}")
    tweets = await gather(api.search(q["query"], limit=limit))
    rows = [_tweet_to_dict(t, q) for t in tweets]
    logger.info(f"  -> {len(rows)} tweets recolectados")
    return rows


def _write_jsonl(rows: List[Dict[str, Any]], out_path: Path) -> None:
    """Escribe filas en formato JSONL."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


async def run_collection(cfg: Dict[str, Any], max_queries: Optional[int] = None) -> Dict[str, int]:
    """Ejecuta la recoleccion completa. Retorna estadisticas."""
    if not TWSCRAPE_AVAILABLE:
        logger.error("twscrape no esta instalado. Ejecute: pip install twscrape")
        return {"total": 0, "queries": 0}

    api = API()  # usa accounts.db por defecto
    queries = build_all_queries(cfg)
    if max_queries:
        queries = queries[:max_queries]

    out_dir = Path(cfg["output"]["raw_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = out_dir / f"tweets_{timestamp}.jsonl"

    total = 0
    per_query_limit = cfg["limits"]["max_tweets_per_query"]
    max_total = cfg["limits"]["max_tweets_total"]

    for q in queries:
        if total >= max_total:
            logger.warning(f"Limite total alcanzado: {total}/{max_total}")
            break
        rows = await collect_query(api, q, per_query_limit)
        _write_jsonl(rows, out_path)
        total += len(rows)
        await asyncio.sleep(cfg["limits"]["rate_limit_sleep_seconds"])

    logger.success(f"Recoleccion completada: {total} tweets en {out_path}")
    return {"total": total, "queries": len(queries), "output": str(out_path)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Recolector de tweets - Peru 2026")
    parser.add_argument("--config", default="configs/collection.yaml")
    parser.add_argument("--max-queries", type=int, default=None,
                        help="Limita el numero de queries (util para pruebas)")
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args()

    setup_logger(level=args.log_level)
    cfg = load_config(args.config)
    asyncio.run(run_collection(cfg, max_queries=args.max_queries))


if __name__ == "__main__":
    main()
