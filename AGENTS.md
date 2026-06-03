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
# baixar um dataset específico
# usa a API CKAN do dados.gov.br; em caso de falha (ex.: 401 Unauthorized)
# o downloader cai automaticamente no catalog.json local do dataset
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

## Camada de análise para agentes (economia de tokens)

> **Leia esta seção antes de escrever qualquer código de correlação ou ML.**
> Para correlacionar séries entre datasets e construir matrizes de features, **não
> reescreva** a cola de `to_period` / `astype(str)` / `merge` / lags. O SDK já
> oferece quatro primitivas que fazem isso de forma correta e em uma chamada.
> Usá-las economiza tokens e elimina erros sutis de alinhamento de frequência.

### Fluxo recomendado: catálogo → painel → correlação → features → ML

```python
from anp_lake import ANPDataLake, analysis

lake = ANPDataLake()

# 1) Descubra as séries disponíveis (LEITURA ÚNICA — não inspecione DataFrames).
cat = lake.catalog()          # list[dict]: key, label, reader, unit, freq, agg, ...
#    Cada 'key' pode ser passada diretamente ao build_panel.

# 2) Monte um painel mensal alinhado de várias séries de uma vez.
panel = lake.build_panel(
    ["precos.gasolina_c", "vendas.gasolina_c", "producao.petroleo",
     "participacoes.royalties", "biocombustiveis.biodiesel"],
    freq="M", start="2015-01",          # freq: "M"|"Q"|"Y"|"W"
)
# → DataFrame largo: índice = PeriodIndex (mensal), uma coluna por série (label).
#   Séries sem dados locais são puladas com aviso — nunca quebra.

# 3) Matriz de correlação (cuida de sobreposição parcial via min_overlap).
corr = analysis.correlation_matrix(panel, min_overlap=12)

# 4) Correlação lead/lag contra um alvo (dezenas de variáveis × ±lags).
ll = analysis.lead_lag_corr(panel, target="vendas_gasolina_c", max_lag=12)
#   lag > 0  →  a variável ANTECEDE (lidera) o alvo em 'lag' períodos:
#               variavel(t-lag) prevê alvo(t).  lag < 0 → reage ao alvo.
#   formato longo (tidy): variable, lag, corr, n_overlap.

# 5) Features de ML (lags, médias móveis com shift(1), sazonalidade) → modelo.
feats = analysis.ts_features(panel["vendas_gasolina_c"].dropna(),
                             lags=(1,2,3,12), rolls=(3,12), seasonal=True, trend=True)
X = feats.drop(columns=["vendas_gasolina_c"]); y = feats["vendas_gasolina_c"]
```

### As quatro primitivas

| Função | Para quê | Retorno |
|---|---|---|
| `lake.catalog()` | Menu machine-readable das ~18 séries temporais | `list[dict]` |
| `lake.build_panel(series, freq, start, end, how)` | Alinhar N séries num painel largo (linhas=período) | wide `DataFrame` |
| `analysis.correlation_matrix(panel, min_overlap=12)` | Matriz de correlação robusta a sobreposição parcial | `DataFrame` |
| `analysis.lead_lag_corr(panel, target, max_lag=12)` | Correlação defasada lead/lag vs alvo | tidy `DataFrame` |
| `analysis.ts_features(serie, lags, rolls, seasonal, trend)` | Matriz de features para ML | `DataFrame` (com `dropna`) |

Atalhos no cliente: `lake.correlation_matrix(series, ...)` e
`lake.lead_lag(series, target, ...)` montam o painel e analisam em uma só chamada.

### Séries ad-hoc (fora do catálogo)

Para uma série que não está no catálogo, passe um **spec explícito** em `build_panel`:

```python
panel = lake.build_panel([
    "precos.diesel_s10",                                  # chave do catálogo
    {"reader": "comercio_exterior", "method": "serie_temporal",
     "kwargs": {"produto": "diesel", "tipo": "importacoes"},
     "date_col": "periodo", "value_col": "volume",
     "label": "import_diesel", "agg": "sum"},             # spec explícito
], freq="M")
```

### Semântica de agregação (correção)

Cada série declara como colapsa para um valor por período: **`sum`** para fluxos e
valores (volume, R$ — vendas, produção, royalties), **`mean`** para grandezas
intensivas (preço, taxa %). Isso está no catálogo (`agg`) e é aplicado tanto na
colagem de múltiplas linhas no mesmo período quanto na reamostragem entre
frequências. Em specs ad-hoc, **defina `agg` corretamente** — somar preços é erro.

Exemplo completo de ponta a ponta em [`examples/13_painel_correlacao_ml.py`](examples/13_painel_correlacao_ml.py).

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

> **⚠ Granularidade:** `royalties()` é publicado por **ente federativo** (União, estados, municípios),
> **não por campo produtor**. Para análise no nível de campo, use `participacao_especial()`. Ver T1.

```python
# royalties distribuídos por ente federativo (União, estados ou municípios)
# NÃO é granular por campo — a coluna "campo" quando presente indica origem geográfica
# agregada, não receita individual de campo. Use PE para análise por campo.
df = lake.participacoes.royalties(
    ente="estados",     # "uniao"|"estados"|"municipios"|None (todos)
    uf="RJ",
    start="2020-01",
)
# colunas: ano, mes, data, operador, bacia, uf, municipio, valor_rs, ente

# distribuição entre entes federativos
distrib = lake.participacoes.distribuicao_entes(ano=2023)
# colunas: ente, valor_total_rs, share_pct

# participação especial — ESTA é a fonte com granularidade por campo
pe = lake.participacoes.participacao_especial(fonte="campos", start="2022-01")
# colunas: ano, mes, data, campo, operador, bacia, valor_rs
# Use PE para royalty yield por campo, screening fiscal e valuation de blocos.

# preços de referência usados no cálculo
precos_ref = lake.participacoes.precos_referencia(produto="petroleo")
```

**Cobertura**: 2009–atual | **Unidade**: R$

---

### `lake.ep` — DS24/DS26/DS28/DS29/DS30/DS31/DS33/DS39 · Exploração e Produção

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

# previsão de CAPEX exploratório por operador
df = lake.ep.previsao_investimentos()

# taxa de sucesso exploratório por poço/bacia (DS39)
df = lake.ep.resultado_poco(bacia="Campos", resultado="Descoberta comercial")
# colunas: poco, bacia, operador, resultado, data, profundidade_m

# resumo de taxa de sucesso por bacia sedimentar
tab = lake.ep.taxa_sucesso_por_bacia()
# colunas: bacia, total_pocos, descobertas, sucesso_pct

# conformidade de conteúdo local (DS30/DS31)
df = lake.ep.conteudo_local(operador="PETROBRAS", tipo="fiscalizacao")
# colunas: operador, contrato, cl_obrigatorio_pct, cl_realizado_pct, gap_cl, tipo
# gap_cl > 0 → abaixo da cota → risco de multa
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

### `lake.gas` — DS20/DS22 · Mercado de Gás Natural

```python
# movimentação de gás por gasoduto (DS20)
df = lake.gas.movimentacao(start="2020-01", freq="YE")
# colunas: data, gasoduto, trecho, volume_m3

# comercialização por segmento (DS22) — 3 arquivos por tipo de mercado
df = lake.gas.comercializacao()                            # todos os segmentos
df = lake.gas.comercializacao(segmento="distribuidoras")  # mercado regulado
df = lake.gas.comercializacao(segmento="produtores")      # upstream (gás rico)
df = lake.gas.comercializacao(segmento="comercializadores")
# colunas: segmento, ano, mes, volume_1000m3, preco_medio_rs

# diferencial de preço entre segmentos (proxy de margem de midstream)
spread = lake.gas.spread_segmentos()
# colunas: ano, mes, distribuidoras, produtores, comercializadores, spread_rs
```

**Cobertura DS20**: 2002–atual (mensal) | **Cobertura DS22**: 2000–atual

---

### `lake.logistica` — DS06/DS07/DS18/DS19 · Infraestrutura Logística

```python
# capacidade de tancagem por UF ao longo do tempo (DS06)
df = lake.logistica.tancagem(uf="SP", start="2022-01")
# colunas: data, uf, produto, capacidade_m3

# capacidade de terminais de distribuição — snapshot (DS07)
df = lake.logistica.terminais(uf="RJ", produto="ÓLEO DIESEL")
# colunas: empresa, terminal, uf, produto, capacidade_m3

# movimentação de derivados por duto/modal (DS18)
# ⚠ DS18 é fluxo LOGÍSTICO com dupla contagem — NÃO use como proxy de demanda.
# Para demanda, use lake.vendas.get(). DS18 serve para análise O-D e modal share.
df = lake.logistica.movimentacao(produto="GASOLINA A", start="2023-01")
# colunas: data, uf, produto, modal, volume_m3

# movimentação em terminais aquaviários — portos (DS19, set/2022–)
df = lake.logistica.aquaviario(start="2023-01", operacao="Recebimento")
# colunas: data, terminal, produto, operacao, volume_m3

# dias de cobertura de estoque por UF — com filtro de segmento recomendado
# Sem filtro: inclui usinas de etanol, refinarias e polos de gás (superestimado)
cob = lake.logistica.days_of_cover(
    produto="ÓLEO DIESEL",
    segmentos_distribuicao=["TERMINAL", "BASE DE DISTRIBUIÇÃO", "BASES DO RAMO"],
)
# colunas: uf, capacidade_m3, mov_mensal_m3, days_of_cover (menor = maior risco)

# ranking de terminais portuários por volume (DS19)
rank = lake.logistica.ranking_terminais_aquaviarios(produto="PETRÓLEO", top_n=10)
# colunas: rank, terminal, volume_total_m3, share_pct
```

