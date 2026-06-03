"""
Exemplo 11 — Forecasting de Demanda: Walk-Forward Rigoroso
===========================================================
Comparação sistemática de XGBoost, SARIMA e Naive (YoY) para previsão
de demanda de combustíveis, com backtesting walk-forward correto e
análise de acurácia direcional — métricas de escolha para laudos de IB.

  A) Dados + feature engineering — DS17 (vendas) + DS01 (preço)
  B) Walk-forward CV (8 folds, min_train=36m) — tabela por modelo
  C) Acurácia direcional — % de meses com direção correta
  D) Degradação por horizonte — h=1, 3, 6, 12 meses
  E) Feature importance + diagnóstico de resíduos (Ljung-Box)
  F) Forecast 12 meses com IC 95% (bootstrap de resíduos)
  G) Sumário executivo — tabela pronta para apresentação

Requer: scikit-learn>=1.3, xgboost>=2.0, statsmodels>=0.14
"""

import warnings
import numpy as np
import pandas as pd
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import mean_absolute_error, mean_absolute_percentage_error, mean_squared_error

from anp_lake import ANPDataLake

lake = ANPDataLake()

PRODUTO     = "ÓLEO DIESEL"
N_SPLITS    = 8
MIN_TRAIN   = 36      # meses de treino mínimo
N_BOOT      = 300     # bootstrap para IC do forecast
SEED        = 42
rng = np.random.default_rng(SEED)


# ─── A. Dados e Feature Engineering ──────────────────────────────────────────
print("=" * 65)
print(f"A) Dados e Feature Engineering — {PRODUTO}")
print("=" * 65)

# Tenta carregar dados reais; cria sintéticos se indisponível
ts = pd.Series(dtype=float)
try:
    df_v = lake.vendas.get(produto=PRODUTO, start="2005-01")
    if not df_v.empty and "vendas_m3" in df_v.columns:
        ts = (
            df_v.groupby("data")["vendas_m3"].sum()
            .asfreq("MS").interpolate(limit=2)
            .dropna()
        )
        print(f"DS17 carregado: {ts.index[0].date()} → {ts.index[-1].date()} ({len(ts)} meses)")
except Exception:
    pass

if ts.empty:
    print("DS17 indisponível — série sintética (sazonalidade + tendência + ruído)")
    n = 216  # 18 anos
    t = np.arange(n, dtype=float)
    sazon = 1 + 0.12 * np.sin(2 * np.pi * t / 12 - np.pi / 2)
    safra = 1 + 0.08 * (np.isin(t % 12, [2, 3, 4, 7, 8, 9])).astype(float)
    trend = 3_000_000 * (1 + 0.015 / 12) ** t
    noise = rng.normal(0, 80_000, n)
    ts = pd.Series((trend * sazon * safra + noise).clip(1), index=pd.date_range("2005-01", periods=n, freq="MS"))
    print(f"Série sintética: {n} meses")

# Feature engineering
def build_features(s: pd.Series) -> pd.DataFrame:
    d = s.rename("volume").to_frame()
    d["mes"]       = d.index.month
    d["ano"]       = d.index.year
    d["trim"]      = d.index.quarter
    d["is_safra"]  = d["mes"].isin([3, 4, 5, 8, 9, 10]).astype(int)
    d["is_covid"]  = ((d["ano"] == 2020) & d["mes"].between(4, 8)).astype(int)
    for lag in [1, 2, 3, 6, 12]:
        d[f"lag_{lag}m"] = d["volume"].shift(lag)
    d["roll_3m"]  = d["volume"].shift(1).rolling(3).mean()
    d["roll_12m"] = d["volume"].shift(1).rolling(12).mean()
    d["yoy"]      = d["volume"].shift(12)
    d["trend"]    = np.arange(len(d), dtype=float)
    return d.dropna()

feat_df = build_features(ts)
feat_cols = [c for c in feat_df.columns if c != "volume"]
X = feat_df[feat_cols].values
y = feat_df["volume"].values
idx = feat_df.index

print(f"Features ({len(feat_cols)}): {', '.join(feat_cols)}")
print(f"Amostra com features: {feat_df.index[0].date()} → {feat_df.index[-1].date()} ({len(feat_df)} meses)")


# ─── B. Walk-Forward CV ───────────────────────────────────────────────────────
print("\n" + "=" * 65)
print(f"B) Walk-Forward CV ({N_SPLITS} folds, min_train={MIN_TRAIN}m)")
print("=" * 65)

