"""
Exemplo 13 — Painel multi-dataset, correlação e ML para agentes
================================================================
Demonstra a **camada de análise** do SDK, projetada para que um agente
consumidor correlacione dezenas de variáveis e treine modelos sem reescrever
a cola de alinhamento de período / merge / feature engineering.

Fluxo de ponta a ponta:
  1) Descobrir as séries disponíveis via catálogo (leitura única).
  2) Montar um painel mensal alinhado de várias séries (build_panel).
  3) Matriz de correlação (correlation_matrix).
  4) Correlação lead/lag contra um alvo (lead_lag_corr).
  5) Features de série temporal (ts_features) → modelo GradientBoosting
     com validação walk-forward (TimeSeriesSplit).

Sem dados baixados, o script cai num modo sintético para ilustrar a API.
"""

import numpy as np
import pandas as pd

from anp_lake import ANPDataLake, analysis

lake = ANPDataLake()

# ─── 1. Catálogo — o menu que o agente lê uma única vez ──────────────────────
print("=" * 64)
print("1) Catálogo de séries disponíveis")
print("=" * 64)
cat = lake.catalog()
print(f"{len(cat)} séries no catálogo. Exemplos:")
for item in cat[:6]:
    print(f"  - {item['key']:32s} {item['unit']:8s} {item['description']}")

# ─── 2. Painel alinhado ───────────────────────────────────────────────────────
print("\n" + "=" * 64)
print("2) Painel mensal alinhado (build_panel)")
print("=" * 64)

keys = [
    "precos.gasolina_c", "precos.diesel_s10",
    "producao.petroleo", "producao.gas_natural",
    "vendas.diesel", "vendas.gasolina_c",
    "participacoes.royalties", "biocombustiveis.biodiesel",
]

panel = lake.build_panel(keys, freq="M", start="2015-01")

if panel.empty:
    print("Nenhuma série disponível localmente — gerando painel sintético "
          "para ilustrar a API.")
    idx = pd.period_range("2015-01", periods=96, freq="M")
    rng = np.random.default_rng(42)
    trend = np.linspace(0, 1, len(idx))
    base = rng.normal(size=len(idx)).cumsum()
    panel = pd.DataFrame({
        "preco_gasolina_c": 4 + trend + rng.normal(0, 0.1, len(idx)),
        "preco_diesel_s10": 3.5 + trend + rng.normal(0, 0.1, len(idx)),
        "producao_petroleo": 1e6 * (1 + 0.3 * trend) + base * 1e4,
        "vendas_diesel": 4e6 + 3e5 * np.sin(np.arange(len(idx)) / 12 * 2 * np.pi)
                         + base * 1e4,
        "royalties_rs": 2e9 * (1 + 0.5 * trend) + rng.normal(0, 5e7, len(idx)),
    }, index=idx)
    panel.index.name = "periodo"

print(f"Painel: {panel.shape[0]} períodos × {panel.shape[1]} séries")
print("Colunas:", list(panel.columns))
print("\nNaN por coluna (cobertura desigual entre datasets):")
print(panel.isna().sum())
print("\nÚltimos períodos:")
print(panel.tail(3).round(2))

# ─── 3. Matriz de correlação ───────────────────────────────────────────────────
print("\n" + "=" * 64)
print("3) Matriz de correlação (min_overlap=12)")
print("=" * 64)
corr = analysis.correlation_matrix(panel, min_overlap=12)
print(corr.round(2))

# par de maior correlação absoluta (fora da diagonal)
if not corr.empty:
    abscorr = corr.where(~np.eye(len(corr), dtype=bool)).abs()
    i, j = np.unravel_index(np.nanargmax(abscorr.values), abscorr.shape)
    print(f"\nPar mais correlacionado: {corr.index[i]} × {corr.columns[j]} "
          f"= {corr.iloc[i, j]:.3f}")

# ─── 4. Correlação lead/lag contra um alvo ─────────────────────────────────────
print("\n" + "=" * 64)
print("4) Lead/lag vs alvo (lag>0 = variável antecede o alvo)")
print("=" * 64)
target = "vendas_diesel" if "vendas_diesel" in panel.columns else panel.columns[0]
ll = analysis.lead_lag_corr(panel, target=target, max_lag=12, min_overlap=12)
if not ll.empty:
    # melhor defasagem (|corr| máx) por variável
    best = (
        ll.dropna(subset=["corr"])
        .loc[lambda d: d.groupby("variable")["corr"]
             .transform(lambda s: s.abs() == s.abs().max())]
        .sort_values("corr", key=lambda s: s.abs(), ascending=False)
    )
    print(f"Alvo = {target}. Melhor defasagem por variável:")
    print(best[["variable", "lag", "corr", "n_overlap"]].to_string(index=False))

# ─── 5. Features + modelo walk-forward ─────────────────────────────────────────
print("\n" + "=" * 64)
print("5) ts_features → GradientBoosting (walk-forward)")
print("=" * 64)
serie = panel[target].dropna()
feats = analysis.ts_features(serie, lags=(1, 2, 3, 12), rolls=(3, 12),
                             seasonal=True, trend=True)
print(f"Matriz de features: {feats.shape[0]} linhas × {feats.shape[1]} colunas")
print("Features:", [c for c in feats.columns if c != serie.name])

try:
    from sklearn.ensemble import GradientBoostingRegressor
    from sklearn.metrics import mean_absolute_percentage_error
    from sklearn.model_selection import TimeSeriesSplit

    X = feats.drop(columns=[serie.name])
    y = feats[serie.name]
    if len(X) >= 24:
        model = GradientBoostingRegressor(n_estimators=200, max_depth=3,
                                          random_state=42)
        mapes = []
        for tr, va in TimeSeriesSplit(n_splits=4).split(X):
            model.fit(X.iloc[tr], y.iloc[tr])
            mapes.append(mean_absolute_percentage_error(
                y.iloc[va], model.predict(X.iloc[va])))
        print(f"MAPE médio walk-forward: {np.mean(mapes):.1%}")
        model.fit(X, y)
        fi = pd.Series(model.feature_importances_, index=X.columns)
        print("\nTop drivers:")
        print(fi.sort_values(ascending=False).head(6).round(3))
    else:
        print("Histórico insuficiente para validação walk-forward.")
except ImportError:
    print("scikit-learn não instalado — pule a etapa de ML "
          "(pip install -e \".[ml]\").")

print("\n" + "=" * 64)
print("Pronto. Toda a cola (alinhamento, correlação, features) ficou no SDK.")
print("=" * 64)
