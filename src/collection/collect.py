"""Recolector de tweets de X usando Playwright (sesion logueada).

Estrategia:
  - Reusa la sesion guardada por src.collection.login (cookies en
    data/auth/session.json).
  - Por cada query del YAML, abre la URL de busqueda 'Latest' en x.com.
  - Hace scroll progresivo y extrae los <article role="article"> visibles.
  - Cada tweet se guarda como una linea JSONL en data/raw/.

Uso:
    python -m src.collection.collect --config configs/collection.yaml
    python -m src.collection.collect --max-queries 2   # prueba rapida

Notas:
  - Playwright NO es asincrono aqui: usamos sync_api porque es mas
    legible para un proyecto academico.
  - Si te aparece captcha durante el scraping, el script duerme y
    avisa por consola; resuelvelo manualmente y continua.
"""
from __future__ import annotations
import argparse
import json
import os
import random
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from playwright.sync_api import (
    Page, BrowserContext, sync_playwright, TimeoutError as PWTimeout
)

from src.collection.queries import build_all_queries
from src.utils.config import load_config
from src.utils.logger import setup_logger, logger


TWEET_SELECTOR = 'article[data-testid="tweet"]'
LOGIN_HINTS = ("/i/flow/login", "/login")


# -------------------- Extraccion de un tweet --------------------

def _safe_text(page_locator) -> str:
    """Retorna el text_content de un locator, '' si falla."""
    try:
        return (page_locator.text_content() or "").strip()
    except Exception:
        return ""


def _parse_count(s: str) -> int:
    """Convierte '1.2K', '3M', '15' en int."""
    if not s:
        return 0
    s = s.replace(",", "").replace(".", "").strip()
    mult = 1
    if s.endswith("K"):
        mult, s = 1_000, s[:-1]
    elif s.endswith("M"):
        mult, s = 1_000_000, s[:-1]
    try:
        return int(float(s) * mult)
    except ValueError:
        return 0


