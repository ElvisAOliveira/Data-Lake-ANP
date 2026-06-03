"""
Exemplo 10 — Curva de Declínio: Fitting + Backtesting de Rigor
===============================================================
Demonstra o pipeline completo de ajuste de curvas de Arps e validação
fora-de-amostra via backtesting rolling-origin — pronto para laudo de
due diligence ou nota de valuation de blocos E&P.

  A) Dados — DS14 por campo, ou série sintética com declínio conhecido
  B) Fitting — exponencial vs. hiperbólico (AIC, R², MAPE)
  C) Bootstrap — IC 90% para q0 e D (N=500 reamostras)
  D) Backtesting rolling-origin — tabela por fold (MAE, MAPE, RMSE, R², Dir%)
  E) Degradação por horizonte — como a acurácia cai de h=1 a h=8 trimestres
  F) PV10 com incerteza — P10/P50/P90 × três cenários de Brent

NOTA DE DADOS:
  DS14 2021+: snapshots trimestrais — o mesmo valor bbl/d é repetido nos 3
  meses do trimestre. Fitar Arps com step mensal produz D ≈ 3× subestimado
  e taxa_anual ≈ 3× baixa. Resampleamos para freq="QE" antes do fitting;
  D é expresso por TRIMESTRE. Declínio anual correto: 1 − exp(−D × 4).
  Para curva com step mensal genuíno, use DS13 nacional (Exemplo 5-D).

Requer: scipy>=1.11  (pip install "anp-lake[ml]")
"""

import warnings
import numpy as np
import pandas as pd

from anp_lake import ANPDataLake
from anp_lake.metrics import decline_fit, pv10

lake = ANPDataLake()

# ── Configurações ─────────────────────────────────────────────────────────────
BACIA          = "Campos"
N_BOOTSTRAP    = 500
HORIZONTE_Q    = 4      # trimestres de hold-out por fold (≈ 1 ano)
STEP_Q         = 2      # roll a cada 2 trimestres (≈ 6 meses)
MIN_TRAIN_Q    = 12     # mínimo de trimestres de treino (= 3 anos)
OPEX_USD_BBL   = 12.0
ROYALTY_RATE   = 0.15
SEED           = 42
rng = np.random.default_rng(SEED)


# ─── A. Dados ─────────────────────────────────────────────────────────────────
print("=" * 65)
print("A) Carregando dados de produção por campo (DS14 → resample QE)")
print("   DS14 2021+: snapshots trimestrais — D fitado por trimestre")
print("=" * 65)

dados_sinteticos = False
try:
    raw = lake.producao.por_poco(bacia=BACIA, start="2010-01", end="2023-12")
    if raw.empty or "oleo_bbl_d" not in raw.columns:
        raise ValueError("DS14 indisponível")
    ts_field = (
        raw[raw["oleo_bbl_d"] > 0]
        .groupby(["data", "campo"])["oleo_bbl_d"]
        .mean()
        .reset_index()
    )
    n_obs = ts_field.groupby("campo")["oleo_bbl_d"].count()
    campo_alvo = n_obs.idxmax()
    ts_monthly = (
        ts_field[ts_field["campo"] == campo_alvo]
        .sort_values("data")
        .set_index("data")["oleo_bbl_d"]
    )
    # DS14 2021+: mesmo valor repetido 3 meses → resamplar para trimestre
    # elimina o viés que produziria D ~3× subestimado na série mensal bruta
    ts = ts_monthly.resample("QE").mean().dropna()
    print(f"Campo: {campo_alvo} | Bacia: {BACIA}")
    print(f"Período: {ts.index[0].date()} → {ts.index[-1].date()} ({len(ts)} trimestres)")
except Exception:
    print("DS14 não disponível — usando série sintética")
    print("  D_real=0.036/tri ≈ 13.4%/ano, q0=50.000 bbl/d, 52 trimestres")
    t_syn = np.arange(52, dtype=float)
    q_syn = 50_000 * np.exp(-0.036 * t_syn) + rng.normal(0, 800, 52)
    q_syn = np.clip(q_syn, 50, None)
    ts = pd.Series(q_syn, index=pd.date_range("2010-01", periods=52, freq="QS"))
    campo_alvo = "SINTÉTICO"
    dados_sinteticos = True

