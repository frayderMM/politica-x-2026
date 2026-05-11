"""EDA: figuras estaticas sobre el corpus procesado."""
from __future__ import annotations
import argparse
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src.utils.logger import setup_logger, logger


def _is_iterable_non_str(x) -> bool:
    return hasattr(x, "__iter__") and not isinstance(x, str)


def load_data(path):
    path = Path(path)
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    return pd.read_csv(path)


def plot_temporal(df, out: Path) -> None:
    if "created_at" not in df:
        return
    d = df.copy()
    d["created_at"] = pd.to_datetime(d["created_at"], errors="coerce", utc=True)
    d["fecha"] = d["created_at"].dt.date
    g = d.groupby(["fecha", "candidate_target"]).size().unstack(fill_value=0)
    fig, ax = plt.subplots(figsize=(12, 5))
    g.plot(ax=ax, marker="o", linewidth=2)
    ax.set_title("Volumen diario de tweets por candidato", fontsize=14, fontweight="bold")
    ax.set_xlabel("Fecha")
    ax.set_ylabel("Numero de tweets")
    ax.legend(title="Candidato")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(out / "01_volumen_diario.png", dpi=150)
    plt.close(fig)
    logger.info(f"  -> 01_volumen_diario.png")


def plot_top_hashtags(df, out: Path, top_n: int = 20) -> None:
    if "hashtags" not in df:
        return
    all_h = Counter()
    for h in df["hashtags"].dropna():
        if _is_iterable_non_str(h):
            all_h.update([str(x).lower() for x in h if x])
    common = all_h.most_common(top_n)
    if not common:
        return
    labels, vals = zip(*common)
    fig, ax = plt.subplots(figsize=(10, 7))
    ax.barh(range(len(labels)), vals, color="#1E2761")
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels([f"#{l}" for l in labels])
    ax.invert_yaxis()
    ax.set_title(f"Top {top_n} hashtags", fontsize=14, fontweight="bold")
    ax.set_xlabel("Frecuencia")
    fig.tight_layout()
    fig.savefig(out / "02_top_hashtags.png", dpi=150)
    plt.close(fig)
    logger.info(f"  -> 02_top_hashtags.png")


def plot_top_users(df, out: Path, top_n: int = 20) -> None:
    if "username" not in df:
        return
    counts = df["username"].value_counts().head(top_n)
    fig, ax = plt.subplots(figsize=(10, 7))
    ax.barh(range(len(counts)), counts.values, color="#F96167")
    ax.set_yticks(range(len(counts)))
    ax.set_yticklabels([f"@{u}" for u in counts.index])
    ax.invert_yaxis()
    ax.set_title(f"Top {top_n} usuarios por volumen", fontsize=14, fontweight="bold")
    ax.set_xlabel("Numero de tweets")
    fig.tight_layout()
    fig.savefig(out / "03_top_usuarios.png", dpi=150)
    plt.close(fig)
    logger.info(f"  -> 03_top_usuarios.png")


def plot_length_distribution(df, out: Path) -> None:
    if "n_tokens" not in df:
        return
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.hist(df["n_tokens"].dropna(), bins=40, color="#1E2761", edgecolor="white")
    ax.set_title("Distribucion del numero de tokens por tweet",
                 fontsize=14, fontweight="bold")
    ax.set_xlabel("Numero de tokens (tras limpieza)")
    ax.set_ylabel("Frecuencia")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(out / "04_distribucion_tokens.png", dpi=150)
    plt.close(fig)
    logger.info(f"  -> 04_distribucion_tokens.png")


def plot_candidate_balance(df, out: Path) -> None:
    if "candidate_target" not in df:
        return
    counts = df["candidate_target"].value_counts()
    fig, ax = plt.subplots(figsize=(7, 5))
    bars = ax.bar(counts.index, counts.values, color=["#1E2761", "#F96167"])
    for b, v in zip(bars, counts.values):
        ax.text(b.get_x() + b.get_width() / 2, v, str(v),
                ha="center", va="bottom", fontsize=12)
    ax.set_title("Balance de tweets por candidato", fontsize=14, fontweight="bold")
    ax.set_ylabel("Numero de tweets")
    fig.tight_layout()
    fig.savefig(out / "05_balance_candidatos.png", dpi=150)
    plt.close(fig)
    logger.info(f"  -> 05_balance_candidatos.png")


def plot_wordcloud(df, out: Path) -> None:
    try:
        from wordcloud import WordCloud
    except ImportError:
        logger.warning("wordcloud no instalado; se omite la nube de palabras")
        return
    parts = []
    for toks in df["lemmas"].dropna():
        if _is_iterable_non_str(toks):
            parts.append(" ".join(str(t) for t in toks))
    text = " ".join(parts)
    if not text.strip():
        return
    wc = WordCloud(width=1200, height=600, background_color="white",
                   colormap="cividis").generate(text)
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.imshow(wc, interpolation="bilinear")
    ax.axis("off")
    ax.set_title("Nube de palabras - Corpus completo", fontsize=14, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out / "06_nube_palabras.png", dpi=150)
    plt.close(fig)
    logger.info(f"  -> 06_nube_palabras.png")


def run_eda(input_path, out_dir) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    df = load_data(input_path)
    logger.info(f"Dataset cargado: {len(df)} filas")
    plot_temporal(df, out)
    plot_top_hashtags(df, out)
    plot_top_users(df, out)
    plot_length_distribution(df, out)
    plot_candidate_balance(df, out)
    plot_wordcloud(df, out)
    logger.success(f"EDA completado en {out}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/processed/tweets_processed.parquet")
    parser.add_argument("--out", default="outputs/figures")
    args = parser.parse_args()
    setup_logger()
    run_eda(args.input, args.out)


if __name__ == "__main__":
    main()
