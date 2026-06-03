"""Métricas derivadas com rigor de investment banking.

Funções puras que recebem DataFrames dos readers ANP e retornam
análises prontas para modelos financeiros, due diligence e valuation.

Entrada: DataFrames retornados diretamente pelos readers do ANPDataLake.
Saída: DataFrame ou escalar com colunas documentadas.

Constantes de referência
-------------------------
BBL_POR_M3 = 6.2898     (1 m³ = 6.2898 barris)
FX_BRL_USD = 5.20       (câmbio de referência; substituir por cotação real)

Dependências opcionais
-----------------------
scipy >= 1.11    para ``decline_fit`` e ``pv10``

Exemplos
--------
>>> from anp_lake import ANPDataLake
>>> from anp_lake.metrics import cagr, hhi, decline_fit, pv10, royalty_yield
>>> lake = ANPDataLake()
>>> df = lake.producao.nacional("petroleo")
>>> print(f"CAGR produção: {cagr(df):.1%}")
>>> res = hhi(lake.producao.por_poco(start="2023-01", end="2023-12"),
...           group_col="operador", value_col="oleo_bbl_d")
>>> print(f"HHI E&P: {res['hhi']} — {res['classificacao']}")
"""

from __future__ import annotations

import math
import warnings
from typing import Literal

import numpy as np
import pandas as pd

BBL_POR_M3: float = 6.2898
M3_POR_BBL: float = 1 / BBL_POR_M3
FX_BRL_USD: float = 5.20


# ── Utilitários internos ──────────────────────────────────────────────────────

def _to_period_m(s: pd.Series) -> pd.Series:
    if hasattr(s, "dt") and hasattr(s.dt, "to_period"):
        return s.dt.to_period("M")
    return pd.to_datetime(s, errors="coerce").dt.to_period("M")


def _warn_missing(cols: list[str], ctx: str) -> None:
    warnings.warn(f"{ctx}: colunas ausentes {cols} — retornando vazio.", stacklevel=3)


def _has_cols(df: pd.DataFrame, *cols: str, ctx: str = "") -> bool:
    missing = [c for c in cols if c not in df.columns]
    if missing:
        _warn_missing(missing, ctx)
    return not missing


# ── 1. Mercado e Competição ───────────────────────────────────────────────────

def cagr(
    df: pd.DataFrame,
    date_col: str = "periodo",
    value_col: str = "volume",
    start: str | None = None,
    end: str | None = None,
) -> float:
    """Compound Annual Growth Rate (CAGR) de uma série temporal.

    Parameters
    ----------
    df:
        DataFrame com colunas ``date_col`` e ``value_col``. Compatível com
        ``producao.nacional()``, ``vendas.crescimento_anual()``, etc.
    date_col, value_col:
        Colunas de data (Period/datetime/str) e valor numérico.
    start, end:
        Filtros de período no formato ``"YYYY"`` ou ``"YYYY-MM"``.

    Returns
    -------
    float
        CAGR anual (0.05 = 5% a.a.). ``nan`` se dados insuficientes.

    Examples
    --------
    >>> df = lake.producao.nacional("petroleo")
    >>> cagr(df, start="2015", end="2023")
    0.043   # 4.3% a.a.
    """
    if not _has_cols(df, date_col, value_col, ctx="cagr"):
        return math.nan

    d = df[[date_col, value_col]].dropna().copy()
    d[date_col] = _to_period_m(pd.to_datetime(d[date_col].astype(str), errors="coerce"))
    if start:
        d = d[d[date_col] >= pd.Period(start, "M")]
    if end:
        d = d[d[date_col] <= pd.Period(end, "M")]
    d = d.sort_values(date_col)

    if len(d) < 2:
        return math.nan

    v0, v1 = float(d[value_col].iloc[0]), float(d[value_col].iloc[-1])
    if v0 <= 0 or v1 <= 0:
        return math.nan

    n_meses = (d[date_col].iloc[-1] - d[date_col].iloc[0]).n
    return (v1 / v0) ** (12 / n_meses) - 1 if n_meses > 0 else math.nan


