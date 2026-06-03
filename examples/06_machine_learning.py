"""
Exemplo 6 — Machine Learning aplicado ao Data Lake ANP
=======================================================
Receitas de ML prontas para uso com scikit-learn, XGBoost e statsmodels.

  A) KMeans — segmentação de postos por perfil de preço
  B) Isolation Forest — detecção de anomalias de preço (proxy anti-cartel)
  C) PCA — fatores latentes de precificação regional
  D) Gradient Boosting — previsão de royalties com walk-forward
  E) XGBoost — forecasting de demanda de diesel com features de safra
  F) SARIMA — decomposição tendência/sazonalidade nas vendas de gasolina
  G) Monte Carlo — simulação de royalties sob incerteza de preço do Brent

Requer: scikit-learn>=1.3, xgboost>=2.0, statsmodels>=0.14, scipy>=1.11
"""

import warnings
import numpy as np
import pandas as pd

from anp_lake import ANPDataLake

lake = ANPDataLake()


# ─── A. KMeans — segmentação de postos por perfil de preço ───────────────────
print("=" * 65)
print("A) Segmentação de postos por perfil de preço (KMeans, k=4)")
print("=" * 65)

try:
    from sklearn.cluster import KMeans
    from sklearn.preprocessing import StandardScaler

    df = lake.precos.get(produto="GASOLINA C", uf="SP", start="2024-01", end="2024-12")

    features = (
        df.groupby("revenda")
        .agg(
            preco_medio  =("preco_venda",   "mean"),
            volatilidade =("preco_venda",   "std"),
            margem_media =("margem_bruta",  "mean"),
            n_semanas    =("preco_venda",   "count"),
        )
        .dropna()
        .query("n_semanas >= 10")  # ao menos 10 observações
    )

    X = StandardScaler().fit_transform(features[["preco_medio", "volatilidade", "margem_media"]])
    km = KMeans(n_clusters=4, random_state=42, n_init=10)
    features["cluster"] = km.fit_predict(X)

    print("Perfil médio por cluster:")
    perfil = features.groupby("cluster")[["preco_medio", "volatilidade", "margem_media", "n_semanas"]].mean().round(3)
    perfil.columns = ["Preço Médio (R$/L)", "Volatilidade", "Margem Média (R$/L)", "N semanas"]
    print(perfil.to_string())

    # Rotular clusters automaticamente
    labels = {
        perfil["Preço Médio (R$/L)"].idxmax(): "Premium (preço alto)",
        perfil["Preço Médio (R$/L)"].idxmin(): "Desconto (preço baixo)",
        perfil["Volatilidade"].idxmax():       "Alta volatilidade",
    }
    print("\nInterpretação dos clusters:")
    for cl, label in labels.items():
        n = (features["cluster"] == cl).sum()
        print(f"  Cluster {cl}: {label} — {n} postos ({n/len(features)*100:.1f}%)")

except ImportError:
    print("Instalar: pip install scikit-learn")
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── B. Isolation Forest — anomalias de preço ────────────────────────────────
print("\n" + "=" * 65)
print("B) Detecção de preços anômalos por UF (Isolation Forest)")
print("=" * 65)

try:
    from sklearn.ensemble import IsolationForest

    df = lake.precos.get(produto="GASOLINA C", start="2024-01", end="2024-06")

    feat = df[["preco_venda", "margem_bruta"]].dropna().copy()
    iso = IsolationForest(contamination=0.02, random_state=42)
    feat["anomalia"] = iso.fit_predict(feat)

    anomalos = df.loc[feat.index[feat["anomalia"] == -1]]
    total = len(df.dropna(subset=["preco_venda", "margem_bruta"]))
    print(f"Total de registros avaliados: {total:,}")
    print(f"Registros anômalos: {len(anomalos):,} ({len(anomalos)/total*100:.1f}%)")

    if not anomalos.empty:
        print("\nTop UFs com maior concentração de anomalias:")
        anomalos_uf = (
            anomalos.groupby("uf")
            .agg(n_anomalos=("preco_venda", "count"),
                 preco_medio_anomalo=("preco_venda", "mean"))
            .sort_values("n_anomalos", ascending=False)
            .head(8)
        )
        print(anomalos_uf.to_string())

    # Preço de corte: mediana +/- 3 × MAD (Median Absolute Deviation)
    mediana = df["preco_venda"].median()
    mad = (df["preco_venda"] - mediana).abs().median()
    lower, upper = mediana - 3*mad, mediana + 3*mad
    print(f"\nFaixa esperada (mediana ± 3×MAD): R${lower:.3f} – R${upper:.3f}")

