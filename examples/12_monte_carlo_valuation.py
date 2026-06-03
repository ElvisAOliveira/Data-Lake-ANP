"""
Exemplo 12 — Monte Carlo: Valuation de Blocos E&P para Investment Banking
==========================================================================
Integra curvas de declínio calibradas, royalties históricos e simulação
de preço do Brent com choques correlacionados para gerar distribuições
de valor usáveis em apresentações de M&A, IBO e licitações de blocos.

  A) Calibração — q0, D (DS14 resampleado para QE), royalty yield médio (DS32)
  B) Modelo estocástico — produção, Brent e FX correlacionados (Cholesky)
  C) Simulação Monte Carlo — 50.000 cenários, 5 anos mensais
  D) Distribuições de valor — P5/P25/P50/P75/P95
  E) Análise de sensibilidade (tornado) — contribuição de variância
  F) Sumário executivo — tabela Bear/Base/Bull para apresentações

Requer: scipy>=1.11, numpy>=1.24  (pip install "anp-lake[ml]")
"""

import warnings
import numpy as np
import pandas as pd

from anp_lake import ANPDataLake
from anp_lake.metrics import decline_fit, pv10, royalty_yield, BBL_POR_M3

lake = ANPDataLake()

# ── Parâmetros globais ────────────────────────────────────────────────────────
N_SIM        = 50_000
N_ANOS       = 5
OPEX_USD_BBL = 12.0
ROYALTY_RATE = 0.15          # calibrado na seção A
BRENT_BASE   = 70.0          # USD/bbl
FX_BASE      = 5.20          # BRL/USD
BRENT_VOL    = 0.25          # volatilidade anual do Brent (GBM)
PROD_SIGMA   = 0.05          # incerteza sobre o parâmetro D (desvio rel.)
FX_KAPPA     = 2.0           # velocidade de reversão do câmbio
FX_THETA     = 5.20          # média de longo prazo BRL/USD
FX_SIGMA     = 0.15          # volatilidade anual do câmbio
# Correlações: [Brent, Produção, FX]
RHO = np.array([              # matriz de correlação 3×3
    [1.0,  0.15, -0.35],     # Brent-Brent, Brent-Prod, Brent-FX
    [0.15, 1.0,  -0.10],     # Prod-Brent, Prod-Prod, Prod-FX
    [-0.35,-0.10, 1.0],      # FX-Brent, FX-Prod, FX-FX
])
SEED = 42
rng = np.random.default_rng(SEED)


# ─── A. Calibração ────────────────────────────────────────────────────────────
print("=" * 65)
print("A) Calibração de parâmetros (DS14 + DS32 ou valores de referência)")
print("=" * 65)

q0_cal = 50_000.0   # bbl/d — default
D_cal  = 0.036      # /trimestre — default (~13% a.a. com 4 tri/ano)
ry_cal = 0.20       # 20% royalty yield como padrão

try:
    raw = lake.producao.por_poco(start="2018-01", end="2022-12")
    if not raw.empty and "oleo_bbl_d" in raw.columns:
        # DS14 2021+: snapshots trimestrais → resamplar para QE antes do fitting.
        # D retornado será por trimestre; taxa anual = 1 − exp(−D × 4).
        prod_agg = (
            raw[raw["oleo_bbl_d"] > 0]
            .groupby("data")["oleo_bbl_d"].sum()
            .resample("QE").mean()
            .dropna()
            .reset_index()
        )
        params = decline_fit(prod_agg, volume_col="oleo_bbl_d")
        if params:
            q0_cal = float(params["q0"])
            D_cal  = float(params["D"])
            taxa_anual = (1 - np.exp(-D_cal * 4)) * 100
            print(f"Declínio calibrado: q0={q0_cal:,.0f} bbl/d | D={D_cal:.5f}/tri | {taxa_anual:.1f}%/a.a.")
        else:
            print("Fit de declínio não convergiu — usando valores de referência")
except Exception:
    print("DS14 indisponível — usando valores de referência")

try:
    # DS32 royalties() agrega por ENTE FEDERATIVO (União/estados/municípios),
    # NÃO por campo ou produtor. O yield calculado aqui é a taxa efetiva média
    # nacional (royalties pagos / produção nacional) — adequado para calibrar
    # a alíquota de royalties do modelo agregado, mas não é campo-específico.
    # Para royalty yield por campo use participacao_especial(fonte="campos").
    roy_df = lake.participacoes.royalties(start="2018-01")
    prod_df = lake.producao.get(produto="petroleo", start="2018-01")
    if not roy_df.empty and not prod_df.empty:
        df_ry = royalty_yield(roy_df, prod_df, brent_usd=BRENT_BASE)
        if not df_ry.empty and "yield_pct" in df_ry.columns:
            ry_cal = float(df_ry["yield_pct"].mean()) / 100
            print(f"Royalty yield médio nacional calibrado: {ry_cal:.1%}/ano (por ente federativo)")