q_vals = ts.values.astype(float)
q_vals = np.clip(q_vals, 1, None)
t_vals = np.arange(len(q_vals), dtype=float)

print(f"\nq0 (1º trimestre): {q_vals[0]:>12,.0f} bbl/d")
print(f"q_atual:           {q_vals[-1]:>12,.0f} bbl/d")
print(f"Variação total:    {(q_vals[-1]/q_vals[0]-1)*100:>+12.1f}%")


# ─── B. Fitting: Exponencial vs. Hiperbólico ──────────────────────────────────
print("\n" + "=" * 65)
print("B) Comparação de modelos de declínio (Arps) — step = trimestre")
print("=" * 65)

try:
    from scipy.optimize import curve_fit as _cfv
except ImportError:
    print('Instalar: pip install "anp-lake[ml]"'); exit(1)

def exp_model(t, q0, D):
    return q0 * np.exp(-D * t)

def hyp_model(t, q0, D, b):
    return q0 / (1 + b * D * t) ** (1 / b)

fits: dict[str, dict] = {}
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    for nome, fn, p0_, bounds_ in [
        ("exponencial", exp_model,
         [float(q_vals[0]), 0.015],
         ([0, 1e-6], [float(q_vals[0]) * 3, 0.5])),
        ("hiperbólico", hyp_model,
         [float(q_vals[0]), 0.015, 0.5],
         ([0, 1e-6, 1e-3], [float(q_vals[0]) * 3, 0.5, 1.5])),
    ]:
        try:
            popt, _ = _cfv(fn, t_vals, q_vals, p0=p0_, bounds=bounds_, maxfev=10_000)
            q_p = fn(t_vals, *popt)
            ss_r = np.sum((q_vals - q_p)**2)
            ss_t = np.sum((q_vals - q_vals.mean())**2)
            r2 = 1 - ss_r / ss_t
            mape = float(np.mean(np.abs((q_vals - q_p) / q_vals)) * 100)
            n_p = len(p0_)
            aic = len(t_vals) * np.log(ss_r / len(t_vals)) + 2 * n_p
            # D é por trimestre → 4 trimestres/ano
            fits[nome] = {
                "popt": popt, "fn": fn,
                "q0": float(popt[0]), "D": float(popt[1]),
                "b": float(popt[2]) if len(popt) > 2 else None,
                "r2": r2, "mape": mape, "aic": aic,
                "taxa_anual_pct": (1 - np.exp(-float(popt[1]) * 4)) * 100,
                "t_half_anos": np.log(2) / float(popt[1]) / 4,
            }
        except Exception as exc:
            print(f"  {nome}: fit não convergiu — {exc}")

header = f"{'Modelo':<13} | {'q0 (bbl/d)':>11} | {'D/tri':>8} | {'b':>6} | {'R²':>6} | {'MAPE%':>7} | {'AIC':>8} | {'Declínio/ano':>13} | {'t½(anos)':>9}"
print(header)
print("-" * len(header))
for nome, r in fits.items():
    b_s = f"{r['b']:.3f}" if r["b"] is not None else "  —"
    print(f"{nome:<13} | {r['q0']:>11,.0f} | {r['D']:>8.5f} | {b_s:>6} | {r['r2']:>6.4f} | {r['mape']:>7.2f} | {r['aic']:>8.1f} | {r['taxa_anual_pct']:>12.1f}% | {r['t_half_anos']:>8.1f}a")
print("Nota: D expresso por trimestre (pós-resample QE); taxa anual = 1−exp(−D×4)")

melhor = min(fits, key=lambda x: fits[x]["aic"]) if fits else None
if melhor:
    print(f"\nModelo preferido (AIC menor): {melhor.upper()}")
    fn_melhor = fits[melhor]["fn"]
    popt_melhor = fits[melhor]["popt"]