try:
    import xgboost as xgb
    from statsmodels.tsa.statespace.sarimax import SARIMAX
except ImportError as e:
    print(f"Instalar dependência: {e}"); exit(1)

tscv = TimeSeriesSplit(n_splits=N_SPLITS, test_size=12)

fold_results: list[dict] = []
all_resid_xgb: list[float] = []
feat_imp_acc: np.ndarray = np.zeros(len(feat_cols))

for fold, (tr_idx, te_idx) in enumerate(tscv.split(X)):
    if len(tr_idx) < MIN_TRAIN:
        continue

    X_tr, y_tr = X[tr_idx], y[tr_idx]
    X_te, y_te = X[te_idx], y[te_idx]

    # XGBoost
    model_xgb = xgb.XGBRegressor(
        n_estimators=300, max_depth=4, learning_rate=0.05,
        subsample=0.8, colsample_bytree=0.8,
        random_state=SEED, verbosity=0,
    )
    model_xgb.fit(X_tr, y_tr)
    y_hat_xgb = model_xgb.predict(X_te)
    feat_imp_acc += model_xgb.feature_importances_

    mae_xgb  = mean_absolute_error(y_te, y_hat_xgb)
    mape_xgb = mean_absolute_percentage_error(y_te, y_hat_xgb)
    rmse_xgb = float(np.sqrt(mean_squared_error(y_te, y_hat_xgb)))
    dir_xgb  = float(np.mean(np.sign(np.diff(y_te)) == np.sign(np.diff(y_hat_xgb)))) if len(y_te) > 1 else np.nan
    all_resid_xgb.extend((y_te - y_hat_xgb).tolist())

    # SARIMA (1,1,1)(1,1,1,12) — baseline econométrico
    ts_tr = ts.iloc[tr_idx[0]: tr_idx[-1] + 1]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            sarima = SARIMAX(ts_tr, order=(1, 1, 1), seasonal_order=(1, 1, 1, 12))
            res = sarima.fit(disp=False)
            y_hat_sar = res.forecast(steps=len(te_idx)).values
        except Exception:
            y_hat_sar = np.full(len(te_idx), y_tr[-1])
    mae_sar  = mean_absolute_error(y_te, y_hat_sar)
    mape_sar = mean_absolute_percentage_error(y_te, y_hat_sar)
    dir_sar  = float(np.mean(np.sign(np.diff(y_te)) == np.sign(np.diff(y_hat_sar)))) if len(y_te) > 1 else np.nan

    # Naive YoY (mesmo mês do ano anterior)
    yoy_idx = [max(0, i - 12) for i in te_idx]
    y_hat_naive = y[yoy_idx]
    mae_naive  = mean_absolute_error(y_te, y_hat_naive)
    mape_naive = mean_absolute_percentage_error(y_te, y_hat_naive)
    dir_naive  = float(np.mean(np.sign(np.diff(y_te)) == np.sign(np.diff(y_hat_naive)))) if len(y_te) > 1 else np.nan

    fold_results.append({
        "fold": fold + 1, "treino_m": len(tr_idx), "teste_m": len(te_idx),
        "xgb_mae": mae_xgb, "xgb_mape": mape_xgb*100, "xgb_rmse": rmse_xgb, "xgb_dir": dir_xgb*100,
        "sar_mae": mae_sar, "sar_mape": mape_sar*100, "sar_dir": dir_sar*100,
        "naive_mape": mape_naive*100, "naive_dir": dir_naive*100,
    })

df_res = pd.DataFrame(fold_results)
if not df_res.empty:
    print(f"\n{'Fold':>4} | {'Treino':>6} | XGB MAPE% | XGB Dir% | SAR MAPE% | SAR Dir% | Naive MAPE%")
    print("-" * 70)
    for _, r in df_res.iterrows():
        print(f"{int(r['fold']):>4} | {int(r['treino_m']):>6} | {r['xgb_mape']:>9.2f} | {r['xgb_dir']:>8.1f} | {r['sar_mape']:>9.2f} | {r['sar_dir']:>8.1f} | {r['naive_mape']:>11.2f}")
    print("-" * 70)
    print(f"{'MÉDIA':>4} | {'':>6} | {df_res['xgb_mape'].mean():>9.2f} | {df_res['xgb_dir'].mean():>8.1f} | {df_res['sar_mape'].mean():>9.2f} | {df_res['sar_dir'].mean():>8.1f} | {df_res['naive_mape'].mean():>11.2f}")
    print(f"{'DP':>4} | {'':>6} | {df_res['xgb_mape'].std():>9.2f} | {df_res['xgb_dir'].std():>8.1f} | {df_res['sar_mape'].std():>9.2f} | {df_res['sar_dir'].std():>8.1f} | {df_res['naive_mape'].std():>11.2f}")