def hhi(
    df: pd.DataFrame,
    group_col: str,
    value_col: str,
) -> dict[str, object]:
    """Herfindahl-Hirschman Index (HHI) de concentração de mercado.

    Filtrar por período, produto ou UF antes de chamar conforme necessário.

    Parameters
    ----------
    df:
        DataFrame com uma linha por agente.
    group_col:
        Coluna que identifica o agente (ex: ``"operador"``, ``"bandeira"``).
    value_col:
        Coluna com o volume ou valor (ex: ``"oleo_bbl_d"``, ``"valor_rs"``).

    Returns
    -------
    dict
        ``hhi`` (0–10 000), ``classificacao``, ``n_agentes``,
        ``top1_agente``, ``top1_share_pct``, ``top3_share_pct``,
        ``cr4_pct``.

    Notes
    -----
    DOJ/FTC: HHI < 1 500 = competitivo | 1 500–2 500 = moderado |
    > 2 500 = altamente concentrado.

    Examples
    --------
    >>> df23 = lake.producao.por_poco(start="2023-01", end="2023-12")
    >>> hhi(df23, group_col="operador", value_col="oleo_bbl_d")
    {'hhi': 4812, 'classificacao': 'Altamente concentrado', ...}
    """
    if not _has_cols(df, group_col, value_col, ctx="hhi"):
        return {}

    s = df.groupby(group_col)[value_col].sum()
    s = s[s > 0]
    if s.empty:
        return {}

    shares = s / s.sum() * 100
    hhi_val = float((shares**2).sum())
    shares_sorted = shares.sort_values(ascending=False)

    classif = (
        "Altamente concentrado" if hhi_val > 2500
        else "Moderadamente concentrado" if hhi_val > 1500
        else "Competitivo"
    )
    return {
        "hhi": round(hhi_val),
        "classificacao": classif,
        "n_agentes": len(shares),
        "top1_agente": str(shares_sorted.index[0]),
        "top1_share_pct": round(float(shares_sorted.iloc[0]), 2),
        "top3_share_pct": round(float(shares_sorted.head(3).sum()), 2),
        "cr4_pct": round(float(shares_sorted.head(4).sum()), 2),
    }


def price_volatility(
    precos_df: pd.DataFrame,
    produto: str | None = None,
    uf: str | None = None,
) -> pd.DataFrame:
    """Volatilidade histórica anualizada de preço de combustível.

    Calcula σ dos retornos logarítmicos mensais, anualizado por √12.

    Parameters
    ----------
    precos_df:
        Retorno de ``lake.precos.get(...)``.
    produto, uf:
        Filtros opcionais.

    Returns
    -------
    pd.DataFrame
        Colunas: ``produto``, ``uf`` (se uf=None), ``n_periodos``,
        ``preco_medio_rs``, ``vol_mensal_pct``, ``vol_anual_pct``,
        ``coef_variacao_pct``.
    """
    if not _has_cols(precos_df, "preco_venda", ctx="price_volatility"):
        return pd.DataFrame()

    d = precos_df.copy()
    if produto and "produto" in d.columns:
        d = d[d["produto"].astype(str).str.upper() == produto.upper()]
    if uf and "uf" in d.columns:
        d = d[d["uf"].astype(str).str.upper() == uf.upper()]
    if d.empty:
        return pd.DataFrame()

    date_col = "data_coleta" if "data_coleta" in d.columns else "data"
    if date_col not in d.columns:
        return pd.DataFrame()
    d["_per"] = pd.to_datetime(d[date_col], errors="coerce").dt.to_period("M")

    group_cols = [c for c in (["produto", "uf"] if uf is None else ["produto"]) if c in d.columns]
    rows = []
    for keys, grp in d.groupby(group_cols, observed=True):
        ts = grp.groupby("_per")["preco_venda"].mean().sort_index()
        if len(ts) < 6:
            continue
        log_ret = np.log(ts / ts.shift(1)).dropna()
        vol_m = float(log_ret.std())
        row = dict(zip(group_cols, keys if isinstance(keys, tuple) else [keys]))
        row.update({
            "n_periodos": len(ts),
            "preco_medio_rs": round(float(ts.mean()), 4),
            "vol_mensal_pct": round(vol_m * 100, 3),
            "vol_anual_pct": round(vol_m * math.sqrt(12) * 100, 2),
            "coef_variacao_pct": round(float(ts.std() / ts.mean() * 100), 2),
        })
        rows.append(row)
    return pd.DataFrame(rows).reset_index(drop=True)


