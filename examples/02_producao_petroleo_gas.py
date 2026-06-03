"""
Exemplo 2 — Análise de Produção de Petróleo e Gás (DS13/DS14)
=============================================================
Demonstra análises de produção nacional, por estado e por poço.
"""

from anp_lake import ANPDataLake

lake = ANPDataLake()

# ── 1. Produção nacional mensal de petróleo (últimos 5 anos) ─────────────────
producao_nacional = lake.producao.nacional(
    produto="petroleo",
    freq="ME",
    start="2020-01",
)
print("Produção nacional de petróleo (últimas 12 competências):")
print(producao_nacional.tail(12).to_string(index=False))

# ── 2. Ranking de estados produtores de petróleo em 2024 ─────────────────────
ranking_estados = lake.producao.ranking_estados(
    produto="petroleo",
    start="2024-01",
    end="2024-12",
    top_n=10,
)
print("\nRanking de estados — Petróleo (2024):")
print(ranking_estados.to_string(index=False))

# ── 3. Offshore vs onshore — participação do mar na produção ─────────────────
presal = lake.producao.presal_vs_total(start="2015-01")
print("\nEvolução Terra vs Mar (últimos 12 meses):")
print(presal.tail(12).to_string(index=False))

# ── 4. Produção de gás natural por estado (série anual) ──────────────────────
gas_anual = lake.producao.nacional(produto="gas_natural", freq="YE")
print("\nProdução de gás natural — série anual:")
print(gas_anual.to_string(index=False))

# ── 5. Produção de LGN (Líquido de Gás Natural) ──────────────────────────────
lgn = lake.producao.nacional(produto="lgn", freq="YE")
print("\nProdução de LGN (anual):")
print(lgn.to_string(index=False))

# ── 6. Gás disponível vs produção bruta (balanço do gás) ─────────────────────
bruto = lake.producao.nacional(produto="gas_natural", freq="YE")
disponivel = lake.producao.nacional(produto="gas_disponivel", freq="YE")
if not bruto.empty and not disponivel.empty:
    import pandas as pd
    balanco = bruto.rename(columns={"volume": "producao_bruta"}).merge(
        disponivel.rename(columns={"volume": "gas_disponivel"}),
        on="periodo",
        how="inner",
    )
    balanco["perda_reinjecao"] = balanco["producao_bruta"] - balanco["gas_disponivel"]
    balanco["pct_aproveitamento"] = (
        balanco["gas_disponivel"] / balanco["producao_bruta"] * 100
    ).round(2)
    print("\nBalanço do gás natural (anual):")
    print(balanco.to_string(index=False))

# ── 7. Produção por poço (se DS14 disponível) ────────────────────────────────
try:
    pocos_petrobras = lake.producao.por_poco(
        operador="PETROBRAS",
        start="2024-01",
        end="2024-06",
    )
    if not pocos_petrobras.empty:
        top_pocos = (
            pocos_petrobras.groupby("poco", observed=True)["oleo_bbl_d"]
            .mean()
            .nlargest(10)
            .reset_index()
            .rename(columns={"oleo_bbl_d": "media_bbl_d"})
        )
        print("\nTop 10 poços PETROBRAS por produção média (1S2024):")
        print(top_pocos.to_string(index=False))
except FileNotFoundError as e:
    print(f"\nDS14 não disponível: {e}")
