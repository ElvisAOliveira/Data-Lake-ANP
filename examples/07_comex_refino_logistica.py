"""
Exemplo 7 — Comércio Exterior, Refino e Logística
==================================================
Análises dos fluxos de importação/exportação, eficiência de refino
e infraestrutura logística.

  A) Balanço comercial de petróleo e derivados (2000–atual)
  B) Principais parceiros comerciais por produto
  C) Mix de derivados por refinaria — análise de complexidade
  D) Tendência de importação de derivados vs. capacidade de refino
  E) Sazonalidade de vendas por produto (DS17 — não DS18)
  F) Proxy de margem de refino (crack spread doméstico)
"""

import numpy as np
import pandas as pd

from anp_lake import ANPDataLake

lake = ANPDataLake()


# ─── A. Balanço comercial petróleo e derivados ───────────────────────────────
print("=" * 65)
print("A) Balanço comercial — petróleo e derivados (anual)")
print("=" * 65)

try:
    for produto in ("petroleo", "derivados"):
        balanca = lake.comercio_exterior.balanca_comercial(produto=produto, freq="YE")
        if balanca.empty:
            continue
        print(f"\n{produto.upper()}:")
        print(f"{'Período':<10} | {'Import. (Mm³)':>13} | {'Export. (Mm³)':>13} | {'Saldo (Mm³)':>11} | {'Cobertura (%)':>13}")
        print("-" * 68)
        for _, row in balanca.tail(12).iterrows():
            cobertura = f"{row['cobertura_pct']:.1f}%" if pd.notna(row.get("cobertura_pct")) else "—"
            print(
                f"{str(row['periodo']):<10} | "
                f"{row['importacoes']/1e6:>13.2f} | "
                f"{row['exportacoes']/1e6:>13.2f} | "
                f"{row['saldo']/1e6:>11.2f} | "
                f"{cobertura:>13}"
            )
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── B. Principais parceiros comerciais ──────────────────────────────────────
print("\n" + "=" * 65)
print("B) Principais parceiros comerciais (importação de petróleo)")
print("=" * 65)

try:
    parceiros = lake.comercio_exterior.principais_parceiros(
        produto="petroleo", tipo="importacoes", start="2020-01", top_n=12
    )
    if not parceiros.empty:
        print(f"{'Rank':>4} | {'País':<30} | {'Volume total (Mm³)':>18} | {'Share (%)':>9}")
        print("-" * 70)
        for _, row in parceiros.iterrows():
            bar = "█" * int(row["share_pct"] / 2)
            print(
                f"{int(row['rank']):>4} | {str(row['pais']):<30} | "
                f"{row['volume_total']/1e6:>18.2f} | "
                f"{row['share_pct']:>9.1f}% {bar}"
            )
except Exception as e:
    print(f"Dados insuficientes: {e}")

# Exportações
try:
    exp_parceiros = lake.comercio_exterior.principais_parceiros(
        produto="petroleo", tipo="exportacoes", start="2020-01", top_n=8
    )
    if not exp_parceiros.empty:
        print("\nPrincipais destinos de exportação de petróleo (2020–):")
        print(exp_parceiros[["rank", "pais", "volume_total", "share_pct"]].to_string(index=False))
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── C. Mix de derivados por refinaria ───────────────────────────────────────
print("\n" + "=" * 65)
print("C) Mix de derivados por refinaria (último ano disponível)")
print("=" * 65)

try:
    ranking = lake.processamento.ranking_refinarias(top_n=8)
    if not ranking.empty:
        print("Ranking de refinarias por volume total de derivados:")
        print(ranking.to_string(index=False))

    # Mix da REPLAN (maior refinaria do Brasil)
    print("\nMix de derivados — REPLAN (se disponível):")
    for refinaria in ["REPLAN", "REDUC", "RLAM", "REPAR"]:
        mix = lake.processamento.mix_de_derivados(refinaria=refinaria)
        if not mix.empty:
            print(f"\n{refinaria}:")
            top5 = mix.head(5)
            for _, row in top5.iterrows():
                bar = "█" * int(row["share_pct"] / 2)
                print(f"  {str(row['produto']):<25}: {row['share_pct']:>5.1f}% {bar}")
            break
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── D. Importação de derivados vs. produção nacional ────────────────────────
print("\n" + "=" * 65)
print("D) Dependência de importação de derivados vs. produção de refino")
print("=" * 65)

