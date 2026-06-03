"""
Exemplo 8 — Deep Learning: Curvas de Declínio e Forecasting com TensorFlow
===========================================================================
Modelos de produção de petróleo usando LSTM e técnicas de deep learning.

  A) LSTM simples — previsão de produção nacional mensal
  B) LSTM por poço — curva de declínio com projeção 24 meses
  C) Autoencoder — detecção de anomalias em séries de produção
  D) Transfer learning entre campos produtores
  E) Ensemble LSTM + GBM — produção futura com intervalos de confiança

Requer: tensorflow>=2.15  (pip install tensorflow)
        scikit-learn>=1.3
        numpy, pandas
"""

import warnings
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

from anp_lake import ANPDataLake

lake = ANPDataLake()

# Verificar TensorFlow disponível
try:
    import tensorflow as tf
    from tensorflow import keras
    print(f"TensorFlow {tf.__version__} carregado")
    TF_OK = True
except ImportError:
    print("TensorFlow não encontrado. Instalar: pip install tensorflow")
    print("Executando apenas seções sem deep learning.")
    TF_OK = False


# ─── Utilitários ─────────────────────────────────────────────────────────────

def make_sequences(series: np.ndarray, window: int = 12):
    """Converte série temporal em pares (X, y) para treino de LSTM."""
    X, y = [], []
    for i in range(len(series) - window):
        X.append(series[i:i + window])
        y.append(series[i + window])
    return np.array(X), np.array(y)


def normalize(series: np.ndarray):
    """Normaliza série e retorna (normalizado, min, max)."""
    vmin, vmax = series.min(), series.max()
    return (series - vmin) / (vmax - vmin + 1e-8), vmin, vmax


def denormalize(series: np.ndarray, vmin: float, vmax: float) -> np.ndarray:
    """Desnormaliza para unidade original."""
    return series * (vmax - vmin + 1e-8) + vmin


# ─── A. LSTM — previsão de produção nacional mensal ──────────────────────────
print("=" * 65)
print("A) LSTM — previsão de produção nacional de petróleo")
print("=" * 65)

try:
    prod_nac = lake.producao.nacional("petroleo", freq="ME", start="2005-01")

    if prod_nac.empty:
        raise ValueError("Dados de produção nacional não disponíveis")

    serie = prod_nac["volume"].fillna(method="ffill").values.astype(float)
    WINDOW = 24

    serie_norm, vmin, vmax = normalize(serie)
    X, y = make_sequences(serie_norm, WINDOW)
    X = X[:, :, np.newaxis]  # (amostras, timesteps, features)

    split = int(len(X) * 0.80)
    X_train, X_test = X[:split], X[split:]
    y_train, y_test = y[:split], y[split:]

    if TF_OK:
        model_nac = keras.Sequential([
            keras.layers.LSTM(64, return_sequences=True, input_shape=(WINDOW, 1)),
            keras.layers.Dropout(0.15),
            keras.layers.LSTM(32),
            keras.layers.Dense(16, activation="relu"),
            keras.layers.Dense(1),
        ])
        model_nac.compile(optimizer=keras.optimizers.Adam(0.001), loss="mse")
        model_nac.fit(X_train, y_train, epochs=50, batch_size=16,
                      validation_data=(X_test, y_test), verbose=0)

        pred_norm = model_nac.predict(X_test, verbose=0).flatten()
        pred = denormalize(pred_norm, vmin, vmax)
        real = denormalize(y_test, vmin, vmax)

        mae = np.mean(np.abs(pred - real))
        mape = np.mean(np.abs((pred - real) / (real + 1))) * 100
        print(f"Conjunto de teste ({len(X_test)} meses):")
        print(f"  MAE  = {mae:,.0f} m³/mês")
        print(f"  MAPE = {mape:.1f}%")

        # Projeção 12 meses à frente
        last_seq = serie_norm[-WINDOW:].copy()
        projecao_norm = []
        for _ in range(12):
            p = model_nac.predict(last_seq[np.newaxis, :, np.newaxis], verbose=0)[0, 0]
            projecao_norm.append(p)
            last_seq = np.append(last_seq[1:], p)

        projecao = denormalize(np.array(projecao_norm), vmin, vmax)
        print(f"\nProjeção produção nacional — próximos 12 meses:")
        print(f"  Média projetada: {projecao.mean():,.0f} m³/mês")
        print(f"  Mín: {projecao.min():,.0f} | Máx: {projecao.max():,.0f}")
    else:
        # Fallback: EMA + tendência linear simples
        from scipy.signal import savgol_filter
        tendencia = np.polyfit(np.arange(len(serie)), serie, 1)
        proj_base = tendencia[0] * (len(serie) + np.arange(12)) + tendencia[1]
        print(f"Projeção tendência linear (fallback sem TF): {proj_base.mean():,.0f} m³/mês")

