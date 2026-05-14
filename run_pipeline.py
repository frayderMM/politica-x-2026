"""Orquestador end-to-end del Avance 1.

Ejecuta en orden:
  1. (Opcional) Recoleccion con Playwright.
  2. Preprocesamiento del corpus crudo.

Uso tipico:
    # Recolectar Y preprocesar
    python run_pipeline.py --collect

    # Solo preprocesar (si ya tienes tweets en data/raw/)
    python run_pipeline.py

    # Recoleccion limitada (prueba rapida)
    python run_pipeline.py --collect --max-queries 2

Requisitos previos:
    - .env configurado (ver .env.example)
    - Sesion de Playwright generada: python -m src.collection.login
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

from dotenv import load_dotenv

from src.utils.config import load_config
from src.utils.logger import setup_logger, logger


def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline Avance 1 - Peru 2026")
    parser.add_argument("--collect", action="store_true",
                        help="Ejecuta la recoleccion con Playwright antes de preprocesar")
    parser.add_argument("--collection-config", default="configs/collection.yaml")
    parser.add_argument("--preprocessing-config", default="configs/preprocessing.yaml")
    parser.add_argument("--max-queries", type=int, default=None,
                        help="(Solo con --collect) limita el numero de queries")
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args()

    load_dotenv()
    setup_logger(level=args.log_level)

    # ----- 1) Recoleccion (opcional) -----
    if args.collect:
        from src.collection.collect import run_collection
        col_cfg = load_config(args.collection_config)
        logger.info("=" * 60)
        logger.info("FASE 1: RECOLECCION CON PLAYWRIGHT")
        logger.info("=" * 60)
        col_stats = run_collection(col_cfg, max_queries=args.max_queries)
        logger.info(f"Recoleccion: {json.dumps(col_stats, indent=2, ensure_ascii=False)}")

    # ----- 2) Preprocesamiento -----
    from src.preprocessing.preprocess import run_pipeline as run_preprocess
    pre_cfg = load_config(args.preprocessing_config)
    raw_dir = Path(pre_cfg["input"]["raw_dir"])
    if not any(raw_dir.glob("*.jsonl")):
        logger.error(
            f"No hay tweets crudos en {raw_dir}. "
            f"Corre primero la recoleccion: python run_pipeline.py --collect"
        )
        return

    logger.info("=" * 60)
    logger.info("FASE 2: PREPROCESAMIENTO")
    logger.info("=" * 60)
    pre_stats = run_preprocess(pre_cfg)
    logger.success(f"Pipeline completo:\n{json.dumps(pre_stats, indent=2, ensure_ascii=False)}")


if __name__ == "__main__":
    main()
