"""Tests del modulo de limpieza."""
from src.preprocessing.cleaner import (
    clean_text, remove_urls, extract_hashtags, extract_mentions, text_hash,
)


def test_remove_urls():
    assert "http" not in remove_urls("hola http://x.com mundo")


def test_extract_hashtags():
    out = extract_hashtags("hola #Peru2026 y #Keiko ")
    assert "peru2026" in out and "keiko" in out


def test_extract_mentions():
    out = extract_mentions("Saludos @keiko y @robertoSanchez")
    assert "keiko" in out


def test_clean_pipeline_replaces_mention_and_lowers():
    s = "Hola @user, mira http://x.com #Peru2026 :)"
    cl = clean_text(s)
    assert cl == cl.lower()
    assert "http" not in cl
    assert "@user" in cl.lower() or "@USER" in cl.lower()


def test_text_hash_stable():
    assert text_hash("abc") == text_hash("abc")
    assert text_hash("abc") != text_hash("abd")