except ImportError:
    print("Instalar: pip install scikit-learn")
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── C. PCA — fatores latentes de preço regional ─────────────────────────────
print("\n" + "=" * 65)
print("C) Fatores latentes de variação de preço por estado (PCA)")
print("=" * 65)

try:
    from sklearn.decomposition import PCA
    from sklearn.preprocessing import StandardScaler

    df = lake.precos.get(produto="GASOLINA C", start="2020-01", end="2024-12")

    if not df.empty and "data_coleta" in df.columns:
        pivot = (
            df.groupby(["data_coleta", "uf"], observed=True)["preco_venda"]
            .mean().unstack("uf")
            .dropna(thresh=20)     # exige ao menos 20 UFs com dados
            .interpolate(limit=4)  # preenche lacunas curtas
            .dropna()
        )

        X = StandardScaler().fit_transform(pivot)
        pca = PCA(n_components=min(5, pivot.shape[1]))
        pca.fit(X)

        var_exp = pca.explained_variance_ratio_
        var_acum = np.cumsum(var_exp)
        n90 = int(np.argmax(var_acum >= 0.90)) + 1

        print(f"Componentes para explicar 90% da variância: {n90}")
        print("\nVariância explicada por componente:")
        for i, (v, va) in enumerate(zip(var_exp, var_acum)):
            bar = "█" * int(v * 40)
            print(f"  PC{i+1}: {v*100:5.1f}% (acum: {va*100:5.1f}%) {bar}")

        loadings = pd.DataFrame(
            pca.components_[:n90].T,
            index=pivot.columns,
            columns=[f"PC{i+1}" for i in range(n90)],
        )
        print("\nLoadings PC1 (fator nacional de preço) — UFs com maior peso:")
        print(loadings["PC1"].sort_values(ascending=False).head(5).to_string())
        print(loadings["PC1"].sort_values().head(5).to_string())

except ImportError:
    print("Instalar: pip install scikit-learn")
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── D. Gradient Boosting — previsão de royalties ────────────────────────────
print("\n" + "=" * 65)
print("D) Previsão de royalties com Gradient Boosting (walk-forward)")
print("=" * 65)

try:
    from sklearn.ensemble import GradientBoostingRegressor
    from sklearn.model_selection import TimeSeriesSplit
    from sklearn.metrics import mean_absolute_percentage_error

    prod = lake.producao.nacional("petroleo", freq="ME")
    roy  = lake.participacoes.royalties()

    if not prod.empty and not roy.empty:
        roy_mes = (
            roy.assign(periodo=pd.to_datetime(roy["data"]).dt.to_period("M"))
            .groupby("periodo")["valor_rs"].sum().reset_index()
        )
        df_m = (
            roy_mes
            .merge(prod.rename(columns={"volume": "producao_m3"}), on="periodo")
            .sort_values("periodo")
            .dropna()
        )

        # Features com lags e rolling mean
        df_m["lag_1"] = df_m["producao_m3"].shift(1)
        df_m["lag_3"] = df_m["producao_m3"].shift(3)
        df_m["roll_6"] = df_m["producao_m3"].shift(1).rolling(6).mean()
        df_m["mes"]    = df_m["periodo"].apply(lambda p: p.month)
        df_m = df_m.dropna()

        feat_cols = ["producao_m3", "lag_1", "lag_3", "roll_6", "mes"]
        X, y = df_m[feat_cols].values, df_m["valor_rs"].values

        tscv = TimeSeriesSplit(n_splits=5)
        model = GradientBoostingRegressor(n_estimators=200, max_depth=4,
                                          learning_rate=0.05, random_state=42)
        mapes = []
        for train_idx, val_idx in tscv.split(X):
            model.fit(X[train_idx], y[train_idx])
            mapes.append(mean_absolute_percentage_error(y[val_idx], model.predict(X[val_idx])))

        print(f"MAPE médio (5-fold walk-forward): {np.mean(mapes):.1%}")
        print(f"MAPE por fold: {[f'{m:.1%}' for m in mapes]}")

        model.fit(X, y)
        fi = pd.Series(model.feature_importances_, index=feat_cols).sort_values(ascending=False)
        print("\nImportância das features:")
        for feat, imp in fi.items():
            bar = "█" * int(imp * 30)
            print(f"  {feat:<15}: {imp*100:5.1f}% {bar}")

