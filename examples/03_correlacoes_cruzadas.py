"""
Exemplo 3 — Correlações Cruzadas entre Datasets
================================================
Demonstra análises que cruzam múltiplos datasets para extrair
insights não disponíveis em nenhuma fonte isolada.

Análises incluídas:
  A) Produção nacional × preço ao consumidor
  B) Sazonalidade de vendas × preços
  C) Biocombustíveis: produção vs vendas (oferta vs demanda)
  D) Royalties × produção por estado (receita por barril)
  E) Qualidade dos combustíveis × bandeira (PMQC × DS01)
"""

import pandas as pd

from anp_lake import ANPDataLake

lake = ANPDataLake()

# ─── A. Produção nacional × preço ao consumidor ──────────────────────────────
print("=" * 60)
print("A) Produção nacional de petróleo vs preço da gasolina")
print("=" * 60)

try:
    producao = lake.producao.nacional("petroleo", freq="ME", start="2019-01")
    precos_nac = lake.precos.serie_temporal("GASOLINA C", freq="ME", start="2019-01")

    if not producao.empty and not precos_nac.empty:
        # alinha os períodos
        prod = producao.copy()
        prod["periodo_str"] = prod["periodo"].astype(str)
        prec = precos_nac.copy()
        prec["periodo_str"] = prec["periodo"].astype(str)

        merged = prod.merge(prec, on="periodo_str", suffixes=("_prod", "_preco"))
        merged = merged.rename(columns={
            "volume": "producao_m3",
            "preco_medio": "preco_gasolina",
        })

        corr = merged[["producao_m3", "preco_gasolina"]].corr().iloc[0, 1]
        print(f"Correlação produção × preço: {corr:.3f}")
        print("(negativa = maior produção → menor preço; positiva = ambos crescem)")
        print(merged[["periodo_str", "producao_m3", "preco_gasolina"]].tail(12).to_string(index=False))
except Exception as e:
    print(f"Dados insuficientes: {e}")

# ─── B. Sazonalidade de vendas × sazonalidade de preços ─────────────────────
print("\n" + "=" * 60)
print("B) Sazonalidade: vendas vs preços de diesel")
print("=" * 60)

try:
    sazon_vendas = lake.vendas.sazonalidade("ÓLEO DIESEL")
    sazon_precos_df = lake.precos.get(produto="ÓLEO DIESEL S10")
    if not sazon_precos_df.empty and "data_coleta" in sazon_precos_df.columns:
        sazon_precos_df["mes"] = sazon_precos_df["data_coleta"].dt.month
        sazon_precos = (
            sazon_precos_df.groupby("mes")["preco_venda"]
            .mean()
            .reset_index()
            .rename(columns={"preco_venda": "preco_medio_mes"})
        )

        if not sazon_vendas.empty:
            sazon_combined = sazon_vendas.merge(sazon_precos, on="mes")
            sazon_combined.columns = ["mes", "indice_venda", "media_mensal", "preco_medio"]
            print(sazon_combined[["mes", "indice_venda", "preco_medio"]].to_string(index=False))
            corr_sv = sazon_combined["indice_venda"].corr(sazon_combined["preco_medio"])
            print(f"\nCorrelação sazonalidade vendas × preço: {corr_sv:.3f}")
except Exception as e:
    print(f"Dados insuficientes: {e}")

# ─── C. Biocombustíveis: produção vs vendas ───────────────────────────────────
print("\n" + "=" * 60)
print("C) Biodiesel — produção vs vendas (oferta × demanda)")
print("=" * 60)

try:
    producao_bio = lake.biocombustiveis.serie_nacional("BIODIESEL", freq="YE")
    vendas_bio = lake.vendas.get(produto="BIODIESEL")

    if not producao_bio.empty and not vendas_bio.empty:
        vendas_anual = (
            vendas_bio.groupby("ano", observed=False)["vendas_m3"]
            .sum()
            .reset_index()
        )
        producao_bio["ano"] = producao_bio["periodo"].dt.year
        balance = producao_bio[["ano", "volume_m3"]].merge(
            vendas_anual, on="ano", how="inner"
        )
        balance["saldo_m3"] = balance["volume_m3"] - balance["vendas_m3"]
        balance["cobertura_pct"] = (balance["volume_m3"] / balance["vendas_m3"] * 100).round(1)
        print("Ano | Produção (m³) | Vendas (m³) | Cobertura (%)")
        print(balance.rename(columns={
            "volume_m3": "producao_m3",
        }).to_string(index=False))
except Exception as e:
    print(f"Dados insuficientes: {e}")

# ─── D. Royalties × produção por estado ──────────────────────────────────────
print("\n" + "=" * 60)
print("D) Receita de royalties por m³ produzido (por estado, 2023)")
print("=" * 60)

try:
    roy = lake.participacoes.royalties(start="2023-01", end="2023-12")
    prod_estado = lake.producao.por_estado("petroleo", start="2023-01", end="2023-12")

    if not roy.empty and not prod_estado.empty:
        roy_uf = (
            roy.groupby("uf", observed=True)["valor_rs"]
            .sum().reset_index()
            .rename(columns={"valor_rs": "royalties_rs"})
        )
        prod_uf = (
            prod_estado.groupby("uf", observed=True)["volume"]
            .sum().reset_index()
            .rename(columns={"volume": "producao_m3"})
        )
        merged = roy_uf.merge(prod_uf, on="uf")
        merged["royalty_por_m3"] = (merged["royalties_rs"] / merged["producao_m3"]).round(2)
        print(merged.sort_values("royalties_rs", ascending=False).to_string(index=False))
except Exception as e:
    print(f"Dados insuficientes: {e}")

# ─── E. PMQC × Preços: conformidade vs preço por bandeira ────────────────────
print("\n" + "=" * 60)
print("E) Qualidade vs preço — bandeiras com maior conformidade cobram mais?")
print("=" * 60)

try:
    conformidade = lake.pmqc.ranking_bandeiras("GASOLINA C", start="2023-01", end="2024-12")
    precos_bandeira = lake.precos.ranking_bandeiras("GASOLINA C", start="2023-01", end="2024-12", top_n=50)

    if not conformidade.empty and not precos_bandeira.empty:
        merged = conformidade.merge(
            precos_bandeira[["bandeira", "preco_medio"]],
            on="bandeira",
            how="inner",
        )
        corr = merged["taxa_conformidade_pct"].corr(merged["preco_medio"])
        print(f"Correlação conformidade × preço médio: {corr:.3f}")
        print("(positiva = bandeiras de maior qualidade cobram mais)")
        print(merged.sort_values("taxa_conformidade_pct", ascending=False).head(10).to_string(index=False))
except Exception as e:
    print(f"Dados insuficientes: {e}")
