# Data Lake ANP

SDK Python para acesso aos **42 datasets abertos** da Agência Nacional do Petróleo, Gás Natural e Biocombustíveis (ANP), publicados no [dados.gov.br](https://dados.gov.br/dados/organizacoes/visualizar/agencia-nacional-do-petroleo-gas-natural-e-biocombustiveis-anp).

## Instalação

```bash
pip install -e .                  # core (pandas, requests, chardet)
pip install -e ".[ml]"            # + scikit-learn, xgboost, statsmodels, scipy
pip install -e ".[viz]"           # + matplotlib, seaborn, plotly
pip install -e ".[all]"           # tudo, incluindo TensorFlow e GeoPandas
```

## Uso rápido

```python
from anp_lake import ANPDataLake

lake = ANPDataLake()   # usa ./data como diretório raiz

# ── Download ──────────────────────────────────────────────────────────────────
lake.download("producao-de-petroleo-e-gas-natural-por-estado-e-localizacao")
lake.download_all()    # todos os 42 datasets

# ── Preços (DS01) ─────────────────────────────────────────────────────────────
df    = lake.precos.get(produto="GASOLINA C", uf="SP", start="2023-01")
media = lake.precos.media_por_estado("GASOLINA C", start="2024-01")
serie = lake.precos.serie_temporal("ÓLEO DIESEL S10", freq="ME")

# ── Produção (DS13/DS14) ──────────────────────────────────────────────────────
serie  = lake.producao.nacional(produto="petroleo", freq="YE")
ranking= lake.producao.ranking_estados(start="2024-01")
pocos  = lake.producao.por_poco(bacia="Campos", start="2020-01")

# ── Vendas (DS17) ─────────────────────────────────────────────────────────────
share  = lake.vendas.market_share(start="2024-01", end="2024-12")
sazon  = lake.vendas.sazonalidade("ÓLEO DIESEL")

# ── Biocombustíveis (DS16) ────────────────────────────────────────────────────
bio    = lake.biocombustiveis.serie_nacional(produto="BIODIESEL")

# ── Participações Governamentais (DS32) ───────────────────────────────────────
top    = lake.participacoes.ranking_campos(top_n=20, ano=2023)

# ── E&P (DS23–DS31/DS33/DS39) ────────────────────────────────────────────────
blocos = lake.ep.blocos_ativos(bacia="Santos")
inc    = lake.ep.incidentes(start="2020-01")
cl     = lake.ep.conteudo_local(operador="PETROBRAS")

# ── Qualidade — PMQC (DS09) ───────────────────────────────────────────────────
conf   = lake.pmqc.taxa_conformidade_por_estado("GASOLINA C")

# ── Processamento de Petróleo (DS15) ─────────────────────────────────────────
mix    = lake.processamento.mix_de_derivados()
rank_r = lake.processamento.ranking_refinarias(ano=2024)

# ── Comércio Exterior (DS21) ──────────────────────────────────────────────────
bal    = lake.comercio_exterior.balanca_comercial("petroleo")

# ── Gás Natural (DS20/DS22/DS34) ─────────────────────────────────────────────
mov    = lake.gas.movimentacao(start="2020-01")
com    = lake.gas.comercializacao(segmento="distribuidoras")
spread = lake.gas.spread_segmentos()

# ── Logística (DS06/DS07/DS18/DS19) ──────────────────────────────────────────
doc    = lake.logistica.days_of_cover(produto="ÓLEO DIESEL")
aqua   = lake.logistica.aquaviario(start="2023-01")

# ── Fiscalização (DS02/DS08) ──────────────────────────────────────────────────
aut    = lake.fiscalizacao.autuacoes(uf="SP", start="2020-01")
risco  = lake.fiscalizacao.perfil_risco(cnpj="00.000.000/0001-00")

# ── Cadastros (DS03/DS04/DS05/DS12) ──────────────────────────────────────────
rev    = lake.cadastros.revendedores(uf="RJ", apenas_ativas=True)
dist   = lake.cadastros.distribuidores(produto="GASOLINA")

# ── Lubrificantes (DS10/DS11) ─────────────────────────────────────────────────
pml    = lake.lubrificantes.pml(produto="ÓLEO DE MOTOR", conformidade="NC")
reg    = lake.lubrificantes.registro(apenas_ativos=True)

# ── Dados Técnicos BDEP (DS35–DS38) ──────────────────────────────────────────
pocos_pub = lake.dados_tecnicos.pocos_publicos(bacia="Campos")
amostras  = lake.dados_tecnicos.amostras(tipo="rocha", start="2015-01")

# ── Pesquisa e Anuário (DS40/DS41/DS42) ──────────────────────────────────────
pd_i   = lake.pesquisa.obrigacoes_pdi(start="2020-01")
anua   = lake.pesquisa.anuario_tabela(edicao=2024, tabela="producao")
```

## Módulo de Métricas (`anp_lake.metrics`)

Funções puras prontas para modelos financeiros, due diligence e valuation:

```python
from anp_lake.metrics import (
    cagr, hhi, price_volatility, demand_elasticity,  # mercado e competição
    decline_fit, pv10,                                # produção E&P
    royalty_yield, fiscal_breakeven,                  # fiscalidade
    crack_spread_321, import_dependency,              # refino e comex
    storage_utilization,                              # logística
)

# exemplos
print(f"CAGR produção: {cagr(lake.producao.nacional('petroleo')):.1%}")

resultado = hhi(lake.producao.por_poco(start="2023-01", end="2023-12"),
                group_col="operador", value_col="oleo_bbl_d")
# → {'hhi': 4812, 'classificacao': 'Altamente concentrado', 'cr4_pct': 91.2}

params = decline_fit(df_campo, volume_col="oleo_bbl_d")
valor  = pv10(params, price_usd=75, royalty_rate=0.20, opex_usd_bbl=12)
# → {'pv10_usd': 2_840_000_000, 'breakeven_usd_bbl': 15.0}

df_ry  = royalty_yield(lake.participacoes.royalties(), lake.producao.get(), brent_usd=75)
cs     = crack_spread_321(lake.processamento.mix_de_derivados(), price_crude_usd=70)
```

## Camada de análise (correlação e ML multi-dataset)

Para correlacionar séries entre datasets e montar features de ML sem reescrever a
cola de alinhamento de período/merge:

```python
from anp_lake import ANPDataLake, analysis

lake = ANPDataLake()

cat   = lake.catalog()                              # menu machine-readable de séries
panel = lake.build_panel(                           # painel mensal alinhado
    ["precos.gasolina_c", "vendas.gasolina_c", "producao.petroleo"],
    freq="M", start="2015-01",
)
corr  = analysis.correlation_matrix(panel)          # matriz de correlação
ll    = analysis.lead_lag_corr(panel, target="vendas_gasolina_c", max_lag=12)
feats = analysis.ts_features(panel["vendas_gasolina_c"].dropna(), trend=True)
```

Ver [AGENTS.md](AGENTS.md) (seção "Camada de análise para agentes") e
`examples/13_painel_correlacao_ml.py`.

## Gestão de Atualizações

```python
report = lake.updates.check()         # detecta datasets com novidades
lake.updates.update_stale()           # baixa o que mudou
print(lake.updates.status_report())   # relatório completo
```

## Estrutura do projeto

```
Data-Lake-ANP/
├── AGENTS.md                          # guia completo para agentes de IA
├── METADATA.md                        # catálogo dos 42 datasets (fontes, campos, períodos)
├── README.md
├── pyproject.toml
├── requirements.txt
├── src/
│   └── anp_lake/
│       ├── __init__.py
│       ├── client.py                  # ANPDataLake — ponto de entrada único
│       ├── download.py                # download via CKAN API
│       ├── catalog.py                 # catálogo machine-readable de séries (descoberta p/ agentes)
│       ├── analysis.py                # painel multi-dataset, correlação, lead/lag, features ML
│       ├── metrics.py                 # métricas de investment banking (funções puras)
│       ├── updates.py / updates/      # gerenciamento de atualizações incrementais
│       ├── readers/
│       │   ├── base.py
│       │   ├── precos.py              # DS01 — preços de combustíveis e GLP
│       │   ├── producao.py            # DS13/14 — produção petróleo e gás
│       │   ├── vendas.py              # DS17 — vendas de derivados
│       │   ├── biocombustiveis.py     # DS16 — produção de biocombustíveis
│       │   ├── participacoes.py       # DS32 — royalties e part. especial
│       │   ├── ep.py                  # DS23–DS31/DS33/DS39 — E&P
│       │   ├── pmqc.py                # DS09 — qualidade de combustíveis
│       │   ├── processamento.py       # DS15 — processamento em refinarias
│       │   ├── comercio_exterior.py   # DS21 — importações e exportações
│       │   ├── gas.py                 # DS20/DS22/DS34 — gás natural
│       │   ├── logistica.py           # DS06/07/18/19 — tancagem e terminais
│       │   ├── fiscalizacao.py        # DS02/DS08 — autuações e multas
│       │   ├── cadastros.py           # DS03/04/05/12 — revendedores e distribuidores
│       │   ├── lubrificantes.py       # DS10/11 — PML e registro de lubrificantes
│       │   ├── dados_tecnicos.py      # DS35–DS38 — BDEP, shapefiles, amostras
│       │   └── pesquisa.py            # DS40/41/42 — P&D, prestadores, anuário
│       └── utils/
│           ├── io.py                  # leitura CSV/ZIP/XLSX/JSON com detecção de encoding
│           └── geo.py                 # mapeamentos geográficos BR
├── data/                              # datasets baixados (criado automaticamente)
│   ├── 01_precos_abastecimento/       # DS01–DS12
│   ├── 02_producao_logistica/         # DS13–DS22
│   ├── 03_exploracao_producao/        # DS23–DS33
│   ├── 04_gas_natural/                # DS34
│   ├── 05_dados_tecnicos/             # DS35–DS39
│   └── 06_pesquisa_desenvolvimento/   # DS40–DS42
└── examples/
    ├── 01_precos_combustiveis.py
    ├── 02_producao_petroleo_gas.py
    ├── 03_correlacoes_cruzadas.py
    ├── 04_download_e_quickstart.py
    ├── 05_ep_royalties_valuation.py
    ├── 06_machine_learning.py
    ├── 07_comex_refino_logistica.py
    ├── 08_deep_learning_decline_curves.py
    ├── 09_mercado_gas_natural.py
    ├── 10_declinio_backtesting.py     # fitting + backtesting de curva de declínio
    ├── 11_demanda_walk_forward.py     # walk-forward rigoroso XGBoost × SARIMA
    ├── 12_monte_carlo_valuation.py    # Monte Carlo valuation E&P (50k cenários)
    └── 13_painel_correlacao_ml.py     # catálogo → painel → correlação → lead/lag → ML
```

## Datasets cobertos

| Grupo | Datasets | Período |
|---|---|---|
| Preços e Abastecimento | DS01–DS12 (12 datasets) | 1998–atual |
| Produção e Logística | DS13–DS22 (10 datasets) | 1947–atual |
| Exploração e Produção | DS23–DS33 (11 datasets) | 1941–atual |
| Gás Natural | DS34 (1 dataset) | 2004–atual |
| Dados Técnicos | DS35–DS39 (5 datasets) | 2004–atual |
| Pesquisa e Adm. | DS40–DS42 (3 datasets) | 2008–atual |

Consulte [METADATA.md](METADATA.md) para descrição detalhada de cada dataset, campos disponíveis e unidades.
Consulte [AGENTS.md](AGENTS.md) para guia completo de análises, ML e uso do SDK com agentes de IA.

## Fontes

- [Portal ANP — Dados Abertos](https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos)
- [dados.gov.br — ANP](https://dados.gov.br/dados/organizacoes/visualizar/agencia-nacional-do-petroleo-gas-natural-e-biocombustiveis-anp)