**Cobertura DS18**: 1982–atual | **DS19**: set/2022–atual | **DS06/07**: snapshot mensal

---

### `lake.fiscalizacao` — DS02/DS08 · Fiscalização e Multas

```python
# ações de fiscalização em postos varejistas (DS02, 1998–atual)
df = lake.fiscalizacao.autuacoes(uf="SP", start="2020-01")
# colunas: uf, municipio, cnpj, empresa, bandeira, data, tipo_infracao, resultado

# multas aplicadas pela ANP (DS08, 2016–atual, per-year CSVs)
df = lake.fiscalizacao.multas(uf="RJ", start="2022-01")
# colunas: cnpj, empresa, uf, municipio, processo, data_decisao, valor_rs, tipo_infracao

# perfil de risco de uma distribuidora (autuações + multas combinados)
df = lake.fiscalizacao.perfil_risco(cnpj="00000000000100")
# colunas: cnpj, empresa, n_autuacoes, n_multas, valor_total_multas_rs, ufs_autuadas
```

**Uso IB**: due diligence regulatório de distribuidoras e redes de postos; perfil de reincidência.

---

### `lake.cadastros` — DS03/DS04/DS05/DS12 · Cadastros de Agentes

```python
# revendedores varejistas de combustíveis automotivos (DS03)
df = lake.cadastros.revendedores(uf="SP", bandeira="IPIRANGA", apenas_ativas=True)
# colunas: cnpj, empresa, nome_fantasia, bandeira, uf, municipio, cep, situacao

# revendas de GLP (gás de cozinha) autorizadas (DS04)
df = lake.cadastros.revendas_glp(uf="MG")

# distribuidores de combustíveis líquidos autorizados (DS12)
df = lake.cadastros.distribuidores(produto="GASOLINA")
# colunas: cnpj, empresa, uf, municipio, tipo_produto, situacao

# contratos de cessão de espaço ou carregamento (DS12)
df = lake.cadastros.contratos_cessao()

# resumo de estrutura de mercado por UF (DS03 + DS04 + DS12)
df = lake.cadastros.resumo_mercado(uf="SP")
# colunas: uf, n_revendedores_ativos, n_revendas_glp_ativas, n_distribuidores
```

**Uso IB**: market sizing para M&A de redes varejistas; análise de concentração de bandeiras.

---

### `lake.lubrificantes` — DS10/DS11 · Lubrificantes

```python
# PML — resultados de monitoramento de lubrificantes no mercado (DS10)
df = lake.lubrificantes.pml(produto="ÓLEO DE MOTOR", uf="SP")
# colunas: produto, classificacao_sae, tipo, marca, fabricante, uf, data_coleta, conformidade

# taxa de conformidade por produto/UF (pior primeiro)
tab = lake.lubrificantes.taxa_conformidade_pml(produto="ÓLEO DE MOTOR")
# colunas: produto, uf, n_amostras, n_conformes, taxa_conformidade_pct

# registro de óleos, graxas e lubrificantes autorizados (DS11, atualização semanal)
df = lake.lubrificantes.registro(apenas_ativos=True)
# colunas: registro_anp, produto, fabricante, cnpj, classificacao, viscosidade_sae, situacao

# top marcas com maior número de não conformidades
top = lake.lubrificantes.top_nao_conformes(top_n=10)
```

---

### `lake.dados_tecnicos` — DS35/DS36/DS37/DS38 · Dados Técnicos E&P

```python
# poços públicos históricos — acervo BDEP (DS35)
df = lake.dados_tecnicos.pocos_publicos(bacia="Campos", operador="PETROBRAS")
# colunas: poco, bacia, operador, tipo, latitude, longitude, profundidade_m, data_conclusao

# levantamentos sísmicos públicos (DS35)
df = lake.dados_tecnicos.sismica_publica(bacia="Santos")
# colunas: levantamento, bacia, empresa, tipo, km_2d, km2_3d, ano_inicio, ano_fim

# dados georreferenciados como GeoDataFrame — requer: pip install geopandas (DS36)
gdf = lake.dados_tecnicos.blocos_gdf(tipo="em_contrato")    # blocos ativos
gdf = lake.dados_tecnicos.blocos_gdf(tipo="campos_producao") # campos produtores
gdf = lake.dados_tecnicos.blocos_gdf(tipo="pocos")           # localização de poços

# amostras de rochas e fluidos por tipo (DS37, arquivos anuais 2015–)
df = lake.dados_tecnicos.amostras(tipo="fluidos", start="2020-01")
# tipo: "calha"|"celulas"|"plugues"|"laterais"|"fluidos"|"laminas"|"secoes"

# campanhas de aquisição sísmica (DS38)
df = lake.dados_tecnicos.aquisicao_sismica(start="2020-01")
# colunas: data, empresa, bacia, tipo_dado, km_2d, km2_3d
```

**Uso IB**: sizing de portfólio de poços por bacia; mapeamento geoespacial de blocos para rodadas.

---

### `lake.pesquisa` — DS40/DS41/DS42 · P&D e Anuário Estatístico

```python
# obrigações de investimento em P,D&I por empresa (DS40)
df = lake.pesquisa.obrigacoes_pdi(empresa="PETROBRAS")
# colunas: empresa, cnpj, ano, receita_bruta_rs, obrigacao_pct, valor_obrigatorio_rs,
#          valor_investido_rs, superavit_deficit_rs

# cobertura de obrigações P&D por empresa (gap analysis)
tab = lake.pesquisa.investimento_pdi_por_empresa()
# colunas: empresa, total_obrigatorio_rs, total_investido_rs, cobertura_pct, n_anos

# unidades de pesquisa credenciadas pela ANP (DS40)
df = lake.pesquisa.unidades_pesquisa(uf="RJ", tipo="Universidade")

# prestadores de serviços administrativos (DS41)
df = lake.pesquisa.prestadores_servicos()
# colunas: cnpj, empresa, objeto, valor_rs, vigencia_inicio, vigencia_fim, situacao

# Anuário Estatístico — listar edições disponíveis (DS42)
df = lake.pesquisa.anuario_listagem()
# colunas: edicao, arquivo, periodo_coberto, tamanho_mb

# extrair tabela específica de uma edição do Anuário (DS42)
df = lake.pesquisa.anuario_tabela(edicao=2025, tabela="reservas")
df = lake.pesquisa.anuario_tabela(edicao=2025)  # lista tabelas disponíveis
```

**Cobertura DS42**: 8 edições (2018–2025), cada uma com janela de 10 anos de dados históricos.

---

## Módulo `anp_lake.metrics` — Métricas de Investment Banking

Funções puras que recebem DataFrames dos readers e retornam métricas
prontas para modelos financeiros, due diligence e valuation. Não requerem
conexão com o lago — operam inteiramente sobre DataFrames já carregados.

```python
from anp_lake.metrics import (
    cagr, hhi, price_volatility, demand_elasticity,
    decline_fit, pv10,
    royalty_yield, fiscal_breakeven,
    crack_spread_321, import_dependency,
    storage_utilization,
)
```

### Mercado e Competição

```python
# CAGR de produção nacional
df = lake.producao.nacional("petroleo")
print(f"CAGR 2015–2023: {cagr(df, start='2015', end='2023'):.1%}")

# HHI de concentração de operadores (DOJ scale)
df23 = lake.producao.por_poco(start="2023-01", end="2023-12")
resultado = hhi(df23, group_col="operador", value_col="oleo_bbl_d")
# → {'hhi': 4812, 'classificacao': 'Altamente concentrado',
#    'top1_share_pct': 68.4, 'cr4_pct': 91.2, ...}

# Volatilidade histórica anualizada de preço (σ × √12)
vol = price_volatility(lake.precos.get(produto="GASOLINA C", start="2020-01"))
# → colunas: produto, uf, n_periodos, preco_medio_rs, vol_mensal_pct, vol_anual_pct

# Elasticidade-preço da demanda rolling (log-log OLS)
elast = demand_elasticity(
    lake.precos.get(produto="GASOLINA C", start="2010-01"),
    lake.vendas.get(produto="GASOLINA C", start="2010-01"),
    produto="GASOLINA C", window=24,
)
# → colunas: periodo, elasticidade, r2, n_obs
# Referência: elasticidade de combustíveis no Brasil: −0.15 a −0.40 (IPEA, 2020)
```

### Produção E&P — Declínio e Valuation

```python
# Ajuste de curva de Arps (exponencial ou hiperbólica)
# ⚠ DS14 2021+: snapshots trimestrais. OBRIGATÓRIO resamplar para trimestral
# antes de decline_fit(). Dados mensais de 2021+ têm valores repetidos por 3
# meses — aplicar Arps sem resampling gera taxa de declínio ~3× subestimada.
df_campo = lake.producao.por_poco(bacia="Campos", start="2015-01")
df_albacora = df_campo[df_campo["campo"] == "ALBACORA"].copy()

# Resamplar para trimestral (corrige viés de snapshot para dados 2021+)
df_albacora["trim"] = df_albacora["data"].dt.to_period("Q")
df_trim = df_albacora.groupby("trim")["oleo_bbl_d"].mean().reset_index()
df_trim.columns = ["periodo", "oleo_bbl_d"]

params = decline_fit(df_trim, volume_col="oleo_bbl_d", method="exponential")
# → {'q0': 48234, 'D': 0.01203, 'r2': 0.987,
#    'taxa_anual_pct': 13.5, 't_half_anos': 4.8}
# Nota: D aqui é por trimestre; taxa_anual = 1 - exp(-D*4)

# PV10 — valor presente a 10% de desconto
valor = pv10(
    params,
    n_anos=20,
    price_usd=75,
    royalty_rate=0.20,
    opex_usd_bbl=12,
)
# → {'pv10_usd': 2_840_000_000, 'pv10_brl': 14_768_000_000,
#    'eur_bbl': 98_400_000, 'breakeven_usd_bbl': 15.0}
```