else:
    print("Nenhum modelo convergiu."); exit(1)


# ─── C. Bootstrap — IC 90% para q0 e D ───────────────────────────────────────
print("\n" + "=" * 65)
print(f"C) Bootstrap ({N_BOOTSTRAP} reamostras) — IC 90% para parâmetros")
print("=" * 65)

boot_q0: list[float] = []
boot_D: list[float] = []
boot_b: list[float] = []
r_melhor = fits[melhor]

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    for _ in range(N_BOOTSTRAP):
        idx = rng.integers(0, len(q_vals), size=len(q_vals))
        t_b = t_vals[idx]
        q_b = q_vals[idx]
        order = np.argsort(t_b)
        t_b, q_b = t_b[order], q_b[order]
        try:
            if melhor == "exponencial":
                popt_b, _ = _cfv(exp_model, t_b, q_b,
                                   p0=[r_melhor["q0"], r_melhor["D"]],
                                   bounds=([0, 1e-6], [r_melhor["q0"] * 3, 0.5]),
                                   maxfev=5_000)
                boot_q0.append(float(popt_b[0]))
                boot_D.append(float(popt_b[1]))
            else:
                popt_b, _ = _cfv(hyp_model, t_b, q_b,
                                   p0=[r_melhor["q0"], r_melhor["D"], r_melhor["b"] or 0.5],
                                   bounds=([0, 1e-6, 1e-3], [r_melhor["q0"] * 3, 0.5, 1.5]),
                                   maxfev=5_000)
                boot_q0.append(float(popt_b[0]))
                boot_D.append(float(popt_b[1]))
                boot_b.append(float(popt_b[2]))
        except Exception:
            continue

if boot_D:
    p5_D, p50_D, p95_D = np.percentile(boot_D, [5, 50, 95])
    p5_q0, p50_q0, p95_q0 = np.percentile(boot_q0, [5, 50, 95])
    print(f"{'Parâmetro':<12} | {'P5':>14} | {'P50':>14} | {'P95':>14}")
    print("-" * 55)
    print(f"{'q0 (bbl/d)':<12} | {p5_q0:>14,.0f} | {p50_q0:>14,.0f} | {p95_q0:>14,.0f}")
    print(f"{'D (1/tri)':<12} | {p5_D:>14.5f} | {p50_D:>14.5f} | {p95_D:>14.5f}")
    # D é por trimestre → taxa anual = 1 − exp(−D × 4)
    print(f"\nDeclínio anual IC90: "
          f"{(1-np.exp(-p95_D*4))*100:.1f}% – {(1-np.exp(-p5_D*4))*100:.1f}%")
    if boot_b:
        p5_b, p50_b, p95_b = np.percentile(boot_b, [5, 50, 95])
        print(f"b (hiperbólico) IC90: {p5_b:.3f} – {p95_b:.3f}")
else:
    print("Bootstrap insuficiente — amostras não convergiram.")


# ─── D. Backtesting Rolling-Origin ───────────────────────────────────────────
print("\n" + "=" * 65)
print(f"D) Backtesting Rolling-Origin (H={HORIZONTE_Q}tri, roll={STEP_Q}tri)")
print("=" * 65)

