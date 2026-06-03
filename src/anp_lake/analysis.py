"""Motor de análise multi-dataset para agentes — painel, correlação e features.

Esta camada existe para **economizar tokens do agente consumidor**. Em vez de
reescrever, para cada par de variáveis, a mesma cola de alinhamento de período
(`to_period → astype(str) → merge`), o agente chama uma função:

- ``build_panel``     monta um DataFrame largo (linhas = período, colunas =
  séries) alinhando dezenas de séries de frequências diferentes.
- ``correlation_matrix`` calcula a matriz de correlação do painel.
- ``lead_lag_corr``   correlação defasada (lead/lag) de cada variável vs um alvo.
- ``ts_features``     gera features de ML (lags, médias móveis, sazonalidade)
  a partir de uma série — consolida o builder duplicado nos examples 06 e 11.

As funções são puras: recebem um ``lake`` (duck-typed — qualquer objeto com os
readers como atributos) e nunca importam ``client`` (evita import circular).

Exemplos
--------
>>> from anp_lake import ANPDataLake, analysis
>>> lake = ANPDataLake()
>>> panel = analysis.build_panel(lake,
...     ["precos.gasolina_c", "vendas.gasolina_c", "producao.petroleo"],
...     freq="M", start="2015-01")
>>> corr = analysis.correlation_matrix(panel)
>>> ll = analysis.lead_lag_corr(panel, target="vendas_gasolina_c", max_lag=12)
>>> feats = analysis.ts_features(panel["vendas_gasolina_c"].dropna(), trend=True)
"""

from __future__ import annotations

import inspect
import warnings
from typing import Any

import numpy as np
import pandas as pd

from .catalog import SeriesDescriptor, get_descriptor

# Alias de frequência: período (API do painel) → offset pandas (API dos readers).
_PERIOD_TO_OFFSET = {"W": "W", "M": "ME", "Q": "QE", "Y": "YE", "A": "YE"}
_OFFSET_TO_PERIOD = {"W": "W", "ME": "M", "M": "M", "QE": "Q", "Q": "Q",
                     "YE": "Y", "Y": "Y", "A": "Y"}


# ── Resolução de specs ─────────────────────────────────────────────────────────

def _resolve(spec: str | dict | SeriesDescriptor) -> SeriesDescriptor:
    """Normaliza uma entrada de `series` para um SeriesDescriptor.

    Aceita: chave do catálogo (str), dict de spec explícito, ou um descritor.
    """
    if isinstance(spec, SeriesDescriptor):
        return spec
    if isinstance(spec, str):
        return get_descriptor(spec)
    if isinstance(spec, dict):
        date_col = spec.get("date_col", "data")
        needs_agg = spec.get("needs_aggregation", date_col == "data")
        agg = spec.get("agg", "sum")
        reader = spec["reader"]
        method = spec["method"]
        value_col = spec["value_col"]
        label = spec.get("label") or f"{reader}_{method}_{value_col}"
        return SeriesDescriptor(
            key=spec.get("key", label),
            label=label,
            reader=reader,
            method=method,
            date_col=date_col,
            value_col=value_col,
            freq=spec.get("freq", "M"),
            unit=spec.get("unit", ""),
            needs_aggregation=needs_agg,
            agg=agg,
            description=spec.get("description", ""),
            default_kwargs=spec.get("kwargs", spec.get("default_kwargs", {})),
        )
    raise TypeError(
        f"Entrada de série inválida: {spec!r}. Use chave (str), dict de spec "
        "ou SeriesDescriptor."
    )


def _call_reader(lake, d: SeriesDescriptor, freq: str,
                 start: str | None, end: str | None) -> pd.DataFrame:
    """Chama o método do reader passando apenas os kwargs que ele aceita."""
    reader = getattr(lake, d.reader, None)
    if reader is None:
        raise AttributeError(f"lake não possui reader '{d.reader}'")
    method = getattr(reader, d.method, None)
    if method is None:
        raise AttributeError(f"reader '{d.reader}' não possui método '{d.method}'")

    kwargs: dict[str, Any] = dict(d.default_kwargs)
    params = inspect.signature(method).parameters
    # injeta start/end/freq apenas quando o método os aceita
    if "start" in params and start is not None:
        kwargs.setdefault("start", start)
    if "end" in params and end is not None:
        kwargs.setdefault("end", end)
    if "freq" in params and "freq" not in kwargs:
        kwargs["freq"] = _PERIOD_TO_OFFSET.get(freq, freq)
    return method(**kwargs)


