# Sistema de Analitica Web - Postura Politica e Influencia Digital
## X/Twitter | Segunda Vuelta Presidencial del Peru 2026

**Curso:** Analitica de la Web [S-001] - ESAN 2026-1
**Docente:** Fabian Artiaga Junior
**Grupo 2:**
- Chanca Huaman, Omar JeanPool
- Meza Morveli, Frayder
- Rivadeneyra Huaman, Stephano Williams

---

## 1. Descripcion

Sistema de analitica web para detectar postura politica e influencia digital en la red social X (antes Twitter) durante la segunda vuelta presidencial del Peru 2026 entre Keiko Fujimori y Roberto Sanchez.

Capacidades del sistema:
- Recoleccion automatizada de tweets por hashtags, cuentas y palabras clave.
- Preprocesamiento de texto en espanol (limpieza, normalizacion, tokenizacion, lematizacion).
- Analisis de sentimiento con `pysentimiento` (RoBERTuito).
- Deteccion de postura politica (zero-shot + fine-tuning de BETO).
- Modelado de topicos con BERTopic y LDA.
- Analisis de influencia con PageRank, HITS y deteccion de comunidades (Louvain).
- Dashboard interactivo con Streamlit + Plotly.

## 2. Estructura del Proyecto

```
proyecto/
├── data/
│   ├── raw/           # JSONL crudos
│   ├── interim/       # Datos intermedios (post-deduplicacion)
│   ├── processed/     # Parquet listo para modelos
│   └── external/      # Diccionarios, lexicos
├── src/
│   ├── collection/    # Recoleccion (twscrape)
│   ├── preprocessing/ # Limpieza y NLP
│   ├── analysis/      # Postura, sentimiento, topicos, grafos
│   ├── visualization/ # Plots y dashboard
│   └── utils/         # Logging, helpers
├── notebooks/         # EDA y experimentos
├── configs/           # YAML de configuracion
├── tests/             # pytest
├── outputs/
│   ├── figures/
│   ├── reports/
│   └── models/
├── requirements.txt
├── README.md
└── run_pipeline.py    # Orquestador end-to-end
```

## 3. Instalacion

```bash
# Crear entorno virtual
python -m venv .venv
source .venv/bin/activate     # Linux/Mac
.venv\Scripts\activate        # Windows

# Instalar dependencias
pip install -r requirements.txt

# Modelo de espanol para spaCy
python -m spacy download es_core_news_md
```

## 4. Configuracion

Editar `configs/collection.yaml` con los parametros de recoleccion (hashtags, cuentas, fechas).

Para usar twscrape se necesita anadir cuentas de X (ver `src/collection/setup_accounts.md`).

## 5. Uso

### Recoleccion
```bash
python -m src.collection.collect --config configs/collection.yaml
```

### Preprocesamiento
```bash
python -m src.preprocessing.preprocess --input data/raw --output data/processed
```

### Pipeline completo
```bash
python run_pipeline.py
```

### Dashboard
```bash
streamlit run src/visualization/dashboard.py
```

## 6. Avance 1 (Mayo 2026)

Este primer avance entrega:
- Recoleccion configurada y probada.
- Preprocesamiento ejecutado sobre corpus piloto.
- EDA inicial en `notebooks/01_eda_inicial.ipynb`.
- Pipeline reproducible.

## 7. Licencia

Proyecto academico. Uso educativo, ESAN 2026-1.