try:
    imp_deriv = lake.comercio_exterior.serie_temporal("derivados", "importacoes", freq="YE")
    producao_refino = lake.processamento.nacional(freq="YE")

    if not imp_deriv.empty and not producao_refino.empty:
        imp_anual = (
            imp_deriv.rename(columns={"volume": "importacao_m3"})
            .assign(periodo_str=lambda x: x["periodo"].astype(str))
        )
        prod_anual = (
            producao_refino.groupby("periodo")["volume_m3"]
            .sum().reset_index()
            .assign(periodo_str=lambda x: x["periodo"].astype(str))
        )

        merged = imp_anual.merge(prod_anual, on="periodo_str", how="inner")
        merged["dep_importacao_pct"] = (
            merged["importacao_m3"] / (merged["importacao_m3"] + merged["volume_m3"]) * 100
        ).round(1)

        print(f"{'Período':<10} | {'Import. Deriv. (Mm³)':>20} | {'Prod. Refino (Mm³)':>18} | {'Dep. Import. (%)':>16}")
        print("-" * 72)
        for _, row in merged.tail(10).iterrows():
            print(
                f"{row['periodo_str']:<10} | "
                f"{row['importacao_m3']/1e6:>20.2f} | "
                f"{row['volume_m3']/1e6:>18.2f} | "
                f"{row['dep_importacao_pct']:>16.1f}%"
            )
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── E. Sazonalidade de vendas e distribuição ─────────────────────────────────
print("\n" + "=" * 65)
print("E) Sazonalidade de vendas por produto (DS17)")
print("   Nota: DS18 (movimentação) NÃO é demanda — tem dupla contagem.")
print("   Use DS17 (vendas) para análises de consumo e market share.")
print("=" * 65)

try:
    produtos_sazon = ["GASOLINA C", "ÓLEO DIESEL", "GLP"]
    for produto in produtos_sazon:
        sazon = lake.vendas.sazonalidade(produto)
        if sazon.empty:
            continue
        print(f"\n{produto} — índice sazonal por mês (1.00 = média anual):")
        meses_nome = ["Jan","Fev","Mar","Abr","Mai","Jun","Jul","Ago","Set","Out","Nov","Dez"]
        if "mes" in sazon.columns and "indice_sazonal" in sazon.columns:
            for _, row in sazon.iterrows():
                m = int(row["mes"])
                idx = row["indice_sazonal"]
                bar = "█" * int(idx * 15)
                sinal = "↑" if idx > 1.03 else ("↓" if idx < 0.97 else "—")
                print(f"  {meses_nome[m-1]}: {idx:.3f} {sinal} {bar}")
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── F. Proxy de crack spread doméstico ──────────────────────────────────────
print("\n" + "=" * 65)
print("F) Proxy de crack spread — preço varejo vs. custo de importação")
print("=" * 65)

try:
    preco_varejo = lake.precos.serie_temporal("GASOLINA C", freq="ME", start="2015-01")
    imp_petroleo = lake.comercio_exterior.balanca_comercial("petroleo", freq="ME", start="2015-01")

    if not preco_varejo.empty and not imp_petroleo.empty:
        prec = preco_varejo.assign(periodo_str=lambda x: x["periodo"].astype(str))
        imp  = imp_petroleo.assign(periodo_str=lambda x: x["periodo"].astype(str))
        merged = prec.merge(imp, on="periodo_str", how="inner")

        # Normalizar em índice base 100 = jan/2015
        if len(merged) > 0:
            merged["idx_preco"] = merged["preco_medio"] / merged["preco_medio"].iloc[0] * 100
            merged["idx_import"] = merged["importacoes"] / (merged["importacoes"].iloc[0] + 1) * 100

            corr = merged["idx_preco"].corr(merged["idx_import"])
            print(f"Correlação índice preço varejo × volume importação: {corr:.3f}")
            print("\nÚltimos 12 períodos (índice base 100 = início da série):")
            print(merged[["periodo_str", "idx_preco", "idx_import"]].tail(12).to_string(index=False))

        print("\nNota: Crack spread real requer preço CIF de importação (fonte: MDIC/ComexStat).")
        print("Este proxy usa volume de importação como indicador de pressão de custo de insumo.")
except Exception as e:
    print(f"Dados insuficientes: {e}")

print("\n✓ Exemplo 7 concluído — análise de comércio exterior, refino e logística")
