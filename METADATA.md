# Data Lake ANP — Metadados Completos

**Fonte**: Agência Nacional do Petróleo, Gás Natural e Biocombustíveis (ANP)  
**Portais**: [dados.gov.br/ANP](https://dados.gov.br/dados/organizacoes/visualizar/agencia-nacional-do-petroleo-gas-natural-e-biocombustiveis-anp) | [gov.br/anp/dados-abertos](https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos)  
**Plano de Dados Abertos vigente**: 2024–2026 (inventário atualizado em dezembro/2025)  
**Última revisão deste documento**: junho/2026  
**Total de conjuntos de dados**: 42  

---

## Sumário

- [Grupo 1 — Preços e Abastecimento](#grupo-1--preços-e-abastecimento) (12 datasets)
- [Grupo 2 — Produção e Logística](#grupo-2--produção-e-logística) (10 datasets)
- [Grupo 3 — Exploração e Produção (E&P)](#grupo-3--exploração-e-produção-ep) (11 datasets)
- [Grupo 4 — Gás Natural](#grupo-4--gás-natural) (1 dataset)
- [Grupo 5 — Dados Técnicos e Exploratórios](#grupo-5--dados-técnicos-e-exploratórios) (5 datasets)
- [Grupo 6 — Pesquisa, Desenvolvimento e Administração](#grupo-6--pesquisa-desenvolvimento-e-administração) (3 datasets)
- [Plataformas de Acesso](#plataformas-de-acesso)
- [Notas Técnicas Gerais](#notas-técnicas-gerais)
- [Mapa de Correlações Analíticas](#mapa-de-correlações-analíticas)

---

## Grupo 1 — Preços e Abastecimento

### 01 · Série Histórica de Preços de Combustíveis e de GLP

| Campo | Valor |
|---|---|
| **Diretório** | `data/01_precos_abastecimento/01_serie_historica_precos_combustiveis/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/serie-historica-de-precos-de-combustiveis |
| **dados.gov.br** | https://dados.gov.br/dados/conjuntos-dados/serie-historica-de-precos-de-combustiveis-e-de-glp |
| **Período** | 2004–2026 |
| **Atualização** | Semanal (pesquisa de campo); disponibilização semestral, mensal e em janelas de 4 semanas |
| **Formatos** | CSV, XLSX, ZIP |

**Descrição**: Pesquisa semanal de preços praticados por revendedores de combustíveis automotivos e GLP em botijão de 13 kg em todo o Brasil, realizada por empresa contratada pela ANP conforme Lei 9.478/1997 (Art. 8).

**Produtos cobertos**: Óleo diesel S-500, Óleo diesel S-10, Gasolina C, GNV (gás natural veicular), GLP P13

**Recursos (arquivos) disponíveis**:

| Recurso | Cobertura | Formato |
|---|---|---|
| Arquivos semestrais (2004–2022) | Histórico completo semestral | CSV/XLSX por semestre |
| Arquivo mensal corrente | Mês mais recente | CSV |
| Janela móvel 4 semanas | Últimas 4 semanas | CSV |
| Metadados | Estrutura dos campos | PDF (atualizado mar/2026) |

**Campos principais**:
- `Produto` — tipo de combustível
- `Data da Coleta` — data da pesquisa de preço
- `Regiao`, `Estado`, `Municipio` — localização geográfica
- `Revenda` / `CNPJ da Revenda` — identificação do posto
- `Bandeira` — bandeira do posto revendedor
- `Preco de Venda` — preço praticado (R$/litro ou R$/kg para GLP)
- `Preco de Compra` — preço de aquisição declarado pelo posto
- `Margem Bruta` — diferença entre venda e compra

**Unidades**: R$/litro (combustíveis líquidos), R$/m³ (GNV), R$/13 kg (GLP P13)

---

### 02 · Ações de Fiscalização do Abastecimento

| Campo | Valor |
|---|---|
| **Diretório** | `data/01_precos_abastecimento/02_acoes_fiscalizacao_abastecimento/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/acoes-de-fiscalizacao |
| **Período** | 1998–2025 (dados até mai/2026) |
| **Atualização** | Mensal (com defasagem de 2 meses) |
| **Formatos** | XLSX |

**Descrição**: Registros de ações de fiscalização da cadeia de distribuição e revenda de combustíveis em todo o território nacional. Inclui autuações resultantes de irregularidades identificadas pelos fiscais da ANP.

**Recursos disponíveis**:

| Recurso | Cobertura | Formato |
|---|---|---|
| Fiscalização histórica | 1998–2018 | XLSX |
| Fiscalização recente | 2019–2025 | XLSX |

**Campos principais**:
- `Número do Auto de Infração`
- `Data da Autuação`
- `UF`, `Município`
- `Tipo de Estabelecimento` (posto, distribuidora, TRR, etc.)
- `CNPJ do Autuado` / `Razão Social`
- `Tipo de Irregularidade`
- `Status do Processo`

**Observação**: Autuados têm direito ao contraditório e ampla defesa; dados refletem processos administrativos que podem estar em andamento.

---

### 03 · Dados Cadastrais dos Revendedores Varejistas de Combustíveis Automotivos

| Campo | Valor |
|---|---|
| **Diretório** | `data/01_precos_abastecimento/03_cadastro_revendedores_varejistas/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-cadastrais-dos-revendedores-varejistas-de-combustiveis-automotivos |
| **Período** | Cadastro ativo (snapshot contínuo) |
| **Atualização** | Contínua (última: 02/jun/2026) |
| **Formatos** | CSV |

**Descrição**: Cadastro completo dos revendedores varejistas de combustíveis automotivos (postos de abastecimento) ativos no Brasil, regulados pela Lei 9.847/1999.

**Recursos disponíveis**:

| Recurso | Formato |
|---|---|
| `cadastro-revendedores-varejistas.csv` | CSV |
| Metadados | PDF |

**Campos principais**:
- `CNPJ`, `Razão Social`, `Nome Fantasia`
- `Logradouro`, `Número`, `Complemento`, `Bairro`, `Município`, `UF`, `CEP`
- `Telefone`, `E-mail`
- `Bandeira`
- `Situação Cadastral` (ativo/inativo)
- `Data de Registro ANP`
- `Modalidade` (posto revendedor, posto flutuante, etc.)

**Base legal**: Lei 9.847/1999

---

### 04 · Dados Cadastrais das Revendas de GLP

| Campo | Valor |
|---|---|
| **Diretório** | `data/01_precos_abastecimento/04_cadastro_revendas_glp/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-cadastrais-das-revendas-de-gas-liquefeito-de-petroleo |
| **Período** | Cadastro ativo |
| **Atualização** | Contínua (última: 02/jun/2026) |
| **Formatos** | CSV |

**Descrição**: Cadastro dos revendedores de Gás Liquefeito de Petróleo (GLP) autorizados pela ANP, incluindo revendas de botijões P13 e outras vasilhames.

**Recursos disponíveis**:

| Recurso | Formato |
|---|---|
| `cadastro-revendas-glp.csv` | CSV |
| Metadados | PDF |

**Campos principais**: CNPJ, Razão Social, endereço completo, bandeira distribuidora, situação cadastral, tipo de vasilhame comercializado, data de registro ANP.

**Publicação inicial**: 7 de abril de 2022

---

### 05 · Pontos de Abastecimento Autorizados

| Campo | Valor |
|---|---|
| **Diretório** | `data/01_precos_abastecimento/05_pontos_abastecimento_autorizados/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/pontos-de-abastecimento-autorizados |
| **Sistema** | https://spa.anp.gov.br/ |
| **Período** | Tempo real / snapshot atual |
| **Atualização** | Contínua (migrou para sistema dinâmico em mai/2024) |
| **Formatos** | Sistema web interativo (SPA); exportação CSV disponível via sistema |

**Descrição**: Pontos de abastecimento em operação no Brasil regulados pela Resolução ANP nº 939/2023. Inclui postos de gasolina, postos de GNV, postos de abastecimento marítimo e aeronáutico.

**Campos disponíveis via SPA**:
- Identificação do ponto (CNPJ, nome, endereço)
- Tipo de ponto de abastecimento
- Combustíveis autorizados para comercialização
- Coordenadas geográficas (latitude/longitude)
- Situação da autorização

**Nota**: Desde mai/2024, os dados são acessados exclusivamente pelo sistema SPA (https://spa.anp.gov.br/) em vez de arquivos estáticos periódicos.

---

### 06 · Tancagem do Abastecimento Nacional de Combustíveis

| Campo | Valor |
|---|---|
| **Diretório** | `data/01_precos_abastecimento/06_tancagem_abastecimento_nacional/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/tancagem-do-abastecimento-nacional-de-combustiveis |
| **Período** | jun/2022–abr/2026 |
| **Atualização** | Mensal |
| **Formatos** | CSV (arquivos mensais individuais); Dashboard Power BI |

**Descrição**: Capacidade de armazenagem de combustíveis por tipo de instalação (distribuidoras, TRR, produtores, terminais), produto e localização geográfica. Dashboard interativo disponível em Power BI.

**Recursos disponíveis**:

| Recurso | Cobertura | Formato |
|---|---|---|
| Arquivos mensais | jun/2022–abr/2026 (~47 arquivos) | CSV por mês |
| Dashboard Power BI | Visualização interativa | Power BI online |

**Campos principais**:
- `Mês/Ano de Referência`
- `UF`, `Município`, `Região`
- `Tipo de Instalação` (distribuidora, TRR, produtor, terminal, etc.)
- `Produto` (gasolina, diesel, etanol, GLP, querosene, etc.)
- `Capacidade Total (m³)` — capacidade instalada de tancagem

**Unidades**: m³

---

### 07 · Capacidade de Armazenagem de Terminais

| Campo | Valor |
|---|---|
| **Diretório** | `data/01_precos_abastecimento/07_capacidade_armazenagem_terminais/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/capacidade-de-armazenagem-de-terminais |
| **Atualização** | Regular (última: abr/2025) |
| **Formatos** | CSV, XLSX |

**Descrição**: Capacidade de armazenagem das instalações de logística de movimentação e armazenamento de produtos líquidos (petróleo bruto, derivados, biocombustíveis). Regulada pela Resolução ANP nº 52/2015. Não inclui terminais de GNL.

**Recursos disponíveis**:

| Recurso | Formato |
|---|---|
| `capacidade-armazenagem-terminais.csv` | CSV |
| `capacidade-armazenagem-terminais.xlsx` | XLSX |

**Campos principais**:
- Identificação do terminal (nome, CNPJ, município, UF)
- Tipo de terminal (aquaviário, dutoviário, ferroviário, rodoviário)
- Produtos armazenados
- Capacidade por produto (m³)
- Situação operacional

**Unidades**: m³

---

### 08 · Multas Aplicadas Decorrentes de Autuações em Ações de Fiscalização

| Campo | Valor |
|---|---|
| **Diretório** | `data/01_precos_abastecimento/08_multas_aplicadas/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/multas-aplicadas-com-vencimento-a-partir-de-2016 |
| **Período** | 2016–2025 |
| **Atualização** | Anual (extração ao final do ano fiscal) |
| **Formatos** | CSV (maioria dos anos), XLSX (2021, 2024–2025) |

**Descrição**: Compilação de multas aplicadas em autos de infração resultantes de ações de fiscalização da ANP. Inclui número do processo, dados do autuado, valores aplicados e pagos, e status.

**Recursos disponíveis**:

| Recurso | Período | Formato |
|---|---|---|
| Multas 2016 | 2016 | CSV |
| Multas 2017 | 2017 | CSV |
| Multas 2018 | 2018 | CSV |
| Multas 2019 | 2019 | CSV |
| Multas 2020 | 2020 | CSV |
| Multas 2021 | 2021 | XLSX |
| Multas 2022 | 2022 | CSV |
| Multas 2023 | 2023 | CSV |
| Multas 2024 | 2024 | XLSX |
| Multas 2025 | 2025 | XLSX |

**Campos principais**:
- `Número do Processo Administrativo`
- `Número do Auto de Infração`
- `CNPJ` / `Razão Social` do autuado
- `Tipo de Infração`
- `UF`, `Município`
- `Valor Aplicado (R$)` — valor original da multa
- `Valor Pago (R$)` — valor efetivamente pago
- `Status do Processo` (em andamento, encerrado, pago, etc.)

**Unidades**: R$ (Reais)

---

### 09 · PMQC — Programa de Monitoramento da Qualidade dos Combustíveis

| Campo | Valor |
|---|---|
| **Diretório** | `data/01_precos_abastecimento/09_pmqc_qualidade_combustiveis/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/pmqc-programa-de-monitoramento-da-qualidade-dos-combustiveis |
| **Período** | 2016–2026 |
| **Atualização** | Mensal (defasagem de 30–60 dias após período de coleta) |
| **Formatos** | CSV, JSON |

**Descrição**: Monitoramento sistemático da conformidade de gasolina, etanol e óleo diesel comercializados em postos varejistas no Brasil. O programa não tem caráter fiscalizatório e não gera autuações — é puramente de monitoramento.

**Recursos disponíveis**:

| Recurso | Período | Formato |
|---|---|---|
| Dados mensais de gasolina | 2016–2026 | CSV por mês |
| Dados mensais de etanol | 2016–2026 | CSV por mês |
| Dados mensais de diesel | 2016–2026 | CSV por mês |
| Dados em JSON | 2016–2026 | JSON por mês |
| Guia de metadados | — | PDF |
| Tutorial Excel | — | PDF |

**Produtos monitorados**: Gasolina C comum, Gasolina C aditivada, Etanol hidratado, Óleo diesel S-500, Óleo diesel S-10

**Campos principais**:
- `Mês/Ano da Coleta`
- `UF`, `Município`
- `CNPJ do Posto`, `Razão Social`, `Bandeira`
- `Produto Amostrado`
- Parâmetros físico-químicos analisados (teor de enxofre, destilação, massa específica, etc.)
- `Resultado` (conforme/não conforme por parâmetro)

**Observação importante**: Apenas amostras **aprovadas** (conformes) são incluídas nos dados abertos; resultados não conformes são excluídos para não expor estabelecimentos antes do processo fiscalizatório.

---

### 10 · PML — Programa de Monitoramento dos Lubrificantes

| Campo | Valor |
|---|---|
| **Diretório** | `data/01_precos_abastecimento/10_pml_monitoramento_lubrificantes/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/o-programa-de-monitoramento-dos-lubrificantes-pml |
| **Atualização** | Semestral (última: 15/mai/2026) |
| **Formatos** | CSV |

**Descrição**: Monitoramento sistemático da qualidade de óleos lubrificantes comercializados no Brasil. Análises físico-químicas realizadas pelo CPT (Centro de Pesquisas e Análises Tecnológicas da ANP).

**Recursos disponíveis**:

| Recurso | Formato |
|---|---|
| `dados-abertos-pml.csv` | CSV |
| Painel Dinâmico do PML | Dashboard online |
| Metadados | PDF |

**Campos principais**:
- `Período de Referência`
- `Produto` (tipo de lubrificante, viscosidade SAE)
- `UF`, `Município`, `Tipo de Ponto de Coleta`
- `Parâmetros analisados` (viscosidade cinemática, índice de viscosidade, ponto de fulgor, etc.)
- `Resultado por parâmetro` (conforme/não conforme)

---

### 11 · Registro de Óleos e Graxas Lubrificantes

| Campo | Valor |
|---|---|
| **Diretório** | `data/01_precos_abastecimento/11_registro_oleos_graxas_lubrificantes/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/registro-de-oleos-e-graxas-lubrificantes |
| **Sistema CDP** | https://cdp.anp.gov.br/ords/r/cdp_apex/consulta-dados-publicos-cdp/ |
| **Atualização** | Semanal |
| **Formatos** | CSV (via sistema CDP) + painel dinâmico |

**Descrição**: Registro oficial de produtos lubrificantes (óleos e graxas) autorizados pela ANP. Regulado pela Resolução ANP nº 804/2019. A ANP utiliza as especificações registradas para avaliar a qualidade dos produtos no mercado.

**Campos principais**:
- `Número de Registro ANP`
- `Empresa Registrante` (CNPJ, razão social)
- `Nome Comercial do Produto`
- `Tipo de Produto` (óleo automotivo, industrial, graxa, etc.)
- `Classificação SAE / ISO` (viscosidade)
- `Categoria API / NLGI`
- `Data de Registro`, `Data de Validade`
- `Status do Registro`

**Base regulatória**: Resolução ANP nº 804/2019

---

### 12 · Distribuidores de Combustíveis Líquidos

| Campo | Valor |
|---|---|
| **Diretório** | `data/01_precos_abastecimento/12_distribuidores_combustiveis_liquidos/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-distribuidores-de-combustiveis-liquidos |
| **Atualização** | Regular (última: mai/2025) |
| **Formatos** | CSV |

**Descrição**: Entidades autorizadas a distribuir combustíveis líquidos no Brasil. Base legal: Lei nº 9.847/1999.

**Recursos disponíveis**:

| Recurso | Arquivo | Formato |
|---|---|---|
| Distribuidores autorizados (sede e filiais) | `planilha-aea-filiais.csv` | CSV |
| Contratos de cessão de espaço e carregamento | `ce-cr.csv` | CSV |
| Inutilizadores de botijões de GLP | `inutilizadores.csv` | CSV |

**Campos principais** (`planilha-aea-filiais.csv`):
- `CNPJ`, `Razão Social`, `Nome Fantasia`
- `UF`, `Município`, `Endereço`
- `Tipo` (sede, filial)
- `Situação da Autorização`
- `Data de Autorização`
- `Combustíveis Autorizados`

---

## Grupo 2 — Produção e Logística

### 13 · Produção de Petróleo e Gás Natural por Estado e Localização

| Campo | Valor |
|---|---|
| **Diretório** | `data/02_producao_logistica/13_producao_petroleo_gas_por_estado/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/producao-de-petroleo-e-gas-natural-por-estado-e-localizacao |
| **dados.gov.br** | https://dados.gov.br/dataset/a-producao-de-petroleo-e-gas-natural-por-estado-e-localizacao |
| **Período** | 1997–2026 |
| **Atualização** | Mensal (até o último dia do mês subsequente ao período de referência) |
| **Última atualização** | 29/mai/2026 |
| **Formatos** | CSV |

**Descrição**: Dados mensais de produção de petróleo, LGN e gás natural por estado e tipo de localização (terra/mar). Inclui volumes de reinjeção, queima e perdas, consumo próprio e gás disponível.

**Recursos disponíveis** (um arquivo por grandeza, cobertura 1997–2026):

| Arquivo | Conteúdo | Unidade |
|---|---|---|
| `producao-petroleo-m3.csv` | Produção de petróleo bruto | m³ |
| `producao-lgn-m3.csv` | Produção de LGN (líquido de gás natural) | m³ |
| `producao-gas-natural-1000m3.csv` | Produção bruta de gás natural | 1.000 m³ |
| `reinjecao-gn-1000m3.csv` | Reinjeção de gás natural (2000–2026) | 1.000 m³ |
| `queima-e-perda-gn-1000m3.csv` | Queima e perda de gás natural (2000–2026) | 1.000 m³ |
| `consumo-proprio-gn1000m3.csv` | Consumo próprio em E&P (2000–2026) | 1.000 m³ |
| `gn-disponivel-1000m3.csv` | Gás natural disponível (2000–2026) | 1.000 m³ |

**Campos comuns**:
- `Ano`, `Mês`
- `Estado (UF)`
- `Localização` (Terra / Mar)
- `Volume` (na unidade do arquivo)

**Metadados**: PDF atualizado em mar/2026

---

### 14 · Produção de Petróleo e Gás Natural por Poço

| Campo | Valor |
|---|---|
| **Diretório** | `data/02_producao_logistica/14_producao_petroleo_gas_por_poco/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/producao-de-petroleo-e-gas-natural-por-poco |
| **dados.gov.br** | https://dados.gov.br/dados/conjuntos-dados/producao-de-petroleo-e-gas-natural-por-poco |
| **Período** | 2005–2026 |
| **Atualização** | Mensal (defasagem de 2 meses) |
| **Formatos** | ZIP contendo CSV |

**Descrição**: Dados mensais de produção de petróleo e gás natural por poço individual. Granularidade máxima disponível — permite análise por campo, bacia, operador, tipo de reservatório.

**Recursos disponíveis**:

| Tipo | Cobertura | Organização |
|---|---|---|
| Histórico consolidado | 2005–2020 | 1 arquivo ZIP por ano |
| Arquivos mensais (terra) | 2021–presente | 1 ZIP por mês — onshore |
| Arquivos mensais (mar) | 2021–presente | 1 ZIP por mês — offshore |
| Arquivos mensais (pré-sal) | 2021–presente | 1 ZIP por mês — pré-sal |
| Dados 2024+ via CDP | 2024–presente | Sistema https://cdp.anp.gov.br/ |

**Campos principais**:
- `Número do Poço` (código ANP)
- `Nome do Poço`, `Nome do Campo`
- `Bacia Sedimentar`, `Estado (UF)`
- `Operador`, `Número do Contrato`
- `Localização` (terra/mar/pré-sal)
- `Ano`, `Mês`
- `Produção de Óleo (bbl/dia)` — barris por dia
- `Produção de Gás (Mm³/dia)` — milhões de m³/dia
- `Grau API` — densidade do óleo
- `Fração de Destilados`
- Percentuais de composição de hidrocarbonetos (C1, C2, C3, etc.)
- `Dias de Produção`

**Unidades**: bbl/dia (óleo), Mm³/dia (gás), grau API (densidade)

---

### 15 · Processamento de Petróleo e Produção de Derivados

| Campo | Valor |
|---|---|
| **Diretório** | `data/02_producao_logistica/15_processamento_petroleo_derivados/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/processamento-de-petroleo-e-producao-de-derivados |
| **Período** | 1990–2026 |
| **Atualização** | Mensal (última: 27/mai/2026) |
| **Formatos** | CSV |

**Descrição**: Dados de refino e produção de derivados em refinarias, centrais petroquímicas, usinas de xisto e outros produtores.

**Recursos disponíveis** (6 categorias):

| Arquivo/Categoria | Período | Unidade |
|---|---|---|
| Processamento de petróleo por refinaria | 1990–2026 | m³ |
| Produção de derivados por refinaria | 1990–2026 | m³ |
| Produção de gás combustível por refinaria | 2000–2026 | mil m³ |
| Produção de derivados por central petroquímica | 2001–2026 | m³ |
| Produção de derivados de xisto | 2001–2026 | m³ |
| Produção de derivados por outros produtores | 2003–2026 | m³ |

**Campos principais**:
- `Ano`, `Mês`
- `Refinaria` / `Planta` / `Produtor`
- `UF`
- `Produto` (gasolina A, diesel, nafta, querosene, GLP, coque, asfalto, etc.)
- `Volume Produzido (m³)` ou `Volume (mil m³)` para gás

**Derivados mapeados**: Gasolina A, Óleo diesel, GLP, Nafta petroquímica, Querosene de aviação (QAV), Querosene iluminante, Fuel oil, Coque de petróleo, Asfalto, Solventes, Lubrificantes, Parafina

---

### 16 · Produção de Biocombustíveis

| Campo | Valor |
|---|---|
| **Diretório** | `data/02_producao_logistica/16_producao_biocombustiveis/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/producao-de-biocombustiveis |
| **dados.gov.br** | https://dados.gov.br/dataset/painel-de-produtores-de-derivados-producao-de-biocombustiveis |
| **Período** | 2005–2026 |
| **Atualização** | Mensal (última: 20/mai/2026) |
| **Formatos** | CSV |

**Descrição**: Produção nacional de biodiesel e etanol por região geográfica. Dados pós-2023 são agregados por região por motivo de confidencialidade empresarial.

**Recursos disponíveis**:

| Arquivo/Recurso | Período | Produto |
|---|---|---|
| Biodiesel histórico | 2005–2023 | Biodiesel (B100) |
| Biodiesel atual (agregado por região) | 2024–2026 | Biodiesel (B100) |
| Etanol anidro | 2012–2026 | Etanol anidro (EA) |
| Etanol hidratado | 2012–2026 | Etanol hidratado (EH) |

**Campos principais**:
- `Ano`, `Mês`
- `Região` (Norte, Nordeste, Centro-Oeste, Sudeste, Sul)
- `UF` (para dados até 2023)
- `Produtor` (para dados até 2023)
- `Volume Produzido (m³)`

**Unidades**: m³

**Nota**: A partir de 2024, dados são publicados apenas por região (não por empresa/UF) para proteger informações comercialmente sensíveis de pequenos produtores.

---

### 17 · Vendas de Derivados de Petróleo e Biocombustíveis

| Campo | Valor |
|---|---|
| **Diretório** | `data/02_producao_logistica/17_vendas_derivados_biocombustiveis/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/vendas-de-derivados-de-petroleo-e-biocombustiveis |
| **dados.gov.br** | https://dados.gov.br/dataset/vendas-de-derivados-de-petroleo-e-biocombustiveis |
| **Período** | 1947–2026 |
| **Atualização** | Mensal (última: 29/mai/2026) |
| **Formatos** | CSV |

**Descrição**: Série histórica de vendas de derivados de petróleo e etanol. Uma das séries mais longas disponíveis — 79 anos de registros ininterruptos.

**Recursos disponíveis**:

| Arquivo/Categoria | Período | Última Atualização |
|---|---|---|
| Vendas de derivados de petróleo e etanol (nacional) | 1990–2026 | 29/mai/2026 |
| Vendas por segmento de consumo | 2012–2026 | 29/mai/2026 |
| Vendas de GLP por vasilhame | 2007–2026 | 29/mai/2026 |
| Vendas de óleo diesel por tipo | 2013–2026 | 29/mai/2026 |
| Vendas de biodiesel (B100) | variável | 22/mai/2026 |
| Vendas anuais por município | 1990–2024 | 05/jan/2026 |
| Dados históricos por estado | 1947–1989 | sem atualização |

**Produtos cobertos**: Gasolina C, Etanol hidratado (EH), Óleo diesel (S-500, S-10), GLP (doméstico, industrial, granel), Querosene de aviação (QAV), Gasolina de aviação (GAV), Querosene iluminante, Óleo combustível, Asfaltos, Biodiesel B100, Nafta, Solventes

**Campos principais**:
- `Ano`, `Mês`
- `UF` / `Município` (conforme granularidade)
- `Produto`
- `Segmento de Consumo` (agropecuário, ferroviário, hidroviário, rodoviário, etc.)
- `Volume Vendido` na unidade correspondente

**Unidades**: m³ (líquidos), kg (GLP, asfalto, óleo combustível), L (etanol, gasolina, querosene), t (dados históricos 1947–1989)

---

### 18 · Movimentação de Derivados de Petróleo e Biocombustíveis

| Campo | Valor |
|---|---|
| **Diretório** | `data/02_producao_logistica/18_movimentacao_derivados_biocombustiveis/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-movimentacao-de-derivados-de-petroleo |
| **dados.gov.br** | https://dados.gov.br/dataset/movimentacao-de-derivados-de-petroleo-e-gas-natural-e-biocombustivei |
| **Atualização** | Mensal (última: 01/jun/2026) |
| **Formatos** | CSV comprimido em ZIP |

**Descrição**: Comercializações de derivados de petróleo e biocombustíveis realizadas pelo segmento de distribuição — reportadas pelas distribuidoras à ANP mensalmente.

**Recursos disponíveis** (9 subcategorias, cada uma com arquivos CSV mensais em ZIP):

| Subcategoria | Conteúdo |
|---|---|
| Asfaltos | Comercialização de asfaltos e produtos asfálticos |
| Combustíveis de aviação | QAV, GAV por aeroporto/estado |
| Combustíveis líquidos | Gasolina, diesel, etanol, GLP, querosene |
| GLP | Detalhamento por vasilhame e segmento |
| Lubrificantes e graxas | Movimentação por tipo e aplicação |
| Solventes | Solventes e aguarrás |
| TRR | Transportador Revendedor Retalhista (diesel off-road) |
| Fornecedores de Etanol (Venda Direta) | Vendas diretas de usinas a grandes consumidores |
| Logística do Abastecimento Nacional | Consolidado logístico nacional |

**Campos principais** (variam por subcategoria):
- `Competência` (mês/ano de referência)
- `CNPJ do Distribuidor`, `Razão Social`
- `UF de Destino`, `UF de Origem`
- `Produto`
- `Volume Comercializado (m³)`
- `Segmento de Destino`

---

### 19 · Movimentação dos Terminais Aquaviários

| Campo | Valor |
|---|---|
| **Diretório** | `data/02_producao_logistica/19_movimentacao_terminais_aquaviarios/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/movimentacao-dos-terminais-aquaviarios |
| **Período** | set/2022–presente |
| **Atualização** | Mensal (última: 08/abr/2026) |
| **Formatos** | CSV |

**Descrição**: Movimentação mensal de petróleo bruto, derivados, derivados de gás natural e biocombustíveis nos terminais aquaviários autorizados pela ANP, conforme Resolução ANP 881/2022.

**Recursos disponíveis**:

| Recurso | Cobertura | Formato |
|---|---|---|
| Arquivos mensais | set/2022–presente (~43 arquivos) | CSV por mês |

**Campos principais**:
- `Mês/Ano de Referência`
- `Terminal` (nome, CNPJ, município, UF)
- `Tipo de Operação` (recebimento / expedição)
- `Origem/Destino` (nacional, importação, exportação)
- `Produto`
- `Volume (m³)`
- `Modal de Transporte` (cabotagem, longo curso, dutoviário, etc.)

---

### 20 · Movimentação de Gás Natural em Gasodutos de Transporte

| Campo | Valor |
|---|---|
| **Diretório** | `data/02_producao_logistica/20_movimentacao_gas_gasodutos/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-consolidados-movimentacao-de-gas-natural-em-gasodutos-de-transporte |
| **Período** | jan/2021–dez/2025 |
| **Atualização** | Mensal |
| **Formatos** | CSV |

**Descrição**: Dados consolidados de movimentação de gás natural na malha de gasodutos de transporte do Brasil, por ponto de entrega/recebimento e transportadora.

**Recursos disponíveis**:

| Recurso | Cobertura | Formato |
|---|---|---|
| Arquivos mensais | jan/2021–dez/2025 (60 arquivos) | CSV por mês |
| Metadados | — | PDF (abr/2026) |

**Campos principais**:
- `Mês/Ano de Referência`
- `Transportadora` (TBG, TAG, NTS, etc.)
- `Ponto de Recebimento` / `Ponto de Entrega`
- `UF Origem`, `UF Destino`
- `Volume Movimentado (1.000 m³)`
- `Tipo de Gás` (processado, rico, etc.)

**Unidades**: 1.000 m³

**Nota**: Dados de jan–abr/2024 passaram por correção retroativa (novo ponto de recepção da TBG em Guaruva/SC).

---

### 21 · Importações e Exportações

| Campo | Valor |
|---|---|
| **Diretório** | `data/02_producao_logistica/21_importacoes_exportacoes/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/importacoes-e-exportacoes |
| **Período** | 2000–2026 |
| **Atualização** | Mensal (última: 29/mai/2026) |
| **Formatos** | CSV |

**Descrição**: Dados de comércio exterior de petróleo, gás natural, derivados de petróleo e etanol — importações e exportações mensais por produto e país de origem/destino.

**Recursos disponíveis**:

| Arquivo | Produto | Período | Unidade |
|---|---|---|---|
| Petróleo importações | Petróleo bruto | 2000–2026 | m³ |
| Petróleo exportações | Petróleo bruto | 2000–2026 | m³ |
| Gás natural importações | Gás natural | 2000–2026 | mil m³ |
| Derivados importações | Derivados de petróleo | 2000–2026 | m³ |
| Derivados exportações | Derivados de petróleo | 2000–2026 | m³ |
| Etanol importações | Etanol | 2012–2026 | m³ |
| Etanol exportações | Etanol | 2012–2026 | m³ |

**Campos principais**:
- `Ano`, `Mês`
- `Produto`
- `País de Origem` / `País de Destino`
- `Volume (m³ ou mil m³)`
- `Valor (USD)` — em alguns arquivos

---

### 22 · Comercialização de Gás Natural

| Campo | Valor |
|---|---|
| **Diretório** | `data/02_producao_logistica/22_comercializacao_gas_natural/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/comercializacao-de-gas-natural |
| **Atualização** | Mensal (última: 15/jan/2026) |
| **Formatos** | CSV |

**Descrição**: Dados de comercialização de gás natural com preços médios ponderados — três segmentos de mercado cobertos.

**Recursos disponíveis**:

| Arquivo | Conteúdo | Formato |
|---|---|---|
| `distribuidoras-consumidores-livres.csv` | Vendas a distribuidoras ou consumidores livres | CSV |
| `vendas-entre-produtores.csv` | Vendas entre produtores e comercializadores de gás rico | CSV |
| `vendas-aos-comercializadores.csv` | Vendas entre comercializadores de gás processado | CSV |
| Metadados | — | PDF (abr/2026) |

**Campos principais**:
- `Período de Referência`
- `Vendedor` / `Comprador`
- `UF`
- `Volume Comercializado (1.000 m³)`
- `Preço Médio Ponderado (R$/1.000 m³)` — agregado para preservar confidencialidade

**Nota**: Preços publicados de forma agregada para preservar confidencialidade comercial.

---

## Grupo 3 — Exploração e Produção (E&P)

### 23 · Dados de E&P — Gestão de Contratos de Exploração e Produção

| Campo | Valor |
|---|---|
| **Diretório** | `data/03_exploracao_producao/23_dados_ep_contratos/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/gestao-contratos-exploracao-producao-dados-e-p |
| **Sistema CDP** | https://cdp.anp.gov.br/ords/r/cdp_apex/consulta-dados-publicos-cdp/ |
| **Atualização** | Variável por componente |
| **Formatos** | CSV (via CDP) + metadados PDF |

**Descrição**: Documentação completa de contratos de exploração e produção de petróleo e gás natural do Brasil — poços exploratórios, blocos, concessões, operadores e histórico de descobertas.

**Componentes disponíveis**:

| Componente | Conteúdo |
|---|---|
| Poços exploratórios (ativos) | Poços em atividade de exploração |
| Poços exploratórios (concluídos) | Histórico completo de poços perfurados |
| Concessões e blocos (ativos) | Blocos com contrato vigente |
| Concessionários e operadores | Empresas e participações por bloco |
| Consulta de áreas de blocos | Polígonos das áreas dos blocos |
| Poços com indicações de hidrocarbonetos | Poços com shows ou descobertas |
| Declarações de comercialidade | Descobertas declaradas comerciais |

**Campos principais** (poços):
- `Código ANP do Poço`, `Nome do Poço`
- `Operador`, `Número do Contrato`
- `Bacia Sedimentar`, `Campo`, `Bloco`
- `Localização` (terra/mar), `Profundidade`
- `Objetivo Geológico`, `Resultado`
- `Data de Início`, `Data de Conclusão`

---

### 24 · Fase de Exploração

| Campo | Valor |
|---|---|
| **Diretório** | `data/03_exploracao_producao/24_fase_exploracao/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/fase-exploracao |
| **Período** | fev/2023–abr/2026 |
| **Atualização** | Mensal |
| **Formatos** | CSV |

**Descrição**: Status atual de contratos de E&P na fase exploratória — blocos ativos, declarações de comercialidade, PADs (Planos de Avaliação de Descobertas) em andamento e concluídos.

**Recursos disponíveis** (4 componentes, cada um com arquivos mensais):

| Componente | Conteúdo |
|---|---|
| Blocos sob contrato | Lista mensal de blocos em fase de exploração ativa |
| Declarações de comercialidade | Descobertas formalmente declaradas comerciais no mês |
| PADs concluídos | Planos de Avaliação de Descobertas finalizados |
| PADs em andamento | PADs com avaliação em curso |

**Campos principais** (blocos):
- `Competência` (mês/ano)
- `Número do Contrato`, `Bloco`, `Bacia`
- `Operador`, `Participantes`
- `Fase Exploratória` (PE1, PE2, etc.)
- `Data de Início`, `Data de Vencimento da Fase`
- `Prazo Remanescente`

---

### 25 · Fase de Desenvolvimento e Produção

| Campo | Valor |
|---|---|
| **Diretório** | `data/03_exploracao_producao/25_fase_desenvolvimento_producao/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/fase-de-desenvolvimento-e-producao |
| **Período** | 1941–2026 (85+ anos) |
| **Atualização** | Regular (última: 02/jun/2026) |
| **Formatos** | CSV |

**Descrição**: Informações sobre contratos de petróleo e gás na fase de desenvolvimento e produção. Dados históricos cobrem produção offshore desde 1941 e onshore desde 1983.

**Recursos disponíveis**:

| Recurso | Cobertura | Formato |
|---|---|---|
| Histórico offshore | 1941–2026 | CSV |
| Histórico onshore | 1983–2026 | CSV |
| Metadados offshore | — | PDF |
| Metadados onshore | — | PDF |

**Campos principais**:
- `Número do Contrato`, `Campo`, `Bacia`
- `Operador`, `Regime` (concessão, cessão onerosa, partilha de produção)
- `Fase Atual` (desenvolvimento, produção)
- `Data de Início do Contrato`
- `UF`, `Localização` (terra/mar)

---

### 26 · Previsão de Atividades e Investimentos Exploratórios

| Campo | Valor |
|---|---|
| **Diretório** | `data/03_exploracao_producao/26_previsao_atividades_exploratorias/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/previsao-de-exploracao |
| **Última atualização dos dados** | 30/jan/2026 |
| **Formatos** | CSV |

**Descrição**: Projeções de atividades e CAPEX da fase exploratória submetidas pelos operadores à ANP — aquisição sísmica, perfuração de poços e operações de teste.

**Recursos disponíveis**:

| Recurso | Formato |
|---|---|
| Relatório de Previsão de Investimentos Exploratórios | CSV |
| Metadados | PDF (mar/2026) |

**Campos principais**:
- `Operador`, `Bloco`, `Contrato`, `Bacia`
- `Tipo de Atividade` (sísmica 2D, sísmica 3D, perfuração exploratória, etc.)
- `Quantidade Prevista` (km de sísmica, número de poços, etc.)
- `Investimento Previsto (US$ mil)` — em dólares
- `Investimento Previsto (R$ mil)` — em reais
- `Ano de Referência`

**Base regulatória**: Resolução ANP nº 876/2022

---

### 27 · Blocos com Fase Exploratória Encerrada

| Campo | Valor |
|---|---|
| **Diretório** | `data/03_exploracao_producao/27_blocos_fase_exploratoria_encerrada/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/blocos-com-fase-exploratoria-encerrada |
| **Última atualização** | 08/out/2024 |
| **Formatos** | PDF (metadados) + sistema CDP |

**Descrição**: Blocos exploratórios devolvidos integralmente pelos concessionários, com dados sobre empresa operadora, data de assinatura do contrato de concessão e data de devolução.

**Campos principais**:
- `Bloco`, `Bacia Sedimentar`
- `Operador` (empresa responsável no momento da devolução)
- `Data de Assinatura do Contrato`
- `Data de Devolução`
- `Rodada de Licitação de Origem`

---

### 28 · Relação de Concessionários

| Campo | Valor |
|---|---|
| **Diretório** | `data/03_exploracao_producao/28_relacao_concessionarios/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/relacao-de-concessionarios |
| **Última atualização** | 06/mar/2026 |
| **Formatos** | CSV |

**Descrição**: Contratos ativos com a ANP por rodada de licitação, fase atual, empresas signatárias e percentuais de participação. Inclui dataset do país de origem dos concessionários.

**Recursos disponíveis**:

| Arquivo | Conteúdo | Formato |
|---|---|---|
| `relacao-concessionarios.csv` | Contratos, empresas e participações | CSV |
| `relacao-pais-origem-concessionarios.csv` | País de origem das empresas concessionárias | CSV |

**Campos principais** (`relacao-concessionarios.csv`):
- `Número do Contrato`, `Bloco/Campo`, `Rodada`
- `Empresa Concessionária` (CNPJ, razão social)
- `País de Origem`
- `Participação (%)` no contrato
- `É Operador?` (sim/não)
- `Fase Atual`

---

### 29 · Rodadas de Licitações de Petróleo e Gás Natural

| Campo | Valor |
|---|---|
| **Diretório** | `data/03_exploracao_producao/29_rodadas_licitacoes/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/rodadas-de-licitacoes-de-petroleo-e-gas-natural |
| **Período** | 2001–2026 |
| **Última atualização** | 06/mar/2026 |
| **Formatos** | CSV |

**Descrição**: Histórico completo dos leilões pelos quais a União concede direitos de exploração e produção de petróleo e gás natural, incluindo blocos ofertados, ofertas vencedoras e cessões contratuais.

**Recursos disponíveis**:

| Arquivo | Conteúdo | Cobertura |
|---|---|---|
| `blocos-ofertados-rodadas.csv` | Todos os blocos ofertados | Rodadas 9ª–17ª |
| `ofertas-vencedoras-rodadas.csv` | Blocos que receberam oferta e foram arrematados | Rodadas 9ª–17ª |
| `processos-cessao-contratos.csv` | Cessão e transferência de contratos entre empresas | 2001–2026 |

**Campos principais** (`blocos-ofertados-rodadas.csv`):
- `Rodada`, `Número do Bloco`, `Bacia`
- `Área (km²)`
- `Profundidade Lâmina d'Água`
- `Resultado` (arrematado, não arrematado, devolvido)

**Campos principais** (`ofertas-vencedoras-rodadas.csv`):
- `Rodada`, `Bloco`, `Empresa(s) Vencedora(s)`
- `Participação (%)`, `Operador`
- `Bônus de Assinatura Ofertado (R$)` / `(USD$)`
- `Percentual de Conteúdo Local ofertado`
- `Percentual de Participação Especial ofertado`

---

### 30 · Aditamento de Conteúdo Local

| Campo | Valor |
|---|---|
| **Diretório** | `data/03_exploracao_producao/30_aditamento_conteudo_local/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/aditamento-conteudo-local |
| **Período** | 2018 (prazo do aditamento: até 10/ago/2018) |
| **Formatos** | CSV |

**Descrição**: Aditamentos contratuais que permitiram a empresas de E&P modificar exigências de conteúdo local. Cobre 266 contratos com 258 blocos exploratórios e 85 campos de produção.

**Recursos disponíveis**:

| Arquivo | Formato |
|---|---|
| Planilha de aditamento de conteúdo local | CSV |
| Metadados | PDF |

**Campos principais**:
- `Número do Contrato`, `Bloco/Campo`, `Operador`
- `Fase` (exploração/produção)
- `Percentual Original de CL` (conteúdo local exigido)
- `Percentual Aditivado de CL` (novo percentual negociado)
- `Tipo de Aditamento`

**Base regulatória**: Resolução ANP 726/2018; Resolução CNPE 1/2018

---

### 31 · Fiscalização de Conteúdo Local

| Campo | Valor |
|---|---|
| **Diretório** | `data/03_exploracao_producao/31_fiscalizacao_conteudo_local/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-fiscalizacao-de-conteudo-local |
| **Última atualização dos dados** | dez/2022 |
| **Formatos** | CSV |

**Descrição**: Dados de supervisão do cumprimento dos percentuais de conteúdo local estabelecidos nos contratos de E&P nos três regimes contratuais (concessão, cessão onerosa e partilha de produção).

**Recursos disponíveis** (organizados por fase e grupo de rodadas):

| Recurso | Fase | Rodadas |
|---|---|---|
| Exploração — Rodadas 1–6 | Exploração | Rodadas 1ª–6ª |
| Exploração — Rodadas 7+ | Exploração | Rodadas 7ª em diante |
| Desenvolvimento onshore — grupos de rodadas | Desenvolvimento | Vários grupos |
| Desenvolvimento offshore — grupos de rodadas | Desenvolvimento | Vários grupos |

**Campos principais**:
- `Contrato`, `Bloco/Campo`, `Operador`
- `Fase`, `Etapa do Contrato`
- `Percentual de CL Obrigatório (%)`
- `Percentual de CL Realizado (%)`
- `Situação` (em conformidade / em descumprimento)
- `Período de Referência`

---

### 32 · Participações Governamentais

| Campo | Valor |
|---|---|
| **Diretório** | `data/03_exploracao_producao/32_participacoes_governamentais/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/participacoes-governamentais |
| **Período** | 2009–2025 |
| **Atualização** | Regular (última: mai/2026) |
| **Formatos** | CSV |

**Descrição**: Compensações financeiras devidas pelas empresas outorgadas de direitos de E&P — royalties e participação especial distribuídos entre União, Estados e Municípios, além de preços de referência.

**Recursos disponíveis**:

| Arquivo/Recurso | Conteúdo | Período |
|---|---|---|
| Royalties — distribuição à União | Royalties repassados à União | 2009–2025 |
| Royalties — distribuição aos estados | Royalties por estado | 2009–2025 |
| Royalties — distribuição aos municípios | Royalties por município | 2009–2025 |
| Participação especial — União | Partic. especial repassada à União | variável |
| Participação especial — estados | Partic. especial por estado | variável |
| Participação especial — municípios | Partic. especial por município | variável |
| Participação especial — por campo | Partic. especial por campo produtor | variável |
| Preços de referência — gás natural | Preços de referência para cálculo de royalties | 2010–2025 |
| Preços de referência — petróleo | Preços de referência | 2018–2025 |
| Preços mínimos — petróleo | Preços mínimos (descontinuado) | 2009–2017 |

**Campos principais**:
- `Mês/Ano de Referência`
- `Campo`, `Contrato`, `Operador`, `Bacia`
- `UF`, `Município Beneficiário`
- `Tipo de Participação` (royalty, participação especial)
- `Valor Distribuído (R$)`
- `Alíquota (%)` para royalties

**Base legal**: Leis 9.478/1997 e 7.990/1989; Decretos 2.705/1998 e 1/1991

---

### 33 · Incidentes de Segurança Operacional em E&P

| Campo | Valor |
|---|---|
| **Diretório** | `data/03_exploracao_producao/33_incidentes_seguranca_operacional/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/incidentes-seguranca-operacional |
| **Atualização** | Contínua (última: 20/mai/2026) |
| **Formatos** | CSV (5 tabelas relacionais) |

**Descrição**: Dados de incidentes ocorridos nas atividades de E&P, reportados via SISO-Incidentes. Desde nov/2025, a ANP divulga imediatamente operador e instalação ao ser notificada.

**Recursos disponíveis** (5 arquivos CSV relacionais):

| Arquivo | Conteúdo |
|---|---|
| `Incidentes.csv` | Registro principal de cada incidente |
| `Incidentes-classificacao.csv` | Classificações do incidente |
| `Incidentes-feridos.csv` | Dados de feridos e vítimas |
| `Incidentes-substancias.csv` | Substâncias envolvidas no incidente |
| `Incidentes-tipo.csv` | Tipos de incidente |

**Campos principais** (`Incidentes.csv`):
- `ID do Incidente`
- `Operador`, `Instalação`
- `Data e Hora do Incidente`
- `Localização` (terra/mar, UF, município)
- `Tipo de Incidente` (derramamento, explosão, incêndio, etc.)
- `Descrição`
- `Número de Feridos` / `Mortos`

**Base legal**: Resolução ANP nº 882/2022; Lei 12.527/2011 (LAI)

---

## Grupo 4 — Gás Natural

### 34 · Autorizações de Gás Natural

| Campo | Valor |
|---|---|
| **Diretório** | `data/04_gas_natural/34_autorizacoes_gas_natural/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-autorizacoes-gas-natural |
| **Última atualização** | 02/abr/2025 |
| **Formatos** | CSV, XLSX |

**Descrição**: Listagem de autorizações para instalações de transporte e/ou movimentação de gás natural (construção e operação de gasodutos e instalações correlatas).

**Recursos disponíveis**:

| Arquivo | Formato |
|---|---|
| `autorizacoes-construcao-operacao-gas-natural.csv` | CSV |
| `autorizacoes-construcao-operacao-gas-natural.xlsx` | XLSX |
| Metadados | PDF (abr/2025) |

**Campos principais**:
- `Número da Autorização`, `Tipo` (construção/operação)
- `Empresa Autorizada` (CNPJ, razão social)
- `Tipo de Instalação` (gasoduto, compressor, unidade de tratamento, etc.)
- `UF(s)`, `Extensão (km)` — para gasodutos
- `Data de Emissão`, `Data de Validade`
- `Situação da Autorização`

**Publicação inicial**: 26 de outubro de 2020

---

## Grupo 5 — Dados Técnicos e Exploratórios

### 35 · Acervo de Dados Técnicos (BDEP)

| Campo | Valor |
|---|---|
| **Diretório** | `data/05_dados_tecnicos/35_acervo_dados_tecnicos_bdep/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/acervo-de-dados-tecnicos |
| **Sistema CDP** | https://cdp.anp.gov.br/ords/r/cdp_apex/consulta-dados-publicos-cdp/ |
| **Atualização** | Anual/variável por componente |
| **Formatos** | CSV, sistema CDP |

**Descrição**: Repositório técnico do BDEP (Banco de Dados de Exploração e Produção). Inclui dados de poços, levantamentos sísmicos, dados não-sísmicos, avaliações geoquímicas, estudos de interpretação.

**Recursos disponíveis**:

| Tabela/Componente | Formato | Última Atualização |
|---|---|---|
| Dados de poços | Sistema CDP | Contínua |
| Programas geofísicos | CSV | out/2025 |
| Dados de geoquímica | CSV | ago/2021 |
| Levantamentos geoquímicos | CSV | abr/2022 |
| Estudos de interpretação | CSV | ago/2021 |
| Poços públicos (consolidado anual) | CSV | 2019–2023 |
| Levantamentos sísmicos públicos (consolidado anual) | CSV | 2019–2023 |

**Prazo de confidencialidade**: 2–10 anos conforme tipo de dado (sísmico, geoquímico, interpretação, etc.)

**Campos principais** (poços públicos):
- `Código ANP`, `Nome do Poço`
- `Bacia Sedimentar`, `Campo`, `Bloco`
- `Operador`
- `Data de Início`, `Data de Conclusão`
- `Profundidade Final (m)`
- `Localização` (coordenadas, UF, terra/mar)
- `Resultado` (seco, com indícios, descoberta comercial)

---

### 36 · Dados Georreferenciados das Bacias Sedimentares Brasileiras

| Campo | Valor |
|---|---|
| **Diretório** | `data/05_dados_tecnicos/36_dados_georreferenciados_bacias/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-georreferenciados-das-bacias-sedimentares-brasileiras |
| **Ferramenta** | GeoMapsANP |
| **Atualização** | Regular |
| **Formatos** | Shapefile (SHP) |

**Descrição**: Informações geoespaciais das bacias sedimentares brasileiras — poços perfurados, dados sísmicos, blocos licitados e campos de produção, acessíveis via GeoMapsANP.

**Recursos disponíveis** (Shapefiles por categoria):

| Categoria | Conteúdo |
|---|---|
| Blocos em contrato | Polígonos dos blocos com contratos ativos |
| Campos de produção | Polígonos dos campos produtores |
| Blocos de rodadas encerradas | Blocos de rodadas com fase encerrada |
| Poços | Pontos com localização de poços |
| Programas geofísicos | Linhas/polígonos de aquisição sísmica |
| Levantamentos geoquímicos | Pontos de coleta geoquímica |

**Sistema de coordenadas**: WGS84 (EPSG:4326) — compatível com QGIS, ArcGIS, Python (geopandas), R (sf)

**Metadados**: PDF individualizado por shapefile (atualizado mar/2026)

---

### 37 · Amostras de Rochas e Fluidos

| Campo | Valor |
|---|---|
| **Diretório** | `data/05_dados_tecnicos/37_amostras_rochas_fluidos/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/amostras-de-rochas-e-fluidos |
| **Período** | 2015–2026 |
| **Atualização** | Anual |
| **Formatos** | CSV, ZIP |

**Descrição**: Catálogo de amostras de rocha, sedimento ou fluido extraído de poços, fundo oceânico ou superfície terrestre das bacias sedimentares brasileiras, sob custódia da ANP.

**Tipos de amostras e recursos disponíveis**:

| Tipo de Amostra | Formato |
|---|---|
| Testemunhos de calha | CSV por ano |
| Testemunhos em células | CSV por ano |
| Testemunhos em plugues | CSV por ano |
| Testemunhos laterais | CSV por ano |
| Fluidos | CSV por ano |
| Lâminas bioestratigráficas | CSV por ano |
| Seções polidas | CSV por ano |

**Campos principais**:
- `Código da Amostra`, `Tipo de Amostra`
- `Poço` (código ANP), `Bacia`
- `Profundidade Inicial (m)`, `Profundidade Final (m)`
- `Formação Geológica`
- `Localização de Armazenamento`
- `Status da Amostra` (disponível, sob concessão, destruída)

**Nota**: Acesso físico às amostras requer SAA (Solicitação de Acesso a Amostras) com taxas de recuperação de custos.

**Base regulatória**: Resolução ANP nº 71/2014

---

### 38 · Aquisição, Processamento e Estudo de Dados

| Campo | Valor |
|---|---|
| **Diretório** | `data/05_dados_tecnicos/38_aquisicao_processamento_dados/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/aquisicao-procedimento-e-estudo-de-dados |
| **Período** | 2004–2026 |
| **Atualização** | Mensal (última: abr/2026) |
| **Formatos** | CSV, XLSX, ZIP, PDF |

**Descrição**: Autorizações para aquisição geofísica (sísmica e não-sísmica) e métricas mensais de desempenho de avaliação de dados técnicos para exploração de óleo e gás.

**Recursos disponíveis**:

| Recurso | Período | Formato |
|---|---|---|
| Consolidados históricos | 2004–2015 | ZIP |
| Arquivos mensais | 2016–abr/2026 | CSV/XLSX por mês |
| Metadados | — | PDF (mar/2026) |

**Campos principais**:
- `Competência` (mês/ano)
- `Empresa Autorizada`, `Número da Autorização`
- `Tipo de Levantamento` (sísmica 2D, 3D, 4D, não-sísmica)
- `Bacia`, `Bloco`
- `Volume Adquirido` (km para 2D, km² para 3D)
- `Status da Avaliação` (em análise, aprovado, reprovado)

---

### 39 · Resultado de Poço

| Campo | Valor |
|---|---|
| **Diretório** | `data/05_dados_tecnicos/39_resultado_poco/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/resultados-de-poco |
| **Sistema CDP** | https://cdp.anp.gov.br/ |
| **Última atualização da página** | 22/abr/2026 |
| **Formatos** | CSV (via sistema CDP) |

**Descrição**: Atributos geológicos de poços a partir dos quais podem ser inferidas conclusões gerais sobre as condições do prospecto perfurado, conforme Resolução ANP nº 699/2017.

**Campos principais**:
- `Código ANP do Poço`, `Nome do Poço`
- `Bacia`, `Campo`, `Bloco`
- `Resultado Geológico` (seco, com indícios de HC, descoberta)
- `Tipo de Hidrocarboneto` (óleo, gás, gás condensado)
- `Formação Produtora` / `Formação Portadora`
- `Intervalos Testados`
- `Profundidade Final (m)`, `Tipo de Término`

---

## Grupo 6 — Pesquisa, Desenvolvimento e Administração

### 40 · Pesquisa, Desenvolvimento e Inovação (PD&I)

| Campo | Valor |
|---|---|
| **Diretório** | `data/06_pesquisa_desenvolvimento/40_pesquisa_desenvolvimento_inovacao/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-pesquisa-e-desenvolvimento-e-inovacao-pd-i |
| **Atualização** | Mensal a trimestral por dataset |
| **Formatos** | CSV, XLSX |

**Descrição**: Dados relativos à cláusula de P&D (Art. 5º, Inciso X da Lei 9.478/1997), que obriga empresas petrolíferas a investir percentual da receita bruta de produção em pesquisa e inovação.

**Recursos disponíveis**:

| Dataset | Última Atualização | Formato |
|---|---|---|
| Obrigações de investimento em PD&I por empresa | mar/2026 | CSV |
| Investimentos do PRH-ANP (Programa Recursos Humanos) | jan/2026 | CSV |
| Unidades de pesquisa credenciadas | nov/2025 | Diretório/CSV |
| Áreas/temas de credenciamento das unidades | recente | XLSX |
| Projetos RT 3-2015 | fev/2026 | CSV |
| Projetos RT 5-2005 | recente | CSV |

**Campos principais** (obrigações de investimento):
- `Empresa`, `CNPJ`
- `Período de Referência`
- `Obrigação de Investimento (R$)` — percentual da receita bruta
- `Valor Investido (R$)` — realizado
- `Situação` (adimplente/inadimplente)
- `Detalhamento por Tipo de Investimento`

---

### 41 · Prestadores de Serviços de Apoio Administrativo

| Campo | Valor |
|---|---|
| **Diretório** | `data/06_pesquisa_desenvolvimento/41_prestadores_servicos_apoio/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/prestadores-de-servicos-de-apoio-administrativo |
| **Última atualização** | 10/abr/2026 |
| **Formatos** | XLSX |

**Descrição**: Informações sobre terceiros prestadores de serviços de apoio administrativo contratados pela ANP (sede no RJ, escritório em Brasília e unidades regionais: AM, BA, MG, RS, SP).

**Recursos disponíveis**:

| Arquivo | Formato |
|---|---|
| `dados-abertos-apoio-adm-rj-df.xlsx` | XLSX |
| `metadados-apoio-adm-rj-df.pdf` | PDF |

**Campos principais**:
- `Nome do Prestador`, `CNPJ`
- `Unidade ANP` (sede/escritório/unidade regional)
- `Tipo de Serviço Prestado`
- `Valor do Contrato (R$)`
- `Vigência do Contrato`

---

### 42 · Anuário Estatístico Brasileiro do Petróleo, Gás Natural e Biocombustíveis

| Campo | Valor |
|---|---|
| **Diretório** | `data/06_pesquisa_desenvolvimento/42_anuario_estatistico/` |
| **URL** | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/anuario-estatistico-brasileiro-do-petroleo-gas-natural-e-biocombustiveis |
| **Edições disponíveis** | 2018–2025 |
| **Janela temporal** | Série de 10 anos (edição 2025 cobre 2015–2024) |
| **Atualização** | Anual |
| **Formatos** | CSV (tabelas estatísticas) |

**Descrição**: Publicação anual que consolida dados sobre desempenho das indústrias de petróleo, gás natural e biocombustíveis e do sistema nacional de abastecimento. Cobre janela móvel de 10 anos.

**Recursos disponíveis**:

| Edição | Período coberto | Formato |
|---|---|---|
| Anuário 2025 | 2015–2024 | CSV + texto |
| Anuário 2024 | 2014–2023 | CSV + texto |
| Anuário 2023 | 2013–2022 | CSV + texto |
| Anuário 2022 | 2012–2021 | CSV + texto |
| Anuário 2021 | 2011–2020 | CSV + texto |
| Anuário 2020 | 2010–2019 | CSV + texto |
| Anuário 2019 | 2009–2018 | CSV + texto |
| Anuário 2018 | 2008–2017 | CSV + texto |

**Seções cobertas** (dentro de cada edição):
- Panorama do setor
- Reservas de petróleo e gás
- Exploração
- Produção de petróleo e gás
- Refino
- Biocombustíveis
- Abastecimento e preços
- Gás natural
- Derivados e petroquímica
- Comércio exterior

---

## Plataformas de Acesso

| Plataforma | URL | Uso Principal |
|---|---|---|
| Portal Dados Abertos ANP | https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos | Página principal com todos os datasets |
| Portal dados.gov.br/ANP | https://dados.gov.br/dados/organizacoes/visualizar/agencia-nacional-do-petroleo-gas-natural-e-biocombustiveis-anp | Espelho/catálogo CKAN |
| Sistema CDP | https://cdp.anp.gov.br/ords/r/cdp_apex/consulta-dados-publicos-cdp/ | E&P, poços, lubrificantes, resultados |
| Sistema SPA | https://spa.anp.gov.br/ | Pontos de abastecimento (tempo real) |
| GeoMapsANP | (via portal ANP) | Dados geoespaciais/cartográficos |
| Dashboard Power BI | (via portal ANP — Tancagem) | Visualização interativa de tancagem |

---

## Notas Técnicas Gerais

### Defasagem de Publicação
- **Dados mensais padrão**: publicados até o último dia do mês subsequente ao período de referência (≈ 30 dias de defasagem)
- **Produção por poço**: defasagem de 2 meses
- **PMQC**: 30–60 dias após período de coleta
- **Multas**: publicação anual ao final do ano fiscal

### Formatos e Codificação
- CSV: codificação geralmente **UTF-8** ou **ISO-8859-1 (Latin-1)**; separador **ponto-e-vírgula (;)** na maioria dos arquivos ANP
- Decimais: **vírgula (,)** como separador decimal (padrão BR)
- Datas: `DD/MM/AAAA` ou `MM/AAAA` (dependendo do arquivo)

### Licença
Dados em formato aberto, sem restrições para uso por cidadãos, acadêmicos, jornalistas e agentes econômicos. Referência recomendada à ANP como fonte.

### Plano de Dados Abertos
Vigência **2024–2026**; inventário atualizado em **dezembro/2025**.

---

## Mapa de Correlações Analíticas

Esta seção identifica possíveis cruzamentos e análises entre os datasets disponíveis.

### Correlações de Alta Relevância

| Análise | Datasets Envolvidos | Hipótese Exploratória |
|---|---|---|
| Preço ao consumidor vs. produção nacional | DS01 × DS13 × DS21 | Aumento de produção reduz preço? |
| Preço ao consumidor vs. câmbio/importação | DS01 × DS21 | Exposição do preço local ao dólar |
| Qualidade do combustível por região | DS09 × DS03 | Postos de qual bandeira têm mais conformidade? |
| Autuações × qualidade do combustível | DS02 × DS09 | Correlação entre fiscalização e conformidade |
| Produção pré-sal vs. total nacional | DS13 × DS14 | Participação do pré-sal na produção total |
| Royalties vs. produção por campo | DS32 × DS14 | Receita governamental por poço/campo |
| Vendas de combustível vs. PIB regional | DS17 × externos | Demanda energética como proxy de atividade econômica |
| Biodiesel produção vs. vendas | DS16 × DS17 | Equilíbrio oferta-demanda de biocombustíveis |
| Investimento em E&P × descobertas | DS26 × DS23 | ROI exploratório por bacia |
| Conteúdo local × eficiência contratual | DS31 × DS32 | Impacto do CL nos resultados dos contratos |
| Incidentes × produção × operador | DS33 × DS14 | Segurança operacional por empresa |
| Tancagem × movimentação | DS06 × DS18 | Gargalos logísticos regionais |
| Multas × autuações × reincidência | DS08 × DS02 | Efetividade da fiscalização |
| Preços GLP × renda regional | DS01 × externos | Impacto do preço do gás de cozinha em populações vulneráveis |

### Série Temporal Mais Longa
- Vendas de derivados: **1947–2026** (79 anos) — DS17
- Produção offshore: **1941–2026** (85 anos) — DS25
- Produção petróleo/gás por estado: **1997–2026** (29 anos) — DS13

### Granularidade Geográfica Máxima
- Por município: DS01 (preços), DS17 (vendas), DS32 (royalties)
- Por poço individual: DS14 (produção)
- Georreferenciado (lat/lon + shapefile): DS36, DS05 (via SPA)
