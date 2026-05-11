"""Generador de datos sinteticos para demo del pipeline.

Cuando todavia no se tienen cuentas activas de twscrape, este script
produce un dataset realista con la misma estructura de salida que
`collect.py`, suficiente para probar preprocesamiento y EDA.

Uso:
    python -m src.collection.generate_demo_data --n 5000 --out data/raw/demo.jsonl
"""
from __future__ import annotations
import argparse
import json
import random
import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Any, List


CANDIDATES = [
    {"id": "keiko", "name": "Keiko Fujimori", "handle": "KeikoFujimori"},
    {"id": "sanchez", "name": "Roberto Sanchez", "handle": "RobertoSanchezPe"},
]

HASHTAGS_POOL = [
    "#Peru2026", "#EleccionesPeru2026", "#SegundaVuelta2026", "#Keiko2026",
    "#KeikoPresidenta", "#SanchezPresidente", "#RobertoSanchez2026",
    "#DebatePresidencial2026", "#JNEPeru", "#ONPE", "#VotaInformado",
    "#NoAlFujimorismo", "#PeruDecide", "#SegundaVuelta",
]

TEMPLATES_POSITIVOS = [
    "Apoyo total a {nombre}. Su propuesta sobre {tema} es la mejor para el Peru. {hashtag}",
    "Voy a votar por {nombre} porque ofrece un plan serio en {tema}. {hashtag}",
    "Excelente intervencion de {nombre} en el debate. Claridad en {tema}. {hashtag}",
    "{nombre} es la mejor opcion para liderar el Peru. {hashtag} {hashtag2}",
    "Confio en la propuesta de {nombre} sobre {tema}. {hashtag}",
]

TEMPLATES_NEGATIVOS = [
    "No me convence {nombre}. Su postura sobre {tema} es preocupante. {hashtag}",
    "Otra vez {nombre} con propuestas vacias en {tema}. {hashtag} {hashtag2}",
    "No al gobierno de {nombre}. {tema} requiere otra vision. {hashtag}",
    "Decepcionante la actitud de {nombre} en el debate sobre {tema}. {hashtag}",
    "{nombre} no representa lo que el Peru necesita. {hashtag}",
]

TEMPLATES_NEUTROS = [
    "{nombre} hablo de {tema} en su ultima entrevista. {hashtag}",
    "El JNE anuncio nuevas reglas para la segunda vuelta. {hashtag}",
    "Sondeo: {nombre} se mantiene en intencion de voto. {hashtag}",
    "Hoy es el dia clave para las propuestas de {nombre} sobre {tema}. {hashtag}",
    "Cobertura del debate presidencial: {nombre} y su vision de {tema}. {hashtag}",
]

TEMAS = [
    "economia", "seguridad ciudadana", "educacion", "salud", "corrupcion",
    "empleo", "mineria", "inversion publica", "lucha contra el narcotrafico",
    "politica social", "descentralizacion", "infraestructura",
]


def _make_user(idx: int) -> Dict[str, Any]:
    rng = random.Random(idx)
    return {
        "user_id": str(10_000_000 + idx),
        "username": f"usuario_demo_{idx}",
        "user_displayname": f"Usuario Demo {idx}",
        "user_followers": rng.choice([10, 50, 120, 350, 800, 1500, 4500, 12000, 50000, 200000]),
        "user_verified": rng.random() < 0.05,
    }


def _make_tweet(idx: int, start: datetime, end: datetime) -> Dict[str, Any]:
    rng = random.Random(idx * 7919 + 1)
    cand = rng.choice(CANDIDATES)
    polaridad = rng.choices(
        ["pos", "neg", "neu"], weights=[0.35, 0.35, 0.30], k=1
    )[0]
    if polaridad == "pos":
        template = rng.choice(TEMPLATES_POSITIVOS)
    elif polaridad == "neg":
        template = rng.choice(TEMPLATES_NEGATIVOS)
    else:
        template = rng.choice(TEMPLATES_NEUTROS)

    h1 = rng.choice(HASHTAGS_POOL)
    h2 = rng.choice(HASHTAGS_POOL)
    tema = rng.choice(TEMAS)
    text = template.format(nombre=cand["name"], tema=tema, hashtag=h1, hashtag2=h2)

    # 5% de tweets en otro idioma para probar el filtro
    if rng.random() < 0.05:
        text = "This is a non-spanish tweet about " + cand["name"]

    # 8% duplicados artificiales
    if rng.random() < 0.08 and idx > 100:
        text = template.format(nombre=cand["name"], tema=rng.choice(TEMAS),
                               hashtag=h1, hashtag2=h2)

    delta = (end - start).total_seconds()
    created = start + timedelta(seconds=rng.random() * delta)

    user = _make_user(rng.randint(0, 5000))
    tweet_id = hashlib.md5(f"{idx}-{created.isoformat()}".encode()).hexdigest()[:18]
    return {
        "tweet_id": tweet_id,
        **user,
        "created_at": created.isoformat(),
        "text": text,
        "lang": "es" if "non-spanish" not in text else "en",
        "retweets": rng.randint(0, 500),
        "likes": rng.randint(0, 3000),
        "replies": rng.randint(0, 200),
        "quotes": rng.randint(0, 100),
        "views": rng.randint(0, 50000),
        "hashtags": [h.lstrip("#") for h in (h1, h2)],
        "mentions": [cand["handle"]] if rng.random() < 0.3 else [],
        "urls": [],
        "is_retweet": rng.random() < 0.4,
        "is_reply": rng.random() < 0.15,
        "source_query_type": rng.choice(["hashtag", "keyword", "account"]),
        "source_query_label": h1.lstrip("#"),
        "candidate_target": cand["id"],
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "_synthetic_polarity": polaridad,  # solo para validacion futura
    }


def generate(n: int, out_path: Path, seed: int = 42) -> Dict[str, Any]:
    random.seed(seed)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    start = datetime(2026, 3, 28, tzinfo=timezone.utc)
    end = datetime(2026, 6, 8, tzinfo=timezone.utc)
    rows: List[Dict[str, Any]] = []
    with open(out_path, "w", encoding="utf-8") as f:
        for i in range(n):
            row = _make_tweet(i, start, end)
            rows.append(row)
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return {
        "n": n,
        "path": str(out_path),
        "candidates": {c["id"]: sum(1 for r in rows if r["candidate_target"] == c["id"]) for c in CANDIDATES},
        "langs": {l: sum(1 for r in rows if r["lang"] == l) for l in {r["lang"] for r in rows}},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generador de datos sinteticos")
    parser.add_argument("--n", type=int, default=5000)
    parser.add_argument("--out", default="data/raw/demo.jsonl")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    stats = generate(args.n, Path(args.out), seed=args.seed)
    print(json.dumps(stats, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
