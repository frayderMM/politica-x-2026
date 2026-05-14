# Politica X 2026

**Sistema de monitoreo de postura politica e influencia digital en X/Twitter durante la segunda vuelta presidencial Peru 2026.**

Curso: **Analitica de la Web** — ESAN 2026-1  
Docente: Fabian Arteaga Junior  
Grupo 2: Omar Chanca, Frayder Meza, Stephano Rivadeneyra

---

## Roadmap del proyecto

El sistema se construye en dos entregas:

| Fase | Modulo | Estado |
|------|--------|--------|
| 1 — Recoleccion | `src/collection/` — scraping con Playwright | Avance 1 |
| 2 — Preprocesamiento | `src/preprocessing/` — limpieza, idioma, dedup, tokens | Avance 1 |
| 3 — EDA | `notebooks/01_eda_inicial.ipynb` — estadisticas descriptivas | Avance 1 |
| 4 — Analisis de sentimiento | `src/analysis/sentiment.py` — pysentimiento | Avance 2 |
| 5 — Analisis de postura | `src/analysis/stance.py` — BETO / RoBERTuito | Avance 2 |
| 6 — Modelado de topicos | `src/analysis/topics.py` — BERTopic + LDA | Avance 2 |
| 7 — Grafos de influencia | `src/analysis/graph.py` — NetworkX, PageRank, HITS | Avance 2 |
| 8 — Dashboard | `app/dashboard.py` — Streamlit | Avance 2 |

---

## 1. Estructura del proyecto (Avance 1)

```
politica-x-2026/
|
|-- configs/
|   |-- collection.yaml        # hashtags, keywords, candidatos, limites del scraper
|   |-- preprocessing.yaml     # reglas de limpieza, filtros de idioma, tokenizacion
|
|-- data/
|   |-- auth/                  # sesion Playwright (ignorado por git)
|   |-- raw/                   # tweets crudos en JSONL  (ignorado por git)
|   |-- interim/               # corpus antes de filtrar (ignorado por git)
|   |-- processed/             # corpus final en Parquet  (ignorado por git)
|
|-- notebooks/
|   |-- 01_eda_inicial.ipynb   # analisis exploratorio del corpus
|
|-- src/
|   |-- collection/
|   |   |-- login.py           # abre navegador para login manual y guarda sesion
|   |   |-- collect.py         # recolector Playwright (scroll + extraccion)
|   |   |-- queries.py         # construye las queries de busqueda desde el YAML
|   |
|   |-- preprocessing/
|   |   |-- cleaner.py         # limpieza de texto con expresiones regulares
|   |   |-- language.py        # deteccion de idioma (langdetect + heuristico)
|   |   |-- tokenizer.py       # tokenizacion simple y con spaCy
|   |   |-- preprocess.py      # pipeline end-to-end: lee JSONL -> escribe Parquet
|   |
|   |-- utils/
|       |-- config.py          # carga de archivos YAML
|       |-- logger.py          # configuracion de loguru
|
|-- tests/
|   |-- test_cleaner.py        # tests unitarios del modulo de limpieza
|
|-- run_pipeline.py            # orquestador: ejecuta collect y/o preprocess
|-- requirements.txt
|-- .env.example               # plantilla de variables de entorno
|-- README.md
```

> Todos los comandos se ejecutan desde la **raiz del proyecto** (`politica-x-2026/`),
> salvo el notebook que se abre con Jupyter desde ahi mismo.

---

## 2. Instalacion (primera vez)

### 2.1 Crear entorno virtual y activarlo

```powershell
# Windows PowerShell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

```bash
# Linux / Mac
python3 -m venv .venv
source .venv/bin/activate
```

El prompt cambia a `(.venv)` cuando esta activo. **Todos los comandos siguientes
requieren el entorno activo.**

### 2.2 Instalar dependencias

```bash
pip install -r requirements.txt
```

### 2.3 Instalar el navegador de Playwright

```bash
playwright install chromium
```

### 2.4 Configurar credenciales

Copiar `.env.example` como `.env`:

```powershell
# Windows
Copy-Item .env.example .env
```
```bash
# Linux / Mac
cp .env.example .env
```

Abrir `.env` y completar con los datos reales:

| Variable | Descripcion | Requerida |
|----------|-------------|-----------|
| `X_USERNAME` | Nombre de usuario de la cuenta de X usada para scraping | Si |
| `X_PASSWORD` | Contrasena de esa cuenta de X | Si |
| `X_EMAIL` | Correo asociado a la cuenta (X puede pedirlo para verificar) | Recomendada |
| `GMAIL_APP_PASSWORD` | Contrasena de aplicacion del Gmail (no la del Gmail normal) | Opcional |
| `X_SESSION_PATH` | Ruta donde se guarda la sesion (por defecto `data/auth/session.json`) | No cambiar |

> `.env` esta en `.gitignore`. No subir al repositorio.

---

## 3. Login (una sola vez por cuenta)

Abre un Chromium real para que el usuario se loguee manualmente.
Cloudflare se resuelve como humano. Al terminar guarda las cookies en
`data/auth/session.json`.

```bash
# Desde la raiz del proyecto, con el venv activo
python -m src.collection.login
```

Pasos:
1. Se abre un navegador en `https://x.com/i/flow/login`.
2. Iniciar sesion manualmente (usuario + contrasena + captcha si aparece).
3. Esperar a llegar a `x.com/home`.
4. Volver a la terminal y presionar **ENTER**.
5. El script confirma: `Sesion guardada en: data/auth/session.json`.

La sesion dura dias o semanas. Si X cierra la sesion, repetir este paso.

---

## 4. Recoleccion de tweets

### 4.1 Configurar queries

Editar `configs/collection.yaml`:

- `hashtags`: lista de hashtags a monitorear (sin `#`)
- `keywords`: frases de busqueda libre
- `candidates`: handles de los candidatos
- `time_window`: rango de fechas
- `limits.max_tweets_per_query`: tope por busqueda (default 200)
- `limits.max_tweets_total`: tope global por corrida (default 5000)
- `browser.headless`: `false` para ver el navegador, `true` para fondo

Hashtags actualmente configurados:
`Peru2026`, `EleccionesPeru2026`, `SegundaVuelta2026`, `Keiko2026`,
`KeikoPresidenta`, `SanchezPresidente`, `DebatePresidencial2026`, `JNEPeru`, `ONPE`

Keywords actualmente configurados:
`Keiko Fujimori`, `Roberto Sanchez`, `segunda vuelta Peru`,
`elecciones Peru 2026`, `debate presidencial`, `Fuerza Popular`, `Juntos por el Peru`

### 4.2 Ejecutar el recolector

```bash
# Desde la raiz del proyecto, con el venv activo

# Prueba rapida (2 queries solamente)
python -m src.collection.collect --max-queries 2

# Corrida completa (todos los hashtags + keywords = 16 queries)
python -m src.collection.collect
```

Salida: `data/raw/tweets_YYYYMMDD_HHMMSS.jsonl` (una linea = un tweet en JSON).

---

## 5. Preprocesamiento

```bash
# Desde la raiz del proyecto, con el venv activo
python -m src.preprocessing.preprocess
```

El pipeline:
1. Lee todos los `*.jsonl` de `data/raw/`.
2. Limpia texto (URLs, menciones, emojis, normaliza hashtags).
3. Detecta idioma y descarta tweets no en espanol.
4. Deduplica por hash del texto limpio.
5. Tokeniza (`split + lower + stopwords`).
6. Guarda en `data/processed/tweets_processed.parquet`.

`configs/preprocessing.yaml` controla cada paso. Para activar lematizacion con spaCy:

```bash
pip install spacy
python -m spacy download es_core_news_sm
# Luego en preprocessing.yaml: tokenization.use_spacy: true
```

---

## 6. Pipeline completo en un comando

```bash
# Desde la raiz del proyecto, con el venv activo

# Recolecta y preprocesa
python run_pipeline.py --collect

# Solo preprocesa (si ya hay archivos en data/raw/)
python run_pipeline.py

# Prueba rapida (2 queries + preprocesa)
python run_pipeline.py --collect --max-queries 2
```

---

## 7. Analisis exploratorio (EDA)

El notebook usa el corpus de `data/processed/tweets_processed.parquet`.

```bash
# Desde la raiz del proyecto, con el venv activo
jupyter notebook notebooks/01_eda_inicial.ipynb
```

> **Importante — kernel correcto:** el notebook debe ejecutarse con el kernel del
> entorno virtual (`.venv`), no con el Python del sistema. Si aparece error de
> `pyarrow` o `wordcloud`, la celda 0 del notebook los instala automaticamente
> en el Python activo del kernel. Si el problema persiste, registrar el venv como
> kernel:
>
> ```bash
> python -m ipykernel install --user --name=politica-x-2026 --display-name "Python (politica-x-2026)"
> ```
>
> Luego en Jupyter: **Kernel → Change kernel → Python (politica-x-2026)**.

Contenido del notebook:
- Volumen de tweets por fecha
- Balance por query / candidato objetivo
- Top 20 hashtags
- Top 20 usuarios mas activos
- Distribucion de longitud (tokens por tweet)
- Nube de palabras
- Resumen estadistico

---

## 8. Tests

```bash
# Desde la raiz del proyecto, con el venv activo
pytest -v
```

Cubre el modulo de limpieza: regex de URLs, menciones, hashtags y hash de texto.

---

## 9. Flujo completo — tabla de referencia

Todos los comandos se ejecutan desde la **raiz del proyecto** con el entorno virtual activo.

| Paso | Comando | Frecuencia |
|------|---------|------------|
| Activar entorno | `.\.venv\Scripts\Activate.ps1` (Win) / `source .venv/bin/activate` (Mac/Linux) | Cada sesion de trabajo |
| Instalar deps | `pip install -r requirements.txt` | Solo primera vez |
| Instalar Chromium | `playwright install chromium` | Solo primera vez |
| Crear `.env` | `Copy-Item .env.example .env` y completar | Solo primera vez |
| Login X | `python -m src.collection.login` | Primera vez y cuando expire la sesion |
| Recolectar + preprocesar | `python run_pipeline.py --collect` | Cada vez que se quiera nuevo corpus |
| Solo preprocesar | `python run_pipeline.py` | Si ya hay JSONL en `data/raw/` |
| EDA | `jupyter notebook notebooks/01_eda_inicial.ipynb` | Despues de preprocesar |
| Tests | `pytest -v` | Para verificar modulo de limpieza |

---

## 10. Decisiones de diseno

- **Playwright en lugar de API oficial o clientes HTTP:**
  X bloquea via Cloudflare los clientes HTTP automatizados. Playwright simula un
  navegador real y la sesion logueada manualmente pasa el challenge sin captcha
  durante la recoleccion.

- **Tokenizacion simple (`split + stopwords`) por defecto:**
  Minimiza dependencias externas y es suficiente para la fase exploratoria.
  La lematizacion con spaCy esta disponible como opcion en `preprocessing.yaml`.

- **JSONL para datos crudos, Parquet para datos procesados:**
  JSONL es tolerante a interrupciones (cada linea es independiente).
  Parquet es columnar y eficiente para consultas con pandas.

- **Credenciales en `.env`, sesion en JSON:**
  `.env` no se sube al repositorio (`.gitignore`). La sesion de Playwright
  se reutiliza entre corridas sin requerir un nuevo login.