### Fiscalidade

```python
# Royalty yield NACIONAL (por ente) = royalties agregados / produção nacional
# NÃO é por campo individual. Resultado = taxa média ponderada do setor.
# Para yield por campo: substitua royalties() por participacao_especial(fonte="campos").
df_yield = royalty_yield(
    lake.participacoes.royalties(start="2018-01"),   # por ente, agregado nacional
    lake.producao.get(produto="petroleo", start="2018-01"),
    brent_usd=75,
)
# → colunas: periodo, producao_bbl, royalties_rs,
#             receita_bruta_usd, royalty_usd_bbl, yield_pct

# Breakeven fiscal NACIONAL — mesma ressalva: royalties() é por ente, não por campo
df_be = fiscal_breakeven(
    lake.participacoes.royalties(start="2018-01"),
    lake.producao.get(produto="petroleo", start="2018-01"),
    opex_usd_bbl=12,
    brent_referencia=70,
)
# → colunas: periodo, royalty_usd_bbl, opex_usd_bbl,
#             breakeven_usd, margem_vs_brent
```

### Comércio Exterior e Refino

```python
# Crack spread 3-2-1 (margem de refinaria)
cs = crack_spread_321(
    lake.processamento.mix_de_derivados(),
    price_crude_usd=70, price_gasolina_usd=88, price_diesel_usd=95,
)
# → {'crack_321_usd': 17.3, 'margem_refinaria_usd': 19.1,
#    'crack_vs_crude_pct': 24.7}

# Dependência de importações por produto
dep = import_dependency(
    lake.vendas.get(produto="GASOLINA C", start="2015-01"),
    lake.comercio_exterior.get(produto="gasolina", start="2015-01"),
    produto="GASOLINA C",
)
# → colunas: periodo, consumo_aparente_m3, importacoes_m3, dependencia_pct
```

### Logística

```python
# Utilização de tancagem e days-of-cover
util = storage_utilization(
    lake.logistica.tancagem(),
    lake.logistica.movimentacao(),
    produto="ÓLEO DIESEL",
)
# → colunas: uf, produto, capacidade_m3,
#             mov_media_mensal_m3, utilizacao_pct, days_of_cover
```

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
| DS01 | `lake.precos` | Série Histórica de Preços de Combustíveis e GLP | 2004–atual |
| DS02 | `lake.fiscalizacao.autuacoes()` | Ações de Fiscalização do Abastecimento | 1998–atual |
| DS03 | `lake.cadastros.revendedores()` | Cadastro de Revendedores Varejistas | ativo |
| DS04 | `lake.cadastros.revendas_glp()` | Cadastro de Revendas de GLP | ativo |
| DS05 | `lake.cadastros.pontos_abastecimento()` | Pontos de Abastecimento Autorizados (SPA) | ativo |
| DS06 | `lake.logistica.tancagem()` | Tancagem do Abastecimento Nacional | jun/2022–atual |
| DS07 | `lake.logistica.terminais()` | Capacidade de Armazenagem de Terminais | ativo |
| DS08 | `lake.fiscalizacao.multas()` | Multas Aplicadas (autuações) | 2016–atual |
| DS09 | `lake.pmqc` | PMQC — Qualidade dos Combustíveis | 2016–atual |
| DS10 | `lake.lubrificantes.pml()` | PML — Monitoramento de Lubrificantes | ativo |
| DS11 | `lake.lubrificantes.registro()` | Registro de Óleos e Graxas Lubrificantes | ativo |
| DS12 | `lake.cadastros.distribuidores()` | Distribuidores de Combustíveis Líquidos | ativo |

### Grupo 2 — Produção e Logística (10 datasets)

| Dataset ANP | SDK | Descrição | Período |
|---|---|---|---|
| DS13 | `lake.producao` | Produção de Petróleo e Gás por Estado | 1997–atual |
| DS14 | `lake.producao.por_poco()` | Produção de Petróleo e Gás por Poço | 2005–atual |
| DS15 | `lake.processamento` | Processamento de Petróleo e Derivados | 1990–atual |
| DS16 | `lake.biocombustiveis` | Produção de Biocombustíveis | 2005–atual |
| DS17 | `lake.vendas` | Vendas de Derivados e Biocombustíveis | 1947–atual |
| DS18 | `lake.logistica.movimentacao()` | Movimentação de Derivados e Biocombustíveis | ativo |
| DS19 | `lake.logistica.aquaviario()` | Movimentação dos Terminais Aquaviários | set/2022–atual |
| DS20 | `lake.gas.movimentacao()` | Movimentação de Gás em Gasodutos | 2002–atual |
| DS21 | `lake.comercio_exterior` | Importações e Exportações | 2000–atual |
| DS22 | `lake.gas.comercializacao()` | Comercialização de Gás Natural | 2000–atual |

### Grupo 3 — Exploração e Produção (11 datasets)

| Dataset ANP | SDK | Descrição | Período |
|---|---|---|---|
| DS23 | `lake.ep.pocos_exploratorios()` | Dados de E&P — Gestão de Contratos / CDP | ativo |
| DS24 | `lake.ep.blocos_ativos()` | Fase de Exploração (blocos ativos) | fev/2023–atual |
| DS25 | `lake.ep.fase_desenvolvimento()` | Fase de Desenvolvimento e Produção | 1941–atual |
| DS26 | `lake.ep.previsao_investimentos()` | Previsão de Atividades Exploratórias | ativo |
| DS27 | `lake.ep.blocos_encerrados()` | Blocos com Fase Exploratória Encerrada | ativo |
| DS28 | `lake.ep.concessionarios()` | Relação de Concessionários | ativo |
| DS29 | `lake.ep.rodadas()` | Rodadas de Licitações | 2001–atual |
| DS30 | `lake.ep.conteudo_local(tipo="aditamento")` | Aditamento de Conteúdo Local | 2018 (estático) |
| DS31 | `lake.ep.conteudo_local(tipo="fiscalizacao")` | Fiscalização de Conteúdo Local | até 2022 |
| DS32 | `lake.participacoes` | Participações Governamentais (Royalties) | 2009–atual |
| DS33 | `lake.ep.incidentes()` | Incidentes de Segurança Operacional | ativo |

### Grupo 4 — Gás Natural (1 dataset)

| Dataset ANP | SDK | Descrição | Período |
|---|---|---|---|
| DS34 | `lake.gas.autorizacoes()` | Autorizações de Gás Natural | ativo |

### Grupo 5 — Dados Técnicos e Exploratórios (5 datasets)

| Dataset ANP | SDK | Descrição | Período |
|---|---|---|---|
| DS35 | `lake.dados_tecnicos.pocos_publicos()` | Acervo de Dados Técnicos — BDEP | ativo |
| DS36 | `lake.dados_tecnicos.blocos_gdf()` | Dados Georreferenciados das Bacias (Shapefile) | ativo |
| DS37 | `lake.dados_tecnicos.amostras()` | Amostras de Rochas e Fluidos | 2015–atual |
| DS38 | `lake.dados_tecnicos.aquisicao_sismica()` | Aquisição, Processamento e Estudo de Dados | 2004–atual |
| DS39 | `lake.ep.resultado_poco()` | Resultado de Poço | ativo |

### Grupo 6 — Pesquisa, Desenvolvimento e Administração (3 datasets)

| Dataset ANP | SDK | Descrição | Período |
|---|---|---|---|
| DS40 | `lake.pesquisa.obrigacoes_pdi()` | Pesquisa, Desenvolvimento e Inovação (PD&I) | ativo |
| DS41 | `lake.pesquisa.prestadores_servicos()` | Prestadores de Serviços de Apoio Administrativo | ativo |
| DS42 | `lake.pesquisa.anuario_tabela()` | Anuário Estatístico ANP (2018–2025) | 2008–2024 |

---

## Armadilhas semânticas — leia antes de analisar

Esta seção documenta casos onde os dados são tecnicamente corretos mas semanticamente enganosos.
Ignorar estas armadilhas leva a conclusões erradas mesmo com código perfeito.

---

### T1 — Royalties DS32: por ente federativo, não por campo

**Sintoma:** Tentativa de calcular royalty yield por campo a partir de `lake.participacoes.royalties()`.

**Causa:** DS32 distribui valores por beneficiário (União, estados, municípios). A coluna `campo`
existe apenas em algumas edições e representa o campo *de onde* o petróleo veio, não um detalhamento
fiscal por campo.

**Correto:**
- Para análise de geração de caixa **por campo**: use `lake.participacoes.participacao_especial()`
  (PE), que tem granularidade de campo.
- Para valuation de blocos: combine PE (DS32) com produção DS14 para calcular yield histórico
  e projetar fluxo.

```python
# ERRADO: royalties agregados não são por campo
roy = lake.participacoes.royalties()  # por ente, não por campo

# CORRETO: Participação Especial tem granularidade de campo
pe = lake.participacoes.participacao_especial(tipo="campos")
```

---

### T2 — DS14 (produção por poço): snapshots trimestrais de 2021 em diante

**Sintoma:** Curva de declínio Arps com step mensal produz taxa de declínio subestimada para
dados pós-2020.

**Causa:** A partir de 2021, a ANP publica arquivos mensais mas com dados que representam
snapshots trimestrais — o mesmo valor de produção aparece repetido por 3 meses consecutivos.

**Consequência:** `decline_fit()` com `step=1 mês` ajusta uma curva sobre valores constantes
por trimestre, gerando taxa de declínio ~3× menor que a real.