def _extract_tweet(article, query_meta: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Extrae los campos de un <article data-testid='tweet'>."""
    try:
        # ID del tweet -> del link al status
        href = article.locator('a[href*="/status/"]').first.get_attribute("href") or ""
        # Formatos posibles: /USUARIO/status/ID, /USUARIO/status/ID/photo/1
        tweet_id = ""
        username = ""
        if "/status/" in href:
            parts = href.split("/status/")
            username = parts[0].lstrip("/").split("/")[0]
            tweet_id = parts[1].split("/")[0].split("?")[0]

        if not tweet_id:
            return None  # tweet sin id no sirve

        # Texto
        text_el = article.locator('div[data-testid="tweetText"]')
        text = _safe_text(text_el) if text_el.count() > 0 else ""

        # Fecha
        time_el = article.locator("time").first
        created_at = ""
        try:
            created_at = time_el.get_attribute("datetime") or ""
        except Exception:
            pass

        # Metricas (reply, retweet, like, view)
        likes = retweets = replies = views = 0
        try:
            reply_el = article.locator('[data-testid="reply"]').first
            replies = _parse_count(_safe_text(reply_el))
        except Exception:
            pass
        try:
            rt_el = article.locator('[data-testid="retweet"]').first
            retweets = _parse_count(_safe_text(rt_el))
        except Exception:
            pass
        try:
            like_el = article.locator('[data-testid="like"]').first
            likes = _parse_count(_safe_text(like_el))
        except Exception:
            pass

        return {
            "tweet_id": tweet_id,
            "username": username,
            "created_at": created_at,
            "text": text,
            "likes": likes,
            "retweets": retweets,
            "replies": replies,
            "views": views,
            "url": f"https://x.com{href}" if href.startswith("/") else href,
            "source_query_type": query_meta.get("type"),
            "source_query_label": query_meta.get("label"),
            "candidate_target": query_meta.get("candidate"),
            "collected_at": datetime.now(timezone.utc).isoformat(),
        }
    except Exception as e:
        logger.debug(f"Fallo al extraer tweet: {e}")
        return None


# -------------------- Recoleccion por query --------------------

def _check_logged_in(page: Page) -> bool:
    """Detecta si la sesion sigue valida."""
    url = page.url
    if any(h in url for h in LOGIN_HINTS):
        return False
    return True


def _scroll_and_collect(
    page: Page,
    query_meta: Dict[str, Any],
    max_tweets: int,
    scroll_pause: float,
    max_scrolls_without_new: int = 5,
) -> List[Dict[str, Any]]:
    """Scrollea la pagina de busqueda extrayendo tweets unicos."""
    collected: Dict[str, Dict[str, Any]] = {}
    scrolls_without_new = 0
    last_count = 0

    while len(collected) < max_tweets:
        articles = page.locator(TWEET_SELECTOR)
        n = articles.count()
        for i in range(n):
            row = _extract_tweet(articles.nth(i), query_meta)
            if row and row["tweet_id"] not in collected:
                collected[row["tweet_id"]] = row

        if len(collected) >= max_tweets:
            break

        if len(collected) == last_count:
            scrolls_without_new += 1
            if scrolls_without_new >= max_scrolls_without_new:
                logger.info(f"  no aparecen nuevos tras {max_scrolls_without_new} scrolls; corto")
                break
        else:
            scrolls_without_new = 0
            last_count = len(collected)

        # scroll y espera variable
        page.mouse.wheel(0, 2000)
        time.sleep(scroll_pause + random.uniform(0, 0.7))

    return list(collected.values())[:max_tweets]


def _write_jsonl(rows: List[Dict[str, Any]], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


# -------------------- Pipeline principal --------------------

def run_collection(cfg: Dict[str, Any], max_queries: Optional[int] = None) -> Dict[str, Any]:
    session_path = Path(os.getenv("X_SESSION_PATH", "data/auth/session.json"))
    if not session_path.exists():
        logger.error(
            f"No existe la sesion en {session_path}. "
            f"Corre primero: python -m src.collection.login"
        )
        return {"total": 0, "queries": 0}

    queries = build_all_queries(cfg)
    if max_queries:
        queries = queries[:max_queries]
    logger.info(f"Total de queries a ejecutar: {len(queries)}")

    out_dir = Path(cfg["output"]["raw_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = out_dir / f"tweets_{timestamp}.jsonl"

    per_query_limit = int(cfg["limits"]["max_tweets_per_query"])
    max_total = int(cfg["limits"]["max_tweets_total"])
    scroll_pause = float(cfg["limits"].get("scroll_pause_seconds", 1.5))
    between_q = float(cfg["limits"].get("between_queries_seconds", 4))
    headless = bool(cfg.get("browser", {}).get("headless", False))

    total = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=headless,
            args=["--disable-blink-features=AutomationControlled"],
        )
        context: BrowserContext = browser.new_context(
            storage_state=str(session_path),
            viewport={"width": 1280, "height": 900},
            locale="es-PE",
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/123.0.0.0 Safari/537.36"
            ),
        )
        page = context.new_page()

        # Verificacion inicial
        page.goto("https://x.com/home", wait_until="domcontentloaded")
        time.sleep(2)
        if not _check_logged_in(page):
            logger.error(
                "La sesion guardada ya NO es valida (X te pide login). "
                "Corre de nuevo: python -m src.collection.login"
            )
            browser.close()
            return {"total": 0, "queries": 0}

        for i, q in enumerate(queries, 1):
            if total >= max_total:
                logger.warning(f"Limite total alcanzado ({total}/{max_total}), corto")
                break

            logger.info(f"[{i}/{len(queries)}] {q['type']:8s} '{q['label']}'")
            try:
                page.goto(q["url"], wait_until="domcontentloaded", timeout=30000)
                # esperar a que cargue al menos un tweet o avisar que no hay
                try:
                    page.wait_for_selector(TWEET_SELECTOR, timeout=15000)
                except PWTimeout:
                    logger.warning(f"  sin tweets visibles para '{q['label']}', skip")
                    continue

                rows = _scroll_and_collect(
                    page, q,
                    max_tweets=min(per_query_limit, max_total - total),
                    scroll_pause=scroll_pause,
                )
                _write_jsonl(rows, out_path)
                total += len(rows)
                logger.info(f"  -> {len(rows)} tweets (acumulado: {total})")

            except Exception as e:
                logger.error(f"  fallo en query '{q['label']}': {e}")

            time.sleep(between_q + random.uniform(0, 2))

        browser.close()

    logger.success(f"Recoleccion completada: {total} tweets en {out_path}")
    return {"total": total, "queries": len(queries), "output": str(out_path)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Recolector Playwright - Peru 2026")
    parser.add_argument("--config", default="configs/collection.yaml")
    parser.add_argument("--max-queries", type=int, default=None,
                        help="Limita el numero de queries (util para pruebas)")
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args()

    load_dotenv()
    setup_logger(level=args.log_level)
    cfg = load_config(args.config)
    run_collection(cfg, max_queries=args.max_queries)


if __name__ == "__main__":
    main()
