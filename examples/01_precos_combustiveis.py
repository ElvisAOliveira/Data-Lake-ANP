"""
Exemplo 1 — Análise de Preços de Combustíveis (DS01)
=====================================================
Demonstra as principais análises disponíveis com a série histórica
de preços semanais de postos revendedores.
"""

from anp_lake import ANPDataLake

lake = ANPDataLake()

# ── 1. Preço médio de gasolina C por estado em 2024 ─────────────────────────
media_estados = lake.precos.media_por_estado(
    produto="GASOLINA C",
    start="2024-01-01",
    end="2024-12-31",
)
print("Preço médio de Gasolina C por estado (2024):")
print(media_estados.to_string(index=False))

# ── 2. Série temporal mensal do diesel S10 no Brasil ─────────────────────────
serie_diesel = lake.precos.serie_temporal(
    produto="ÓLEO DIESEL S10",
    freq="ME",
    start="2020-01-01",
)
print("\nEvolução mensal — Diesel S10 (nacional):")
print(serie_diesel.tail(12).to_string(index=False))

# ── 3. Comparação regional: preço da gasolina C em jan/2025 ──────────────────
gasolina_regioes = lake.precos.get(
    produto="GASOLINA C",
    start="2025-01-01",
    end="2025-01-31",
)
if not gasolina_regioes.empty:
    por_regiao = (
        gasolina_regioes.groupby("regiao", observed=True)["preco_venda"]
        .agg(media="mean", min="min", max="max")
        .round(3)
        .reset_index()
        .sort_values("media")
    )
    print("\nPreço da gasolina C por região (jan/2025):")
    print(por_regiao.to_string(index=False))

# ── 4. Top 10 bandeiras mais baratas em SP ────────────────────────────────────
ranking = lake.precos.ranking_bandeiras(
    produto="GASOLINA C",
    uf="SP",
    start="2024-01-01",
    end="2024-12-31",
    top_n=10,
)
print("\nTop 10 bandeiras — menor preço médio Gasolina C em SP (2024):")
print(ranking.to_string(index=False))

# ── 5. Spread de preço diesel por estado (amplitude max-min) ─────────────────
spread = lake.precos.spread_por_produto(start="2024-01-01", end="2024-12-31")
diesel_spread = spread[spread["produto"] == "ÓLEO DIESEL S10"].head(10)
print("\nEstados com maior spread de preço — Diesel S10 (2024):")
print(diesel_spread.to_string(index=False))

# ── 6. Margem bruta média por produto ────────────────────────────────────────
df_todos = lake.precos.get(start="2024-01-01", end="2024-06-30")
if not df_todos.empty and "margem_bruta" in df_todos.columns:
    margem = (
        df_todos.groupby("produto", observed=True)["margem_bruta"]
        .mean()
        .reset_index()
        .sort_values("margem_bruta", ascending=False)
        .round(4)
    )
    print("\nMargem bruta média por produto (1S2024):")
    print(margem.to_string(index=False))
