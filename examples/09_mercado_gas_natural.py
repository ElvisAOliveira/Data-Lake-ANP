"""
Exemplo 9 — Mercado de Gás Natural e Análise de Bioenergia
===========================================================
Análises do mercado de gás natural, biocombustíveis e
transição energética a partir de múltiplos datasets ANP.

  A) Comercialização de gás natural — preços e volumes por segmento
  B) Biocombustíveis: oferta vs. demanda (produção × vendas)
  C) Mandato de biodiesel — impacto na composição da demanda de diesel
  D) Penetração do etanol no mercado de gasolina (flex-fuel economics)
  E) Causalidade de Granger: biodiesel produção → consumo de diesel
  F) Análise de tendência: transição energética nos transportes
"""

import warnings
import numpy as np
import pandas as pd

from anp_lake import ANPDataLake

lake = ANPDataLake()


# ─── A. Comercialização de gás natural por segmento ──────────────────────────
print("=" * 65)
print("A) Comercialização de gás natural por segmento de mercado")
print("=" * 65)

try:
    # DS22 — três arquivos CSV de segmentos de mercado
    import os
    gas_dir = "data/02_producao_logistica/22_comercializacao_gas_natural"
    if os.path.isdir(gas_dir):
        for arquivo, descricao in [
            ("distribuidoras-consumidores-livres.csv", "Distribuidoras e Consumidores Livres"),
            ("vendas-entre-produtores.csv",            "Entre Produtores (gás rico)"),
            ("vendas-aos-comercializadores.csv",       "Entre Comercializadores"),
        ]:
            caminho = os.path.join(gas_dir, arquivo)
            if os.path.exists(caminho):
                from anp_lake.utils.io import read_anp_csv
                df = read_anp_csv(caminho)
                print(f"\n{descricao}: {len(df)} registros, colunas: {list(df.columns)}")
                print(df.tail(3).to_string())
    else:
        print("Dados DS22 não disponíveis localmente. Use lake.download('comercializacao-de-gas-natural')")
        print("\nEstrutura esperada dos 3 segmentos de mercado:")
        print("  1. Distribuidoras/Consumidores Livres: Volume (1.000 m³), Preço Médio (R$/1.000 m³)")
        print("  2. Entre Produtores (gás rico): Volume, Preço")
        print("  3. Entre Comercializadores (gás processado): Volume, Preço")
except Exception as e:
    print(f"Erro ao acessar DS22: {e}")


# ─── B. Biocombustíveis: oferta vs. demanda ───────────────────────────────────
print("\n" + "=" * 65)
print("B) Biodiesel: produção (DS16) vs. vendas B100 (DS17)")
print("=" * 65)

try:
    prod_bio = lake.biocombustiveis.serie_nacional(produto="BIODIESEL", freq="YE")
    vend_bio = lake.vendas.get(produto="BIODIESEL B100", start="2005-01")

    if not prod_bio.empty:
        print("Produção anual de biodiesel:")
        print(prod_bio.rename(columns={"volume_m3": "producao_m3"}).tail(10).to_string(index=False))

    if not vend_bio.empty:
        vend_anual = (
            vend_bio.assign(ano=vend_bio["data"].dt.year)
            .groupby("ano")["vendas_m3"].sum()
            .reset_index()
            .rename(columns={"vendas_m3": "vendas_m3"})
        )
        print("\nVendas anuais de biodiesel B100:")
        print(vend_anual.tail(10).to_string(index=False))

    if not prod_bio.empty and not vend_bio.empty:
        # Merge produção × vendas
        prod_anual = prod_bio.copy()
        prod_anual["ano"] = prod_anual["periodo"].apply(lambda p: p.year if hasattr(p, "year") else int(str(p)[:4]))
        vend_anual2 = vend_bio.assign(ano=vend_bio["data"].dt.year).groupby("ano")["vendas_m3"].sum().reset_index()
        merged = prod_anual.merge(vend_anual2, on="ano", how="inner")
        merged["excedente_pct"] = (merged["volume_m3"] - merged["vendas_m3"]) / merged["vendas_m3"] * 100
        print("\nBalanço oferta-demanda de biodiesel (%excedente = produção/vendas - 1):")
        print(merged[["ano", "volume_m3", "vendas_m3", "excedente_pct"]].tail(8).to_string(index=False))

