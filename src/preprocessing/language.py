"""Deteccion de idioma con langdetect (heuristica simple como fallback).

Estrategia:
  - Si langdetect esta instalado, se usa (recomendado).
  - Si no, caemos a una heuristica basica que cuenta palabras vacias
    comunes del espanol. Es flaco pero suficiente para filtrar el grueso.
"""
from __future__ import annotations
from typing import Tuple

try:
    from langdetect import detect_langs, DetectorFactory
    DetectorFactory.seed = 0
    _BACKEND = "langdetect"
except ImportError:
    _BACKEND = "heuristic"


# Lista corta para la heuristica
_SPANISH_HINTS = {
    "el", "la", "los", "las", "de", "del", "en", "y", "que", "no",
    "un", "una", "es", "se", "por", "para", "con", "su", "lo", "pero",
}


def _heuristic_es(text: str) -> Tuple[str, float]:
    """Cuenta palabras hint y normaliza por total."""
    words = text.lower().split()
    if not words:
        return ("und", 0.0)
    hits = sum(1 for w in words if w in _SPANISH_HINTS)
    score = hits / max(len(words), 1)
    if score >= 0.05:
        return ("es", min(score * 4, 1.0))  # escalar a algo razonable
    return ("und", score)


def detect_language(text: str) -> Tuple[str, float]:
    """Retorna (codigo_idioma, probabilidad). 'und' si no detecta."""
    if not text or not text.strip():
        return ("und", 0.0)
    if _BACKEND == "langdetect":
        try:
            langs = detect_langs(text)
            if langs:
                top = langs[0]
                return (top.lang, float(top.prob))
            return ("und", 0.0)
        except Exception:
            return ("und", 0.0)
    return _heuristic_es(text)


__all__ = ["detect_language"]