# ─── C. Acurácia Direcional ───────────────────────────────────────────────────
print("\n" + "=" * 65)
print("C) Resumo de Acurácia Direcional (% meses com direção correta)")
print("=" * 65)
print("  Relevância IB: direção do volume determina receita e covenant coverage.")
if not df_res.empty:
    print(f"\n  XGBoost:  {df_res['xgb_dir'].mean():>5.1f}% ± {df_res['xgb_dir'].std():.1f}%")
    print(f"  SARIMA:   {df_res['sar_dir'].mean():>5.1f}% ± {df_res['sar_dir'].std():.1f}%")
    print(f"  Naive:    {df_res['naive_dir'].mean():>5.1f}% ± {df_res['naive_dir'].std():.1f}%")
    venc = "XGBoost" if df_res["xgb_dir"].mean() >= df_res["sar_dir"].mean() else "SARIMA"
    print(f"\n  Modelo com maior acurácia direcional: {venc}")


# ─── D. Degradação por Horizonte ──────────────────────────────────────────────
print("\n" + "=" * 65)
print("D) Degradação de acurácia por horizonte (último fold OOS)")
print("=" * 65)

# Treina no penúltimo split, avalia no último
last_splits = list(tscv.split(X))
if len(last_splits) >= 2:
    tr_last, te_last = last_splits[-1]
    if len(tr_last) >= MIN_TRAIN:
        X_tr_l, y_tr_l = X[tr_last], y[tr_last]
        X_te_l, y_te_l = X[te_last], y[te_last]

        m = xgb.XGBRegressor(n_estimators=300, max_depth=4, learning_rate=0.05,
                              subsample=0.8, random_state=SEED, verbosity=0)
        m.fit(X_tr_l, y_tr_l)
        y_pr_l = m.predict(X_te_l)

        print(f"\n{'Horizonte':>10} | {'MAE':>12} | {'MAPE%':>8} | {'Lift vs h=12':>13}")
        print("-" * 50)
        mape_h12 = None
        for h in [1, 3, 6, 12]:
            if h > len(y_te_l):
                break
            mae_h  = float(np.mean(np.abs(y_te_l[:h] - y_pr_l[:h])))
            mape_h = float(np.mean(np.abs((y_te_l[:h] - y_pr_l[:h]) / y_te_l[:h])) * 100)
            if mape_h12 is None and h == 12:
                mape_h12 = mape_h
            lift = (mape_h12 / mape_h) if (mape_h12 and mape_h > 0) else 1.0
            print(f"h={h:>2} meses   | {mae_h:>12,.0f} | {mape_h:>8.2f} | {lift:>12.2f}×")


# ─── E. Feature Importance + Diagnóstico de Resíduos ─────────────────────────
print("\n" + "=" * 65)
print("E) Feature Importance (XGBoost — gain) + Diagnóstico de Resíduos")
print("=" * 65)

# Feature importance média dos folds
if len(fold_results) > 0:
    fi_media = feat_imp_acc / len(fold_results)
    fi_series = pd.Series(fi_media, index=feat_cols).sort_values(ascending=False)
    print("\nTop features por gain médio:")
    for feat, imp in fi_series.head(10).items():
        bar = "█" * int(imp * 40)
        print(f"  {feat:<12}: {imp*100:5.1f}% {bar}")

# Diagnóstico de resíduos (Ljung-Box)
if all_resid_xgb:
    try:
        from statsmodels.stats.diagnostic import acorr_ljungbox
        resid_s = pd.Series(all_resid_xgb)
        lb = acorr_ljungbox(resid_s, lags=[12], return_df=True)
        p_val = float(lb["lb_pvalue"].iloc[0])
        print(f"\nLjung-Box test (lag=12): p-value = {p_val:.4f}")
        if p_val > 0.05:
            print("  Resíduos não apresentam autocorrelação significativa (bom sinal).")
        else:
            print("  Resíduos autocorrelacionados — modelo pode estar subespecificado.")
    except ImportError:
        pass


# ─── F. Forecast 12 Meses com IC 95% ─────────────────────────────────────────
print("\n" + "=" * 65)
print("F) Forecast 12 meses — IC 95% via Bootstrap de Resíduos")
print("=" * 65)

