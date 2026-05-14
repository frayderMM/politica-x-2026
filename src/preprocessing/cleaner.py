"""Limpieza y normalizacion de texto de tweets en espanol.

Inspirado en lo trabajado en clase (Text Mining I y II):
  - Operaciones de string: lower, strip, replace, split, join.
  - Regex (re) para hashtags, menciones, URLs.
  - Set/dict.fromkeys para deduplicar tokens.

Cada funcion es una transformacion pura sobre str para que sea facil
de testear y de explicar.
"""
from __future__ import annotations
import hashlib
import re
import unicodedata
from typing import List


# ---------- Patrones reutilizables (regex) ----------
URL_PATTERN = re.compile(r"https?://\S+|www\.\S+")
EMAIL_PATTERN = re.compile(r"[\w\.-]+@[\w\.-]+\.\w+")
MENTION_PATTERN = re.compile(r"@(\w{1,15})")
HASHTAG_PATTERN = re.compile(r"#(\w+)")
MULTISPACE_PATTERN = re.compile(r"\s+")
NON_PRINTABLE = re.compile(r"[\x00-\x1f\x7f-\x9f]")
# Emojis y simbolos no-ASCII fuera del rango basico latino
EMOJI_PATTERN = re.compile(
    "["
    "\U0001F600-\U0001F64F"  # emoticons
    "\U0001F300-\U0001F5FF"  # symbols & pictographs
    "\U0001F680-\U0001F6FF"  # transport & map symbols
    "\U0001F1E0-\U0001F1FF"  # flags
    "\U00002500-\U00002BEF"  # chinese chars
    "\U00002702-\U000027B0"
    "\U000024C2-\U0001F251"
    "\U0001F900-\U0001F9FF"
    "\U0001FA70-\U0001FAFF"
    "]+",
    flags=re.UNICODE,
)


# ---------- Operaciones individuales ----------

def remove_urls(text: str) -> str:
    return URL_PATTERN.sub(" ", text)


def remove_emails(text: str) -> str:
    return EMAIL_PATTERN.sub(" ", text)


def strip_mentions(text: str) -> str:
    """Quita @usuario completamente."""
    return MENTION_PATTERN.sub(" ", text)


def replace_mentions(text: str, token: str = "@USER") -> str:
    """Sustituye @usuario por un token generico."""
    return MENTION_PATTERN.sub(token, text)


def hashtags_to_words(text: str) -> str:
    """#Peru2026 -> peru2026 (conservamos la palabra, quitamos el simbolo)."""
    return HASHTAG_PATTERN.sub(lambda m: m.group(1).lower(), text)


def remove_emojis(text: str) -> str:
    return EMOJI_PATTERN.sub(" ", text)


def remove_accents(text: str) -> str:
    """ó -> o, ñ -> n, etc. Opcional, lo dejamos desactivado por defecto
    porque la acentuacion ayuda a la deteccion de idioma."""
    nf = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nf if not unicodedata.combining(c))


def remove_non_printable(text: str) -> str:
    return NON_PRINTABLE.sub(" ", text)


def normalize_whitespace(text: str) -> str:
    return MULTISPACE_PATTERN.sub(" ", text).strip()


# ---------- Extractores (no alteran el texto) ----------

def extract_hashtags(text: str) -> List[str]:
    return [m.group(1).lower() for m in HASHTAG_PATTERN.finditer(text)]


def extract_mentions(text: str) -> List[str]:
    return [m.group(1).lower() for m in MENTION_PATTERN.finditer(text)]


def extract_urls(text: str) -> List[str]:
    return URL_PATTERN.findall(text)


# ---------- Pipeline configurable ----------

def clean_text(
    text: str,
    *,
    do_urls: bool = True,
    do_emails: bool = True,
    mentions: str = "replace",          # replace | strip | keep
    mention_token: str = "@USER",
    emojis: str = "remove",             # remove | keep
    keep_hashtags_text: bool = True,
    lower: bool = True,
    strip_accents: bool = False,
) -> str:
    """Aplica los pasos de limpieza en orden y devuelve el texto resultante.

    El orden importa: quitamos primero lo que es "ruido" claro (URLs,
    emails, caracteres no imprimibles), y al final hacemos lower y
    colapsamos espacios.
    """
    if not isinstance(text, str):
        return ""

    t = remove_non_printable(text)

    if do_urls:
        t = remove_urls(t)
    if do_emails:
        t = remove_emails(t)

    if mentions == "replace":
        t = replace_mentions(t, mention_token)
    elif mentions == "strip":
        t = strip_mentions(t)
    # keep: no se toca

    if emojis == "remove":
        t = remove_emojis(t)

    if keep_hashtags_text:
        t = hashtags_to_words(t)

    if lower:
        t = t.lower()
    if strip_accents:
        t = remove_accents(t)

    return normalize_whitespace(t)


def text_hash(text: str) -> str:
    """Hash MD5 estable para deduplicar por contenido limpio."""
    return hashlib.md5(text.encode("utf-8")).hexdigest()


__all__ = [
    "clean_text", "text_hash",
    "remove_urls", "remove_emails", "remove_emojis", "remove_accents",
    "remove_non_printable", "normalize_whitespace",
    "strip_mentions", "replace_mentions", "hashtags_to_words",
    "extract_hashtags", "extract_mentions", "extract_urls",
]
