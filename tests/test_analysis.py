"""Testes do motor de análise (anp_lake.analysis) com lake sintético."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from anp_lake import analysis


# ── Fakes ────────────────────────────────────────────────────────────────────

class _FakeReader:
    """Reader sintético: expõe métodos que devolvem DataFrames pré-fabricados."""

    def __init__(self, **methods):
        self._methods = methods

    def __getattr__(self, name):
        if name in self._methods:
            return self._methods[name]
        raise AttributeError(name)


class _FakeLake:
    def __init__(self, **readers):
        for k, v in readers.items():
            setattr(self, k, v)


def _periodo_df(periods, values, value_col="preco_medio"):
    return pd.DataFrame({
        "periodo": pd.PeriodIndex(periods, freq="M"),
        value_col: values,
    })


def _data_df(dates, values, value_col="vendas_m3"):
    return pd.DataFrame({"data": pd.to_datetime(dates), value_col: values})


# ── build_panel: caminho pré-agregado (periodo) ───────────────────────────────

def test_build_panel_pre_aggregated_mean():
    # série de preço com período duplicado → deve colapsar por mean
    def serie_temporal(produto=None, freq=None, start=None, end=None):
        return _periodo_df(["2020-01", "2020-01", "2020-02"], [10.0, 20.0, 30.0])

    lake = _FakeLake(precos=_FakeReader(serie_temporal=serie_temporal))
    spec = {"reader": "precos", "method": "serie_temporal", "date_col": "periodo",
            "value_col": "preco_medio", "label": "preco", "agg": "mean"}
    panel = analysis.build_panel(lake, [spec], freq="M")
    assert list(panel.columns) == ["preco"]
    assert panel.loc[pd.Period("2020-01", "M"), "preco"] == 15.0  # média de 10,20
    assert panel.loc[pd.Period("2020-02", "M"), "preco"] == 30.0


# ── build_panel: caminho row-level (data) com soma ────────────────────────────

def test_build_panel_row_level_sum():
    def get(produto=None, start=None, end=None):
        return _data_df(["2020-01-05", "2020-01-20", "2020-02-10"],
                        [100.0, 50.0, 70.0])

    lake = _FakeLake(vendas=_FakeReader(get=get))
    spec = {"reader": "vendas", "method": "get", "date_col": "data",
            "value_col": "vendas_m3", "label": "vendas", "agg": "sum"}
    panel = analysis.build_panel(lake, [spec], freq="M")
    assert panel.loc[pd.Period("2020-01", "M"), "vendas"] == 150.0
    assert panel.loc[pd.Period("2020-02", "M"), "vendas"] == 70.0


# ── build_panel: frequências mistas alinhadas ─────────────────────────────────

def test_build_panel_mixed_alignment():
    def preco(produto=None, freq=None, start=None, end=None):
        return _periodo_df(["2020-01", "2020-02"], [10.0, 12.0])

    def vendas(produto=None, start=None, end=None):
        return _data_df(["2020-01-01", "2020-02-01", "2020-03-01"],
                        [5.0, 6.0, 7.0])

    lake = _FakeLake(
        precos=_FakeReader(serie_temporal=preco),
        vendas=_FakeReader(get=vendas),
    )
    specs = [
        {"reader": "precos", "method": "serie_temporal", "date_col": "periodo",
         "value_col": "preco_medio", "label": "preco", "agg": "mean"},
        {"reader": "vendas", "method": "get", "date_col": "data",
         "value_col": "vendas_m3", "label": "vendas", "agg": "sum"},
    ]
    panel = analysis.build_panel(lake, specs, freq="M", how="outer")
    assert set(panel.columns) == {"preco", "vendas"}
    # outer → união de períodos (jan, fev, mar); preço ausente em mar
    assert pd.Period("2020-03", "M") in panel.index
    assert np.isnan(panel.loc[pd.Period("2020-03", "M"), "preco"])

    panel_inner = analysis.build_panel(lake, specs, freq="M", how="inner")
    assert pd.Period("2020-03", "M") not in panel_inner.index


# ── build_panel: pula séries indisponíveis sem derrubar ───────────────────────

def test_build_panel_skips_missing():
    def ok(produto=None, freq=None, start=None, end=None):
        return _periodo_df(["2020-01", "2020-02"], [1.0, 2.0])

    def boom(**kwargs):
        raise FileNotFoundError("dados não baixados")

    lake = _FakeLake(
        precos=_FakeReader(serie_temporal=ok),
        vendas=_FakeReader(get=boom),
    )
    specs = [
        {"reader": "precos", "method": "serie_temporal", "date_col": "periodo",
         "value_col": "preco_medio", "label": "preco", "agg": "mean"},
        {"reader": "vendas", "method": "get", "date_col": "data",
         "value_col": "vendas_m3", "label": "vendas", "agg": "sum"},
    ]
    with pytest.warns(UserWarning):
        panel = analysis.build_panel(lake, specs, freq="M")
    assert list(panel.columns) == ["preco"]  # a que falhou foi pulada


def test_build_panel_all_missing_returns_empty():
    def boom(**kwargs):
        raise FileNotFoundError("nada")

    lake = _FakeLake(vendas=_FakeReader(get=boom))
    spec = {"reader": "vendas", "method": "get", "date_col": "data",
            "value_col": "vendas_m3", "label": "vendas", "agg": "sum"}
    with pytest.warns(UserWarning):
        panel = analysis.build_panel(lake, [spec], freq="M")
    assert panel.empty


def test_build_panel_duplicate_label_raises():
    def ok(produto=None, freq=None, start=None, end=None):
        return _periodo_df(["2020-01"], [1.0])

    lake = _FakeLake(precos=_FakeReader(serie_temporal=ok))
    spec = {"reader": "precos", "method": "serie_temporal", "date_col": "periodo",
            "value_col": "preco_medio", "label": "dup", "agg": "mean"}
    with pytest.raises(ValueError):
        analysis.build_panel(lake, [spec, spec], freq="M")


# ── correlation_matrix ─────────────────────────────────────────────────────────

def test_correlation_matrix_min_overlap():
    idx = pd.period_range("2020-01", periods=6, freq="M")
    panel = pd.DataFrame({"a": range(6), "b": range(6)}, index=idx)
    # min_overlap maior que o nº de pontos → NaN (e dropado)
    corr_strict = analysis.correlation_matrix(panel, min_overlap=12)
    assert corr_strict.empty or corr_strict.isna().all().all()
    # min_overlap baixo → correlação perfeita
    corr_loose = analysis.correlation_matrix(panel, min_overlap=3)
    assert corr_loose.loc["a", "b"] == pytest.approx(1.0)


# ── lead_lag_corr ──────────────────────────────────────────────────────────────

def test_lead_lag_known_shift():
    n = 40
    idx = pd.period_range("2018-01", periods=n, freq="M")
    rng = np.random.default_rng(0)
    x = pd.Series(rng.normal(size=n), index=idx)
    # y(t) = x(t-2): x antecede y em 2 períodos → pico em lag=+2
    y = x.shift(2)
    panel = pd.DataFrame({"x": x, "y": y})
    ll = analysis.lead_lag_corr(panel, target="y", max_lag=6, min_overlap=5)
    sub = ll[ll["variable"] == "x"].dropna(subset=["corr"])
    best = sub.loc[sub["corr"].abs().idxmax()]
    assert best["lag"] == 2


# ── ts_features ────────────────────────────────────────────────────────────────

def test_ts_features_shapes_and_no_lookahead():
    idx = pd.period_range("2015-01", periods=48, freq="M")
    s = pd.Series(np.arange(48, dtype=float) + 100, index=idx, name="vol")
    feats = analysis.ts_features(s, lags=(1, 2, 3, 12), rolls=(3, 12),
                                 seasonal=True, trend=True)
    for col in ["lag_1m", "lag_12m", "roll_3m", "roll_12m", "yoy",
                "mes", "ano", "trim", "is_safra", "is_covid", "trend"]:
        assert col in feats.columns
    assert not feats.isna().any().any()  # dropna aplicado
    # roll_3m em t = média de t-3..t-1 (confirma shift(1), sem look-ahead)
    t = feats.index[0]
    pos = list(idx).index(t)
    esperado = float(np.mean([s.iloc[pos - 3], s.iloc[pos - 2], s.iloc[pos - 1]]))
    assert feats.loc[t, "roll_3m"] == pytest.approx(esperado)


def test_ts_features_dataframe_input_requires_col():
    df = pd.DataFrame({"v": [1.0, 2.0]})
    with pytest.raises(ValueError):
        analysis.ts_features(df)


# ── imports sem ciclo ──────────────────────────────────────────────────────────

def test_no_circular_import():
    import importlib
    import anp_lake.analysis as a
    import anp_lake.client as c
    importlib.reload(a)
    importlib.reload(c)
    assert hasattr(a, "build_panel")
    assert hasattr(c, "ANPDataLake")