except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── C. Mandato de biodiesel — impacto no consumo de diesel ──────────────────
print("\n" + "=" * 65)
print("C) Mandato de biodiesel — evolução da mistura e consumo total")
print("=" * 65)

try:
    diesel_vendas = lake.vendas.get(produto="ÓLEO DIESEL", start="2005-01")

    # Mandatos de biodiesel no Brasil (% de biodiesel na mistura diesel)
    mandatos = {
        2008: 2, 2009: 3, 2010: 5, 2014: 7, 2015: 8,
        2016: 8, 2017: 8, 2018: 8, 2019: 10, 2020: 12,
        2021: 13, 2022: 12, 2023: 14, 2024: 14, 2025: 15,
    }

    if not diesel_vendas.empty:
        diesel_anual = (
            diesel_vendas.assign(ano=diesel_vendas["data"].dt.year)
            .groupby("ano")["vendas_m3"].sum()
            .reset_index()
        )
        diesel_anual["mandato_pct"] = diesel_anual["ano"].map(mandatos).fillna(0)
        diesel_anual["biodiesel_embutido_m3"] = (
            diesel_anual["vendas_m3"] * diesel_anual["mandato_pct"] / 100
        ).round(0)
        diesel_anual["diesel_puro_m3"] = (
            diesel_anual["vendas_m3"] - diesel_anual["biodiesel_embutido_m3"]
        )

        print("Impacto do mandato de biodiesel no mercado de diesel:")
        print(f"{'Ano':>4} | {'Vendas total (Mm³)':>18} | {'Mandato (%)':>11} | {'Biodiesel embutido (Mm³)':>24}")
        print("-" * 68)
        for _, row in diesel_anual[diesel_anual["ano"] >= 2010].iterrows():
            print(
                f"{int(row['ano']):>4} | "
                f"{row['vendas_m3']/1e6:>18.2f} | "
                f"{row['mandato_pct']:>11.0f} | "
                f"{row['biodiesel_embutido_m3']/1e6:>24.2f}"
            )
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── D. Economia do flex-fuel — etanol vs. gasolina ──────────────────────────
print("\n" + "=" * 65)
print("D) Economia do flex-fuel — ponto de paridade etanol/gasolina")
print("=" * 65)

try:
    df_gasolina = lake.precos.serie_temporal("GASOLINA C", freq="ME", start="2015-01")
    df_etanol   = lake.precos.serie_temporal("ETANOL HIDRATADO", freq="ME", start="2015-01")

    if not df_gasolina.empty and not df_etanol.empty:
        prec_g = df_gasolina.set_index("periodo")["preco_medio"].rename("gasolina")
        prec_e = df_etanol.set_index("periodo")["preco_medio"].rename("etanol")

        df_paridade = pd.concat([prec_g, prec_e], axis=1).dropna()
        # Paridade: etanol vale a pena se razão < 0.70 (eficiência do motor)
        df_paridade["razao"] = df_paridade["etanol"] / df_paridade["gasolina"]
        df_paridade["recomendacao"] = df_paridade["razao"].apply(
            lambda r: "ETANOL" if r < 0.70 else "GASOLINA"
        )

        pct_etanol = (df_paridade["recomendacao"] == "ETANOL").mean() * 100
        print(f"Períodos em que etanol foi vantajoso: {pct_etanol:.1f}% dos meses")
        print(f"\nÚltimos 12 meses — razão etanol/gasolina (limiar: 0.70):")
        print(f"{'Período':<12} | {'Gasolina (R$/L)':>15} | {'Etanol (R$/L)':>13} | {'Razão':>6} | {'Recomendação':>12}")
        print("-" * 68)
        for periodo, row in df_paridade.tail(12).iterrows():
            print(
                f"{str(periodo):<12} | {row['gasolina']:>15.3f} | "
                f"{row['etanol']:>13.3f} | {row['razao']:>6.3f} | {row['recomendacao']:>12}"
            )
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── E. Causalidade de Granger: biodiesel → diesel ───────────────────────────
print("\n" + "=" * 65)
print("E) Causalidade de Granger: produção de biodiesel → vendas de diesel")
print("=" * 65)

