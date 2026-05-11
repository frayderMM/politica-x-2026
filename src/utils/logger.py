"""Configuracion centralizada de logging con loguru."""
from __future__ import annotations
from pathlib import Path
import sys
from loguru import logger


def setup_logger(log_dir: str | Path = "logs", level: str = "INFO") -> None:
    """Configura el logger global con salida a consola y archivo rotativo."""
    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)

    logger.remove()
    logger.add(
        sys.stderr,
        level=level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
               "<level>{level: <8}</level> | "
               "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
               "<level>{message}</level>",
    )
    logger.add(
        log_dir / "pipeline_{time:YYYYMMDD}.log",
        level=level,
        rotation="50 MB",
        retention="14 days",
        compression="zip",
        encoding="utf-8",
    )
    logger.info(f"Logger inicializado | nivel={level} | dir={log_dir}")


__all__ = ["setup_logger", "logger"]
