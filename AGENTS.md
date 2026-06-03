# AGENTS.md — Guia para Agentes de IA

> Este documento foi escrito para agentes de inteligência artificial que trabalham com o **Data Lake ANP**.
> Leia-o antes de qualquer consulta, análise ou geração de código relacionado a este repositório.

---

## O que é este repositório

Este é um **data lake estruturado** com os 42 conjuntos de dados abertos da **Agência Nacional do Petróleo, Gás Natural e Biocombustíveis (ANP)** do Brasil, publicados em [dados.gov.br](https://dados.gov.br/dados/organizacoes/visualizar/agencia-nacional-do-petroleo-gas-natural-e-biocombustiveis-anp).

O repositório contém:
- **Estrutura de diretórios** (`data/`) pronta para receber os arquivos baixados
- **SDK Python** (`src/anp_lake/`) para leitura, consulta e análise
- **Módulo de atualizações** (`src/anp_lake/updates/`) para sincronização periódica
- **METADATA.md** com metadados completos de cada dataset
- **Scripts de download** (`scripts/`) para aquisição dos dados

---

## Como usar o SDK

### Instalação

```bash
pip install -e .
# ou
pip install -r requirements.txt
```

### Criação do cliente

```python
from anp_lake import ANPDataLake

lake = ANPDataLake()                      # usa ./data relativo ao CWD
lake = ANPDataLake("/caminho/para/data")  # caminho explícito
```

### Download de dados

```python
# baixar um dataset específico (usa a API CKAN do dados.gov.br)
lake.download("producao-de-petroleo-e-gas-natural-por-estado-e-localizacao")

# baixar múltiplos
lake.download_all([
    "serie-historica-de-precos-de-combustiveis-e-de-glp",
    "vendas-de-derivados-de-petroleo-e-biocombustiveis",
])

# baixar todos os 42
lake.download_all()

# inspecionar recursos remotos antes de baixar
recursos = lake.list_remote_resources("participacoes-governamentais")
```

### Verificar o que está disponível localmente

```python
status = lake.status()
# retorna dict: reader_name → {arquivos: int, tem_dados: bool, diretorio: str}

print(lake)
# ANPDataLake(data_dir='./data', readers_com_dados=3/9)
```

---

## Readers disponíveis

Cada reader é acessado como atributo do cliente. Todos retornam `pd.DataFrame`.

### `lake.precos` — DS01 · Preços de Combustíveis

```python
# preços semanais de gasolina C em SP desde jan/2023
df = lake.precos.get(
    produto="GASOLINA C",   # "ÓLEO DIESEL S10", "GNV", "GLP", etc.
    uf="SP",                # sigla de estado, ex: "RJ", ["SP","MG"]
    start="2023-01-01",
    end="2024-12-31",
)
# colunas: regiao, uf, municipio, revenda, bandeira, produto, preco_venda,
#          preco_compra, margem_bruta, data_coleta, unidade

# preço médio por estado
media = lake.precos.media_por_estado("GASOLINA C", start="2024-01-01")
# colunas: uf, preco_medio, preco_min, preco_max, n_observacoes

# série temporal mensal nacional
serie = lake.precos.serie_temporal("ÓLEO DIESEL S10", freq="ME")
# colunas: periodo, preco_medio, preco_min, preco_max

# amplitude de preço por produto e estado
spread = lake.precos.spread_por_produto(start="2024-01-01")

# ranking de bandeiras por preço
ranking = lake.precos.ranking_bandeiras("GASOLINA C", uf="SP", top_n=10)
```

**Cobertura**: 2004–atual | **Granularidade**: por posto (CNPJ) | **Unidade**: R$/litro (ou R$/m³ para GNV, R$/kg para GLP)

---

### `lake.producao` — DS13/DS14 · Produção de Petróleo e Gás

```python
# produção mensal nacional de petróleo
df = lake.producao.nacional(produto="petroleo", freq="YE")
# produto: "petroleo"|"lgn"|"gas_natural"|"reinjecao_gas"|
#          "queima_perda"|"consumo_proprio"|"gas_disponivel"

# por estado, com filtro de localização
df = lake.producao.get(produto="petroleo", uf="RJ", localizacao="Mar")
# colunas: ano, mes, data, regiao, uf, localizacao, volume, unidade

# ranking de estados produtores
ranking = lake.producao.ranking_estados("petroleo", start="2024-01", top_n=10)

# offshore vs onshore
df = lake.producao.presal_vs_total(start="2015-01")

# produção por poço individual (DS14 — requer arquivos ZIP mensais)
df = lake.producao.por_poco(
    bacia="Santos",
    operador="PETROBRAS",
    start="2024-01",
)
# colunas: poco, campo, bacia, uf, operador, data, oleo_bbl_d, gas_mm3_d, grau_api
```

**Cobertura DS13**: 1997–atual | **DS14**: 2005–atual | **Unidades**: m³ (petróleo/LGN), 1.000 m³ (gás)

---

### `lake.vendas` — DS17 · Vendas de Derivados e Biocombustíveis

```python
df = lake.vendas.get(
    produto="GASOLINA C",
    uf="SP",
    start="2020-01",
    fonte="nacional",   # "nacional"|"segmento"|"glp_vasilhame"|"diesel_tipo"|"municipio"
)
# colunas: ano, mes, data, regiao, uf, produto, vendas_m3

# market share por produto em 2024
share = lake.vendas.market_share(start="2024-01", end="2024-12")
# colunas: produto, volume_total_m3, share_pct

# sazonalidade mensal (índice: 1.0 = média do ano)
sazon = lake.vendas.sazonalidade("ÓLEO DIESEL")
# colunas: mes, media_mensal, indice_sazonal

# crescimento anual
cresc = lake.vendas.crescimento_anual("GASOLINA C")
# colunas: ano, volume_m3, crescimento_pct
```

**Cobertura**: 1947–atual (79 anos) | **Unidade**: m³

---

### `lake.biocombustiveis` — DS16 · Produção de Biocombustíveis

```python
df = lake.biocombustiveis.get(
    produto="BIODIESEL",   # "BIODIESEL"|"ETANOL ANIDRO"|"ETANOL HIDRATADO"
    regiao="Centro-Oeste",
    start="2018-01",
)
# colunas: ano, mes, data, regiao, uf (até 2023), produto, volume_m3

# série nacional por produto
serie = lake.biocombustiveis.serie_nacional(produto="BIODIESEL", freq="YE")

# participação regional
part = lake.biocombustiveis.participacao_regional(produto="BIODIESEL", ano=2023)
# colunas: regiao, volume_m3, share_pct

# crescimento anual
cresc = lake.biocombustiveis.crescimento_anual()
```

**Cobertura**: Biodiesel 2005–atual; Etanol 2012–atual | **Unidade**: m³

---

### `lake.participacoes` — DS32 · Royalties e Participação Especial

```python
# royalties distribuídos por campo/estado/município
df = lake.participacoes.royalties(
    ente="estados",     # "uniao"|"estados"|"municipios"|None (todos)
    uf="RJ",
    start="2020-01",
)
# colunas: ano, mes, data, campo, operador, bacia, uf, municipio, valor_rs, ente

# ranking dos campos que mais pagam royalties
ranking = lake.participacoes.ranking_campos(top_n=20, ano=2023)
# colunas: campo, operador, bacia, valor_total_rs, rank

# distribuição entre entes federativos
distrib = lake.participacoes.distribuicao_entes(ano=2023)
# colunas: ente, valor_total_rs, share_pct

# participação especial (campos de alta produção)
pe = lake.participacoes.participacao_especial(fonte="campos", start="2022-01")

# preços de referência usados no cálculo
precos_ref = lake.participacoes.precos_referencia(produto="petroleo")
```

**Cobertura**: 2009–atual | **Unidade**: R$

---

### `lake.ep` — DS24/DS28/DS29/DS33 · Exploração e Produção

```python
# concessionários com contratos ativos
df = lake.ep.concessionarios(bacia="Santos", operador="PETROBRAS")
# colunas: contrato, bloco, rodada, empresa, participacao_pct, fase_atual, bacia

# blocos ofertados e vencedores nas rodadas de licitação
df = lake.ep.rodadas(rodada=17, apenas_vencedoras=True)
# colunas: rodada, bloco, bacia, area_km2, empresa, bonus_rs, cl_ofertado_pct

# blocos com exploração ativa (snapshot mensal mais recente)
df = lake.ep.blocos_ativos(bacia="Campos")
# colunas: competencia, contrato, bloco, bacia, operador, fase, vencimento

# incidentes de segurança operacional
df = lake.ep.incidentes(operador="PETROBRAS", start="2020-01")
# colunas: operador, instalacao, uf, localizacao, data, tipo, descricao, n_feridos

# previsão de investimentos exploratórios
df = lake.ep.previsao_investimentos()
```

**Nota**: DS33 (incidentes) é atualizado de forma contínua; DS29 (rodadas) é estático.

---

### `lake.pmqc` — DS09 · Qualidade dos Combustíveis

```python
# resultados de conformidade por estado
df = lake.pmqc.get(produto="GASOLINA C", uf="SP", start="2023-01")
# colunas: ano, mes, data, uf, municipio, produto, cnpj_posto, bandeira, resultado

# taxa de conformidade por estado
conf = lake.pmqc.taxa_conformidade_por_estado(produto="GASOLINA C")
# colunas: uf, produto, n_amostras, n_conformes, taxa_conformidade_pct

# evolução temporal da conformidade
evol = lake.pmqc.evolucao_conformidade("ÓLEO DIESEL S10", uf="SP", freq="QE")

# ranking de bandeiras por conformidade
ranking = lake.pmqc.ranking_bandeiras("GASOLINA C", start="2023-01")
```

**Atenção**: O PMQC publica **apenas amostras conformes**. Dados não conformes são retidos para fins de fiscalização. Isso significa que a taxa de conformidade calculada a partir dos dados abertos é sempre 100% — use este dataset para análise de parâmetros físico-químicos, não para medir não-conformidade.

---

### `lake.processamento` — DS15 · Processamento e Refino

```python
df = lake.processamento.get(
    fonte="derivados_refinaria",  # "processamento"|"derivados_refinaria"|
                                  # "gas_combustivel"|"derivados_petroquimica"|
                                  # "derivados_xisto"|"outros_produtores"
    produto="GASOLINA A",
    start="2020-01",
)
# colunas: ano, mes, data, instalacao, uf, produto, volume_m3, fonte

# série nacional por derivado
serie = lake.processamento.nacional(freq="YE")

# ranking de refinarias
ranking = lake.processamento.ranking_refinarias(produto="ÓLEO DIESEL", ano=2024)

# mix de derivados de uma refinaria
mix = lake.processamento.mix_de_derivados(refinaria="REDUC", ano=2024)
```

**Cobertura**: 1990–atual | **Unidade**: m³ (derivados líquidos), mil m³ (gás combustível)

---

### `lake.comercio_exterior` — DS21 · Importações e Exportações

```python
# importações de petróleo por país de origem
df = lake.comercio_exterior.get(
    produto="petroleo",      # "petroleo"|"gas_natural"|"derivados"|"etanol"
    tipo="importacoes",      # "importacoes"|"exportacoes"
    pais="Arábia Saudita",
    start="2015-01",
)
# colunas: ano, mes, data, pais, produto_detalhe, volume, unidade, valor_usd

# balanço comercial (exportações - importações)
balanca = lake.comercio_exterior.balanca_comercial("petroleo", freq="YE")
# colunas: periodo, importacoes, exportacoes, saldo, cobertura_pct

# principais parceiros comerciais
parceiros = lake.comercio_exterior.principais_parceiros("derivados", "exportacoes", top_n=15)
# colunas: pais, volume_total, share_pct, rank

# série temporal
serie = lake.comercio_exterior.serie_temporal("petroleo", "exportacoes", freq="YE")
```

**Cobertura**: 2000–atual | **Unidades**: m³ (petróleo/derivados/etanol), mil m³ (gás)

---

## Gestão de Atualizações

Os dados da ANP são atualizados periodicamente. Use o módulo `updates` para sincronizar.

```python
# verificar quais datasets têm dados novos disponíveis
report = lake.updates.check()
# retorna lista de dicts: {dataset_id, status, stale, remote_resources, local_files}

# atualizar apenas o que está desatualizado (incremental)
relatorio = lake.updates.update_stale()
print(relatorio)

# forçar atualização de um dataset específico
resultado = lake.updates.update(
    "serie-historica-de-precos-de-combustiveis-e-de-glp",
    force=True,
)

# simular sem baixar (dry-run)
relatorio = lake.updates.update_stale(dry_run=True)

# status completo com detalhes
print(lake.updates.status_report(verbose=True))

# agenda: próximas verificações ordenadas por urgência
agenda = lake.updates.next_update_schedule()
# retorna list[dict] com: dataset_id, freq, next_check, overdue

# verificar apenas um grupo temático
from anp_lake.updates import datasets_by_group
precos_ids = [s.dataset_id for s in datasets_by_group("precos")]
lake.updates.update_stale(datasets=precos_ids)
```

### Frequências de atualização por dataset

| Frequência | Datasets | check_every_days |
|---|---|---|
| `continuous` | Cadastros (postos, revendas, incidentes) | 7 |
| `weekly` | Preços de combustíveis, registro de lubrificantes | 7 |
| `monthly` | Produção, vendas, royalties, exportações (maioria) | 30 |
| `quarterly` | PML — monitoramento de lubrificantes | 90 |
| `annual` | Anuário estatístico, previsão exploratória | 180 |
| `static` | Aditamento de conteúdo local, rodadas encerradas | 365 |

O estado de sincronização é salvo em `data/.anp_state.json` — não modifique manualmente.

---

## Catálogo completo dos 42 datasets

### Grupo 1 — Preços e Abastecimento (12 datasets)

| ID SDK | Dataset ANP | Descrição | Período |
|---|---|---|---|
| DS01 | `precos` | Série Histórica de Preços de Combustíveis e GLP | 2004–atual |
| DS02 | — | Ações de Fiscalização do Abastecimento | 1998–atual |
| DS03 | — | Cadastro de Revendedores Varejistas | ativo |
| DS04 | — | Cadastro de Revendas de GLP | ativo |
| DS05 | — | Pontos de Abastecimento Autorizados (sistema SPA) | ativo |
| DS06 | — | Tancagem do Abastecimento Nacional | jun/2022–atual |
| DS07 | — | Capacidade de Armazenagem de Terminais | ativo |
| DS08 | — | Multas Aplicadas (autuações) | 2016–atual |
| DS09 | `pmqc` | PMQC — Qualidade dos Combustíveis | 2016–atual |
| DS10 | — | PML — Monitoramento de Lubrificantes | ativo |
| DS11 | — | Registro de Óleos e Graxas Lubrificantes | ativo |
| DS12 | — | Distribuidores de Combustíveis Líquidos | ativo |

### Grupo 2 — Produção e Logística (10 datasets)

| ID SDK | Dataset ANP | Descrição | Período |
|---|---|---|---|
| DS13 | `producao` | Produção de Petróleo e Gás por Estado | 1997–atual |
| DS14 | `producao.por_poco()` | Produção de Petróleo e Gás por Poço | 2005–atual |
| DS15 | `processamento` | Processamento de Petróleo e Derivados | 1990–atual |
| DS16 | `biocombustiveis` | Produção de Biocombustíveis | 2005–atual |
| DS17 | `vendas` | Vendas de Derivados e Biocombustíveis | 1947–atual |
| DS18 | — | Movimentação de Derivados e Biocombustíveis | ativo |
| DS19 | — | Movimentação dos Terminais Aquaviários | set/2022–atual |
| DS20 | — | Movimentação de Gás em Gasodutos | 2021–2025 |
| DS21 | `comercio_exterior` | Importações e Exportações | 2000–atual |
| DS22 | — | Comercialização de Gás Natural | ativo |

### Grupo 3 — Exploração e Produção (11 datasets)

| ID SDK | Dataset ANP | Descrição | Período |
|---|---|---|---|
| DS23 | — | Dados de E&P — Gestão de Contratos | ativo |
| DS24 | `ep.blocos_ativos()` | Fase de Exploração (blocos ativos) | fev/2023–atual |
| DS25 | — | Fase de Desenvolvimento e Produção | 1941–atual |
| DS26 | `ep.previsao_investimentos()` | Previsão de Atividades Exploratórias | ativo |
| DS27 | — | Blocos com Fase Exploratória Encerrada | ativo |
| DS28 | `ep.concessionarios()` | Relação de Concessionários | ativo |
| DS29 | `ep.rodadas()` | Rodadas de Licitações | 2001–atual |
| DS30 | — | Aditamento de Conteúdo Local | 2018 (estático) |
| DS31 | — | Fiscalização de Conteúdo Local | até 2022 |
| DS32 | `participacoes` | Participações Governamentais (Royalties) | 2009–atual |
| DS33 | `ep.incidentes()` | Incidentes de Segurança Operacional | ativo |

### Grupo 4 — Gás Natural (1 dataset)

| ID SDK | Dataset ANP | Descrição | Período |
|---|---|---|---|
| DS34 | — | Autorizações de Gás Natural | ativo |

### Grupo 5 — Dados Técnicos e Exploratórios (5 datasets)

| ID SDK | Dataset ANP | Descrição | Período |
|---|---|---|---|
| DS35 | — | Acervo de Dados Técnicos — BDEP | ativo |
| DS36 | — | Dados Georreferenciados das Bacias (Shapefile) | ativo |
| DS37 | — | Amostras de Rochas e Fluidos | 2015–atual |
| DS38 | — | Aquisição, Processamento e Estudo de Dados | 2004–atual |
| DS39 | — | Resultado de Poço | ativo |

### Grupo 6 — Pesquisa, Desenvolvimento e Administração (3 datasets)

| ID SDK | Dataset ANP | Descrição | Período |
|---|---|---|---|
| DS40 | — | Pesquisa, Desenvolvimento e Inovação (PD&I) | ativo |
| DS41 | — | Prestadores de Serviços de Apoio Administrativo | ativo |
| DS42 | — | Anuário Estatístico (2018–2025) | 2008–2024 |

> Datasets sem "ID SDK" têm diretório pronto em `data/` e podem ser lidos diretamente
> via `read_anp_csv()` de `anp_lake.utils.io`. Readers dedicados estão planejados para versões futuras.

---

## Convenções e qualidade dos dados

### Encoding dos CSVs
- A maioria dos arquivos ANP usa **ISO-8859-1 (Latin-1)** ou **UTF-8**
- O `read_anp_csv()` detecta automaticamente o encoding via `chardet`
- Separador: **ponto-e-vírgula** (`;`)
- Decimal: **vírgula** (`,`)
- Formato de data: `DD/MM/AAAA` (diário) ou `MM/AAAA` (mensal)

### Defasagem temporal
- Dados mensais padrão: publicados **até o último dia do mês seguinte** (~30 dias de lag)
- Produção por poço (DS14): **2 meses** de defasagem
- PMQC (DS09): **30–60 dias** após o período de coleta
- Multas (DS08): publicação **anual** ao final do ano fiscal

### Valores ausentes e zeros
- Volumes `0` podem representar ausência de produção ou não-declaração
- Volumes `NaN` indicam campos não preenchidos no sistema de origem
- Nunca substitua NaN por 0 sem verificar o contexto do dataset

### Agregação regional (DS16 — Biocombustíveis)
- A partir de 2024, dados de biocombustíveis são publicados **apenas por Grande Região**
- Dados por UF e produtor disponíveis apenas para 2005–2023
- Isso é intencional: proteção de confidencialidade de pequenos produtores

### PMQC — interpretação correta
- Os dados abertos do PMQC contêm **apenas amostras aprovadas**
- Amostras reprovadas são retidas para uso interno da fiscalização
- Não use este dataset para inferir taxa de não-conformidade do mercado

---

## Padrões de análise recomendados

### Correlação temporal entre datasets

```python
import pandas as pd
from anp_lake import ANPDataLake

lake = ANPDataLake()

# 1. Alinhar datasets por período antes de correlacionar
prod = lake.producao.nacional("petroleo", freq="ME").assign(
    periodo=lambda x: x["periodo"].astype(str)
)
prec = lake.precos.serie_temporal("GASOLINA C", freq="ME").assign(
    periodo=lambda x: x["periodo"].astype(str)
)
merged = prod.merge(prec, on="periodo")
corr = merged["volume"].corr(merged["preco_medio"])

# 2. Calcular índice de crescimento (base 100)
def base100(series: pd.Series) -> pd.Series:
    return series / series.iloc[0] * 100

df = lake.vendas.get(produto="GASOLINA C")
df["indice"] = base100(df.groupby("ano")["vendas_m3"].transform("sum"))
```

### Análise de séries longas (1947–atual)

```python
# DS17 tem dados desde 1947 — cuidado com mudanças de unidade
df = lake.vendas.get(fonte="historico")   # 1947–1989 em toneladas
df_mod = lake.vendas.get(fonte="nacional") # 1990–atual em m³
# NÃO concatene diretamente sem converter unidades
```

### Dados geoespaciais (DS36)

```python
import geopandas as gpd

# Shapefiles requerem geopandas (pip install geopandas)
shp_path = "data/05_dados_tecnicos/36_dados_georreferenciados_bacias/blocos-em-contrato.shp"
gdf = gpd.read_file(shp_path)
# Sistema de coordenadas: WGS84 (EPSG:4326)
```

---

## Mapa de correlações de alto valor analítico

Estas combinações de datasets produzem insights não disponíveis em nenhuma fonte isolada:

| Análise | Datasets | Pergunta-chave |
|---|---|---|
| Formação de preço ao consumidor | DS01 × DS13 × DS21 | A produção nacional isola o mercado da cotação internacional? |
| Eficiência do refino | DS13 × DS15 | Qual o rendimento das refinarias por barril processado? |
| Impacto fiscal da produção | DS13 × DS32 | Quanta receita de royalties cada campo gera por m³? |
| Qualidade × preço | DS09 × DS01 | Postos com combustível de melhor qualidade cobram mais? |
| Biodiesel: oferta × demanda | DS16 × DS17 | O Brasil produz mais biodiesel do que consome? |
| Sazonalidade de transporte | DS17 × DS01 | Como a demanda de diesel varia com o calendário agrícola? |
| Dependência de importação | DS21 × DS13 | Qual a fração do consumo coberta pela produção nacional? |
| Concentração de mercado E&P | DS28 × DS14 | Como a produção está distribuída entre os operadores? |
| Retorno exploratório | DS26 × DS23 | Quais bacias têm maior taxa de sucesso exploratório? |
| Exposição a incidentes | DS33 × DS14 | Operadores com mais incidentes têm maior ou menor produção? |

---

## Estrutura de diretórios

```
data/
├── 01_precos_abastecimento/
│   ├── 01_serie_historica_precos_combustiveis/    ← lake.precos
│   ├── 02_acoes_fiscalizacao_abastecimento/
│   ├── 03_cadastro_revendedores_varejistas/
│   ├── 04_cadastro_revendas_glp/
│   ├── 05_pontos_abastecimento_autorizados/       ← sistema web (SPA)
│   ├── 06_tancagem_abastecimento_nacional/
│   ├── 07_capacidade_armazenagem_terminais/
│   ├── 08_multas_aplicadas/
│   ├── 09_pmqc_qualidade_combustiveis/            ← lake.pmqc
│   ├── 10_pml_monitoramento_lubrificantes/
│   ├── 11_registro_oleos_graxas_lubrificantes/
│   └── 12_distribuidores_combustiveis_liquidos/
├── 02_producao_logistica/
│   ├── 13_producao_petroleo_gas_por_estado/       ← lake.producao
│   ├── 14_producao_petroleo_gas_por_poco/         ← lake.producao.por_poco()
│   ├── 15_processamento_petroleo_derivados/       ← lake.processamento
│   ├── 16_producao_biocombustiveis/               ← lake.biocombustiveis
│   ├── 17_vendas_derivados_biocombustiveis/       ← lake.vendas
│   ├── 18_movimentacao_derivados_biocombustiveis/
│   ├── 19_movimentacao_terminais_aquaviarios/
│   ├── 20_movimentacao_gas_gasodutos/
│   ├── 21_importacoes_exportacoes/                ← lake.comercio_exterior
│   └── 22_comercializacao_gas_natural/
├── 03_exploracao_producao/
│   ├── 23_dados_ep_contratos/
│   ├── 24_fase_exploracao/                        ← lake.ep.blocos_ativos()
│   ├── 25_fase_desenvolvimento_producao/
│   ├── 26_previsao_atividades_exploratorias/      ← lake.ep.previsao_investimentos()
│   ├── 27_blocos_fase_exploratoria_encerrada/
│   ├── 28_relacao_concessionarios/                ← lake.ep.concessionarios()
│   ├── 29_rodadas_licitacoes/                     ← lake.ep.rodadas()
│   ├── 30_aditamento_conteudo_local/
│   ├── 31_fiscalizacao_conteudo_local/
│   ├── 32_participacoes_governamentais/           ← lake.participacoes
│   └── 33_incidentes_seguranca_operacional/       ← lake.ep.incidentes()
├── 04_gas_natural/
│   └── 34_autorizacoes_gas_natural/
├── 05_dados_tecnicos/
│   ├── 35_acervo_dados_tecnicos_bdep/
│   ├── 36_dados_georreferenciados_bacias/         ← Shapefiles (geopandas)
│   ├── 37_amostras_rochas_fluidos/
│   ├── 38_aquisicao_processamento_dados/
│   └── 39_resultado_poco/
└── 06_pesquisa_desenvolvimento/
    ├── 40_pesquisa_desenvolvimento_inovacao/
    ├── 41_prestadores_servicos_apoio/
    └── 42_anuario_estatistico/
```

---

## Limitações e advertências para agentes

1. **Não acesse dados sem baixá-los antes.** Os readers lançam `FileNotFoundError` com mensagem clara quando os dados não estão localmente disponíveis.

2. **Sempre verifique se o DataFrame retornado não está vazio** antes de operar sobre ele. Use `if df.empty: ...` antes de qualquer agregação.

3. **DS05 (Pontos de Abastecimento)** não tem arquivo estático — os dados são servidos exclusivamente via API interativa em https://spa.anp.gov.br/. Não tente ler um arquivo CSV para ele.

4. **DS14 (Produção por Poço)** tem arquivos muito grandes — cada ZIP mensal pode ter centenas de MB. Filtre por `bacia`, `operador` ou `uf` antes de carregar tudo na memória.

5. **Unidades não são uniformes entre datasets.** Petróleo em m³ no DS13; em bbl/dia no DS14; em m³ no DS17. Sempre confira a coluna `unidade` ou o METADATA.md antes de comparar volumes.

6. **O campo `produto` varia entre datasets.** "GASOLINA A" é o produto da refinaria (DS15); "GASOLINA C" é o produto no varejo (DS01/DS17) — a diferença é o etanol anidro misturado. Não os confunda em análises de preço-custo.

7. **Dados históricos pré-1990 (DS17)** estão em unidades métricas (toneladas), não em m³. O arquivo `vendas-historico-por-estado-1947-1989.csv` não deve ser concatenado diretamente com a série pós-1990.

8. **Confidencialidade nos dados de biocombustíveis (DS16):** a partir de 2024, a desagregação por UF e produtor foi removida. Análises que comparem 2023 e 2024+ precisam usar apenas a granularidade regional.

9. **Incidentes (DS33):** dados publicados de forma contínua; o arquivo pode ter registros de incidentes ainda em investigação. O campo "tipo" pode mudar retroativamente.

10. **Correlações temporais:** use `pd.Period` ou `dt.to_period()` para alinhar datasets de frequências diferentes. Nunca compare datas de calendário brutas entre um dataset semanal (DS01) e um mensal (DS13).

---

## Referências

- [Portal ANP — Dados Abertos](https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos)
- [dados.gov.br — ANP](https://dados.gov.br/dados/organizacoes/visualizar/agencia-nacional-do-petroleo-gas-natural-e-biocombustiveis-anp)
- [API CKAN — dados.gov.br](https://dados.gov.br/api/3/action/package_search?fq=organization:agencia-nacional-do-petroleo-gas-natural-e-biocombustiveis-anp)
- [Sistema CDP — Consulta de Dados Públicos](https://cdp.anp.gov.br/ords/r/cdp_apex/consulta-dados-publicos-cdp/)
- [METADATA.md](./METADATA.md) — metadados detalhados por dataset (campos, unidades, recursos)