except Exception:
    print("DS32 indisponível — royalty yield = referência (15%)")
    ry_cal = ROYALTY_RATE

print(f"\nParâmetros calibrados:")
print(f"  q0 = {q0_cal:>12,.0f} bbl/d")
# D é por trimestre → taxa anual = 1 − exp(−D × 4)
print(f"  D  = {D_cal:>12.5f} /tri   ({(1-np.exp(-D_cal*4))*100:.1f}% a.a.)")
print(f"  Royalty yield = {ry_cal:.1%}")
print(f"  OPEX = USD {OPEX_USD_BBL:.1f}/bbl | Horizonte = {N_ANOS} anos")


# ─── B. Modelo Estocástico ────────────────────────────────────────────────────
print("\n" + "=" * 65)
print("B) Estrutura do Modelo Estocástico (choques correlacionados)")
print("=" * 65)

# Cholesky para gerar choques correlacionados
try:
    L = np.linalg.cholesky(RHO)
    print("Matriz de correlação Cholesky: OK")
except np.linalg.LinAlgError:
    L = np.eye(3)
    print("Correlação negativa semi-definida — usando independência")

print(f"\nBrent: GBM log-normal | μ=0%, σ={BRENT_VOL:.0%}/ano")
print(f"Produção: declínio estocástico | D_sim ~ N(D, {PROD_SIGMA:.0%}×D)")
print(f"FX BRL/USD: Ornstein-Uhlenbeck | κ={FX_KAPPA}, θ={FX_THETA}, σ={FX_SIGMA:.0%}/ano")
print(f"Correlações: ρ(Brent,Prod)={RHO[0,1]:+.2f} | ρ(Brent,FX)={RHO[0,2]:+.2f} | ρ(Prod,FX)={RHO[1,2]:+.2f}")

dt = 1 / 12  # mensal


def simulate_paths(n_sim: int, n_meses: int, brent0: float, fx0: float,
                   q0: float, D: float, L: np.ndarray, rng_: np.random.Generator):
    """Gera n_sim × n_meses de produção (bbl/mês), Brent e FX."""
    # Choques correlacionados: shape (3, n_sim, n_meses)
    Z = rng_.standard_normal((3, n_sim, n_meses))
    ZC = np.einsum("ij,jkl->ikl", L, Z)  # correlação via Cholesky

    # Brent: GBM
    brent = np.zeros((n_sim, n_meses + 1))
    brent[:, 0] = brent0
    for t in range(n_meses):
        brent[:, t + 1] = brent[:, t] * np.exp(
            -0.5 * BRENT_VOL**2 * dt + BRENT_VOL * np.sqrt(dt) * ZC[0, :, t]
        )

    # FX: Ornstein-Uhlenbeck
    fx = np.zeros((n_sim, n_meses + 1))
    fx[:, 0] = fx0
    for t in range(n_meses):
        fx[:, t + 1] = (
            fx[:, t]
            + FX_KAPPA * (FX_THETA - fx[:, t]) * dt
            + FX_SIGMA * np.sqrt(dt) * ZC[2, :, t]
        )
    fx = np.clip(fx, 2.0, 12.0)

    # Produção: declínio + perturbação em D
    D_sim = np.clip(
        D + PROD_SIGMA * D * ZC[1, :, 0],
        D * 0.3, D * 3.0
    )
    t_arr = np.arange(n_meses, dtype=float)
    q0_bbl_mes = q0 * 365.25 / 12
    prod = q0_bbl_mes * np.exp(-D_sim[:, None] * t_arr[None, :])  # (n_sim, n_meses)

    return prod, brent[:, 1:], fx[:, 1:]


# ─── C. Simulação ─────────────────────────────────────────────────────────────
print("\n" + "=" * 65)
print(f"C) Simulação Monte Carlo ({N_SIM:,} cenários × {N_ANOS*12} meses)")
print("=" * 65)

n_meses = N_ANOS * 12
prod_paths, brent_paths, fx_paths = simulate_paths(
    N_SIM, n_meses, BRENT_BASE, FX_BASE, q0_cal, D_cal, L, rng
)

# Receita bruta, royalties e FCF mensal
receita_bruta = prod_paths * brent_paths * fx_paths             # BRL/mês
royalties_m   = receita_bruta * ry_cal
opex_m        = prod_paths * OPEX_USD_BBL * fx_paths
fcf_m         = receita_bruta - royalties_m - opex_m            # FCF bruto BRL/mês
fcf_m         = np.maximum(fcf_m, 0)                            # sem receita negativa

# Agrega por ano
fcf_anual  = fcf_m.reshape(N_SIM, N_ANOS, 12).sum(axis=2)      # (N_SIM, N_ANOS)
receita_a  = receita_bruta.reshape(N_SIM, N_ANOS, 12).sum(axis=2)