try:
    from statsmodels.tsa.stattools import grangercausalitytests

    prod_bio_mes = lake.biocombustiveis.serie_nacional("BIODIESEL", freq="ME")
    diesel_mes   = lake.vendas.get(produto="ÓLEO DIESEL", start="2010-01")

    if not prod_bio_mes.empty and not diesel_mes.empty:
        diesel_agg = diesel_mes.groupby("data")["vendas_m3"].sum().reset_index()
        diesel_agg["periodo_str"] = diesel_agg["data"].dt.to_period("M").astype(str)
        bio_agg = prod_bio_mes.assign(periodo_str=prod_bio_mes["periodo"].astype(str))

        df_g = (
            bio_agg[["periodo_str", "volume_m3"]]
            .merge(diesel_agg[["periodo_str", "vendas_m3"]], on="periodo_str")
            .dropna()
        )

        if len(df_g) >= 24:
            data_granger = df_g[["vendas_m3", "volume_m3"]].values

            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                resultados = grangercausalitytests(data_granger, maxlag=6, verbose=False)

            print("Teste de Granger: produção de biodiesel → vendas de diesel")
            print(f"{'Lag':>4} | {'F-stat':>8} | {'p-valor':>8} | {'Significância':>13}")
            print("-" * 45)
            for lag, res in resultados.items():
                f_stat = res[0]["ssr_ftest"][0]
                p_val  = res[0]["ssr_ftest"][1]
                sig    = "***" if p_val < 0.01 else ("**" if p_val < 0.05 else ("*" if p_val < 0.10 else "n.s."))
                print(f"{lag:>4} | {f_stat:>8.3f} | {p_val:>8.4f} | {sig:>13}")

            print("\n***: p<0.01 | **: p<0.05 | *: p<0.10 | n.s.: não significativo")
        else:
            print("Dados insuficientes para o teste (mínimo: 24 observações)")

except ImportError:
    print("Instalar: pip install statsmodels")
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── F. Tendência de transição energética ─────────────────────────────────────
print("\n" + "=" * 65)
print("F) Tendência: participação de renováveis no mercado de combustíveis")
print("=" * 65)

try:
    inicio = "2010-01"
    produtos_combustivel = {
        "GASOLINA C":       "Fóssil",
        "ÓLEO DIESEL":      "Fóssil",
        "ETANOL HIDRATADO": "Renovável",
        "GNV":              "Gás",
    }

    dfs = {}
    for produto, tipo in produtos_combustivel.items():
        df = lake.vendas.get(produto=produto, start=inicio)
        if not df.empty and "vendas_m3" in df.columns:
            anual = (
                df.assign(ano=df["data"].dt.year)
                .groupby("ano")["vendas_m3"].sum()
            )
            dfs[produto] = anual

    if dfs:
        df_mix = pd.DataFrame(dfs).dropna(how="all").fillna(0)
        df_mix["total"] = df_mix.sum(axis=1)
        df_shares = (df_mix.div(df_mix["total"], axis=0).drop(columns="total") * 100).round(1)

        print("Participação no mercado de combustíveis veiculares (%):")
        print(f"{'Ano':>4}", end="")
        for col in df_shares.columns:
            print(f" | {col[:10]:>12}", end="")
        print()
        print("-" * (6 + 16 * len(df_shares.columns)))

        for ano, row in df_shares.iterrows():
            print(f"{int(ano):>4}", end="")
            for col in df_shares.columns:
                print(f" | {row[col]:>12.1f}", end="")
            print()

        # Tendência de etanol
        if "ETANOL HIDRATADO" in df_shares.columns:
            share_etanol = df_shares["ETANOL HIDRATADO"].dropna()
            if len(share_etanol) >= 5:
                t = np.arange(len(share_etanol))
                coef = np.polyfit(t, share_etanol.values, 1)
                print(f"\nTendência de participação do etanol: {coef[0]:+.2f} p.p./ano")
                if coef[0] > 0:
                    print("→ Penetração crescente do etanol (positivo para mandato de biocombustíveis)")
                else:
                    print("→ Queda na participação do etanol (substitução por gasolina ou diesel)")

except Exception as e:
    print(f"Dados insuficientes: {e}")

print("\n✓ Exemplo 9 concluído — mercado de gás natural, bioenergia e transição energética")
