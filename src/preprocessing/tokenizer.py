"""Tokenizacion y lematizacion con spaCy para espanol."""
from __future__ import annotations
from typing import List, Optional, Tuple

try:
    import spacy
    _SPACY_AVAILABLE = True
except ImportError:
    _SPACY_AVAILABLE = False


_NLP_CACHE = {}

DEFAULT_STOPWORDS_EXTRA = {
    "rt", "via", "jaja", "jajaja", "jajajaja", "asi", "tan", "ahi",
    "pe", "ud", "uds", "etc",
}


def _load_nlp(model: str = "es_core_news_md"):
    if not _SPACY_AVAILABLE:
        raise ImportError("spaCy no esta instalado. Ejecute: pip install spacy")
    if model not in _NLP_CACHE:
        try:
            nlp = spacy.load(model, disable=["parser", "ner"])
        except OSError:
            nlp = spacy.load("es_core_news_sm", disable=["parser", "ner"])
        for sw in DEFAULT_STOPWORDS_EXTRA:
            nlp.Defaults.stop_words.add(sw)
            if sw in nlp.vocab:
                nlp.vocab[sw].is_stop = True
        _NLP_CACHE[model] = nlp
    return _NLP_CACHE[model]


def tokenize(
    text: str,
    *,
    model: str = "es_core_news_md",
    lemmatize: bool = True,
    remove_stopwords: bool = True,
    keep_pos: Optional[List[str]] = None,
    min_len: int = 2,
) -> Tuple[List[str], List[str]]:
    """Tokeniza y opcionalmente lematiza.

    Retorna (tokens, lemmas). Si spaCy no esta disponible, retorna fallback
    basado en split() sin lematizacion.
    """
    if not text:
        return ([], [])
    if not _SPACY_AVAILABLE:
        toks = [t for t in text.lower().split() if len(t) >= min_len]
        return (toks, toks)
    nlp = _load_nlp(model)
    doc = nlp(text)
    tokens: List[str] = []
    lemmas: List[str] = []
    for tok in doc:
        if tok.is_space or tok.is_punct:
            continue
        if remove_stopwords and tok.is_stop:
            continue
        if keep_pos and tok.pos_ not in keep_pos:
            continue
        t = tok.text.lower().strip()
        lm = tok.lemma_.lower().strip()
        if len(lm) < min_len and len(t) < min_len:
            continue
        tokens.append(t)
        lemmas.append(lm if lemmatize else t)
    return (tokens, lemmas)


__all__ = ["tokenize"]
