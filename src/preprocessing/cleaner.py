"""Limpieza y normalizacion de texto de tweets en espanol.

Funciones puras y testeables: cada paso es una transformacion sobre str.
"""
from __future__ import annotations
import hashlib
import re
import unicodedata
from typing import List

import emoji

URL_PATTERN = re.compile(r"https?://\S+|www\.\S+")
MENTION_PATTERN = re.compile(r"@(\w{1,15})")
HASHTAG_PATTERN = re.compile(r"#(\w+)")
EMAIL_PATTERN = re.compile(r"[\w\.-]+@[\w\.-]+\.\w+")
MULTISPACE_PATTERN = re.compile(r"\s+")
NON_PRINTABLE = re.compile(r"[\x00-\x1f\x7f-\x9f]")


def remove_urls(text: str) -> str:
    return URL_PATTERN.sub(" ", text)


def remove_emails(text: str) -> str:
    return EMAIL_PATTERN.sub(" ", text)


def replace_mentions(text: str, token: str = "@USER") -> str:
    return MENTION_PATTERN.sub(token, text)


def strip_mentions(text: str) -> str:
    return MENTION_PATTERN.sub(" ", text)


def hashtags_to_words(text: str) -> str:
    """#Peru2026 -> peru2026 (el simbolo desaparece, el texto queda)."""
    return HASHTAG_PATTERN.sub(lambda m: m.group(1).lower(), text)


def demojize_text(text: str) -> str:
    """Convierte emojis a su descripcion textual."""
    return emoji.demojize(text, language="es", delimiters=(" :", ": "))


def remove_emojis(text: str) -> str:
    return emoji.replace_emoji(text, replace="")


def remove_accents(text: str) -> str:
    nf = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nf if not unicodedata.combining(c))


def normalize_whitespace(text: str) -> str:
    return MULTISPACE_PATTERN.sub(" ", text).strip()


def remove_non_printable(text: str) -> str:
    return NON_PRINTABLE.sub(" ", text)


def extract_hashtags(text: str) -> List[str]:
    return [m.group(1).lower() for m in HASHTAG_PATTERN.finditer(text)]


def extract_mentions(text: str) -> List[str]:
    return [m.group(1).lower() for m in MENTION_PATTERN.finditer(text)]


def extract_urls(text: str) -> List[str]:
    return URL_PATTERN.findall(text)


def clean_text(
    text: str,
    *,
    do_urls: bool = True,
    do_emails: bool = True,
    do_mentions: str = "replace",   # replace | strip | keep
    mention_token: str = "@USER",
    emoji_strategy: str = "demojize",  # demojize | remove | keep
    keep_hashtags_text: bool = True,
    lower: bool = True,
    accents_strip: bool = False,
) -> str:
    """Pipeline configurable de limpieza."""
    if not isinstance(text, str):
        return ""
    t = remove_non_printable(text)
    if do_urls:
        t = remove_urls(t)
    if do_emails:
        t = remove_emails(t)
    if do_mentions == "replace":
        t = replace_mentions(t, mention_token)
    elif do_mentions == "strip":
        t = strip_mentions(t)
    if emoji_strategy == "demojize":
        t = demojize_text(t)
    elif emoji_strategy == "remove":
        t = remove_emojis(t)
    if keep_hashtags_text:
        t = hashtags_to_words(t)
    if lower:
        t = t.lower()
    if accents_strip:
        t = remove_accents(t)
    return normalize_whitespace(t)


def text_hash(text: str) -> str:
    """Hash estable de texto limpio para deduplicacion."""
    return hashlib.md5(text.encode("utf-8")).hexdigest()


__all__ = [
    "clean_text", "remove_urls", "remove_emails", "replace_mentions",
    "strip_mentions", "hashtags_to_words", "demojize_text", "remove_emojis",
    "remove_accents", "normalize_whitespace", "remove_non_printable",
    "extract_hashtags", "extract_mentions", "extract_urls", "text_hash",
]