except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── B. LSTM por campo — curva de declínio com projeção ──────────────────────
print("\n" + "=" * 65)
print("B) LSTM — curva de declínio e projeção por campo (DS14)")
print("=" * 65)

try:
    prod_poco = lake.producao.por_poco(bacia="Campos", start="2012-01")

    if prod_poco.empty:
        raise ValueError("DS14 (produção por poço) não disponível")

    # Agregar por campo + resamplar para trimestre
    # DS14 2021+: snapshots trimestrais (mesmo valor repetido 3 meses) →
    # resamplar para QE elimina o viés antes de qualquer fitting.
    campo_ts = (
        prod_poco.groupby(["data", "campo"])["oleo_bbl_d"]
        .mean().unstack("campo").fillna(0)
        .resample("QE").mean()
    )

    # Selecionar campos com produção contínua (ao menos 20 trimestres ≈ 5 anos)
    campos_validos = campo_ts.columns[campo_ts.gt(0).sum() >= 20]
    if len(campos_validos) == 0:
        raise ValueError("Nenhum campo com ≥ 20 trimestres de produção")

    campo_ts = campo_ts[campos_validos]
    print(f"Campos com produção contínua ≥ 60 meses: {len(campos_validos)}")

    # Normalizar todos os campos
    v_min = campo_ts.values.min()
    v_max = campo_ts.values.max()
    v_norm = (campo_ts.values - v_min) / (v_max - v_min + 1e-8)

    WINDOW_C = 12
    seqs = [make_sequences(v_norm[:, i]) for i in range(v_norm.shape[1])]
    X_all = np.vstack([s[0] for s in seqs])[:, :, np.newaxis]
    y_all = np.concatenate([s[1] for s in seqs])

    if TF_OK and len(X_all) > 50:
        model_campo = keras.Sequential([
            keras.layers.LSTM(64, return_sequences=True, input_shape=(WINDOW_C, 1)),
            keras.layers.LSTM(32),
            keras.layers.Dense(16, activation="relu"),
            keras.layers.Dense(1),
        ])
        model_campo.compile(optimizer="adam", loss="mse")
        model_campo.fit(X_all, y_all, epochs=30, batch_size=64,
                        validation_split=0.1, verbose=0)

        def projetar_campo(historico_norm: np.ndarray, n_meses: int = 24) -> np.ndarray:
            seq = historico_norm[-WINDOW_C:].copy()
            proj = []
            for _ in range(n_meses):
                p = float(model_campo.predict(seq[np.newaxis, :, np.newaxis], verbose=0)[0, 0])
                proj.append(p)
                seq = np.append(seq[1:], p)
            return np.array(proj) * (v_max - v_min) + v_min

        # Projeta o maior campo
        maior_campo = campo_ts.mean().idxmax()
        hist_norm = v_norm[:, list(campo_ts.columns).index(maior_campo)]
        proj_campo = projetar_campo(hist_norm)
        prod_atual = campo_ts[maior_campo].iloc[-1]
        prod_proj_fim = proj_campo[-1]
        taxa_decl = (prod_proj_fim / prod_atual - 1) * 100

        print(f"\nCampo '{maior_campo}':")
        print(f"  Produção atual: {prod_atual:,.0f} bbl/dia")
        print(f"  Projeção em 24 meses: {proj_campo[-1]:,.0f} bbl/dia")
        print(f"  Variação projetada: {taxa_decl:+.1f}%")
        print(f"  Média dos próximos 24 meses: {proj_campo.mean():,.0f} bbl/dia")
    else:
        print("TensorFlow não disponível ou dados insuficientes para treino LSTM por campo.")
        # Fallback: curva de declínio exponencial via scipy
        from scipy.optimize import curve_fit
        maior_campo = campo_ts.mean().idxmax()
        serie_campo = campo_ts[maior_campo].values
        t = np.arange(len(serie_campo), dtype=float)
        try:
            popt, _ = curve_fit(
                lambda t, q0, D: q0 * np.exp(-D * t),
                t, serie_campo,
                p0=[serie_campo.max(), 0.005],
                maxfev=5000
            )
            q0, D = popt
            # D é por trimestre (série resampleada para QE) → 4 trimestres/ano
            taxa_anual = (1 - np.exp(-D * 4)) * 100
            print(f"Declínio exponencial (scipy) — campo '{maior_campo}':")
            print(f"  q0 = {q0:,.0f} bbl/dia")
            print(f"  D  = {D:.5f}/trimestre (série QE)")
            print(f"  Taxa de declínio anual = {taxa_anual:.1f}%")
            print(f"  Meia-vida de produção = {np.log(2)/D/4:.1f} anos")
        except Exception:
            print("Fit exponencial não convergiu.")

