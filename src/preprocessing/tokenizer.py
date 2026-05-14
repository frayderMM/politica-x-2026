"""Tokenizacion simple alineada con lo trabajado en clase.

Por defecto:
  - split() para partir en palabras
  - lower() para normalizar
  - eliminacion de stopwords en espanol (lista basica embebida)
  - eliminacion de tokens muy cortos

Esto es exactamente lo que se hace en los notebooks del curso.
Si quieres lematizar de verdad, instala spaCy y pasa
use_spacy=True (es opcional).
"""
from __future__ import annotations
from typing import List, Tuple


# Stopwords en espanol (lista corta, ampliable). Sacada de los
# notebooks del curso y de las stopwords de NLTK/spacy.
STOPWORDS_ES = {
    "a", "al", "algo", "algunas", "algunos", "ante", "antes", "ayer", "aun", "aunque",
    "bien", "cada", "como", "con", "contra", "cual", "cuando", "de", "del",
    "desde", "donde", "dos", "el", "ella", "ellas", "ellos", "en", "entre", "era",
    "eran", "eras", "eres", "es", "esa", "esas", "ese", "eso", "esos", "esta",
    "estaba", "estamos", "estan", "estar", "estas", "este", "esto", "estos",
    "estoy", "fue", "fueron", "ha", "hacer", "hace", "hacia", "han", "hasta",
    "hay", "la", "las", "le", "les", "lo", "los", "luego", "mas", "me", "mi",
    "mis", "mucho", "muy", "nada", "ni", "no", "nos", "nosotros", "nuestra",
    "nuestro", "o", "os", "otra", "otras", "otro", "otros", "para", "pero",
    "poco", "por", "porque", "pues", "que", "quien", "quienes", "se", "sea",
    "ser", "si", "sido", "siempre", "siendo", "sin", "sobre", "solo", "son",
    "soy", "su", "sus", "tan", "te", "ti", "tiene", "tienen", "todo", "todos",
    "tu", "tus", "u", "un", "una", "uno", "unos", "uso", "va", "vamos", "van",
    "vez", "y", "ya", "yo",
    # ruido tipico de tweets
    "rt", "via", "jaja", "jajaja", "jajajaja", "jeje", "jejeje", "pe",
}


def simple_tokenize(
    text: str,
    *,
    remove_stopwords: bool = True,
    min_len: int = 2,
    extra_stopwords: set = None,
) -> List[str]:
    """Tokenizador del curso: split + lower + stopwords + min_len.

    Devuelve la lista de tokens. Si remove_stopwords=False, se queda
    con todos los tokens (util para conteos brutos).
    """
    if not text:
        return []
    stops = STOPWORDS_ES.copy()
    if extra_stopwords:
        stops.update(s.lower() for s in extra_stopwords)
    tokens = []
    for w in text.lower().split():
        if len(w) < min_len:
            continue
        if remove_stopwords and w in stops:
            continue
        tokens.append(w)
    return tokens


def unique_tokens_preserving_order(tokens: List[str]) -> List[str]:
    """Trucho del curso: dict.fromkeys conserva el orden y deduplica."""
    return list(dict.fromkeys(tokens))


# ---------- Modo extendido: spaCy (opcional) ----------
def spacy_tokenize(
    text: str,
    *,
    model: str = "es_core_news_sm",
    lemmatize: bool = True,
    remove_stopwords: bool = True,
    min_len: int = 2,
) -> Tuple[List[str], List[str]]:
    """Tokeniza con spaCy y devuelve (tokens, lemas).

    Requiere instalar spacy + el modelo:
        pip install spacy
        python -m spacy download es_core_news_sm
    """
    try:
        import spacy
    except ImportError as e:
        raise ImportError(
            "spaCy no esta instalado. Instala con: pip install spacy && "
            "python -m spacy download es_core_news_sm"
        ) from e

    if not hasattr(spacy_tokenize, "_cache"):
        spacy_tokenize._cache = {}
    if model not in spacy_tokenize._cache:
        spacy_tokenize._cache[model] = spacy.load(model, disable=["parser", "ner"])
    nlp = spacy_tokenize._cache[model]

    tokens, lemmas = [], []
    for tok in nlp(text):
        if tok.is_space or tok.is_punct:
            continue
        if remove_stopwords and tok.is_stop:
            continue
        t = tok.text.lower().strip()
        l = tok.lemma_.lower().strip()
        if len(l) < min_len and len(t) < min_len:
            continue
        tokens.append(t)
        lemmas.append(l if lemmatize else t)
    return tokens, lemmas


__all__ = [
    "STOPWORDS_ES",
    "simple_tokenize",
    "unique_tokens_preserving_order",
    "spacy_tokenize",
]
