"""Carga de configuraciones YAML."""
from __future__ import annotations
from pathlib import Path
from typing import Any, Dict
import yaml


def load_config(path: str | Path) -> Dict[str, Any]:
    """Carga un archivo YAML y retorna un diccionario."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Configuracion no encontrada: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def save_config(data: Dict[str, Any], path: str | Path) -> None:
    """Guarda un diccionario como YAML."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, allow_unicode=True, sort_keys=False)


__all__ = ["load_config", "save_config"]