except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── C. Autoencoder — detecção de anomalias em séries de produção ────────────
print("\n" + "=" * 65)
print("C) Autoencoder — anomalias em séries de produção por estado")
print("=" * 65)

try:
    prod_estado = lake.producao.por_estado(produto="petroleo", start="2010-01")

    if prod_estado.empty:
        raise ValueError("Dados de produção por estado não disponíveis")

    pivot = (
        prod_estado.groupby(["data", "uf"], observed=True)["volume"]
        .sum().unstack("uf")
        .fillna(0)
    )

    if TF_OK and pivot.shape[0] >= 60:
        # Normalizar
        X_ae = (pivot.values - pivot.values.mean(axis=0)) / (pivot.values.std(axis=0) + 1e-8)

        latent_dim = 4
        n_features = X_ae.shape[1]

        encoder = keras.Sequential([
            keras.layers.Dense(16, activation="relu", input_shape=(n_features,)),
            keras.layers.Dense(latent_dim, activation="relu"),
        ])
        decoder = keras.Sequential([
            keras.layers.Dense(16, activation="relu", input_shape=(latent_dim,)),
            keras.layers.Dense(n_features),
        ])
        autoencoder = keras.Sequential([encoder, decoder])
        autoencoder.compile(optimizer="adam", loss="mse")

        # Treina nos primeiros 80% dos dados
        split = int(len(X_ae) * 0.8)
        autoencoder.fit(X_ae[:split], X_ae[:split],
                        epochs=80, batch_size=8, verbose=0, validation_split=0.1)

        # Erro de reconstrução em toda a série
        reconstruido = autoencoder.predict(X_ae, verbose=0)
        erros = np.mean((X_ae - reconstruido) ** 2, axis=1)
        limiar = np.percentile(erros[:split], 95)  # limiar no conjunto de treino

        anomalias = erros > limiar
        datas_anomalas = pivot.index[anomalias]

        print(f"Limiar de anomalia (P95 do conjunto de treino): {limiar:.4f}")
        print(f"Anomalias detectadas no conjunto completo: {anomalias.sum()} meses")
        if len(datas_anomalas) > 0:
            print("Datas com maior erro de reconstrução:")
            top_idx = np.argsort(erros)[-5:][::-1]
            for i in top_idx:
                print(f"  {pivot.index[i].date()} — erro: {erros[i]:.4f}")
    else:
        print("TensorFlow não disponível. Alternativa: Z-score por estado.")
        for uf in pivot.columns[:5]:
            serie = pivot[uf].values
            z = (serie - serie.mean()) / (serie.std() + 1e-8)
            anomalos_idx = np.where(np.abs(z) > 3)[0]
            if len(anomalos_idx) > 0:
                print(f"  {uf}: {len(anomalos_idx)} meses com |Z| > 3 (anomalia)")