**Correto:**
- Use frequência trimestral (`freq="QE"`) para dados 2021+.
- Ou aplique `df.resample("QE").mean()` antes do ajuste.
- A coluna `geo_grain` não se aplica aqui, mas verifique o campo `localizacao` — os arquivos
  2021+ são separados por `Terra`, `Mar` e `Pré-Sal`.

```python
# Para curvas de declínio com dados pós-2020
df_poco = lake.producao.por_poco(bacia="Campos", start="2021-01")
df_trim = df_poco.groupby(["campo", pd.Grouper(key="data", freq="QE")])["oleo_bbl_d"].mean()
# → agora aplique decline_fit com step=1 trimestre
```

---

### T3 — DS18 vs DS17: logística ≠ demanda

**Sintoma:** Série de DS18 (`lake.logistica.movimentacao()`) usada como proxy de consumo de
combustíveis, resultando em valores ~2–4× maiores que DS17.

**Causa:** DS18 registra movimentação **física por modal** — o mesmo volume pode ser contado
múltiplas vezes ao passar por terminais intermediários antes de chegar ao posto. É uma métrica
de **fluxo logístico**, não de demanda final.

**Correto:**
- **Demanda e market share:** use DS17 (`lake.vendas.get()`).
- **Análise O-D (origem-destino) e modal share logístico:** use DS18.

```python
# Demanda de diesel por UF
demanda = lake.vendas.get(produto="ÓLEO DIESEL S10", start="2023-01")

# Fluxo logístico (não usar como demanda)
fluxo = lake.logistica.movimentacao(produto="ÓLEO DIESEL S10")
```

---

### T4 — DS06 tancagem: inclui capacidade não-varejista

**Sintoma:** `days_of_cover()` retorna valores de cobertura muito altos (>60 dias) para alguns
estados, especialmente PR, GO e MT.

**Causa:** DS06 soma toda a tancagem: postos varejistas, terminais de distribuição, plantas de
etanol, refinarias e polos de gás. Em estados com grande produção de etanol (PR, GO), a
capacidade de armazenagem de usinas domina a soma, inflando artificialmente a métrica.

**Correto:** Passe `segmentos_distribuicao` para filtrar apenas infraestrutura de distribuição:

```python
# SEM filtro — inclui usinas de etanol, refinarias, polos de gás (superestimado)
doc = lake.logistica.days_of_cover("ÓLEO DIESEL")

# COM filtro — apenas terminais e bases de distribuição (mais realista)
doc = lake.logistica.days_of_cover(
    "ÓLEO DIESEL",
    segmentos_distribuicao=["TERMINAL", "BASE DE DISTRIBUIÇÃO", "BASES DO RAMO"],
)
```

---

### T5 — DS12 unidade: m³ em DS06/DS07, litros em edições antigas de DS18

**Causa:** A ANP mudou a unidade de DS18 de litros para m³ em algumas republicações.
O SDK detecta a coluna `Volume (l)` e converte automaticamente para m³ (÷ 1.000).

**Como verificar:** O atributo `df.attrs["unit"]` é `"m³"` após limpeza pelo SDK.

---

### T6 — DS16 biocombustíveis: quebra de série em 2024

**Sintoma:** Série por UF termina abruptamente em dezembro/2023.

**Causa:** A partir de 2024, a ANP publica apenas por Grande Região para proteger a
confidencialidade de pequenos produtores de etanol.

**Como detectar:** A coluna `geo_grain` indica `"uf"` para registros 2005–2023 com UF
preenchida, e `"regiao"` para 2024+.

```python
df = lake.biocombustiveis.get(produto="ETANOL HIDRATADO")
print(df.groupby("geo_grain")["ano"].agg(["min", "max"]))
# geo_grain  min    max
# regiao     2005   2026  ← série completa por região
# uf         2005   2023  ← UF disponível apenas até 2023

# Compare pré/pós 2024 apenas no nível de Grande Região
serie_sp_proxy = df[df["regiao"] == "SUDESTE"]  # não filtre por uf após 2023
```

---

### T7 — PMQC: apenas amostras conformes nos dados abertos

**Sintoma:** Cálculo de `taxa_conformidade_pct` retorna sempre ~98–100%.

**Causa:** Os dados abertos do PMQC contêm **apenas** amostras aprovadas. Amostras
reprovadas são retidas para uso interno da fiscalização.

**Regra:** Nunca calcule taxa de adulteração/não-conformidade a partir do PMQC aberto.
Para análise de adulteração, use os **Relatórios Anuais de Qualidade** publicados pela
ANP em PDF.

---

### T8 — LSTM/Deep Learning: use GBM ou SARIMA como fallback obrigatório

Modelos LSTM para forecasting de produção e demanda são válidos apenas com histórico
≥ 5 anos e séries sem quebras estruturais (mudanças regulatórias, pandemia). Para
análises operacionais ou quando `tensorflow` não está disponível:

```python
# Fallback recomendado: GradientBoosting + walk-forward
try:
    from tensorflow import keras
    # ... modelo LSTM
except ImportError:
    from sklearn.ensemble import GradientBoostingRegressor
    from sklearn.model_selection import TimeSeriesSplit
    # use analysis.ts_features() → GBM (exemplo completo em examples/13_painel_correlacao_ml.py)
```

---

## Convenções e qualidade dos dados

### Formatos de arquivo suportados

O SDK suporta os quatro formatos publicados pela ANP:

| Formato | Função | Notas |
|---|---|---|
| `.csv` | `read_anp_csv()` | Encoding detectado por `chardet`; separador detectado automaticamente (`;` ou `,`) |
| `.zip` | `read_anp_zip()` | Decompressão in-memory; concatena todos os CSVs internos |
| `.xlsx` / `.xls` | `read_anp_xlsx()` | Multi-aba: abas não-vazias são concatenadas; requer `openpyxl` |
| `.json` | `read_anp_json()` | Normaliza arrays raiz ou aninhados (`data`, `records`, etc.) |
| `.csv` (XLSX disfarçado) | `read_anp_csv()` | DS19: magic bytes `PK\x03\x04` detectados; roteado para `read_anp_xlsx` automaticamente |

Use `read_anp_file(path)` para dispatch automático baseado na extensão e magic bytes.

**DS02 (Ações de Fiscalização)** e **DS41 (Prestadores de Serviços)** são publicados exclusivamente em XLSX. Os readers correspondentes (`lake.fiscalizacao.autuacoes()` e `lake.pesquisa.prestadores_servicos()`) já tratam esses formatos corretamente.

### Encoding e dialeto dos CSVs
- A maioria dos arquivos ANP usa **ISO-8859-1 (Latin-1)** ou **UTF-8**
- O `read_anp_csv()` detecta automaticamente o encoding via `chardet`
- Separador: **ponto-e-vírgula** (`;`) na maioria; DS06/DS07/DS18 usam **vírgula** (`,`) em algumas edições — o SDK usa sniffer automático
- Decimal: **vírgula** (`,`)
- Formato de data: `DD/MM/AAAA` (diário) ou `MM/AAAA` (mensal)

### Download e autenticação

A API CKAN do dados.gov.br requer autenticação desde 2024. O downloader usa esta ordem de fallback:

1. **API CKAN com chave** (se `DADOS_GOV_API_KEY` definida)
2. **API CKAN sem chave** (pode retornar HTTP 401)
3. **catalog.json local** (fallback offline, URLs pré-cadastradas)

```bash
# Obtenha sua chave em https://dados.gov.br/user/register
export DADOS_GOV_API_KEY="sua-chave-aqui"
python -c "from anp_lake import ANPDataLake; ANPDataLake().download('vendas-de-derivados-de-petroleo-e-biocombustiveis')"
```

O SDK usa automaticamente um User-Agent de browser para evitar bloqueio por WAF,
e respeita o header `Retry-After` com backoff exponencial (2s, 4s, 8s, 16s).

### Defasagem temporal
- Dados mensais padrão: publicados **até o último dia do mês seguinte** (~30 dias de lag)
- Produção por poço (DS14): **2 meses** de defasagem; 2021+ são snapshots trimestrais (ver T2)
- PMQC (DS09): **30–60 dias** após o período de coleta
- Multas (DS08): publicação **anual** ao final do ano fiscal

### Valores ausentes e zeros
- Volumes `0` podem representar ausência de produção ou não-declaração
- Volumes `NaN` indicam campos não preenchidos no sistema de origem
- Nunca substitua NaN por 0 sem verificar o contexto do dataset

### Agregação regional (DS16 — Biocombustíveis)
- A partir de 2024, dados de biocombustíveis são publicados **apenas por Grande Região**
- Dados por UF e produtor disponíveis apenas para 2005–2023
- Use a coluna `geo_grain` para detectar a granularidade disponível por linha (ver T6)

### PMQC — interpretação correta
- Os dados abertos do PMQC contêm **apenas amostras aprovadas**
- Amostras reprovadas são retidas para uso interno da fiscalização
- Não use este dataset para inferir taxa de não-conformidade do mercado (ver T7)

---

## Padrões de análise recomendados para O&G Investment Banking

Este data lake é particularmente rico para análise fundamentalista de ativos de E&P, valuations de campos, análise de política energética e due diligence setorial.
Abaixo, padrões de análise com código pronto para uso.

---

### 1. Correlação temporal entre datasets

```python
import pandas as pd
from anp_lake import ANPDataLake

lake = ANPDataLake()

# Alinhar datasets de frequências diferentes com pd.Period
prod = lake.producao.nacional("petroleo", freq="ME").assign(
    periodo=lambda x: x["periodo"].astype(str)
)
prec = lake.precos.serie_temporal("GASOLINA C", freq="ME").assign(
    periodo=lambda x: x["periodo"].astype(str)
)
merged = prod.merge(prec, on="periodo")
corr = merged["volume"].corr(merged["preco_medio"])
print(f"Correlação produção × preço varejo: {corr:.3f}")

# Índice de crescimento (base 100 = primeiro período)
def base100(series: pd.Series) -> pd.Series:
    return series / series.iloc[0] * 100
```

