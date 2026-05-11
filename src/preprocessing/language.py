"""Deteccion de idioma con fasttext-langdetect (con fallback a langdetect)."""
from __future__ import annotations
from typing import Tuple

try:
    from ftlangdetect import detect as _ft_detect
    _BACKEND = "fasttext"
except ImportError:
    _BACKEND = None
    try:
        from langdetect import detect_langs, DetectorFactory
        DetectorFactory.seed = 0
        _BACKEND = "langdetect"
    except ImportError:
        _BACKEND = "none"


def detect_language(text: str) -> Tuple[str, float]:
    """Retorna (codigo_idioma, probabilidad). 'und' si no detecta."""
    if not text or not text.strip():
        return ("und", 0.0)
    try:
        if _BACKEND == "fasttext":
            r = _ft_detect(text=text.replace("\n", " "), low_memory=False)
            return (r["lang"], float(r["score"]))
        elif _BACKEND == "langdetect":
            langs = detect_langs(text)
            if langs:
                top = langs[0]
                return (top.lang, float(top.prob))
            return ("und", 0.0)
        else:
            return ("und", 0.0)
    except Exception:
        return ("und", 0.0)


__all__ = ["detect_language"]
