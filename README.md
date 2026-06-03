# Data Lake ANP

SDK Python para acesso aos **42 datasets abertos** da Agência Nacional do Petróleo, Gás Natural e Biocombustíveis (ANP), publicados no [dados.gov.br](https://dados.gov.br/dados/organizacoes/visualizar/agencia-nacional-do-petroleo-gas-natural-e-biocombustiveis-anp).

## Instalação

```bash
pip install -e .
# ou apenas instalar dependências:
pip install -r requirements.txt
```

## Uso rápido

```python
from anp_lake import ANPDataLake

lake = ANPDataLake()   # usa ./data como diretório raiz

# baixar dados
lake.download("producao-de-petroleo-e-gas-natural-por-estado-e-localizacao")

# preços de combustíveis
df = lake.precos.get(produto="GASOLINA C", uf="SP", start="2023-01")
media = lake.precos.media_por_estado("GASOLINA C", start="2024-01-01")

# produção de petróleo
serie = lake.producao.nacional(produto="petroleo", freq="YE")
ranking = lake.producao.ranking_estados(start="2024-01")

# vendas de derivados
share = lake.vendas.market_share(start="2024-01", end="2024-12")
sazon = lake.vendas.sazonalidade("ÓLEO DIESEL")

# biocombustíveis
bio = lake.biocombustiveis.participacao_regional(produto="BIODIESEL", ano=2023)

# royalties
top_campos = lake.participacoes.ranking_campos(top_n=20, ano=2023)
distrib = lake.participacoes.distribuicao_entes(ano=2023)

# E&P
blocos = lake.ep.blocos_ativos(bacia="Santos")
incidentes = lake.ep.incidentes(start="2020-01")

# qualidade de combustíveis (PMQC)
conformidade = lake.pmqc.taxa_conformidade_por_estado("GASOLINA C")
```

## Estrutura do projeto

```
Data-Lake-ANP/
├── METADATA.md                    # catálogo completo dos 42 datasets
├── README.md
├── requirements.txt
├── pyproject.toml
├── src/
│   └── anp_lake/
│       ├── __init__.py
│       ├── client.py              # ANPDataLake — ponto de entrada
│       ├── download.py            # gerenciador de download via CKAN API
│       ├── schemas.py             # schemas de colunas e tipos
│       ├── readers/
│       │   ├── precos.py          # DS01 — preços de combustíveis
│       │   ├── producao.py        # DS13/14 — produção petróleo e gás
│       │   ├── vendas.py          # DS17 — vendas de derivados
│       │   ├── biocombustiveis.py # DS16 — produção de biocombustíveis
│       │   ├── participacoes.py   # DS32 — royalties e part. especial
│       │   ├── ep.py              # DS24/28/29/33 — E&P e licitações
│       │   └── pmqc.py            # DS09 — qualidade dos combustíveis
│       └── utils/
│           ├── io.py              # leitura de CSV/ZIP com detecção de encoding
│           └── geo.py             # mapeamentos geográficos BR
├── data/                          # datasets baixados (organizado por grupo)
│   ├── 01_precos_abastecimento/
│   ├── 02_producao_logistica/
│   ├── 03_exploracao_producao/
│   ├── 04_gas_natural/
│   ├── 05_dados_tecnicos/
│   └── 06_pesquisa_desenvolvimento/
├── scripts/
│   └── download/
│       ├── download_all.sh        # download via curl/wget
│       └── fetch_dados_gov.py     # download via API CKAN
└── examples/
    ├── 01_precos_combustiveis.py
    ├── 02_producao_petroleo_gas.py
    ├── 03_correlacoes_cruzadas.py
    └── 04_download_e_quickstart.py
```

## Datasets cobertos

| Grupo | Datasets | Período |
|---|---|---|
| Preços e Abastecimento | 12 datasets | 1998–2026 |
| Produção e Logística | 10 datasets | 1947–2026 |
| Exploração e Produção | 11 datasets | 1941–2026 |
| Gás Natural | 1 dataset | 2020–2025 |
| Dados Técnicos | 5 datasets | 2004–2026 |
| Pesquisa e Adm. | 3 datasets | 2008–2026 |

Consulte [METADATA.md](METADATA.md) para descrição detalhada de cada dataset, campos disponíveis e unidades.

## Correlações analíticas sugeridas

- Preços ao consumidor × produção nacional
- Qualidade de combustíveis (PMQC) × bandeiras de postos
- Royalties × produção por campo/estado
- Biocombustíveis: produção vs demanda (vendas)
- Sazonalidade de vendas × preços
- Investimentos em E&P × descobertas de novos campos

## Fontes

- [Portal ANP — Dados Abertos](https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos)
- [dados.gov.br — ANP](https://dados.gov.br/dados/organizacoes/visualizar/agencia-nacional-do-petroleo-gas-natural-e-biocombustiveis-anp)