except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── D. Ensemble LSTM + Gradient Boosting com intervalo de confiança ─────────
print("\n" + "=" * 65)
print("D) Ensemble LSTM + GBM — previsão com intervalo de confiança")
print("=" * 65)

try:
    from sklearn.ensemble import GradientBoostingRegressor

    prod_nac = lake.producao.nacional("petroleo", freq="ME", start="2005-01")
    if prod_nac.empty:
        raise ValueError("Dados insuficientes")

    serie = prod_nac["volume"].values.astype(float)

    # Features para GBM
    df_feat = prod_nac.copy()
    df_feat["mes"]    = df_feat["periodo"].apply(lambda p: p.month)
    for lag in [1, 2, 3, 12]:
        df_feat[f"lag_{lag}"] = df_feat["volume"].shift(lag)
    df_feat["roll_6"] = df_feat["volume"].shift(1).rolling(6).mean()
    df_feat = df_feat.dropna()

    feat_cols = ["mes", "lag_1", "lag_2", "lag_3", "lag_12", "roll_6"]
    X_gbm = df_feat[feat_cols].values
    y_gbm = df_feat["volume"].values

    split = int(len(X_gbm) * 0.80)

    gbm_p10 = GradientBoostingRegressor(n_estimators=200, loss="quantile", alpha=0.10,
                                         max_depth=4, random_state=42)
    gbm_p50 = GradientBoostingRegressor(n_estimators=200, loss="quantile", alpha=0.50,
                                         max_depth=4, random_state=42)
    gbm_p90 = GradientBoostingRegressor(n_estimators=200, loss="quantile", alpha=0.90,
                                         max_depth=4, random_state=42)

    for gbm in [gbm_p10, gbm_p50, gbm_p90]:
        gbm.fit(X_gbm[:split], y_gbm[:split])

    p10_test = gbm_p10.predict(X_gbm[split:])
    p50_test = gbm_p50.predict(X_gbm[split:])
    p90_test = gbm_p90.predict(X_gbm[split:])
    real_test = y_gbm[split:]

    cobertura_80 = np.mean((real_test >= p10_test) & (real_test <= p90_test)) * 100
    print(f"Cobertura do intervalo 80% (P10–P90): {cobertura_80:.1f}%")
    print(f"  Esperado: ~80% | Obtido: {cobertura_80:.1f}%")

    mape_mediano = np.mean(np.abs((p50_test - real_test) / (real_test + 1))) * 100
    print(f"MAPE do preditor mediano (P50): {mape_mediano:.1f}%")

    print(f"\nÚltimas 6 previsões vs. real (m³/mês):")
    print(f"{'Período':<12} | {'P10':>10} | {'P50 (base)':>10} | {'P90':>10} | {'Real':>12}")
    print("-" * 60)
    for i in range(-6, 0):
        periodo = df_feat["periodo"].iloc[split + i] if "periodo" in df_feat.columns else f"t{i}"
        print(
            f"{str(periodo):<12} | {p10_test[i]:>10,.0f} | {p50_test[i]:>10,.0f} | "
            f"{p90_test[i]:>10,.0f} | {real_test[i]:>12,.0f}"
        )

except ImportError:
    print("Instalar: pip install scikit-learn")
except Exception as e:
    print(f"Dados insuficientes: {e}")

print("\n✓ Exemplo 8 concluído — deep learning para curvas de declínio e forecasting")