def demand_elasticity(
    precos_df: pd.DataFrame,
    vendas_df: pd.DataFrame,
    produto: str,
    window: int = 24,
    uf: str | None = None,
) -> pd.DataFrame:
    """Elasticidade-preço da demanda via OLS rolling log-log.

    Estima ε = ∂log(Q)/∂log(P) em janela deslizante. Um valor de −0.3
    indica que +10% no preço reduz a demanda em ~3%.

    Parameters
    ----------
    precos_df:
        Retorno de ``lake.precos.get()``.
    vendas_df:
        Retorno de ``lake.vendas.get()``.
    produto:
        Nome do produto (ex: ``"GASOLINA C"``).
    window:
        Janela de meses para a regressão rolling (mínimo 12).
    uf:
        Restringe a análise à UF.

    Returns
    -------
    pd.DataFrame
        Colunas: ``periodo``, ``log_preco``, ``log_volume``,
        ``elasticidade``, ``r2``, ``n_obs``.

    Notes
    -----
    Elasticidade de preço de combustíveis no Brasil: −0.15 a −0.40
    no curto prazo (IPEA, 2020).
    """
    if not _has_cols(precos_df, "preco_venda", ctx="demand_elasticity"):
        return pd.DataFrame()
    if not _has_cols(vendas_df, "vendas_m3", ctx="demand_elasticity"):
        return pd.DataFrame()

    dp = precos_df.copy()
    if "produto" in dp.columns:
        dp = dp[dp["produto"].astype(str).str.upper() == produto.upper()]
    if uf and "uf" in dp.columns:
        dp = dp[dp["uf"].astype(str).str.upper() == uf.upper()]
    dc = "data_coleta" if "data_coleta" in dp.columns else "data"
    if dc not in dp.columns:
        return pd.DataFrame()
    dp["_per"] = pd.to_datetime(dp[dc], errors="coerce").dt.to_period("M")
    preco_ts = dp.groupby("_per")["preco_venda"].mean()

    dv = vendas_df.copy()
    if "produto" in dv.columns:
        dv = dv[dv["produto"].astype(str).str.upper() == produto.upper()]
    if uf and "uf" in dv.columns:
        dv = dv[dv["uf"].astype(str).str.upper() == uf.upper()]
    if "data" not in dv.columns:
        return pd.DataFrame()
    dv["_per"] = pd.to_datetime(dv["data"], errors="coerce").dt.to_period("M")
    vol_ts = dv.groupby("_per")["vendas_m3"].sum()

    merged = pd.concat([preco_ts.rename("p"), vol_ts.rename("v")], axis=1).dropna().sort_index()
    if len(merged) < window + 2:
        return pd.DataFrame()

    log_p = np.log(merged["p"].values)
    log_v = np.log(merged["v"].values)
    betas, r2s, n_obs = [], [], []
    for i in range(len(merged)):
        if i < window - 1:
            betas.append(np.nan); r2s.append(np.nan); n_obs.append(np.nan)
            continue
        y = log_v[i - window + 1: i + 1]
        x = log_p[i - window + 1: i + 1]
        mask = ~(np.isnan(y) | np.isnan(x))
        if mask.sum() < 6:
            betas.append(np.nan); r2s.append(np.nan); n_obs.append(int(mask.sum()))
            continue
        A = np.vstack([x[mask], np.ones(mask.sum())]).T
        try:
            sol = np.linalg.lstsq(A, y[mask], rcond=None)
            beta = float(sol[0][0])
            y_fit = A @ sol[0]
            ss_res = float(np.sum((y[mask] - y_fit) ** 2))
            ss_tot = float(np.sum((y[mask] - y[mask].mean()) ** 2))
            r2 = 1 - ss_res / ss_tot if ss_tot > 0 else np.nan
        except np.linalg.LinAlgError:
            beta, r2 = np.nan, np.nan
        betas.append(beta)
        r2s.append(round(r2, 4) if not np.isnan(r2) else np.nan)
        n_obs.append(int(mask.sum()))

    return (
        pd.DataFrame({
            "periodo": merged.index,
            "log_preco": log_p.round(6),
            "log_volume": log_v.round(6),
            "elasticidade": np.round(betas, 4),
            "r2": r2s,
            "n_obs": n_obs,
        })
        .dropna(subset=["elasticidade"])
        .reset_index(drop=True)
    )


