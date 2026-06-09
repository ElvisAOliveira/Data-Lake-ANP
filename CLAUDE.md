# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`anp-lake` is a Python SDK that downloads and reads the **42 open datasets** (referred to as DS01–DS42) published by Brazil's National Petroleum Agency (ANP) on dados.gov.br, plus an analysis layer (panels, correlation, ML features) and a library of pure investment-banking metrics. The package lives under `src/anp_lake/`. The repository is written in **Portuguese** (method names, docstrings, column names before normalization); keep new code in the same language to match.

Two long-form documents are the source of truth for behavior and must be consulted before non-trivial work:
- **`AGENTS.md`** — full agent-facing guide: SDK usage, the analysis layer, per-reader API, and the semantic pitfalls (see below).
- **`METADATA.md`** — per-dataset catalog (fields, units, periods, update lag).
- **`data_dictionary.yaml`** — canonical column names/types/units each reader returns after schema normalization.

## Commands

```bash
pip install -e .            # core: pandas, requests, chardet, openpyxl
pip install -e ".[ml]"      # + scikit-learn, xgboost, statsmodels, scipy
pip install -e ".[all]"     # everything (viz, geo, ml, dl, parquet, dev)

pytest tests/                                      # all tests (needs ".[dev]")
pytest tests/test_analysis.py -v                   # one file
pytest tests/test_catalog.py::test_list_series_nonempty   # one test

python scripts/generate_catalogs.py                # regenerate data/**/catalog.json fallback files
```

There is no linter configured. Tests are **fully offline**: they use synthetic `_FakeLake`/`_FakeReader` fixtures and never touch the network or downloaded data, so they run without any `data/` present.

Downloading data requires `DADOS_GOV_API_KEY` (CKAN API has required auth since 2024); without it the downloader falls back to per-dataset `catalog.json` files. `data/` is git-ignored and created on demand.

## Architecture

**Single entry point — `ANPDataLake` (`src/anp_lake/client.py`).** Constructed with a `data_dir` (default `./data`). It owns:
- **16 lazily-initialized readers** exposed as properties (`lake.precos`, `lake.producao`, `lake.vendas`, …). Each property instantiates its reader on first access. The `__repr__` reports `readers_com_dados=N/16`.
- **Download** (`download.py`, `ANPDownloader`) via `lake.download(slug)` / `lake.download_all()`.
- **The analysis layer** via `lake.catalog()`, `lake.build_panel()`, `lake.correlation_matrix()`, `lake.lead_lag()`.

**Reader pattern (`readers/base.py`).** Every reader subclasses `BaseReader`, sets a `_subdir` class attribute (its path under `data/`), and implements `get(**kwargs) -> pd.DataFrame`. File discovery is **dynamic** — `collect_files()` globs `*.csv/*.zip/*.xlsx` under `_subdir`, so dropping in new data files needs no code change. Readers must call `self._require_data()` (raises `FileNotFoundError` with a download hint when empty) and use the inherited helpers `_filter_periodo()` and `_filter_str_col()` (case-insensitive, uppercase-matched). Domain methods follow naming conventions like `serie_temporal()`, `nacional()`, `por_estado()`, `por_poco()`, `market_share()`. Column normalization (Portuguese → snake_case, dtype casts) lives in `schemas.py`.

**File reading (`utils/io.py`).** `read_anp_file()` dispatches by extension and magic bytes. CSVs use `chardet` encoding detection (files are mostly ISO-8859-1 or UTF-8), a separator sniffer (`;` vs `,`), decimal comma. ZIPs are concatenated in-memory; multi-sheet XLSX sheets are concatenated. One ANP quirk handled here: DS19 ships `.csv` files that are actually XLSX (`PK\x03\x04` magic bytes) and are rerouted automatically.

**Analysis layer = token-economy primitives (`catalog.py` + `analysis.py`).** This is the intended path for cross-dataset analysis — **do not hand-roll `to_period()` → merge alignment**. The flow:
1. `lake.catalog()` → machine-readable list of ~18 series (`catalog.py`, frozen `SeriesDescriptor` registry). Each entry declares `reader`, `method`, `date_col`, `value_col`, `unit`, and crucially `agg`.
2. `lake.build_panel(series, freq, start, end)` → wide DataFrame (rows = period, one column per series), accepting catalog **keys** (`"precos.gasolina_c"`) and/or explicit **spec dicts**. Missing series are skipped with a warning, never raising.
3. `analysis.correlation_matrix()`, `analysis.lead_lag_corr()`, `analysis.ts_features()` operate on the panel.

**Aggregation semantics matter:** each series declares `agg="sum"` for flows/values (volume, R$) or `agg="mean"` for intensive quantities (price, %). This is applied both when collapsing multiple rows in a period and when resampling across frequencies. In ad-hoc specs you **must** set `agg` correctly — summing prices is a bug.

**`metrics.py`** is a separate library of **pure, side-effect-free functions** (`cagr`, `hhi`, `decline_fit`, `pv10`, `royalty_yield`, `crack_spread_321`, …). They take a reader's DataFrame and return a scalar/dict/DataFrame. Keep new metrics pure (no I/O, no global state).

**`updates/`** (`UpdateManager`, exposed as `lake.updates`) handles incremental update detection and scheduling.

## Semantic pitfalls — read `AGENTS.md` "Armadilhas semânticas" before analyzing data

The data is often technically correct but semantically misleading. These are the traps that produce wrong conclusions even with perfect code:

- **Units are not uniform across datasets** — oil is m³ in DS13, bbl/day in DS14, m³ in DS17. Always check the `unidade` column / METADATA.md before comparing volumes.
- **`GASOLINA A` (refinery, DS15) ≠ `GASOLINA C` (retail, DS01/DS17)** — the difference is blended anhydrous ethanol. Don't mix them in price-cost analysis.
- **DS32 royalties are per beneficiary entity (Union/state/municipality), not per field.** For field-level cash generation use `participacao_especial()`, not `royalties()`.
- **DS14 (production-by-well) is quarterly snapshots from 2021 on** (same value repeated 3 months). Resample to `freq="QE"` before fitting decline curves, or the decline rate comes out ~3× too low.
- **DS18 logistics ≠ demand** — it double-counts volume across modals/terminals. Use DS17 (`lake.vendas`) for demand and market share.
- **DS06 tankage includes non-retail capacity** (ethanol plants, refineries) — pass `segmentos_distribuicao=[...]` to `days_of_cover()` to avoid inflated coverage.
- **PMQC (DS09) open data contains only conforming samples** → conformity rate is always ~100%. Never compute adulteration/non-conformity rates from it.
- **DS16 biocombustíveis breaks UF granularity in 2024** (region-only after, for producer confidentiality). Compare 2023 vs 2024+ only at Grande Região level; check the `geo_grain` column.
- **DS05 has no static file** (web SPA only); **DS14 files are huge** (filter by `bacia`/`operador`/`uf` first); **DS17 pre-1990 is in tonnes**, not m³ — don't concatenate with the post-1990 series.
- Always guard with `if df.empty:` before aggregating, and never blindly replace `NaN` with `0` (zero vs. non-declaration are different).