# PV10 simulado
discount = np.array([1.10 ** -(a + 1) for a in range(N_ANOS)])
pv10_sim = (fcf_anual * discount[None, :]).sum(axis=1)          # (N_SIM,)

print(f"\nReceita bruta anual mediana:  R$ {np.median(receita_a[:,0])/1e9:.1f} bi")
print(f"FCF mediano (ano 1):          R$ {np.median(fcf_anual[:,0])/1e9:.1f} bi")
print(f"PV10 mediano ({N_ANOS}a):     R$ {np.median(pv10_sim)/1e9:.1f} bi")


# ─── D. Distribuições de Valor ────────────────────────────────────────────────
print("\n" + "=" * 65)
print("D) Distribuições P5/P25/P50/P75/P95 — Receita e PV10")
print("=" * 65)

pcts = [5, 25, 50, 75, 95]
print(f"\n{'Métrica':<25} | {'P5':>9} | {'P25':>9} | {'P50':>9} | {'P75':>9} | {'P95':>9}")
print("-" * 72)

for nome, serie, div, unid in [
    ("Receita bruta total (R$bi)", receita_a.sum(axis=1), 1e9, "R$ bi"),
    ("FCF total (R$ bi)",          fcf_anual.sum(axis=1), 1e9, "R$ bi"),
    ("PV10 (R$ bi)",               pv10_sim,              1e9, "R$ bi"),
    ("Prod acum (Mbbl)",           prod_paths.sum(axis=1)/1e6, 1, "Mbbl"),
]:
    vals = np.percentile(serie / div, pcts)
    print(f"{nome:<25} | " + " | ".join(f"{v:>9.1f}" for v in vals))

# Probabilidade de FCF negativo
prob_neg = float(np.mean(fcf_anual.sum(axis=1) < 0) * 100)
prob_drawdown_30 = float(np.mean(fcf_anual[:, 0] < np.median(fcf_anual[:, 0]) * 0.7) * 100)
print(f"\nProbabilidade de FCF total negativo: {prob_neg:.1f}%")
print(f"Prob. FCF ano 1 < 70% do mediano:    {prob_drawdown_30:.1f}%")


# ─── E. Análise de Sensibilidade (Tornado) ───────────────────────────────────
print("\n" + "=" * 65)
print("E) Análise de Sensibilidade — Contribuição para Variância do PV10")
print("=" * 65)

# Método de variação individual ±1σ (análise de sensibilidade de Morris)
pv10_base = float(np.median(pv10_sim))
sensib = []

variaveis = {
    "Brent (USD/bbl)":    (BRENT_BASE, BRENT_BASE * BRENT_VOL),
    "FX (BRL/USD)":       (FX_BASE, FX_BASE * FX_SIGMA),
    "Declínio D (/mês)":  (D_cal, D_cal * PROD_SIGMA),
    "Royalty rate (%)":   (ry_cal, ry_cal * 0.10),
    "OPEX (USD/bbl)":     (OPEX_USD_BBL, OPEX_USD_BBL * 0.20),
    "q0 (bbl/d)":         (q0_cal, q0_cal * 0.15),
}