---

### 2. Royalty yield por estado — taxa efetiva histórica (proxy fiscal)

```python
# Taxa efetiva de royalties por estado: royalties arrecadados / produção
# Proxy para calibrar alíquota implícita e stress test fiscal de portfólios.
# NOTA: royalties() é por ente federativo, não por campo individual.
# Para análise por campo específico, use participacao_especial(fonte="campos").

roy = lake.participacoes.royalties(uf="RJ", start="2018-01")
prod = lake.producao.get(produto="petroleo", uf="RJ", start="2018-01")

prod_anual = prod.groupby(prod["data"].dt.year)["volume"].sum().rename("vol_m3")
roy_anual  = roy.groupby(roy["data"].dt.year)["valor_rs"].sum().rename("royalties_rs")

merged = pd.concat([prod_anual, roy_anual], axis=1).dropna()
merged["royalty_por_m3"]  = merged["royalties_rs"] / merged["vol_m3"]
merged["royalty_por_bbl"] = merged["royalty_por_m3"] * 6.2898  # 1 m³ ≈ 6.29 bbl
print(merged.tail(5))
# Resultado: taxa efetiva implícita do estado — útil como benchmark de alíquota
# em projeções de cash flow, mas não substitui análise campo-a-campo via PE.
```

---

### 3. Proxy de margem de refino doméstica (crack spread local)

```python
# Diferença entre preço da gasolina C no varejo e custo de importação de petróleo
# Indica pressão ou folga na cadeia de abastecimento
preco_varejo  = lake.precos.serie_temporal("GASOLINA C", freq="ME")
balanca_petro = lake.comercio_exterior.balanca_comercial("petroleo", freq="ME")
deriv_prod    = lake.processamento.nacional(freq="ME")

# O spread entre varejo e input de refino reflete:
# - Eficiência das refinarias nacionais vs. importação de derivados prontos
# - Política de paridade de importação da Petrobras (PPI)
# - Carga tributária (ICMS, CIDE, PIS/COFINS)
```

---

### 4. Autossuficiência energética — balanço nacional

```python
# Quanto o Brasil depende de importação de petróleo vs. produção própria?
prod   = lake.producao.nacional("petroleo", freq="YE")
imp    = lake.comercio_exterior.serie_temporal("petroleo", "importacoes", freq="YE")
exp    = lake.comercio_exterior.serie_temporal("petroleo", "exportacoes", freq="YE")

df = (
    prod.rename(columns={"volume": "producao"})
    .merge(imp.rename(columns={"volume": "importacao"}), on="periodo", how="left")
    .merge(exp.rename(columns={"volume": "exportacao"}), on="periodo", how="left")
    .fillna(0)
)
df["consumo_aparente"]    = df["producao"] + df["importacao"] - df["exportacao"]
df["autossuficiencia_pct"] = df["producao"] / df["consumo_aparente"] * 100
print(df[["periodo", "autossuficiencia_pct"]].tail(10))
```

---

### 5. Índice de concentração de mercado E&P (HHI)

```python
# Herfindahl-Hirschman Index por operador
# > 2500 = mercado concentrado | < 1500 = competitivo
import numpy as np

prod_poco = lake.producao.por_poco(start="2024-01", end="2024-12")
shares = (
    prod_poco.groupby("operador")["oleo_bbl_d"].sum()
    / prod_poco["oleo_bbl_d"].sum() * 100
)
hhi = float((shares ** 2).sum())
print(f"HHI (2024): {hhi:.0f}")

# Série histórica do HHI — revela consolidação ou entrada de novos operadores
# Nota: 2021+ tem snapshots trimestrais repetidos mensalmente; médias anuais
# são corretas mesmo assim, mas pesos mensais são artificialmente iguais por trimestre.
hhi_hist = {}
for ano in range(2010, 2025):
    df = lake.producao.por_poco(start=f"{ano}-01", end=f"{ano}-12")
    if df.empty: continue
    # 2021+: desduplicar via média anual por operador evita viés de snapshot
    s = df.groupby("operador")["oleo_bbl_d"].mean()
    hhi_hist[ano] = float(((s / s.sum() * 100) ** 2).sum())

pd.Series(hhi_hist, name="HHI").plot(title="Concentração do mercado de E&P (HHI)")
```

---

### 6. Curva de declínio por campo — ajuste exponencial (scipy)

```python
# Declínio de produção: q(t) = q0 * exp(-D*t)
# Taxa de declínio anual implícita — chave para estimativa de reservas
import numpy as np
from scipy.optimize import curve_fit

# ⚠ DS14 2021+: snapshots TRIMESTRAIS repetidos por 3 meses.
# Ajustar Arps com step=1 mês sobre esses dados gera taxa de declínio ~3× menor.
# OBRIGATÓRIO: resamplar para trimestral antes de qualquer ajuste de curva.
prod = lake.producao.por_poco(bacia="Campos", start="2015-01")

campo_ts = (
    prod.groupby(["data", "campo"])["oleo_bbl_d"]
    .mean().reset_index().sort_values("data")
)

# Para dados que incluem 2021+: resamplar para frequência trimestral
campo_ts["trim"] = campo_ts["data"].dt.to_period("Q")
campo_ts_q = (
    campo_ts.groupby(["trim", "campo"])["oleo_bbl_d"]
    .mean().reset_index()
)

def declinio_exp(t, q0, D):
    return q0 * np.exp(-D * t)

# Ajuste para o campo de Roncador como exemplo (usando série trimestral)
campo_x = campo_ts_q[campo_ts_q["campo"] == "RONCADOR"]["oleo_bbl_d"].values
t = np.arange(len(campo_x))

popt, _ = curve_fit(declinio_exp, t, campo_x, p0=[campo_x.max(), 0.01], maxfev=5000)
q0, D = popt
# step=1 trimestre → taxa anual: 1 - exp(-D*4)
taxa_anual = 1 - np.exp(-D * 4)
print(f"q0 = {q0:,.0f} bbl/d | Taxa de declínio anual = {taxa_anual:.1%}")
# Para série pré-2021 (passo mensal): taxa_anual = 1 - exp(-D * 12)
```

---

### 7. Screening de rodadas — atratividade fiscal por bacia

```python
# Estimar geração esperada de participações governamentais por bacia
# Útil para calibrar bônus de assinatura em novas rodadas
#
# IMPORTANTE: royalties() é por ente federativo, sem granularidade de campo.
# Para análise por bacia, use Participação Especial (PE), que tem campo e bacia.

pe = lake.participacoes.participacao_especial(fonte="campos", start="2015-01")
# pe tem colunas: campo, bacia, operador, valor_rs

pe_bacia = (
    pe.groupby("bacia")["valor_rs"]
    .sum()
    .sort_values(ascending=False)
)
print("Participação Especial histórica por bacia (R$):")
print(pe_bacia.head(10))

# Para completar com royalties por bacia (dado que royalties() não tem campo),
# usar produção por bacia como proxy de distribuição:
prod_bacia = (
    lake.producao.por_poco(start="2015-01")
    .groupby("bacia")["oleo_bbl_d"].mean()
    .rename("producao_media_bbl_d")
)
roy_total = lake.participacoes.royalties(start="2015-01")["valor_rs"].sum()
# Distribuir royalties proporcionalmente à produção por bacia (aproximação)
dist = prod_bacia / prod_bacia.sum() * roy_total
print("\nRoyalties estimados por bacia (proxy via produção):")
print(dist.sort_values(ascending=False).head(10))
```

---

### 8. Sazonalidade do diesel — calendário agrícola

```python
# O diesel tem forte sazonalidade ligada às safras de soja e milho
# Essencial para estimativas de demanda trimestral
sazon = lake.vendas.sazonalidade("ÓLEO DIESEL")
# meses 3-5 (plantio 1ª safra) e 8-10 (colheita 2ª safra) têm pico

# Crosscheck com biodiesel: aumento de B20/B25 amplifica a curva de diesel
bio = lake.biocombustiveis.serie_nacional("BIODIESEL", freq="ME")
bio["mes"] = bio["periodo"].apply(lambda p: p.month)

import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(12, 4))
sazon.plot(x="mes", y="indice_sazonal", ax=ax, marker="o", label="Índice sazonal diesel")
ax.axhline(1.0, color="gray", linestyle="--")
ax.set_xticks(range(1, 13))
ax.set_xticklabels(["Jan","Fev","Mar","Abr","Mai","Jun","Jul","Ago","Set","Out","Nov","Dez"])
plt.tight_layout()
```

---

### 9. Análise de séries longas (1947–atual)

```python
# DS17 cobre 79 anos — maior série de consumo energético da América Latina
# ATENÇÃO: unidades mudaram em 1990
df_hist = lake.vendas.get(fonte="historico")   # 1947–1989 em toneladas métricas
df_mod  = lake.vendas.get(fonte="nacional")    # 1990–atual em m³

# NÃO concatene diretamente sem converter unidades
# Gasolina: 1 tonelada ≈ 1.333 m³  |  Diesel: 1 tonelada ≈ 1.176 m³
CONV = {"GASOLINA": 1.333, "ÓLEO DIESEL": 1.176, "GLP": 1.961}
```

---

### 10. Dados geoespaciais (DS36)

```python
import geopandas as gpd  # pip install geopandas

shp = "data/05_dados_tecnicos/36_dados_georreferenciados_bacias/blocos-em-contrato.shp"
gdf = gpd.read_file(shp)  # CRS: WGS84 (EPSG:4326)
print(gdf[["BLOCO", "BACIA", "OPERADOR", "FASE", "geometry"]].head())

# Plotar blocos por fase exploratória
gdf.plot(column="FASE", legend=True, figsize=(12, 8), cmap="tab10")
```