# ── 2. Produção E&P ───────────────────────────────────────────────────────────

def decline_fit(
    df: pd.DataFrame,
    date_col: str = "data",
    volume_col: str = "oleo_bbl_d",
    method: Literal["exponential", "hyperbolic"] = "exponential",
) -> dict[str, object]:
    """Ajuste de curva de declínio de Arps.

    - **Exponencial**: q(t) = q₀ × exp(−D × t)
    - **Hiperbólico**: q(t) = q₀ / (1 + b × D × t)^(1/b)

    Parameters
    ----------
    df:
        DataFrame com série temporal de produção.
        Compatível com ``producao.por_poco()`` (DS14) ou
        ``producao.nacional()``.
    date_col:
        Coluna de data ou período.
    volume_col:
        Coluna de volume de produção.
    method:
        ``"exponential"`` (default) ou ``"hyperbolic"``.

    Returns
    -------
    dict
        ``metodo``, ``q0``, ``D`` (mensal), ``b`` (hiperbólico),
        ``r2``, ``mae``, ``taxa_anual_pct``, ``t_half_anos``.

    Raises
    ------
    ImportError
        Se scipy não estiver instalado (``pip install "anp-lake[ml]"``).

    Examples
    --------
    >>> df = lake.producao.por_poco(bacia="Campos", start="2015-01")
    >>> params = decline_fit(df[df["campo"] == "ALBACORA"].copy())
    >>> print(f"Declínio anual: {params['taxa_anual_pct']:.1f}%")
    """
    try:
        from scipy.optimize import curve_fit as _curve_fit
    except ImportError as exc:
        raise ImportError('scipy necessário: pip install "anp-lake[ml]"') from exc

    if not _has_cols(df, date_col, volume_col, ctx="decline_fit"):
        return {}

    d = df[[date_col, volume_col]].dropna().copy()
    d[date_col] = pd.to_datetime(d[date_col], errors="coerce")
    d = d.dropna(subset=[date_col]).sort_values(date_col)
    q = d[volume_col].values.astype(float)
    q = q[q > 0]
    if len(q) < 8:
        warnings.warn("decline_fit: menos de 8 pontos positivos — resultado não confiável.", stacklevel=2)
        return {}

    t = np.arange(len(q), dtype=float)

    if method == "exponential":
        def _model(t, q0, D):
            return q0 * np.exp(-D * t)
        p0 = [float(q[0]), 0.005]
        bounds = ([0.0, 1e-6], [float(q[0]) * 3, 0.5])
        n_params = 2
    else:
        def _model(t, q0, D, b):
            return q0 / (1 + b * D * t) ** (1 / b)
        p0 = [float(q[0]), 0.005, 0.5]
        bounds = ([0.0, 1e-6, 1e-3], [float(q[0]) * 3, 0.5, 1.5])
        n_params = 3

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            popt, _ = _curve_fit(_model, t, q, p0=p0, bounds=bounds, maxfev=10_000)
    except Exception as exc:
        warnings.warn(f"decline_fit: curve_fit não convergiu — {exc}", stacklevel=2)
        return {}

    q_pred = _model(t, *popt)
    ss_res = float(np.sum((q - q_pred) ** 2))
    ss_tot = float(np.sum((q - q.mean()) ** 2))
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else math.nan

    q0_fit, D_fit = float(popt[0]), float(popt[1])
    taxa_anual = 1 - math.exp(-D_fit * 12)
    t_half = math.log(2) / D_fit / 12

    result: dict[str, object] = {
        "metodo": method,
        "q0": round(q0_fit, 2),
        "D": round(D_fit, 6),
        "r2": round(r2, 4),
        "mae": round(float(np.mean(np.abs(q - q_pred))), 2),
        "taxa_anual_pct": round(taxa_anual * 100, 2),
        "t_half_anos": round(t_half, 2),
    }
    if method == "hyperbolic":
        result["b"] = round(float(popt[2]), 4)
    return result