# Treina modelo final em toda a amostra
model_final = xgb.XGBRegressor(
    n_estimators=300, max_depth=4, learning_rate=0.05,
    subsample=0.8, colsample_bytree=0.8, random_state=SEED, verbosity=0,
)
model_final.fit(X, y)
resid_array = np.array(all_resid_xgb) if all_resid_xgb else np.zeros(12)

# Gera próximos 12 meses recursivamente
last_row = feat_df.iloc[-1].copy()
forecasts = []
vol_hist = ts.values[-24:].tolist()  # para calcular lags futuros

for h in range(1, 13):
    fut_date = feat_df.index[-1] + pd.DateOffset(months=h)
    row = {}
    row["mes"]      = fut_date.month
    row["ano"]      = fut_date.year
    row["trim"]     = fut_date.quarter
    row["is_safra"] = int(fut_date.month in [3, 4, 5, 8, 9, 10])
    row["is_covid"] = 0
    # Lags em relação à série histórica + previsões anteriores
    for lag in [1, 2, 3, 6, 12]:
        idx_lag = len(vol_hist) - lag
        row[f"lag_{lag}m"] = vol_hist[idx_lag] if idx_lag >= 0 else vol_hist[0]
    row["roll_3m"]  = float(np.mean(vol_hist[-3:]))
    row["roll_12m"] = float(np.mean(vol_hist[-12:]))
    row["yoy"]      = vol_hist[max(0, len(vol_hist) - 12)]
    row["trend"]    = float(len(feat_df) + h)

    x_fut = np.array([row[c] for c in feat_cols]).reshape(1, -1)
    y_hat = float(model_final.predict(x_fut)[0])

    # IC via bootstrap: adiciona resíduos amostrados
    boot_preds = y_hat + rng.choice(resid_array, size=N_BOOT, replace=True)
    ci_low, ci_hi = float(np.percentile(boot_preds, 2.5)), float(np.percentile(boot_preds, 97.5))

    forecasts.append({
        "mes": fut_date.strftime("%Y-%m"),
        "previsao_m3": round(y_hat, 0),
        "ic_95_low": round(ci_low, 0),
        "ic_95_hi": round(ci_hi, 0),
    })
    vol_hist.append(y_hat)

df_fc = pd.DataFrame(forecasts)
print(f"\n{'Mês':<8} | {'Previsão (m³)':>14} | {'IC 95% Inferior':>15} | {'IC 95% Superior':>15} | {'Amplitude IC':>13}")
print("-" * 74)
for _, r in df_fc.iterrows():
    amp = r["ic_95_hi"] - r["ic_95_low"]
    print(f"{r['mes']:<8} | {r['previsao_m3']:>14,.0f} | {r['ic_95_low']:>15,.0f} | {r['ic_95_hi']:>15,.0f} | {amp:>13,.0f}")


# ─── G. Sumário Executivo ─────────────────────────────────────────────────────
print("\n" + "=" * 65)
print("G) Sumário Executivo — Comparação de Modelos")
print("=" * 65)

if not df_res.empty:
    modelos = {
        "XGBoost":  {"mape": df_res["xgb_mape"].mean(), "dir": df_res["xgb_dir"].mean()},
        "SARIMA":   {"mape": df_res["sar_mape"].mean(), "dir": df_res["sar_dir"].mean()},
        "Naive YoY":{"mape": df_res["naive_mape"].mean(), "dir": df_res["naive_dir"].mean()},
    }
    print(f"\n{'Modelo':<12} | {'MAPE% médio':>11} | {'Acurácia Dir.':>13} | {'Recomendação':>15}")
    print("-" * 60)
    melhor_m = min(modelos, key=lambda k: modelos[k]["mape"])
    for nome, vals in modelos.items():
        rec = "✓ USAR" if nome == melhor_m else "referência" if nome == "Naive YoY" else "alternativo"
        print(f"{nome:<12} | {vals['mape']:>11.2f} | {vals['dir']:>12.1f}% | {rec:>15}")

print(f"\nForecast 12m: volume médio projetado = {df_fc['previsao_m3'].mean():,.0f} m³/mês")
print(f"  vs. histórico recente ({feat_df.index[-1].date()}): {y[-1]:,.0f} m³/mês")
yoy_imp = (df_fc["previsao_m3"].mean() / y[-1] - 1) * 100
print(f"  Variação implícita YoY: {yoy_imp:+.1f}%")

print("\n✓ Exemplo 11 concluído — walk-forward rigoroso de demanda")
