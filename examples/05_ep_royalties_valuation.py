"""
Exemplo 5 — E&P: Royalties, Valuation de Campos e Análise de Mercado
=====================================================================
Análises voltadas para investment banking em O&G:
  A) Royalty yield por campo — proxy para DCF de blocos
  B) Concentração de mercado E&P (Herfindahl-Hirschman Index)
  C) Curva de declínio exponencial por campo (scipy)
  D) Screening de bacias por atratividade fiscal histórica
  E) Autossuficiência energética nacional (balanço produção/comex)
  F) Análise de rodadas de licitação — bônus vs. royalties realizados
"""

import numpy as np
import pandas as pd

from anp_lake import ANPDataLake

lake = ANPDataLake()


# ─── A. Royalty yield por campo — insumo para DCF ────────────────────────────
print("=" * 65)
print("A) Royalty yield por campo (R$/bbl equivalente)")
print("=" * 65)

try:
    roy = lake.participacoes.royalties(uf="RJ", start="2018-01")
    prod = lake.producao.get(produto="petroleo", uf="RJ", start="2018-01")

    # Agrega por ano
    roy_anual = (
        roy.groupby(roy["data"].dt.year)["valor_rs"]
        .sum().rename("royalties_rs")
    )
    prod_anual = (
        prod.groupby(prod["data"].dt.year)["volume"]
        .sum().rename("vol_m3")
    )

    df_yield = pd.concat([prod_anual, roy_anual], axis=1).dropna()
    df_yield["royalty_por_m3"] = df_yield["royalties_rs"] / df_yield["vol_m3"]
    df_yield["royalty_por_bbl"] = df_yield["royalty_por_m3"] * 6.2898
    df_yield["royalty_por_bbl_usd"] = df_yield["royalty_por_bbl"] / 5.20  # BRL/USD aprox.

    print("Ano | Produção (m³)    | Royalties (R$ bi) | Yield (R$/bbl) | Yield (USD/bbl)")
    print("-" * 75)
    for ano, row in df_yield.iterrows():
        print(
            f"{int(ano)} | {row['vol_m3']:>15,.0f} | "
            f"{row['royalties_rs']/1e9:>17.2f} | "
            f"{row['royalty_por_bbl']:>14.2f} | "
            f"{row['royalty_por_bbl_usd']:>15.2f}"
        )

    tendencia = np.polyfit(range(len(df_yield)), df_yield["royalty_por_bbl"], 1)
    print(f"\nTendência: {tendencia[0]:+.2f} R$/bbl/ano ({'+' if tendencia[0]>0 else ''}{'crescente' if tendencia[0]>0 else 'decrescente'})")
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── B. Herfindahl-Hirschman Index — concentração E&P ────────────────────────
print("\n" + "=" * 65)
print("B) Concentração de mercado E&P por operador (HHI)")
print("=" * 65)

try:
    anos_hhi = {}
    for ano in range(2015, 2026):
        df_poco = lake.producao.por_poco(start=f"{ano}-01", end=f"{ano}-12")
        if df_poco.empty or "operador" not in df_poco.columns:
            continue
        s = df_poco.groupby("operador")["oleo_bbl_d"].sum()
        if s.sum() == 0:
            continue
        shares = s / s.sum() * 100
        hhi = float((shares ** 2).sum())
        top1 = shares.idxmax()
        anos_hhi[ano] = {"HHI": hhi, "líder": top1, "share_lider_pct": shares.max()}

    print(f"{'Ano':>4} | {'HHI':>6} | {'Interpretação':<22} | Líder (share%)")
    print("-" * 68)
    for ano, dados in sorted(anos_hhi.items()):
        hhi = dados["HHI"]
        interp = "Altamente concentrado" if hhi > 2500 else "Moderadamente concentrado" if hhi > 1500 else "Competitivo"
        print(f"{ano:>4} | {hhi:>6.0f} | {interp:<22} | {dados['líder']} ({dados['share_lider_pct']:.1f}%)")

    if len(anos_hhi) >= 2:
        anos_list = sorted(anos_hhi.keys())
        variacao = anos_hhi[anos_list[-1]]["HHI"] - anos_hhi[anos_list[0]]["HHI"]
        print(f"\nVariação {anos_list[0]}→{anos_list[-1]}: HHI {variacao:+.0f} ({'concentração' if variacao>0 else 'abertura'})")
        print("Referência: HHI < 1500 = competitivo | 1500–2500 = moderado | > 2500 = concentrado")
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── C. Curva de declínio exponencial por campo ───────────────────────────────
print("\n" + "=" * 65)
print("C) Taxa de declínio de produção por bacia (fit exponencial)")
print("=" * 65)

