"""Pipeline de preprocesamiento end-to-end.

Flujo:
  1. Lee todos los .jsonl en data/raw/.
  2. Por cada tweet aplica clean_text + extraccion de hashtags/menciones.
  3. Detecta idioma y descarta no-espanol.
  4. Deduplica por hash de texto limpio.
  5. Tokeniza (modo simple por defecto; spaCy si se activa).
  6. Guarda como Parquet en data/processed/.

Uso:
    python -m src.preprocessing.preprocess --config configs/preprocessing.yaml
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from typing import Any, Dict, Iterable, List

import pandas as pd
from tqdm import tqdm

from src.preprocessing.cleaner import (
    clean_text, text_hash,
    extract_hashtags, extract_mentions, extract_urls,
)
from src.preprocessing.language import detect_language
from src.preprocessing.tokenizer import simple_tokenize, spacy_tokenize
from src.utils.config import load_config
from src.utils.logger import setup_logger, logger


# ---------- Lectura de raw ----------

def read_jsonl_dir(input_dir: Path, pattern: str = "*.jsonl") -> Iterable[Dict[str, Any]]:
    """Iterador sobre todos los registros JSONL del directorio."""
    files = sorted(input_dir.rglob(pattern))
    logger.info(f"Leyendo {len(files)} archivo(s) de {input_dir}")
    for fp in files:
        with open(fp, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    yield json.loads(line)
                except json.JSONDecodeError as e:
                    logger.warning(f"Linea invalida en {fp.name}: {e}")


# ---------- Procesar un tweet ----------

def process_one(row: Dict[str, Any], cfg: Dict[str, Any]) -> Dict[str, Any]:
    text_orig = row.get("text") or ""
    cl = cfg["cleaning"]
    tk = cfg["tokenization"]

    text_clean = clean_text(
        text_orig,
        do_urls=cl.get("remove_urls", True),
        do_emails=cl.get("remove_emails", True),
        mentions=cl.get("mentions", "replace"),
        mention_token=cl.get("mention_token", "@USER"),
        emojis=cl.get("emojis", "remove"),
        keep_hashtags_text=cl.get("keep_hashtags_text", True),
        lower=cl.get("lower", True),
        strip_accents=cl.get("strip_accents", False),
    )

    lang, prob = detect_language(text_orig)

    # Tokenizacion
    if tk.get("use_spacy", False):
        try:
            tokens, lemmas = spacy_tokenize(
                text_clean,
                model=tk.get("spacy_model", "es_core_news_sm"),
                lemmatize=tk.get("lemmatize", True),
                remove_stopwords=tk.get("remove_stopwords", True),
                min_len=tk.get("min_token_len", 2),
            )
        except ImportError as e:
            logger.warning(f"spaCy no disponible, uso simple_tokenize: {e}")
            tokens = simple_tokenize(
                text_clean,
                remove_stopwords=tk.get("remove_stopwords", True),
                min_len=tk.get("min_token_len", 2),
            )
            lemmas = tokens
    else:
        tokens = simple_tokenize(
            text_clean,
            remove_stopwords=tk.get("remove_stopwords", True),
            min_len=tk.get("min_token_len", 2),
        )
        lemmas = tokens

    return {
        "tweet_id": row.get("tweet_id"),
        "username": row.get("username"),
        "created_at": row.get("created_at"),
        "text_original": text_orig,
        "text_clean": text_clean,
        "text_hash": text_hash(text_clean),
        "tokens": tokens,
        "lemmas": lemmas,
        "n_tokens": len(tokens),
        "hashtags": extract_hashtags(text_orig),
        "mentions": extract_mentions(text_orig),
        "urls": extract_urls(text_orig),
        "lang": lang,
        "lang_prob": prob,
        "likes": row.get("likes", 0),
        "retweets": row.get("retweets", 0),
        "replies": row.get("replies", 0),
        "candidate_target": row.get("candidate_target"),
        "source_query_type": row.get("source_query_type"),
        "source_query_label": row.get("source_query_label"),
        "url": row.get("url"),
    }


# ---------- Pasos del pipeline ----------

def deduplicate(df: pd.DataFrame, strategy: str = "hash_clean_text") -> pd.DataFrame:
    n0 = len(df)
    if strategy == "tweet_id":
        df = df.drop_duplicates(subset=["tweet_id"], keep="first")
    elif strategy == "hash_clean_text":
        df = df.drop_duplicates(subset=["text_hash"], keep="first")
    elif strategy == "both":
        df = df.drop_duplicates(subset=["tweet_id"], keep="first")
        df = df.drop_duplicates(subset=["text_hash"], keep="first")
    n1 = len(df)
    pct = (n0 - n1) / max(n0, 1) * 100
    logger.info(f"Deduplicacion '{strategy}': {n0} -> {n1} ({n0 - n1} eliminados, {pct:.1f}%)")
    return df


def filter_rows(df: pd.DataFrame, cfg: Dict[str, Any]) -> pd.DataFrame:
    f = cfg["filters"]
    n0 = len(df)
    lang = f.get("language", "es")
    min_prob = f.get("language_min_prob", 0.5)
    df = df[(df["lang"] == lang) & (df["lang_prob"] >= min_prob)]
    logger.info(f"Filtro idioma ({lang}, prob>={min_prob}): {n0} -> {len(df)}")
    n1 = len(df)
    df = df[df["n_tokens"].between(f.get("min_tokens", 1), f.get("max_tokens", 280))]
    logger.info(f"Filtro longitud [{f.get('min_tokens', 1)},{f.get('max_tokens', 280)}]: {n1} -> {len(df)}")
    return df


# ---------- Orquestacion ----------

def run_pipeline(cfg: Dict[str, Any]) -> Dict[str, Any]:
    input_dir = Path(cfg["input"]["raw_dir"])
    interim_dir = Path(cfg["output"]["interim_dir"])
    processed_dir = Path(cfg["output"]["processed_dir"])
    interim_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)

    rows: List[Dict[str, Any]] = []
    for raw in tqdm(read_jsonl_dir(input_dir, cfg["input"].get("pattern", "*.jsonl")),
                    desc="Procesando"):
        rows.append(process_one(raw, cfg))

    if not rows:
        logger.error(f"No se leyo ningun tweet desde {input_dir}. "
                     f"Corre primero src.collection.collect.")
        return {"rows_final": 0}

    df = pd.DataFrame(rows)
    logger.info(f"Total tweets leidos: {len(df)}")

    # interim (antes de deduplicar/filtrar) por si quieres auditar
    interim_path = interim_dir / "tweets_interim.parquet"
    df.to_parquet(interim_path, index=False)
    logger.info(f"Guardado interim: {interim_path}")

    df = deduplicate(df, strategy=cfg["filters"].get("duplicate_strategy", "hash_clean_text"))
    df = filter_rows(df, cfg)

    processed_path = processed_dir / "tweets_processed.parquet"
    df.to_parquet(processed_path, index=False)
    logger.success(f"Guardado procesado: {processed_path} ({len(df)} filas)")

    # estadisticas resumen
    stats = {
        "rows_final": int(len(df)),
        "interim_path": str(interim_path),
        "processed_path": str(processed_path),
        "lang_distribution": df["lang"].value_counts().to_dict() if "lang" in df else {},
        "avg_tokens": float(df["n_tokens"].mean()) if len(df) else 0.0,
        "median_tokens": float(df["n_tokens"].median()) if len(df) else 0.0,
    }
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Preprocesador de tweets - Peru 2026")
    parser.add_argument("--config", default="configs/preprocessing.yaml")
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args()

    setup_logger(level=args.log_level)
    cfg = load_config(args.config)
    stats = run_pipeline(cfg)
    logger.info(f"Resumen:\n{json.dumps(stats, indent=2, ensure_ascii=False)}")


if __name__ == "__main__":
    main()