def pv10(
    decline_params: dict,
    n_anos: int = 20,
    price_usd: float = 70.0,
    royalty_rate: float = 0.15,
    opex_usd_bbl: float = 10.0,
    fx_brl_usd: float = FX_BRL_USD,
    volume_unit: Literal["bbl_d", "m3_mes"] = "bbl_d",
) -> dict[str, object]:
    """Valor Presente a 10% de desconto (PV10) a partir dos parâmetros de declínio.

    Parameters
    ----------
    decline_params:
        Dicionário retornado por :func:`decline_fit`.
    n_anos:
        Horizonte de projeção (anos).
    price_usd:
        Preço de referência (USD/bbl Brent).
    royalty_rate:
        Alíquota de royalties (0.15 = 15%).
    opex_usd_bbl:
        OPEX (USD/bbl).
    fx_brl_usd:
        Câmbio BRL/USD.
    volume_unit:
        Unidade de ``q0``: ``"bbl_d"`` (bbl/dia) ou ``"m3_mes"`` (m³/mês).

    Returns
    -------
    dict
        ``pv10_usd``, ``pv10_brl``, ``eur_bbl`` (reservas econômicas),
        ``cf_anual_mm_usd`` (lista), ``breakeven_usd_bbl``.

    Examples
    --------
    >>> params = decline_fit(df_campo)
    >>> val = pv10(params, price_usd=75, royalty_rate=0.20, opex_usd_bbl=12)
    >>> print(f"PV10 = USD {val['pv10_usd']/1e6:.0f} MM")
    """
    if not decline_params:
        return {}

    q0 = float(decline_params["q0"])
    D = float(decline_params["D"])
    b = float(decline_params.get("b") or 0)
    method = decline_params.get("metodo", "exponential")

    q0_bbl_mes = q0 * 365.25 / 12 if volume_unit == "bbl_d" else q0 * BBL_POR_M3

    def _q(t_mes: float) -> float:
        if method == "hyperbolic" and b > 0:
            return q0_bbl_mes / (1 + b * D * t_mes) ** (1 / b)
        return q0_bbl_mes * math.exp(-D * t_mes)

    cfs: list[float] = []
    eur_bbl = 0.0
    for ano in range(1, n_anos + 1):
        vol = sum(_q(t) for t in range((ano - 1) * 12, ano * 12))
        eur_bbl += vol
        cf = vol * (price_usd * (1 - royalty_rate) - opex_usd_bbl)
        if cf <= 0:
            break
        cfs.append(round(cf, 0))

    pv10_usd = sum(cf / 1.10 ** (i + 1) for i, cf in enumerate(cfs))
    breakeven = opex_usd_bbl / (1 - royalty_rate)

    return {
        "pv10_usd": round(pv10_usd, 0),
        "pv10_brl": round(pv10_usd * fx_brl_usd, 0),
        "eur_bbl": round(eur_bbl, 0),
        "cf_anual_mm_usd": [round(cf / 1e6, 2) for cf in cfs],
        "breakeven_usd_bbl": round(breakeven, 2),
    }


# ── 3. Fiscalidade ────────────────────────────────────────────────────────────