def _to_period_series(df: pd.DataFrame, d: SeriesDescriptor,
                      target_period: str) -> pd.Series | None:
    """Coage o DataFrame de um reader para uma Series indexada por PeriodIndex."""
    if df is None or df.empty:
        return None
    if d.value_col not in df.columns or d.date_col not in df.columns:
        warnings.warn(
            f"série '{d.label}': colunas {d.date_col!r}/{d.value_col!r} ausentes "
            f"(disponíveis: {list(df.columns)}) — ignorada.",
            stacklevel=3,
        )
        return None

    work = df[[d.date_col, d.value_col]].copy()
    work[d.value_col] = pd.to_numeric(work[d.value_col], errors="coerce")
    work = work.dropna(subset=[d.value_col])
    if work.empty:
        return None

    col = work[d.date_col]
    # converte a coluna de data em PeriodIndex no freq alvo
    if isinstance(col.dtype, pd.PeriodDtype):
        per = pd.PeriodIndex(col).asfreq(target_period)
    else:
        dt = pd.to_datetime(col, errors="coerce")
        per = pd.PeriodIndex(dt.dt.to_period(target_period))

    s = pd.Series(work[d.value_col].to_numpy(), index=per)
    s = s[s.index.notna()]
    if s.empty:
        return None
    # colapsa múltiplas linhas no mesmo período conforme a semântica da série
    s = s.groupby(level=0).agg(d.agg)
    s.name = d.label
    return s.sort_index()


# ── build_panel ────────────────────────────────────────────────────────────────

def build_panel(
    lake,
    series: list[str | dict | SeriesDescriptor],
    freq: str = "M",
    start: str | None = None,
    end: str | None = None,
    how: str = "outer",
) -> pd.DataFrame:
    """Monta um painel largo alinhado a partir de várias séries do data lake.

    Parameters
    ----------
    lake:
        Instância de ``ANPDataLake`` (ou qualquer objeto com os readers como
        atributos).
    series:
        Lista de chaves do catálogo (ver ``anp_lake.catalog.list_series()``) e/ou
        specs explícitos ``{"reader","method","value_col","label",...}``.
    freq:
        Frequência alvo em alias de período: ``"M"`` (mensal, padrão), ``"Q"``,
        ``"Y"``, ``"W"``. Todas as séries são reamostradas para esta cadência.
    start, end:
        Recorte temporal (ex.: ``"2015-01"``), repassado aos readers que aceitam.
    how:
        ``"outer"`` (união de períodos, padrão) ou ``"inner"`` (interseção).

    Returns
    -------
    pd.DataFrame
        Índice = ``PeriodIndex`` (nome ``"periodo"``) na frequência alvo;
        uma coluna por série (``label``). Séries indisponíveis (dados não
        baixados, vazias ou com colunas ausentes) são puladas com aviso.
        DataFrame vazio se nenhuma série sobreviver.
    """
    target_period = _OFFSET_TO_PERIOD.get(freq, freq)
    collected: dict[str, pd.Series] = {}
    skipped: list[str] = []

    for spec in series:
        d = _resolve(spec)
        if d.label in collected:
            raise ValueError(
                f"label duplicado '{d.label}' — use labels únicos no painel."
            )
        try:
            raw = _call_reader(lake, d, freq, start, end)
        except FileNotFoundError as exc:
            warnings.warn(f"série '{d.label}' ignorada (dados ausentes): {exc}",
                          stacklevel=2)
            skipped.append(d.label)
            continue
        except Exception as exc:  # noqa: BLE001 — robustez: nunca derruba o painel
            warnings.warn(f"série '{d.label}' ignorada (erro: {exc}).", stacklevel=2)
            skipped.append(d.label)
            continue

        s = _to_period_series(raw, d, target_period)
        if s is None:
            skipped.append(d.label)
            continue
        # recorte final por período (para readers que ignoraram start/end)
        if start is not None:
            s = s[s.index >= pd.Period(start, freq=target_period)]
        if end is not None:
            s = s[s.index <= pd.Period(end, freq=target_period)]
        if s.empty:
            skipped.append(d.label)
            continue
        collected[d.label] = s

    if not collected:
        warnings.warn(
            f"build_panel: nenhuma série disponível (puladas: {skipped}).",
            stacklevel=2,
        )
        return pd.DataFrame()

    panel = pd.concat(collected.values(), axis=1, join=how)
    panel = panel.sort_index()
    panel.index.name = "periodo"
    return panel


# ── correlação ─────────────────────────────────────────────────────────────────

def correlation_matrix(
    panel: pd.DataFrame,
    method: str = "pearson",
    min_overlap: int = 12,
) -> pd.DataFrame:
    """Matriz de correlação entre as colunas do painel.

    Parameters
    ----------
    method:
        ``"pearson"`` (padrão), ``"spearman"`` ou ``"kendall"``.
    min_overlap:
        Mínimo de períodos sobrepostos (não-NaN) para um par ser correlacionado;
        abaixo disso a célula vira NaN. Evita correlações espúrias de poucos pontos.

    Returns
    -------
    pd.DataFrame
        Matriz quadrada (label × label). Linhas/colunas totalmente NaN são removidas.
    """
    if panel is None or panel.empty or panel.shape[1] < 2:
        return pd.DataFrame()
    corr = panel.corr(method=method, min_periods=min_overlap)
    corr = corr.dropna(how="all", axis=0).dropna(how="all", axis=1)
    return corr