---

---

### 11. Mercado de gás natural — comercialização e preços por segmento

```python
# DS22 — três segmentos de mercado com preços médios ponderados
from anp_lake.utils.io import read_anp_csv

# Distribuidoras e consumidores livres (preços regulados × mercado livre)
df_dist = read_anp_csv("data/02_producao_logistica/22_comercializacao_gas_natural/distribuidoras-consumidores-livres.csv")

# Preço médio entre produtores (gás rico, upstream)
df_prod = read_anp_csv("data/02_producao_logistica/22_comercializacao_gas_natural/vendas-entre-produtores.csv")

# Diferencial upstream vs. distribuição = spread de processamento + margem de transporte
# Cruzar com DS20 (gasodutos) para entender gargalos de transporte por ponto de entrega
```

---

### 12. Análise do ciclo de vida de contratos E&P

```python
# Rastrear um bloco desde a licitação até as participações governamentais geradas:
# DS29 (rodada/bônus) → DS28 (concessionários) → DS24 (fase exploração)
#   → DS25 (desenvolvimento) → DS14 (produção) → DS32 (PE por campo)

rodadas = lake.ep.rodadas(apenas_vencedoras=True)
concession = lake.ep.concessionarios()

# Calcular ROI implícito de blocos históricos
# (PE acumulada DS32) / (bônus pago DS29 + CAPEX previsto DS26)
#
# ATENÇÃO: use participacao_especial(fonte="campos"), NÃO royalties().
# royalties() é por ente federativo e NÃO tem granularidade confiável por campo.
pe_acum = (
    lake.participacoes.participacao_especial(fonte="campos", start="2010-01")
    .groupby("campo")["valor_rs"].sum()
)
bonus_blocos = rodadas.groupby("bloco")["bonus_rs"].sum() if "bonus_rs" in rodadas.columns else None
capex_prev = lake.ep.previsao_investimentos()  # DS26

# Note: ROI real exige CAPEX realizado (não disponível publicamente)
# Esta análise dá o "revenue multiple" (PE/bônus) como proxy de retorno fiscal
```

---

### 13. Análise de conformidade e risco regulatório

```python
# DS02 (autuações) × DS08 (multas) × DS09 (PMQC) — perfil de risco de distribuidoras
from anp_lake.utils.io import read_anp_csv

# Multas por CNPJ (DS08) — requer dados baixados
from anp_lake.utils.io import read_anp_csv, read_anp_xlsx

multas = read_anp_csv("data/01_precos_abastecimento/08_multas_aplicadas/multas-2023.csv")
# DS02 é publicado em formato XLSX — use read_anp_xlsx (ou read_anp_file para dispatch automático)
autuacoes = read_anp_xlsx("data/01_precos_abastecimento/02_acoes_fiscalizacao_abastecimento/dados-fisc-a-partir-2019.xlsx")

# PMQC — parâmetros físico-químicos (não conformidade de qualidade)
pmqc = lake.pmqc.get(produto="GASOLINA C", start="2023-01")

# Análise de reincidência de autuações (operadora × tipo de infração)
# Útil para due diligence de redes de postos e distribuidoras
```

---

### 14. Logística de abastecimento — gargalos e capacidade

```python
# DS06 (tancagem) × DS07 (capacidade de terminais) × DS17 (vendas/demanda)
# Identificar UFs com baixa relação capacidade/fluxo (risco de desabastecimento)
#
# USE DS17 (vendas) como denominador do days-of-cover, NÃO DS18.
# DS18 registra fluxo logístico com dupla contagem — o mesmo volume aparece
# várias vezes ao transitar por terminais intermediários.

# Método recomendado via SDK (filtra segmento para excluir usinas e refinarias)
doc = lake.logistica.days_of_cover(
    produto="ÓLEO DIESEL",
    segmentos_distribuicao=["TERMINAL", "BASE DE DISTRIBUIÇÃO", "BASES DO RAMO"],
)
# colunas: uf, capacidade_m3, mov_mensal_m3, days_of_cover
# Aviso: PR/GO/MT podem apresentar valores elevados mesmo com filtro,
# pois ainda incluem capacidade de refinarias locais.

# Alternativa manual com DS17 como denominador (mais preciso para varejo):
tanc = lake.logistica.tancagem()
tanc_uf = tanc.groupby("uf")["capacidade_m3"].sum()
vendas_uf = lake.vendas.get(produto="ÓLEO DIESEL", start="2024-01").groupby("uf")["volume_m3"].mean()
doc_manual = (tanc_uf / vendas_uf * 30).rename("days_of_cover_varejo").sort_values()
```

---

### 15. Movimentação aquaviária e portos estratégicos

```python
# DS19 — terminais aquaviários (set/2022–presente)
# Identificar terminais com maior volume de petróleo importado
import glob, pandas as pd
from anp_lake.utils.io import read_anp_csv

aqua_files = sorted(glob.glob(
    "data/02_producao_logistica/19_movimentacao_terminais_aquaviarios/*.csv"
))[-12:]  # últimos 12 meses

if aqua_files:
    df_aqua = pd.concat([read_anp_csv(f) for f in aqua_files])
    # Ranking de terminais por volume de petróleo recebido
    if "Terminal" in df_aqua.columns and "Produto" in df_aqua.columns:
        top_terminais = (
            df_aqua[df_aqua["Produto"].str.contains("PETRÓLEO|petroleo", case=False, na=False)]
            .groupby("Terminal")["Volume (m³)"].sum()
            .sort_values(ascending=False)
            .head(10)
        )
        # Concentração de terminais = risco de supply chain em caso de incidente
```

---

### 16. Dados técnicos E&P — acervo de poços e sísmica (DS35/DS36/DS39)

```python
import geopandas as gpd  # pip install geopandas

# DS36 — Blocos em contrato (shapefile)
blocos_gdf = gpd.read_file(
    "data/05_dados_tecnicos/36_dados_georreferenciados_bacias/blocos-em-contrato.shp"
)

# DS35 — Poços públicos históricos
from anp_lake.utils.io import read_anp_csv
pocos = read_anp_csv("data/05_dados_tecnicos/35_acervo_dados_tecnicos_bdep/pocos-publicos-2023.csv")

# DS39 — Resultado de Poço (taxa de sucesso exploratório por bacia)
# Resultado: "Seco" / "Com indícios" / "Descoberta comercial"
resultados = read_anp_csv("data/05_dados_tecnicos/39_resultado_poco/resultado-poco.csv")
if not resultados.empty and "Resultado" in resultados.columns:
    taxa_sucesso = (
        resultados.groupby("Bacia Sedimentar")["Resultado"]
        .value_counts(normalize=True)
        .unstack(fill_value=0)
        * 100
    )
    # Taxa de sucesso = % de poços com descoberta comercial por bacia
    # Essencial para estimar valor esperado de blocos inexplorados
```

---

### 17. Análise de conteúdo local e risco contratual (DS30/DS31)

```python
# DS30 — Aditamentos de conteúdo local (2018)
# DS31 — Fiscalização de conformidade com CL
from anp_lake.utils.io import read_anp_csv

aditamentos = read_anp_csv("data/03_exploracao_producao/30_aditamento_conteudo_local/aditamento-conteudo-local.csv")
fiscalizacao = read_anp_csv("data/03_exploracao_producao/31_fiscalizacao_conteudo_local/desenvolvimento-offshore.csv")

if not fiscalizacao.empty:
    # Operadores com maior gap entre CL obrigatório e CL realizado
    if "Percentual de CL Obrigatório (%)" in fiscalizacao.columns:
        fiscalizacao["gap_cl"] = (
            fiscalizacao["Percentual de CL Obrigatório (%)"]
            - fiscalizacao.get("Percentual de CL Realizado (%)", 0)
        )
        risco_cl = (
            fiscalizacao.groupby("Operador")["gap_cl"]
            .mean().sort_values(ascending=False)
        )
        # Gap positivo = operador está abaixo da cota → risco de multa
```

---

### 18. Anuário Estatístico — série histórica consolidada (DS42)

```python
# DS42 — 8 edições do anuário cobrindo 2008–2024
# Útil para séries longas de reservas, refino e biocombustíveis não disponíveis em outros datasets
import glob
from anp_lake.utils.io import read_anp_csv

anuario_files = glob.glob("data/06_pesquisa_desenvolvimento/42_anuario_estatistico/**/*.csv",
                          recursive=True)

# Cada edição tem tabelas de: reservas provadas, produção por campo, capacidade de refino,
# consumo de energia, biocombustíveis, comércio exterior — janela de 10 anos por edição

# Concatenar edições para série de reservas provadas (2008–2024)
# Compare com produção acumulada para calcular R/P ratio (anos de reserva restantes)
```

---

## Modelagem Preditiva e Machine Learning

Este data lake é particularmente adequado para ML devido ao volume histórico, granularidade
geográfica e múltiplos sinais correlacionados. Exemplos abaixo usam **scikit-learn**,
**XGBoost**, **statsmodels** e **TensorFlow/Keras**.

---

### KMeans — Segmentação de postos por perfil de preço

> **O que buscamos:** Revelar se o mercado tem estrutura bipartida (postos premium vs. commoditizados), identificar regiões onde um único cluster domina (poder de precificação), e sinalizar targets de due diligence para aquisição/avaliação de redes de postos.