try:
    from scipy.optimize import curve_fit

    def declinio_exp(t, q0, D):
        return q0 * np.exp(-D * t)

    prod_nacional = lake.producao.nacional("petroleo", freq="ME", start="2010-01")
    if not prod_nacional.empty and "volume" in prod_nacional.columns:
        serie = prod_nacional["volume"].values
        t = np.arange(len(serie), dtype=float)

        # Pré-sal (crescimento) vs. pós-sal (declínio) — usamos série 2015–2019
        mask_presal = slice(60, 108)  # aprox. 2015–2018
        t_sub = np.arange(len(serie[mask_presal]), dtype=float)
        q_sub = serie[mask_presal]

        try:
            popt, _ = curve_fit(declinio_exp, t_sub, q_sub, p0=[q_sub.max(), 0.005], maxfev=5000)
            q0, D = popt
            taxa_anual = 1 - np.exp(-D * 12)
            print(f"Produção inicial ajustada: {q0:,.0f} m³/mês")
            print(f"Coef. de declínio mensal (D): {D:.5f}")
            print(f"Taxa de declínio anual implícita: {taxa_anual:.1%}")
            print(f"Meia-vida de produção: {np.log(2)/D/12:.1f} anos")
        except Exception:
            print("Fit não convergiu — use mais dados por campo individual (DS14)")
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── D. Screening de bacias por royalties históricos ─────────────────────────
print("\n" + "=" * 65)
print("D) Ranking de bacias por royalties históricos 2015–2024")
print("=" * 65)

try:
    royalties = lake.participacoes.royalties(start="2015-01", end="2024-12")
    concession = lake.ep.concessionarios()

    if not royalties.empty and not concession.empty:
        # Associar campo → bacia
        campo_bacia = (
            concession[["campo", "bacia"]]
            .dropna()
            .drop_duplicates("campo")
            .set_index("campo")["bacia"]
        )
        royalties["bacia"] = royalties["campo"].map(campo_bacia)

        ranking_bacia = (
            royalties.dropna(subset=["bacia"])
            .groupby("bacia")["valor_rs"]
            .sum()
            .sort_values(ascending=False)
            .reset_index()
        )
        ranking_bacia["acumulado_bi"] = ranking_bacia["valor_rs"] / 1e9
        ranking_bacia["share_pct"] = ranking_bacia["valor_rs"] / ranking_bacia["valor_rs"].sum() * 100

        print(f"{'Bacia':<25} | {'Royalties (R$ bi)':>17} | {'Share (%)':>9}")
        print("-" * 58)
        for _, row in ranking_bacia.head(10).iterrows():
            print(f"{str(row['bacia']):<25} | {row['acumulado_bi']:>17.1f} | {row['share_pct']:>9.1f}%")
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── E. Autossuficiência energética do Brasil ─────────────────────────────────
print("\n" + "=" * 65)
print("E) Autossuficiência energética nacional (petróleo)")
print("=" * 65)

try:
    prod_nac = lake.producao.nacional("petroleo", freq="YE", start="2010-01")
    imp = lake.comercio_exterior.serie_temporal("petroleo", "importacoes", freq="YE")
    exp = lake.comercio_exterior.serie_temporal("petroleo", "exportacoes", freq="YE")

    if not prod_nac.empty and not imp.empty:
        df_bal = (
            prod_nac.rename(columns={"volume": "producao"})
            .merge(imp.rename(columns={"volume": "importacao"}), on="periodo", how="left")
            .merge(exp.rename(columns={"volume": "exportacao"}), on="periodo", how="left")
            .fillna(0)
        )
        df_bal["consumo_aparente"] = df_bal["producao"] + df_bal["importacao"] - df_bal["exportacao"]
        df_bal["autossuficiencia_pct"] = (df_bal["producao"] / df_bal["consumo_aparente"] * 100).round(1)
        df_bal["exportacao_liq_m3"] = df_bal["exportacao"] - df_bal["importacao"]

        print(f"{'Período':<10} | {'Produção (Mm³)':>14} | {'Cons. Apar. (Mm³)':>17} | {'Autossuf. (%)':>13} | {'Export. Líq. (Mm³)':>18}")
        print("-" * 82)
        for _, row in df_bal.tail(10).iterrows():
            print(
                f"{str(row['periodo']):<10} | "
                f"{row['producao']/1e6:>14.2f} | "
                f"{row['consumo_aparente']/1e6:>17.2f} | "
                f"{row['autossuficiencia_pct']:>13.1f} | "
                f"{row['exportacao_liq_m3']/1e6:>18.2f}"
            )
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── F. Rodadas de licitação — bônus vs. royalties realizados ────────────────
print("\n" + "=" * 65)
print("F) Rodadas: bônus ofertado vs. royalties realizados por bacia")
print("=" * 65)

try:
    rodadas = lake.ep.rodadas(apenas_vencedoras=True)
    roy_campos = lake.participacoes.royalties(start="2010-01")

    if not rodadas.empty and not roy_campos.empty:
        # Royalties por bacia (proxy de rentabilidade realizada)
        roy_bacia = (
            roy_campos.groupby("campo")["valor_rs"]
            .sum().reset_index()
            .rename(columns={"valor_rs": "royalties_rs_acum"})
        )

        # Bônus por bloco (das rodadas)
        if "bonus_rs" in rodadas.columns and "bacia" in rodadas.columns:
            bonus_bacia = (
                rodadas.groupby("bacia")["bonus_rs"]
                .sum().reset_index()
                .sort_values("bonus_rs", ascending=False)
            )
            print("Bônus de assinatura por bacia (rodadas históricas):")
            print(bonus_bacia.head(8).to_string(index=False))
        else:
            print("Coluna bonus_rs ou bacia não encontrada — verifique estrutura de rodadas.csv")
except Exception as e:
    print(f"Dados insuficientes: {e}")

print("\n✓ Exemplo 5 concluído — análises E&P para investment banking")
