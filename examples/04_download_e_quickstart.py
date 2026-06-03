"""
Exemplo 4 — Download e Quickstart
==================================
Como baixar os datasets e fazer uma primeira análise rapidamente.
"""

from anp_lake import ANPDataLake

lake = ANPDataLake()

# ── 1. Ver o status do data lake (o que já foi baixado) ──────────────────────
print("Status do Data Lake:")
for reader, info in lake.status().items():
    status = "✓" if info["tem_dados"] else "✗"
    print(f"  [{status}] {reader:20s} — {info['arquivos']} arquivo(s)")

# ── 2. Listar recursos disponíveis remotamente antes de baixar ───────────────
print("\nRecursos disponíveis para DS13 (Produção por Estado):")
recursos = lake.list_remote_resources(
    "producao-de-petroleo-e-gas-natural-por-estado-e-localizacao"
)
for r in recursos:
    print(f"  {r['format']:6s} | {r['name']}")

# ── 3. Baixar um dataset específico ──────────────────────────────────────────
print("\nBaixando DS13...")
arquivos = lake.download(
    "producao-de-petroleo-e-gas-natural-por-estado-e-localizacao"
)
print(f"  {len(arquivos)} arquivo(s) baixado(s)")

# ── 4. Baixar múltiplos datasets de uma vez ───────────────────────────────────
DATASETS_ESSENCIAIS = [
    "serie-historica-de-precos-de-combustiveis-e-de-glp",
    "producao-de-petroleo-e-gas-natural-por-estado-e-localizacao",
    "vendas-de-derivados-de-petroleo-e-biocombustiveis",
    "producao-de-biocombustiveis",
    "participacoes-governamentais",
]

print("\nBaixando datasets essenciais...")
resultados = lake.download_all(datasets=DATASETS_ESSENCIAIS, skip_existing=True)
total = sum(len(v) for v in resultados.values())
print(f"  Total: {total} arquivo(s) baixado(s)")

# ── 5. Primeira análise após download ────────────────────────────────────────
print("\n--- Primeira análise ---")

# produção nacional acumulada dos últimos 3 anos
prod = lake.producao.nacional("petroleo", freq="YE", start="2022-01")
if not prod.empty:
    print("\nProdução nacional de petróleo (últimos 3 anos):")
    print(prod.to_string(index=False))

# preço médio de gasolina nas capitais
preco_capitais = lake.precos.get(
    produto="GASOLINA C",
    municipio=["São Paulo", "Rio de Janeiro", "Brasília", "Salvador", "Fortaleza"],
    start="2025-01-01",
)
if not preco_capitais.empty:
    por_cidade = (
        preco_capitais.groupby("municipio")["preco_venda"]
        .mean()
        .round(3)
        .sort_values()
        .reset_index()
    )
    print("\nPreço médio da gasolina C nas capitais (2025):")
    print(por_cidade.to_string(index=False))