```python
# Identificar clusters de postos com comportamento de preço distinto
# Aplicações: análise de concentração regional, due diligence de bandeiras,
#             identificação de práticas anti-competitivas
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
import pandas as pd
from anp_lake import ANPDataLake

lake = ANPDataLake()
df = lake.precos.get(produto="GASOLINA C", uf="SP", start="2024-01", end="2024-12")

features = (
    df.groupby("revenda")
    .agg(
        preco_medio  =("preco_venda",    "mean"),
        volatilidade =("preco_venda",    "std"),
        margem_media =("margem_bruta",   "mean"),
        n_registros  =("preco_venda",    "count"),
    )
    .dropna()
)

X = StandardScaler().fit_transform(features)
km = KMeans(n_clusters=4, random_state=42, n_init=10)
features["cluster"] = km.fit_predict(X)

# Perfil médio por cluster
print(features.groupby("cluster").mean().round(3))
# Cluster com preço alto + baixa volatilidade = postos premium em localização nobre
# Cluster com margem negativa = suspeita de erro de cadastro ou dado atípico
```

---

### Isolation Forest — Detecção de anomalias de preço

> **O que buscamos:** Postos com preços sistematicamente anômalos podem indicar conluio regional, desvio de combustível adulterado, ou dados de qualidade questionável — relevante para compliance de distribuidoras e sizing de risco regulatório em due diligence.

```python
# Detectar postos com preços estatisticamente anômalos
# Útil como proxy para práticas anti-competitivas, cartel regional ou erro de data entry
from sklearn.ensemble import IsolationForest

df = lake.precos.get(produto="GASOLINA C", start="2024-01")
feat = df[["preco_venda", "margem_bruta"]].dropna()

iso = IsolationForest(contamination=0.02, random_state=42)
feat = feat.copy()
feat["anomalia"] = iso.fit_predict(feat)

anomalos = df.loc[feat["anomalia"] == -1]
print(f"{len(anomalos)} registros anômalos ({len(anomalos)/len(df)*100:.1f}%)")
print(anomalos.groupby("uf")[["preco_venda", "margem_bruta"]].describe())
```

---

### PCA — Fatores latentes de preço regional

> **O que buscamos:** Se 1–2 componentes explicam >80% da variância, o mercado está integrado (arbitragem eficiente). Múltiplos fatores com pesos regionais fortes revelam segmentação por logística ou diferencial de ICMS — oportunidade de precificação diferenciada por praça e insumo para modelagem de margem por estado.

```python
# Quantos fatores independentes explicam a variação de preços entre estados?
# Revela estrutura do mercado: fator nacional, diferencial logístico, efeito ICMS
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
import numpy as np

df = lake.precos.get(produto="GASOLINA C", start="2020-01")
pivot = (
    df.groupby(["data_coleta", "uf"])["preco_venda"]
    .mean().unstack("uf").dropna()
)

X = StandardScaler().fit_transform(pivot)
pca = PCA().fit(X)

var_acum = np.cumsum(pca.explained_variance_ratio_)
n_fatores = int(np.argmax(var_acum >= 0.90)) + 1
print(f"{n_fatores} fatores explicam 90% da variância de preços entre estados")

# Loadings: quais UFs têm maior peso em cada componente
loadings = pd.DataFrame(
    pca.components_[:n_fatores].T,
    index=pivot.columns,
    columns=[f"PC{i+1}" for i in range(n_fatores)],
)
print(loadings.sort_values("PC1", ascending=False))
```

---

### Gradient Boosting — Previsão de royalties

> **O que buscamos:** Projetar receita de royalties 12–24 meses à frente para valuation de blocos E&P e stress test de Brent — insumo direto para modelos de LBO, NAV ou análise de cobertura de dívida de empresas com receitas royalty-linked.

```python
# Projetar receita de royalties com base em produção e preço de referência
# Modelo walk-forward para respeitar a ordem temporal dos dados
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import mean_absolute_percentage_error
import numpy as np

prod = lake.producao.nacional("petroleo", freq="ME")
roy  = lake.participacoes.royalties().groupby("data")["valor_rs"].sum().reset_index()

df_m = (
    roy.assign(periodo=pd.to_datetime(roy["data"]).dt.to_period("M"))
    .merge(prod.rename(columns={"volume": "producao_m3"}), on="periodo")
    .sort_values("data")
    .dropna()
)

X = df_m[["producao_m3"]].values
y = df_m["valor_rs"].values

tscv  = TimeSeriesSplit(n_splits=5)
model = GradientBoostingRegressor(n_estimators=200, max_depth=4, random_state=42)

mapes = []
for train_idx, val_idx in tscv.split(X):
    model.fit(X[train_idx], y[train_idx])
    mapes.append(mean_absolute_percentage_error(y[val_idx], model.predict(X[val_idx])))

print(f"MAPE médio walk-forward: {np.mean(mapes):.1%}")
model.fit(X, y)  # retreinar no conjunto completo para produção
```

---

### XGBoost — Forecasting de demanda de combustíveis

> **O que buscamos:** Estimar volumes futuros de diesel para sizing de capacidade logística, projeção de receita de distribuidoras e detectar antecipação de safra agrícola como driver não-óbvio de demanda — relevante para análise de distribuidores regionais e terminais de armazenagem.

```python
# Prever demanda mensal de diesel com features calendário e lags históricos
# Features de safra agrícola melhoram significativamente o R²
import xgboost as xgb
from sklearn.model_selection import TimeSeriesSplit
import numpy as np

df = lake.vendas.get(produto="ÓLEO DIESEL", start="2005-01")
ts = df.groupby("data")["vendas_m3"].sum().reset_index().sort_values("data")

def add_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["mes"]       = df["data"].dt.month
    df["ano"]       = df["data"].dt.year
    df["trimestre"] = df["data"].dt.quarter
    df["is_safra"]  = df["mes"].isin([3, 4, 5, 8, 9, 10]).astype(int)
    for lag in [1, 2, 3, 12]:
        df[f"lag_{lag}m"] = df["vendas_m3"].shift(lag)
    df["roll_3m"]  = df["vendas_m3"].shift(1).rolling(3).mean()
    df["roll_12m"] = df["vendas_m3"].shift(1).rolling(12).mean()
    return df.dropna()

ts_feat = add_features(ts)
feat_cols = [c for c in ts_feat.columns if c not in ("data", "vendas_m3")]

model = xgb.XGBRegressor(
    n_estimators=300, max_depth=5, learning_rate=0.05,
    subsample=0.8, colsample_bytree=0.8, random_state=42,
)
model.fit(ts_feat[feat_cols], ts_feat["vendas_m3"])

fi = pd.Series(model.feature_importances_, index=feat_cols).sort_values(ascending=False)
print("Top drivers de demanda de diesel:")
print(fi.head(8))
# Tipicamente: lag_1m >> roll_12m > is_safra > mes
```

---

### statsmodels — Decomposição de série e SARIMA

> **O que buscamos:** Separar o efeito estrutural (crescimento/queda secular) do sazonal permite medir o impacto real de políticas de preços Petrobras ou mandatos de biodiesel, isolando o ruído do calendário. A previsão SARIMA fornece baseline probabilístico para projeções de volume.

```python
# Separar tendência, sazonalidade e ruído nas vendas de gasolina
# Essencial para isolar efeito de políticas vs. ciclo sazonal
from statsmodels.tsa.seasonal import seasonal_decompose
from statsmodels.tsa.statespace.sarimax import SARIMAX
import warnings

df = lake.vendas.get(produto="GASOLINA C", start="2010-01")
ts = (
    df.groupby("data")["vendas_m3"].sum()
    .asfreq("MS").interpolate()
)

# Decomposição multiplicativa (sazonalidade proporcional ao nível)
decomp = seasonal_decompose(ts, model="multiplicative", period=12)
decomp.plot()

# A tendência revela:
# - Penetração do flex-fuel (2003-2010): alta
# - Crise 2015-2016: queda abrupta
# - Política de preços Petrobras 2013-2022: distorção de demanda
# - COVID-19 2020: colapso seguido de V-shape recovery

# SARIMA para previsão dos próximos 12 meses
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    sarima = SARIMAX(ts, order=(1, 1, 1), seasonal_order=(1, 1, 1, 12))
    res = sarima.fit(disp=False)

forecast = res.get_forecast(steps=12)
print(forecast.conf_int())
```

---

### TensorFlow/Keras — LSTM para curva de declínio de produção

> **O que buscamos:** Modelar curvas de declínio não-lineares em campos maduros com recompletações e intervenções operacionais, onde o ajuste exponencial simples falha. O output é o perfil de produção futuro normalizado para cálculo de PV10 de reservas remanescentes.

```python
# Modelar e projetar declínio de produção com LSTM
# Mais robusto que ajuste exponencial simples para campos maduros
# com recompletações e intervenções operacionais

import numpy as np
import pandas as pd
import tensorflow as tf
from tensorflow import keras

lake = ANPDataLake()
prod = lake.producao.por_poco(bacia="Campos", start="2010-01")

campo_ts = (
    prod.groupby(["data", "poco"])["oleo_bbl_d"]
    .mean().unstack("poco").fillna(0)
)

v_min, v_max = campo_ts.values.min(), campo_ts.values.max()
v_norm = (campo_ts.values - v_min) / (v_max - v_min + 1e-8)

def make_sequences(series: np.ndarray, window: int = 12):
    X, y = [], []
    for i in range(len(series) - window):
        X.append(series[i:i + window])
        y.append(series[i + window])
    return np.array(X), np.array(y)

seqs  = [make_sequences(v_norm[:, i]) for i in range(v_norm.shape[1])]
X_all = np.vstack([s[0] for s in seqs])[:, :, np.newaxis]
y_all = np.concatenate([s[1] for s in seqs])

model = keras.Sequential([
    keras.layers.LSTM(64, return_sequences=True, input_shape=(12, 1)),
    keras.layers.LSTM(32),
    keras.layers.Dense(16, activation="relu"),
    keras.layers.Dense(1),
])
model.compile(optimizer="adam", loss="mse")
model.fit(X_all, y_all, epochs=30, batch_size=64, validation_split=0.1, verbose=0)

def projetar(historico: np.ndarray, n_meses: int = 24) -> np.ndarray:
    """Projeta produção futura dado histórico normalizado de 12+ meses."""
    seq = historico[-12:].copy()
    proj = []
    for _ in range(n_meses):
        p = model.predict(seq[np.newaxis, :, np.newaxis], verbose=0)[0, 0]
        proj.append(p)
        seq = np.append(seq[1:], p)
    return np.array(proj) * (v_max - v_min) + v_min
```