def royalty_yield(
    royalties_df: pd.DataFrame,
    producao_df: pd.DataFrame,
    brent_usd: float = 70.0,
    fx_brl_usd: float = FX_BRL_USD,
    freq: Literal["A", "M"] = "A",
) -> pd.DataFrame:
    """Yield de royalties (royalties / receita bruta de petróleo).

    Equivalente ao dividend yield no contexto de blocos E&P — quanto o
    governo captura por real de receita do produtor.

    Parameters
    ----------
    royalties_df:
        Retorno de ``lake.participacoes.royalties()``.
    producao_df:
        Retorno de ``lake.producao.get()`` ou ``producao.nacional()``.
    brent_usd:
        Preço de referência Brent (USD/bbl).
    fx_brl_usd:
        Câmbio BRL/USD.
    freq:
        ``"A"`` (anual, default) ou ``"M"`` (mensal).

    Returns
    -------
    pd.DataFrame
        Colunas: ``periodo``, ``producao_bbl``, ``royalties_rs``,
        ``receita_bruta_usd``, ``royalty_usd_bbl``, ``yield_pct``.

    Examples
    --------
    >>> roy = lake.participacoes.royalties(start="2018-01")
    >>> prod = lake.producao.get(produto="petroleo", start="2018-01")
    >>> df = royalty_yield(roy, prod, brent_usd=75)
    """
    if not _has_cols(royalties_df, "valor_rs", ctx="royalty_yield"):
        return pd.DataFrame()
    if not _has_cols(producao_df, "volume", ctx="royalty_yield"):
        return pd.DataFrame()

    r = royalties_df.copy()
    p = producao_df.copy()

    def _agg_col(df: pd.DataFrame) -> pd.Series:
        dc = "data" if "data" in df.columns else None
        if not dc:
            return pd.Series(dtype="object")
        s = pd.to_datetime(df[dc], errors="coerce")
        return s.dt.year if freq == "A" else s.dt.to_period("M")

    r["_agg"] = _agg_col(r)
    p["_agg"] = _agg_col(p)

    roy_agg = r.groupby("_agg")["valor_rs"].sum().rename("royalties_rs")
    prod_agg = p.groupby("_agg")["volume"].sum().rename("vol_m3")

    merged = pd.concat([roy_agg, prod_agg], axis=1).dropna().reset_index()
    merged = merged.rename(columns={"_agg": "periodo"})
    merged["producao_bbl"] = (merged["vol_m3"] * BBL_POR_M3).round(0)
    merged["receita_bruta_usd"] = (merged["producao_bbl"] * brent_usd).round(0)
    merged["royalty_usd_bbl"] = (
        merged["royalties_rs"] / fx_brl_usd / merged["producao_bbl"].replace(0, np.nan)
    ).round(2)
    merged["yield_pct"] = (
        merged["royalties_rs"] / (merged["receita_bruta_usd"] * fx_brl_usd) * 100
    ).round(2)

    return merged[[
        "periodo", "producao_bbl", "royalties_rs",
        "receita_bruta_usd", "royalty_usd_bbl", "yield_pct",
    ]].reset_index(drop=True)


def fiscal_breakeven(
    royalties_df: pd.DataFrame,
    producao_df: pd.DataFrame,
    opex_usd_bbl: float = 12.0,
    fx_brl_usd: float = FX_BRL_USD,
    brent_referencia: float = 70.0,
) -> pd.DataFrame:
    """Preço de breakeven fiscal por período.

    breakeven = royalty_por_bbl_usd + opex_usd_bbl

    Se Brent < breakeven, o produtor não cobre custo operacional após
    pagamento de royalties.

    Parameters
    ----------
    royalties_df, producao_df:
        Mesma assinatura de :func:`royalty_yield`.
    opex_usd_bbl:
        OPEX estimado (USD/bbl).
    brent_referencia:
        Preço atual do Brent para cálculo da margem residual.

    Returns
    -------
    pd.DataFrame
        Colunas: ``periodo``, ``royalty_usd_bbl``, ``opex_usd_bbl``,
        ``breakeven_usd``, ``margem_vs_brent``.
    """
    ry = royalty_yield(royalties_df, producao_df, brent_referencia, fx_brl_usd)
    if ry.empty:
        return pd.DataFrame()

    ry = ry.copy()
    ry["opex_usd_bbl"] = opex_usd_bbl
    ry["breakeven_usd"] = (ry["royalty_usd_bbl"] + opex_usd_bbl).round(2)
    ry["margem_vs_brent"] = (brent_referencia - ry["breakeven_usd"]).round(2)
    return ry[["periodo", "royalty_usd_bbl", "opex_usd_bbl", "breakeven_usd", "margem_vs_brent"]].reset_index(drop=True)


