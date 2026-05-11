"""Orquestador end-to-end del pipeline.

Ejecuta: generacion de demo (si no hay datos) -> preprocesamiento -> stats.
"""
from __future__ import annotations
import argparse
from pathlib import Path

from src.utils.config import load_config
from src.utils.logger import setup_logger, logger
from src.preprocessing.preprocess import run_pipeline as run_preprocess


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--collection-config", default="configs/collection.yaml")
    parser.add_argument("--preprocessing-config", default="configs/preprocessing.yaml")
    parser.add_argument("--use-demo", action="store_true",
                        help="Genera datos sinteticos si no hay tweets crudos")
    parser.add_argument("--n-demo", type=int, default=5000)
    args = parser.parse_args()

    setup_logger()

    pre_cfg = load_config(args.preprocessing_config)
    raw_dir = Path(pre_cfg["input"]["raw_dir"])

    if not any(raw_dir.glob("*.jsonl")):
        if args.use_demo:
            from src.collection.generate_demo_data import generate
            raw_dir.mkdir(parents=True, exist_ok=True)
            stats = generate(args.n_demo, raw_dir / "demo.jsonl")
            logger.info(f"Datos demo generados: {stats}")
        else:
            logger.error(f"No hay tweets crudos en {raw_dir}. Use --use-demo o ejecute collect primero.")
            return

    stats = run_preprocess(pre_cfg)
    logger.success(f"Pipeline completo: {stats}")


if __name__ == "__main__":
    main()