folds = []
t_start = MIN_TRAIN_Q
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    while t_start + HORIZONTE_Q <= len(q_vals):
        t_tr = t_vals[:t_start]
        q_tr = q_vals[:t_start]
        q_te = q_vals[t_start: t_start + HORIZONTE_Q]
        t_te = t_vals[t_start: t_start + HORIZONTE_Q]

        try:
            if melhor == "exponencial":
                pf, _ = _cfv(exp_model, t_tr, q_tr,
                              p0=[q_tr[-1], r_melhor["D"]],
                              bounds=([0, 1e-6], [q_tr.max() * 3, 0.5]),
                              maxfev=5_000)
                q_pr = exp_model(t_te, *pf)
            else:
                pf, _ = _cfv(hyp_model, t_tr, q_tr,
                              p0=[q_tr[-1], r_melhor["D"], r_melhor["b"] or 0.5],
                              bounds=([0, 1e-6, 1e-3], [q_tr.max() * 3, 0.5, 1.5]),
                              maxfev=5_000)
                q_pr = hyp_model(t_te, *pf)

            mae  = float(np.mean(np.abs(q_te - q_pr)))
            mape = float(np.mean(np.abs((q_te - q_pr) / q_te)) * 100)
            rmse = float(np.sqrt(np.mean((q_te - q_pr)**2)))
            ss_r = np.sum((q_te - q_pr)**2)
            ss_t = np.sum((q_te - q_te.mean())**2)
            r2_f = 1 - ss_r / ss_t if ss_t > 0 else np.nan
            dir_acc = float(np.mean(
                np.sign(np.diff(q_te)) == np.sign(np.diff(q_pr))
            ) * 100) if len(q_te) > 1 else np.nan

            folds.append({
                "fold": len(folds) + 1,
                "treino_tri": t_start,
                "mae": round(mae, 0),
                "mape_%": round(mape, 2),
                "rmse": round(rmse, 0),
                "r2": round(r2_f, 4),
                "dir_%": round(dir_acc, 1),
            })
        except Exception:
            pass
        t_start += STEP_Q

df_bt = pd.DataFrame(folds)
if not df_bt.empty:
    print(f"\n{'Fold':>4} | {'Treino(tri)':>11} | {'MAE':>10} | {'MAPE%':>7} | {'RMSE':>10} | {'R²':>7} | {'Dir.Acc%':>8}")
    print("-" * 68)
    for _, row in df_bt.iterrows():
        print(f"{int(row['fold']):>4} | {int(row['treino_tri']):>11} | {row['mae']:>10,.0f} | {row['mape_%']:>7.2f} | {row['rmse']:>10,.0f} | {row['r2']:>7.4f} | {row['dir_%']:>7.1f}%")
    print("-" * 68)
    print(f"{'MÉDIA':>4} | {'':>11} | {df_bt['mae'].mean():>10,.0f} | {df_bt['mape_%'].mean():>7.2f} | {df_bt['rmse'].mean():>10,.0f} | {df_bt['r2'].mean():>7.4f} | {df_bt['dir_%'].mean():>7.1f}%")
    print(f"{'DP':>4} | {'':>11} | {df_bt['mae'].std():>10,.0f} | {df_bt['mape_%'].std():>7.2f} | {df_bt['rmse'].std():>10,.0f} | {df_bt['r2'].std():>7.4f} | {df_bt['dir_%'].std():>7.1f}%")


# ─── E. Degradação por Horizonte ──────────────────────────────────────────────
print("\n" + "=" * 65)
print("E) Degradação de acurácia por horizonte de previsão (em trimestres)")
print("=" * 65)

cutoff = min(MIN_TRAIN_Q + 8, len(q_vals) - 8)
if cutoff > 0 and len(q_vals) - cutoff >= 4:
    t_tr_e = t_vals[:cutoff]
    q_tr_e = q_vals[:cutoff]
    q_oos   = q_vals[cutoff:]
    t_oos   = t_vals[cutoff:]

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            if melhor == "exponencial":
                pe, _ = _cfv(exp_model, t_tr_e, q_tr_e,
                             p0=[q_tr_e[-1], r_melhor["D"]],
                             bounds=([0, 1e-6], [q_tr_e.max()*3, 0.5]), maxfev=5_000)
                q_pr_oos = exp_model(t_oos, *pe)
            else:
                pe, _ = _cfv(hyp_model, t_tr_e, q_tr_e,
                             p0=[q_tr_e[-1], r_melhor["D"], r_melhor["b"] or 0.5],
                             bounds=([0, 1e-6, 1e-3], [q_tr_e.max()*3, 0.5, 1.5]), maxfev=5_000)
                q_pr_oos = hyp_model(t_oos, *pe)

            media_mape = df_bt["mape_%"].mean() if not df_bt.empty else 1.0
            print(f"\n{'h (trim.)':>10} | {'MAE':>10} | {'MAPE%':>8} | {'vs. média geral':>16}")
            print("-" * 52)
            for h in [1, 2, 4, 8]:
                if h > len(q_oos):
                    break
                mae_h  = float(np.mean(np.abs(q_oos[:h] - q_pr_oos[:h])))
                mape_h = float(np.mean(np.abs((q_oos[:h] - q_pr_oos[:h]) / q_oos[:h])) * 100)
                mult   = mape_h / media_mape if media_mape > 0 else np.nan
                label  = {1: "≈3m", 2: "≈6m", 4: "≈1a", 8: "≈2a"}.get(h, "")
                print(f"h={h:>2} tri {label:<4}  | {mae_h:>10,.0f} | {mape_h:>8.2f} | {mult:>14.2f}×")
        except Exception as exc:
            print(f"  Análise de horizonte: {exc}")