# ── 4. Comércio Exterior e Refino ─────────────────────────────────────────────

def crack_spread_321(
    processamento_df: pd.DataFrame,
    price_gasolina_usd: float = 85.0,
    price_diesel_usd: float = 90.0,
    price_crude_usd: float = 70.0,
) -> dict[str, float]:
    """Crack spread 3-2-1 estimado a partir do mix de refinaria (DS15).

    Crack 3-2-1 = 2/3 × P(Gasolina) + 1/3 × P(Diesel) − P(Crude)

    Quando ``processamento_df`` contém coluna ``share_pct``, usa o mix
    real da refinaria no lugar das frações 2/3 e 1/3.

    Parameters
    ----------
    processamento_df:
        Retorno de ``lake.processamento.mix_de_derivados()``.
    price_gasolina_usd, price_diesel_usd, price_crude_usd:
        Preços em USD/bbl.

    Returns
    -------
    dict
        ``crack_321_usd``, ``margem_refinaria_usd``,
        ``crack_vs_crude_pct``, preços de entrada.

    Examples
    --------
    >>> mix = lake.processamento.mix_de_derivados()
    >>> cs = crack_spread_321(mix, price_crude_usd=72, price_gasolina_usd=88, price_diesel_usd=95)
    >>> print(f"Crack 3-2-1: USD {cs['crack_321_usd']:.1f}/bbl")
    """
    crack_321 = (2 / 3) * price_gasolina_usd + (1 / 3) * price_diesel_usd - price_crude_usd
    margem = crack_321

    if not processamento_df.empty and "share_pct" in processamento_df.columns and "produto" in processamento_df.columns:
        mix = processamento_df.copy()
        pstr = mix["produto"].astype(str).str.upper()
        sh_gas = float(mix.loc[pstr.str.contains("GASOLINA"), "share_pct"].sum()) / 100
        sh_die = float(mix.loc[pstr.str.contains("DIESEL"), "share_pct"].sum()) / 100
        if sh_gas + sh_die > 0.05:
            margem = sh_gas * price_gasolina_usd + sh_die * price_diesel_usd - price_crude_usd

    return {
        "crack_321_usd": round(crack_321, 2),
        "margem_refinaria_usd": round(margem, 2),
        "crack_vs_crude_pct": round(crack_321 / price_crude_usd * 100, 1),
        "price_gasolina_usd": price_gasolina_usd,
        "price_diesel_usd": price_diesel_usd,
        "price_crude_usd": price_crude_usd,
    }