for nome, (base, sigma) in variaveis.items():
    pvs = []
    for delta in [-sigma, sigma]:
        val_alt = base + delta
        if "Declínio" in nome:
            D_a = max(val_alt, 1e-6)
            prod_a = (q0_cal * 365.25 / 12) * np.exp(-D_a * np.arange(n_meses))
            prod_a_2d = np.tile(prod_a, (1000, 1))
            fcf_a = prod_a_2d * BRENT_BASE * FX_BASE * (1 - ry_cal) - prod_a_2d * OPEX_USD_BBL * FX_BASE
            pv10_a = (np.maximum(fcf_a, 0).reshape(1000, N_ANOS, 12).sum(axis=2) * discount).sum(axis=1).mean()
        elif "Brent" in nome:
            fcf_a = prod_paths[:1000] * val_alt * fx_paths[:1000] * (1 - ry_cal) - prod_paths[:1000] * OPEX_USD_BBL * fx_paths[:1000]
            pv10_a = (np.maximum(fcf_a, 0).reshape(1000, N_ANOS, 12).sum(axis=2) * discount).sum(axis=1).mean()
        elif "Royalty" in nome:
            fcf_a = prod_paths[:1000] * brent_paths[:1000] * fx_paths[:1000] * (1 - val_alt) - prod_paths[:1000] * OPEX_USD_BBL * fx_paths[:1000]
            pv10_a = (np.maximum(fcf_a, 0).reshape(1000, N_ANOS, 12).sum(axis=2) * discount).sum(axis=1).mean()
        elif "OPEX" in nome:
            fcf_a = prod_paths[:1000] * brent_paths[:1000] * fx_paths[:1000] * (1 - ry_cal) - prod_paths[:1000] * val_alt * fx_paths[:1000]
            pv10_a = (np.maximum(fcf_a, 0).reshape(1000, N_ANOS, 12).sum(axis=2) * discount).sum(axis=1).mean()
        elif "q0" in nome:
            frac = val_alt / q0_cal
            fcf_a = prod_paths[:1000] * frac * brent_paths[:1000] * fx_paths[:1000] * (1 - ry_cal) - prod_paths[:1000] * frac * OPEX_USD_BBL * fx_paths[:1000]
            pv10_a = (np.maximum(fcf_a, 0).reshape(1000, N_ANOS, 12).sum(axis=2) * discount).sum(axis=1).mean()
        else:  # FX
            fcf_a = prod_paths[:1000] * brent_paths[:1000] * val_alt * (1 - ry_cal) - prod_paths[:1000] * OPEX_USD_BBL * val_alt
            pv10_a = (np.maximum(fcf_a, 0).reshape(1000, N_ANOS, 12).sum(axis=2) * discount).sum(axis=1).mean()
        pvs.append(pv10_a)

    low_v, high_v = min(pvs), max(pvs)
    sensib.append({
        "variavel": nome,
        "base_pv10_Rbi": round(pv10_base / 1e9, 2),
        "pv10_low_Rbi": round(low_v / 1e9, 2),
        "pv10_high_Rbi": round(high_v / 1e9, 2),
        "range_Rbi": round((high_v - low_v) / 1e9, 2),
    })

df_tornado = pd.DataFrame(sensib).sort_values("range_Rbi", ascending=False).reset_index(drop=True)
print(f"\n{'Variável':<22} | {'PV10 -1σ':>10} | {'PV10 base':>10} | {'PV10 +1σ':>10} | {'Range':>8}")
print("-" * 68)
for _, r in df_tornado.iterrows():
    bar = "█" * int(r["range_Rbi"] / df_tornado["range_Rbi"].max() * 25)
    print(f"{r['variavel']:<22} | {r['pv10_low_Rbi']:>10.1f} | {r['base_pv10_Rbi']:>10.1f} | {r['pv10_high_Rbi']:>10.1f} | {r['range_Rbi']:>7.1f} {bar}")
print(f"\n(Valores em R$ bilhões | PV10 base = R$ {pv10_base/1e9:.1f} bi)")


# ─── F. Sumário Executivo ─────────────────────────────────────────────────────
print("\n" + "=" * 65)
print("F) Sumário Executivo — Cenários Bear / Base / Bull")
print("=" * 65)

cenario_brents = [("Bear", 50.0), ("Base", 70.0), ("Bull", 90.0)]
print(f"\n{'Cenário':>7} | {'Brent':>7} | {'Receita P50 (Rbi)':>18} | {'FCF P50 (Rbi)':>14} | {'PV10 P50 (Rbi)':>15} | {'Prob FCF>0':>10}")
print("-" * 84)

for nome_cen, brent_cen in cenario_brents:
    prod_c, brent_c, fx_c = simulate_paths(
        20_000, n_meses, brent_cen, FX_BASE, q0_cal, D_cal, L, rng
    )
    receita_c = prod_c * brent_c * fx_c
    fcf_c = receita_c * (1 - ry_cal) - prod_c * OPEX_USD_BBL * fx_c
    fcf_c = np.maximum(fcf_c, 0)
    fcf_anual_c = fcf_c.reshape(20_000, N_ANOS, 12).sum(axis=2)
    pv10_c = (fcf_anual_c * discount).sum(axis=1)

    rec_p50 = float(np.median(receita_c.sum(axis=1))) / 1e9
    fcf_p50 = float(np.median(fcf_anual_c.sum(axis=1))) / 1e9
    pv10_p50 = float(np.median(pv10_c)) / 1e9
    prob_pos = float(np.mean(fcf_anual_c.sum(axis=1) > 0) * 100)

    print(f"{nome_cen:>7} | {brent_cen:>7.0f} | {rec_p50:>18.1f} | {fcf_p50:>14.1f} | {pv10_p50:>15.1f} | {prob_pos:>9.1f}%")

print(f"\n  PV10 IC90 (cenário base): R$ {np.percentile(pv10_sim,5)/1e9:.1f} – R$ {np.percentile(pv10_sim,95)/1e9:.1f} bi")
print(f"  Variável mais sensível: {df_tornado['variavel'].iloc[0]}")
print(f"  Royalty yield calibrado: {ry_cal:.1%} | Breakeven fiscal: USD {OPEX_USD_BBL/(1-ry_cal):.1f}/bbl")

print("\n✓ Exemplo 12 concluído — Monte Carlo valuation E&P")