# ─── F. PV10 com Incerteza ────────────────────────────────────────────────────
print("\n" + "=" * 65)
print("F) PV10 com Incerteza — P10/P50/P90 × Cenários de Brent")
print("=" * 65)
print(f"Premissas: OPEX=USD {OPEX_USD_BBL}/bbl | Royalty={ROYALTY_RATE:.0%} | Horizonte=20 anos\n")

cenarios = [("Bear", 50.0), ("Base", 70.0), ("Bull", 90.0)]
print(f"{'Cenário':>8} | {'Brent':>7} | {'PV10 P10 (MM$)':>14} | {'PV10 P50 (MM$)':>14} | {'PV10 P90 (MM$)':>14} | {'EUR (Mbbl)':>11} | {'BE (USD)':>9}")
print("-" * 90)

for nome_cen, brent in cenarios:
    if boot_D and boot_q0:
        pv10s = []
        for q0_b, D_b in zip(
            rng.choice(boot_q0, size=1000, replace=True),
            rng.choice(boot_D,  size=1000, replace=True),
        ):
            b_b = float(rng.choice(boot_b)) if boot_b else 0.0
            pm = {"metodo": melhor, "q0": q0_b, "D": D_b}
            if boot_b:
                pm["b"] = b_b
            v = pv10(pm, n_anos=20, price_usd=brent,
                     royalty_rate=ROYALTY_RATE, opex_usd_bbl=OPEX_USD_BBL,
                     volume_unit="bbl_d")
            if v:
                pv10s.append(v["pv10_usd"])
        if pv10s:
            p10_v, p50_v, p90_v = np.percentile(pv10s, [10, 50, 90])
            v_base = pv10({"metodo": melhor, "q0": float(np.median(boot_q0)),
                           "D": float(np.median(boot_D))},
                          n_anos=20, price_usd=brent,
                          royalty_rate=ROYALTY_RATE, opex_usd_bbl=OPEX_USD_BBL,
                          volume_unit="bbl_d")
            eur = v_base.get("eur_bbl", 0) / 1e6 if v_base else 0
            be  = v_base.get("breakeven_usd_bbl", 0) if v_base else 0
            print(f"{nome_cen:>8} | {brent:>7.0f} | {p10_v/1e6:>14.1f} | {p50_v/1e6:>14.1f} | {p90_v/1e6:>14.1f} | {eur:>10.2f} | {be:>8.1f}")
    else:
        pm = {"metodo": melhor, "q0": r_melhor["q0"], "D": r_melhor["D"]}
        v = pv10(pm, n_anos=20, price_usd=brent,
                 royalty_rate=ROYALTY_RATE, opex_usd_bbl=OPEX_USD_BBL,
                 volume_unit="bbl_d")
        if v:
            print(f"{nome_cen:>8} | {brent:>7.0f} | {'N/D':>14} | {v['pv10_usd']/1e6:>14.1f} | {'N/D':>14} | {v['eur_bbl']/1e6:>10.2f} | {v['breakeven_usd_bbl']:>8.1f}")

if dados_sinteticos:
    print("\n[Nota: resultados baseados em dados sintéticos — substituir por DS14 real]")
print("\n✓ Exemplo 10 concluído — decline fitting + backtesting de rigor")