def lead_lag_corr(
    panel: pd.DataFrame,
    target: str,
    max_lag: int = 12,
    method: str = "pearson",
    min_overlap: int = 12,
) -> pd.DataFrame:
    """Correlação defasada (lead/lag) de cada variável contra um alvo.

    Para cada coluna ``c`` (≠ ``target``) e cada defasagem ``lag`` em
    ``[-max_lag, max_lag]``, correlaciona ``c.shift(lag)`` com ``target``.

    Convenção de sinal
    ------------------
    ``lag`` **positivo** = a variável **antecede** (lidera) o alvo em ``lag``
    períodos, isto é, ``c(t-lag)`` ajuda a prever ``target(t)``. ``lag`` negativo
    = a variável reage ao alvo.

    Returns
    -------
    pd.DataFrame
        Formato longo (tidy) com colunas: ``variable, lag, corr, n_overlap``,
        ordenado por variável e defasagem. Use
        ``df.loc[df.groupby('variable').corr.apply(lambda s: s.abs().idxmax())]``
        para achar a melhor defasagem por variável.
    """
    if panel is None or panel.empty or target not in panel.columns:
        return pd.DataFrame()

    y = panel[target]
    rows: list[dict] = []
    for col in panel.columns:
        if col == target:
            continue
        x = panel[col]
        for lag in range(-max_lag, max_lag + 1):
            shifted = x.shift(lag)
            pair = pd.concat([shifted, y], axis=1).dropna()
            n = len(pair)
            if n < min_overlap:
                corr = np.nan
            else:
                corr = pair.iloc[:, 0].corr(pair.iloc[:, 1], method=method)
            rows.append({"variable": col, "lag": lag,
                         "corr": corr, "n_overlap": n})

    out = pd.DataFrame(rows)
    if out.empty:
        return out
    return out.sort_values(["variable", "lag"]).reset_index(drop=True)


# ── feature engineering para ML ─────────────────────────────────────────────────

def ts_features(
    series_or_df: pd.Series | pd.DataFrame,
    value_col: str | None = None,
    lags: tuple[int, ...] = (1, 2, 3, 12),
    rolls: tuple[int, ...] = (3, 12),
    seasonal: bool = True,
    trend: bool = False,
) -> pd.DataFrame:
    """Gera matriz de features de série temporal pronta para ML.

    Consolida o builder de features duplicado nos examples 06 e 11: defasagens,
    médias móveis (com ``shift(1)`` para evitar look-ahead), variação anual e
    marcadores sazonais.

    Parameters
    ----------
    series_or_df:
        Série de valores (com índice de período/data) ou DataFrame + ``value_col``.
    value_col:
        Nome da coluna de valor quando ``series_or_df`` é um DataFrame.
    lags:
        Defasagens a gerar (``lag_{k}m``).
    rolls:
        Janelas de média móvel (``roll_{w}m``), todas com ``shift(1)``.
    seasonal:
        Se ``True``, adiciona ``mes, ano, trim, is_safra, is_covid``.
    trend:
        Se ``True``, adiciona um índice linear de tendência.

    Returns
    -------
    pd.DataFrame
        Coluna de valor primeiro, depois as features, com ``.dropna()`` aplicado
        (linhas iniciais sem lags completos são descartadas). Para treinar:
        ``X = out.drop(columns=[value_name]); y = out[value_name]``.
    """
    if isinstance(series_or_df, pd.DataFrame):
        if value_col is None:
            raise ValueError("Passe value_col quando series_or_df for DataFrame.")
        s = series_or_df[value_col].copy()
        value_name = value_col
    else:
        s = series_or_df.copy()
        value_name = s.name or "value"
        s.name = value_name

    d = s.to_frame(name=value_name)
    idx = d.index

    # mês/ano/trimestre funcionam tanto em PeriodIndex quanto DatetimeIndex
    months = getattr(idx, "month", None)
    years = getattr(idx, "year", None)
    quarters = getattr(idx, "quarter", None)

    for k in lags:
        d[f"lag_{k}m"] = d[value_name].shift(k)
    for w in rolls:
        d[f"roll_{w}m"] = d[value_name].shift(1).rolling(w).mean()
    d["yoy"] = d[value_name].shift(12)

    if seasonal and months is not None:
        d["mes"] = np.asarray(months)
        d["ano"] = np.asarray(years)
        d["trim"] = np.asarray(quarters)
        d["is_safra"] = d["mes"].isin([3, 4, 5, 8, 9, 10]).astype(int)
        d["is_covid"] = ((d["ano"] == 2020) & d["mes"].between(4, 8)).astype(int)

    if trend:
        d["trend"] = np.arange(len(d), dtype=float)

    return d.dropna()