def import_dependency(
    vendas_df: pd.DataFrame,
    comercio_df: pd.DataFrame,
    produto: str,
    freq: Literal["A", "M"] = "A",
) -> pd.DataFrame:
    """Dependência de importações por produto.

    Dep. importação = Importações / Consumo Aparente
    Consumo Aparente ≈ Vendas internas (proxy DS17)

    Parameters
    ----------
    vendas_df:
        Retorno de ``lake.vendas.get(produto=produto)``.
    comercio_df:
        Retorno de ``lake.comercio_exterior.get(produto=produto)``.
    produto:
        Nome do produto para filtro e contexto.
    freq:
        ``"A"`` anual ou ``"M"`` mensal.

    Returns
    -------
    pd.DataFrame
        Colunas: ``periodo``, ``consumo_aparente_m3``,
        ``importacoes_m3``, ``exportacoes_m3``, ``dependencia_pct``.
    """
    if not _has_cols(vendas_df, "vendas_m3", ctx="import_dependency"):
        return pd.DataFrame()
    if not _has_cols(comercio_df, "volume", ctx="import_dependency"):
        return pd.DataFrame()

    v = vendas_df.copy()
    if "data" not in v.columns:
        return pd.DataFrame()
    v["_agg"] = pd.to_datetime(v["data"], errors="coerce").dt.year if freq == "A" else pd.to_datetime(v["data"], errors="coerce").dt.to_period("M")
    consumo = v.groupby("_agg")["vendas_m3"].sum()

    c = comercio_df.copy()
    if "data" not in c.columns:
        return pd.DataFrame()
    c["_agg"] = pd.to_datetime(c["data"], errors="coerce").dt.year if freq == "A" else pd.to_datetime(c["data"], errors="coerce").dt.to_period("M")

    if "operacao" in c.columns:
        op = c["operacao"].astype(str).str.lower()
        imp = c[op.str.contains("import")].groupby("_agg")["volume"].sum()
        exp_v = c[op.str.contains("export")].groupby("_agg")["volume"].sum()
    else:
        imp = c.groupby("_agg")["volume"].sum()
        exp_v = pd.Series(dtype=float)

    out = (
        consumo.rename("consumo_aparente_m3").to_frame()
        .join(imp.rename("importacoes_m3"), how="left")
        .join(exp_v.rename("exportacoes_m3"), how="left")
        .fillna(0)
        .reset_index()
        .rename(columns={"_agg": "periodo"})
    )
    out["dependencia_pct"] = (
        out["importacoes_m3"] / out["consumo_aparente_m3"].replace(0, np.nan) * 100
    ).round(2)
    return out.reset_index(drop=True)


# ── 5. Logística ──────────────────────────────────────────────────────────────

def storage_utilization(
    tancagem_df: pd.DataFrame,
    movimentacao_df: pd.DataFrame,
    produto: str | None = None,
    uf: str | None = None,
) -> pd.DataFrame:
    """Taxa de utilização de tancagem e days-of-cover por UF e produto.

    Utilização = Movimentação mensal média / Capacidade de armazenagem
    Days of cover = Capacidade / (Movimentação / 30)

    Parameters
    ----------
    tancagem_df:
        Retorno de ``lake.logistica.tancagem()``.
    movimentacao_df:
        Retorno de ``lake.logistica.movimentacao()``.
    produto, uf:
        Filtros opcionais.

    Returns
    -------
    pd.DataFrame
        Colunas: ``uf``, ``produto``, ``capacidade_m3``,
        ``mov_media_mensal_m3``, ``utilizacao_pct``, ``days_of_cover``.
    """
    if not _has_cols(tancagem_df, "capacidade_m3", ctx="storage_utilization"):
        return pd.DataFrame()
    if not _has_cols(movimentacao_df, "volume_m3", ctx="storage_utilization"):
        return pd.DataFrame()

    t = tancagem_df.copy()
    m = movimentacao_df.copy()

    for dff in [t, m]:
        if produto and "produto" in dff.columns:
            mask = dff["produto"].astype(str).str.upper() == produto.upper()
            dff.drop(dff[~mask].index, inplace=True)
        if uf and "uf" in dff.columns:
            mask = dff["uf"].astype(str).str.upper() == uf.upper()
            dff.drop(dff[~mask].index, inplace=True)

    group_cols = [c for c in ["uf", "produto"] if c in t.columns and c in m.columns]
    if not group_cols:
        return pd.DataFrame()

    cap = t.groupby(group_cols, observed=True)["capacidade_m3"].mean()
    mov = m.groupby(group_cols, observed=True)["volume_m3"].mean()

    result = pd.concat([cap, mov], axis=1).dropna().reset_index()
    result.columns = [*group_cols, "capacidade_m3", "mov_media_mensal_m3"]
    result["utilizacao_pct"] = (result["mov_media_mensal_m3"] / result["capacidade_m3"] * 100).round(2)
    result["days_of_cover"] = (result["capacidade_m3"] / result["mov_media_mensal_m3"] * 30).round(1)
    return result.sort_values("utilizacao_pct", ascending=False).reset_index(drop=True)
