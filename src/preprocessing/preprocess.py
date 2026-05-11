"""Pipeline de preprocesamiento end-to-end.

Lee tweets crudos (JSONL), aplica limpieza, deteccion de idioma,
deduplicacion, tokenizacion y guarda como Parquet listo para NLP.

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

from src.utils.config import load_config
from src.utils.logger import setup_logger, logger
from src.preprocessing.cleaner import (
    clean_text, text_hash, extract_hashtags, extract_mentions, extract_urls
)
from src.preprocessing.language import detect_language

try:
    from src.preprocessing.tokenizer import tokenize
    TOKENIZER_AVAILABLE = True
except Exception as e:
    logger.warning(f"Tokenizador spaCy no disponible: {e}")
    TOKENIZER_AVAILABLE = False


def read_jsonl_dir(input_dir: Path, pattern: str = "*.jsonl") -> Iterable[Dict[str, Any]]:
    """Lee todos los JSONL del directorio."""
    files = sorted(input_dir.rglob(pattern))
    logger.info(f"Leyendo {len(files)} archivos desde {input_dir}")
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


def process_one(row: Dict[str, Any], cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Procesa un tweet individual."""
    text_orig = row.get("text") or ""
    cl = cfg["cleaning"]

    text_clean = clean_text(
        text_orig,
        do_urls=cl.get("remove_urls", True),
        do_emails=cl.get("remove_emails", True),
        do_mentions="replace" if not cl.get("remove_mentions", False) else "strip",
        mention_token=cl.get("replace_mentions_token", "@USER"),
        emoji_strategy=cl.get("emoji_strategy", "demojize"),
        keep_hashtags_text=cl.get("keep_hashtags_text", True),
        lower=cl.get("lower", True),
        accents_strip=cl.get("remove_accents", False),
    )

    # Idioma
    lang, prob = detect_language(text_orig)

    # Tokenizacion (opcional)
    tokens, lemmas = ([], [])
    if TOKENIZER_AVAILABLE and cfg["nlp"].get("enable_lemmatization", True):
        tokens, lemmas = tokenize(
            text_clean,
            model=cfg["nlp"].get("spacy_model", "es_core_news_md"),
            lemmatize=cfg["nlp"].get("enable_lemmatization", True),
            remove_stopwords=cfg["nlp"].get("remove_stopwords", True),
        )

    return {
        "tweet_id": row.get("tweet_id"),
        "user_id": row.get("user_id"),
        "username": row.get("username"),
        "user_followers": row.get("user_followers", 0),
        "user_verified": row.get("user_verified", False),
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
        "retweets": row.get("retweets", 0),
        "likes": row.get("likes", 0),
        "replies": row.get("replies", 0),
        "quotes": row.get("quotes", 0),
        "is_retweet": row.get("is_retweet", False),
        "is_reply": row.get("is_reply", False),
        "candidate_target": row.get("candidate_target"),
        "source_query_type": row.get("source_query_type"),
        "source_query_label": row.get("source_query_label"),
    }


def deduplicate(df: pd.DataFrame, strategy: str = "hash_clean_text") -> pd.DataFrame:
    """Elimina duplicados segun la estrategia."""
    n0 = len(df)
    if strategy == "tweet_id":
        df = df.drop_duplicates(subset=["tweet_id"], keep="first")
    elif strategy == "hash_clean_text":
        df = df.drop_duplicates(subset=["text_hash"], keep="first")
    elif strategy == "both":
        df = df.drop_duplicates(subset=["tweet_id"], keep="first")
        df = df.drop_duplicates(subset=["text_hash"], keep="first")
    n1 = len(df)
    logger.info(f"Deduplicacion ({strategy}): {n0} -> {n1} ({n0 - n1} eliminados, {(n0-n1)/max(n0,1)*100:.1f}%)")
    return df


def filter_rows(df: pd.DataFrame, cfg: Dict[str, Any]) -> pd.DataFrame:
    """Filtra por idioma y longitud."""
    f = cfg["filters"]
    n0 = len(df)
    lang_filter = f.get("language", "es")
    min_prob = f.get("language_min_prob", 0.6)
    df = df[(df["lang"] == lang_filter) & (df["lang_prob"] >= min_prob)]
    logger.info(f"Filtro idioma ({lang_filter}, prob>={min_prob}): {n0} -> {len(df)}")
    n1 = len(df)
    df = df[df["n_tokens"].between(f.get("min_tokens", 1), f.get("max_tokens", 280))]
    logger.info(f"Filtro longitud: {n1} -> {len(df)}")
    return df


def run_pipeline(cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Ejecuta el pipeline completo de preprocesamiento."""
    input_dir = Path(cfg["input"]["raw_dir"])
    interim_dir = Path(cfg["output"]["interim_dir"])
    processed_dir = Path(cfg["output"]["processed_dir"])
    interim_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)

    # Leer y procesar
    rows = []
    for raw in tqdm(read_jsonl_dir(input_dir, cfg["input"].get("pattern", "*.jsonl")),
                    desc="Procesando"):
        rows.append(process_one(raw, cfg))
    df = pd.DataFrame(rows)
    logger.info(f"Total tweets leidos: {len(df)}")

    # Guardar interim
    interim_path = interim_dir / "tweets_interim.parquet"
    df.to_parquet(interim_path, index=False)
    logger.info(f"Guardado intermedio: {interim_path}")

    # Deduplicar
    df = deduplicate(df, strategy=cfg["filters"].get("duplicate_strategy", "hash_clean_text"))

    # Filtrar
    df = filter_rows(df, cfg)

    # Guardar procesado
    processed_path = processed_dir / "tweets_processed.parquet"
    df.to_parquet(processed_path, index=False)
    logger.success(f"Guardado procesado: {processed_path} ({len(df)} filas)")

    stats = {
        "rows_final": len(df),
        "interim_path": str(interim_path),
        "processed_path": str(processed_path),
        "lang_distribution": df["lang"].value_counts().to_dict() if "lang" in df else {},
        "avg_tokens": float(df["n_tokens"].mean()) if "n_tokens" in df and len(df) > 0 else 0.0,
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
    logger.info(f"Resumen: {json.dumps(stats, indent=2, ensure_ascii=False)}")


if __name__ == "__main__":
    main()