except ImportError:
    print("Instalar: pip install scikit-learn")
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── E. XGBoost — forecast de demanda de diesel ──────────────────────────────
print("\n" + "=" * 65)
print("E) Forecast de demanda de Diesel com XGBoost + features de safra")
print("=" * 65)

try:
    import xgboost as xgb
    from sklearn.model_selection import TimeSeriesSplit
    from sklearn.metrics import mean_absolute_percentage_error

    df = lake.vendas.get(produto="ÓLEO DIESEL", start="2005-01")
    ts = df.groupby("data")["vendas_m3"].sum().reset_index().sort_values("data")

    def add_features(df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["mes"]       = df["data"].dt.month
        df["ano"]       = df["data"].dt.year
        df["trimestre"] = df["data"].dt.quarter
        df["is_safra"]  = df["mes"].isin([3, 4, 5, 8, 9, 10]).astype(int)
        df["is_covid"]  = ((df["ano"] == 2020) & (df["mes"].between(4, 8))).astype(int)
        for lag in [1, 2, 3, 12]:
            df[f"lag_{lag}m"] = df["vendas_m3"].shift(lag)
        df["roll_3m"]  = df["vendas_m3"].shift(1).rolling(3).mean()
        df["roll_12m"] = df["vendas_m3"].shift(1).rolling(12).mean()
        df["yoy"]      = df["vendas_m3"].shift(12)  # mesmo mês ano anterior
        return df.dropna()

    ts_feat = add_features(ts)
    feat_cols = [c for c in ts_feat.columns if c not in ("data", "vendas_m3")]

    tscv  = TimeSeriesSplit(n_splits=5)
    model = xgb.XGBRegressor(n_estimators=300, max_depth=5, learning_rate=0.05,
                              subsample=0.8, colsample_bytree=0.8, random_state=42,
                              verbosity=0)

    X = ts_feat[feat_cols].values
    y = ts_feat["vendas_m3"].values

    mapes = []
    for train_idx, val_idx in tscv.split(X):
        model.fit(X[train_idx], y[train_idx])
        mapes.append(mean_absolute_percentage_error(y[val_idx], model.predict(X[val_idx])))

    print(f"MAPE médio walk-forward: {np.mean(mapes):.1%}")
    model.fit(X, y)

    fi = pd.Series(model.feature_importances_, index=feat_cols).sort_values(ascending=False)
    print("\nTop features de demanda de diesel:")
    for feat, imp in fi.head(8).items():
        bar = "█" * int(imp * 50)
        print(f"  {feat:<12}: {imp*100:5.1f}% {bar}")

    print("\nInterpretação: lag_1m (inércia) >> roll_12m (tendência) > is_safra (sazonalidade agrícola)")

except ImportError:
    print("Instalar: pip install xgboost")
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── F. SARIMA — decomposição de série temporal de gasolina ──────────────────
print("\n" + "=" * 65)
print("F) Decomposição de série temporal — vendas Gasolina C (SARIMA)")
print("=" * 65)

try:
    from statsmodels.tsa.seasonal import seasonal_decompose
    from statsmodels.tsa.statespace.sarimax import SARIMAX

    df = lake.vendas.get(produto="GASOLINA C", start="2010-01")
    ts = (
        df.groupby("data")["vendas_m3"].sum()
        .asfreq("MS").interpolate(limit=2)
    )

    if len(ts) >= 24:
        decomp = seasonal_decompose(ts, model="multiplicative", period=12)

        trend = decomp.trend.dropna()
        sazon = decomp.seasonal

        print(f"Série: {ts.index[0].date()} → {ts.index[-1].date()} ({len(ts)} meses)")
        print(f"Tendência: {trend.iloc[0]:,.0f} → {trend.iloc[-1]:,.0f} m³ ({(trend.iloc[-1]/trend.iloc[0]-1)*100:+.1f}%)")

        meses_nome = ["Jan","Fev","Mar","Abr","Mai","Jun","Jul","Ago","Set","Out","Nov","Dez"]
        sazon_mes = sazon.groupby(sazon.index.month).mean()
        print("\nÍndice sazonal por mês (1.00 = média):")
        for m, idx in sazon_mes.items():
            bar = "█" * int(idx * 20)
            sinal = "↑" if idx > 1.02 else ("↓" if idx < 0.98 else "—")
            print(f"  {meses_nome[m-1]}: {idx:.3f} {sinal} {bar}")

        # Previsão SARIMA 12 meses
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            try:
                sarima = SARIMAX(ts, order=(1, 1, 1), seasonal_order=(1, 1, 1, 12))
                res = sarima.fit(disp=False)
                fc = res.get_forecast(steps=12)
                ci = fc.conf_int()
                print(f"\nPrevisão SARIMA — próximos 12 meses:")
                print(f"  Média: {fc.predicted_mean.mean():,.0f} m³")
                print(f"  Intervalo 95%: {ci.iloc[:, 0].mean():,.0f} – {ci.iloc[:, 1].mean():,.0f} m³")
            except Exception:
                print("\nModelo SARIMA: dados insuficientes para convergência")

except ImportError:
    print("Instalar: pip install statsmodels")
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── G. Monte Carlo — royalties sob incerteza de preço de petróleo ───────────
print("\n" + "=" * 65)
print("G) Simulação Monte Carlo — royalties sob choque de preço do Brent")
print("=" * 65)

try:
    roy_hist = lake.participacoes.royalties(start="2020-01")
    prod_hist = lake.producao.nacional("petroleo", freq="YE", start="2020-01")

    if not roy_hist.empty and not prod_hist.empty:
        roy_anual_total = roy_hist.groupby(roy_hist["data"].dt.year)["valor_rs"].sum()
        prod_anual_m3   = prod_hist.groupby(prod_hist["periodo"].astype(str).str[:4])["volume"].sum()

        # Yield médio R$/bbl
        anos_comuns = sorted(set(roy_anual_total.index.astype(str)) & set(prod_anual_m3.index.astype(str)))
        if anos_comuns:
            roy_vals  = roy_anual_total[[int(a) for a in anos_comuns if str(int(a)) in roy_anual_total.index.astype(str)]].values
            prod_vals = prod_anual_m3[anos_comuns].values
            yield_bbl = np.mean(roy_vals / (prod_vals * 6.2898)) if prod_vals.sum() > 0 else 50

            # Monte Carlo: 10.000 simulações de produção e preço
            n_sim    = 10_000
            rng      = np.random.default_rng(42)
            prod_base = prod_anual_m3.iloc[-1] * 6.2898  # último ano em bbl

            # Choque de produção: ±5% a.a. (declínio estocástico)
            delta_prod = rng.normal(loc=-0.03, scale=0.05, size=n_sim)  # -3% ± 5%
            prod_sim   = prod_base * (1 + delta_prod)

            # Choque de preço do Brent → royalty yield proporcional
            # Yield histórico ≈ kBrent (assume correlação ~0.8)
            delta_brent = rng.normal(loc=0.0, scale=0.20, size=n_sim)   # ±20% de volatilidade
            yield_sim   = yield_bbl * (1 + 0.8 * delta_brent)

            royalties_sim = prod_sim * yield_sim  # R$

            p5, p25, p50, p75, p95 = np.percentile(royalties_sim, [5, 25, 50, 75, 95])
            print(f"Base: {prod_base/1e6:.1f} Mbbl/ano × R${yield_bbl:.2f}/bbl = R${prod_base*yield_bbl/1e9:.1f} bi/ano")
            print(f"\nDistribuição de royalties anuais (10.000 simulações):")
            print(f"  P5  (cenário pessimista):  R$ {p5/1e9:.1f} bi")
            print(f"  P25 (cenário conservador): R$ {p25/1e9:.1f} bi")
            print(f"  P50 (cenário base):        R$ {p50/1e9:.1f} bi")
            print(f"  P75 (cenário otimista):    R$ {p75/1e9:.1f} bi")
            print(f"  P95 (cenário bull):        R$ {p95/1e9:.1f} bi")
            print(f"\nRisco de queda > 30%: {(royalties_sim < prod_base*yield_bbl*0.7).mean()*100:.1f}% das simulações")

except Exception as e:
    print(f"Dados insuficientes: {e}")

print("\n✓ Exemplo 6 concluído — ML aplicado ao Data Lake ANP")