---

### Survival Analysis — tempo de vida útil de poços (DS14)

> **O que buscamos:** Estimar a expectativa de vida restante de um portfólio de poços para calcular o CAPEX de manutenção e recompletação necessário, e construir intervalos de confiança na curva de produção agregada — essencial para modelagem de fluxo de caixa de blocos maduros.

```python
# Estimar probabilidade de um poço estar ainda ativo após N meses
# Útil para projeção de produção agregada de portfólio de blocos
from lifelines import KaplanMeierFitter  # pip install lifelines

prod_poco = lake.producao.por_poco(bacia="Campos", start="2005-01")

# Calcular duração de produção de cada poço
vida_pocos = (
    prod_poco[prod_poco["oleo_bbl_d"] > 0]
    .groupby("poco")["data"]
    .agg(inicio="min", fim="max")
)
vida_pocos["duracao_meses"] = (
    (vida_pocos["fim"] - vida_pocos["inicio"]).dt.days / 30
).astype(int)
vida_pocos["censurado"] = (vida_pocos["fim"] == vida_pocos["fim"].max()).astype(int)
# censurado=1 = poço ainda ativo (não observamos o fim)

kmf = KaplanMeierFitter()
kmf.fit(vida_pocos["duracao_meses"], event_observed=1 - vida_pocos["censurado"])
# kmf.median_survival_time_ = mediana do tempo de vida de um poço
print(f"Mediana de vida útil de poços na bacia de Campos: {kmf.median_survival_time_:.0f} meses")
```

---

### NLP — classificação de incidentes por causa raiz (DS33)

> **O que buscamos:** Quantificar a frequência de incidentes por categoria (vazamentos, explosões, fadiga estrutural) por operador/bacia para construir um índice de risco ESG-operacional — diferencial em due diligence de ativos offshore e scoring de contraparte.

```python
# Classificar descrições de incidentes automaticamente usando TF-IDF + Naive Bayes
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from anp_lake.utils.io import read_anp_csv

incidentes = read_anp_csv("data/03_exploracao_producao/33_incidentes_seguranca_operacional/Incidentes.csv")
tipos = read_anp_csv("data/03_exploracao_producao/33_incidentes_seguranca_operacional/Incidentes-tipo.csv")

if not incidentes.empty and "Descrição" in incidentes.columns:
    df = incidentes.merge(tipos, on="ID do Incidente", how="left").dropna(subset=["Descrição"])

    # Pipeline TF-IDF + classificador por tipo
    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(max_features=500, ngram_range=(1, 2), min_df=2)),
        ("clf",   MultinomialNB()),
    ])

    # Treinar em dados históricos; prever categoria de incidentes sem classificação
    # Aplicação: triagem automática de novos incidentes reportados, análise de frequência
    #            por tipo para operadores específicos
```

---

### VAR — modelo vetorial autoregressivo para mercado de gás (DS20 × DS22)

> **O que buscamos:** Testar se choques de oferta no transporte de gás (gasodutos) se propagam para preços ao consumidor, em quanto tempo, e se o efeito é bidirecional — essencial para modelar pass-through em contratos de fornecimento de longo prazo e precificação de capacidade de transporte.

```python
# Modelar interdependência entre volume movimentado em gasodutos e preços de comercialização
from statsmodels.tsa.vector_ar.var_model import VAR
from anp_lake.utils.io import read_anp_csv
import glob, pandas as pd

# Movimentação em gasodutos (DS20 — arquivos mensais)
gas_files = sorted(glob.glob("data/02_producao_logistica/20_movimentacao_gas_gasodutos/*.csv"))
if gas_files:
    df_gas = pd.concat([read_anp_csv(f) for f in gas_files])

    # Comercialização (DS22 — preços e volumes)
    df_com = read_anp_csv("data/02_producao_logistica/22_comercializacao_gas_natural/distribuidoras-consumidores-livres.csv")

    # VAR permite testar: choque de volume de transporte Granger-causa preço?
    # E vice-versa (preço alto reduz demanda e volume transportado?)
    # Impulse response functions mostram efeito dinâmico ao longo de N períodos
    model = VAR(df_endog)  # df_endog = [volume, preco] alinhados por período
    results = model.fit(maxlags=6, ic="aic")
    irf = results.irf(periods=12)
```

---

### Graph Analysis — rede de operadores × campos × bacias

> **O que buscamos:** Identificar operadores-hub com alta betweenness centrality (indispensáveis para a conectividade do sistema) e campos com múltiplos co-concessionários — input para análise antitruste de concentração de mercado E&P e avaliação de sinergias em M&A.

```python
# Construir grafo bipartido: operadores ↔ campos (DS28 × DS14)
# Identificar: operadores centrais, campos compartilhados, clusters de bacia
import networkx as nx  # pip install networkx

concession = lake.ep.concessionarios()
if not concession.empty:
    G = nx.Graph()
    for _, row in concession.iterrows():
        operador = row.get("operador") or row.get("empresa")
        campo    = row.get("campo") or row.get("bloco")
        if operador and campo:
            G.add_edge(str(operador), str(campo), weight=row.get("participacao_pct", 100))

    # Métricas de rede
    grau_operadores = {n: G.degree(n) for n in G.nodes() if n in concession["operador"].values}
    hubs = sorted(grau_operadores, key=grau_operadores.get, reverse=True)[:5]
    print("Operadores com maior número de campos/contratos (hubs de rede):", hubs)

    # Betweenness centrality: quais operadores conectam diferentes bacias?
    bc = nx.betweenness_centrality(G, normalized=True)
```

---

### Idéias de análise para geração de insights de investment banking

| Pergunta | Datasets | Abordagem sugerida |
|---|---|---|
| Qual campo terá maior queda de royalties nos próximos 3 anos? | DS14 × DS32 | Declínio LSTM + projeção de royalty yield |
| Quais distribuidoras têm maior risco de compressão de margem? | DS01 × DS15 × DS21 | Crack spread regional + regressão |
| O pré-sal canibaliza produção pós-sal? | DS14 por bacia | Decomposição de série + correlação negativa |
| Quais blocos da rodada recente têm melhor IRR histórico comparável? | DS29 × DS32 × DS14 | HHI + royalty yield + cluster de bacias |
| O aumento do biodiesel comprimiu a demanda de diesel fóssil? | DS16 × DS17 | Causalidade de Granger (statsmodels) |
| Qual refinaria tem maior risco de ativo encalhado (stranded asset)? | DS15 × DS17 × DS21 | Mix de derivados + penetração de derivados importados |
| Postos de qual bandeira têm menor risco de conformidade de combustível? | DS09 × DS01 | PMQC clustering + prêmio de preço |
| Qual o impacto de um choque de -30% no Brent sobre royalties nacionais? | DS32 × preço Brent externo | Simulação Monte Carlo com GBR |
| Há arbitragem regional de preço de GLP que não foi capturada pelo mercado? | DS01 (GLP) × DS07 | PCA + Z-score por praça |
| Qual operador tem a maior exposição a incidentes por barril produzido? | DS33 × DS14 | Ratio análise + série temporal |

---

## Exemplos de código — arquivos na pasta `examples/`

| Arquivo | Conteúdo | Principais datasets |
|---|---|---|
| `01_precos_combustiveis.py` | Preços semanais, médias por estado, ranking de bandeiras | DS01 |
| `02_producao_petroleo_gas.py` | Produção nacional, por estado, pré-sal vs. total | DS13, DS14 |
| `03_correlacoes_cruzadas.py` | Correlações entre 5 pares de datasets | DS01 × DS13 × DS16 × DS17 × DS32 |
| `04_download_e_quickstart.py` | Download e primeira análise de qualquer dataset | Todos |
| `05_ep_royalties_valuation.py` | Royalty yield, HHI, declínio exponencial, autossuficiência | DS14, DS28, DS29, DS32, DS21 |
| `06_machine_learning.py` | KMeans, Isolation Forest, PCA, GBR, XGBoost, SARIMA, Monte Carlo | DS01, DS17, DS32 |
| `07_comex_refino_logistica.py` | Balanço comercial, parceiros, mix de refinarias, crack spread | DS15, DS21 |
| `08_deep_learning_decline_curves.py` | LSTM nacional, LSTM por campo, autoencoder, ensemble + CI | DS13, DS14 |
| `09_mercado_gas_natural.py` | Gás, biodiesel × diesel, mandato B20, flex-fuel, Granger | DS16, DS17, DS22 |
| `10_declinio_backtesting.py` | Arps exp. vs. hiperbólico, bootstrap IC 90%, rolling-origin backtest, PV10 P10/P50/P90 × Brent | DS14 |
| `11_demanda_walk_forward.py` | XGBoost × SARIMA × Naive, 8-fold walk-forward, acurácia direcional, forecast IC 95% | DS17, DS01 |
| `12_monte_carlo_valuation.py` | Monte Carlo 50k cenários, Cholesky corr., tornado de sensibilidade, sumário Bear/Base/Bull | DS14, DS32 |
| `13_painel_correlacao_ml.py` | Catálogo → build_panel → matriz de correlação → lead/lag → ts_features → GradientBoosting walk-forward | DS01, DS13, DS16, DS17, DS32 |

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
