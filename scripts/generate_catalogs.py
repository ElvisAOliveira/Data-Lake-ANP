"""
generate_catalogs.py
Generates catalog.json files for ANP datasets DS14 through DS42.
"""

import json
from pathlib import Path

DATA_ROOT = Path("/home/user/Data-Lake-ANP/data")

CATALOGS = {
    "02_producao_logistica/14_producao_petroleo_gas_por_poco": {
        "dataset": "Produção de Petróleo e Gás Natural por Poço",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/producao-de-petroleo-e-gas-natural-por-poco",
        "description": (
            "Dados mensais de produção de petróleo e gás natural por poço individual. "
            "Granularidade máxima disponível — permite análise por campo, bacia, operador. "
            "Dados históricos por ano (2005–2020) e mensais por localização (terra/mar/pré-sal) a partir de 2021."
        ),
        "update_frequency": "Mensal",
        "resources": [
            {
                "name": "Produção por Poço - Histórico 2005-2020 (ZIP anual por ano)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/ppgn-pp/historico-2005-2020.zip",
                "format": "ZIP/CSV",
                "period": "2005-2020",
            },
            {
                "name": "Produção por Poço - Terra (arquivos mensais 2021–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/producao-de-petroleo-e-gas-natural-por-poco",
                "format": "ZIP/CSV",
                "period": "2021-2026",
            },
            {
                "name": "Produção por Poço - Mar (arquivos mensais 2021–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/producao-de-petroleo-e-gas-natural-por-poco",
                "format": "ZIP/CSV",
                "period": "2021-2026",
            },
            {
                "name": "Produção por Poço - Pré-sal (arquivos mensais 2021–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/producao-de-petroleo-e-gas-natural-por-poco",
                "format": "ZIP/CSV",
                "period": "2021-2026",
            },
            {
                "name": "Dados 2024+ via Sistema CDP",
                "url": "https://cdp.anp.gov.br/ords/r/cdp_apex/consulta-dados-publicos-cdp/",
                "format": "CSV",
                "period": "2024-atual",
            },
        ],
        "notes": (
            "Cada arquivo ZIP contém CSV com campos: Número do Poço, Nome do Campo, Bacia, Operador, "
            "Localização, Ano, Mês, Produção de Óleo (bbl/dia), Produção de Gás (Mm³/dia), Grau API, "
            "Dias de Produção. Arquivos muito grandes — filtrar por bacia ou operador antes de carregar na memória."
        ),
    },

    "02_producao_logistica/15_processamento_petroleo_derivados": {
        "dataset": "Processamento de Petróleo e Produção de Derivados",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/processamento-de-petroleo-e-producao-de-derivados",
        "description": (
            "Dados mensais de processamento de petróleo e produção de derivados em refinarias, "
            "centrais petroquímicas, usinas de xisto e outros produtores. "
            "Série histórica de 1990 ao presente."
        ),
        "update_frequency": "Mensal",
        "resources": [
            {
                "name": "Processamento de Petróleo por Refinaria (1990–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/ppd/processamento-petroleo.csv",
                "format": "CSV",
                "period": "1990-2026",
                "updated": "2026-05-27",
            },
            {
                "name": "Produção de Derivados por Refinaria (1990–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/ppd/derivados-por-refinaria.csv",
                "format": "CSV",
                "period": "1990-2026",
                "updated": "2026-05-27",
            },
            {
                "name": "Gás Combustível por Refinaria (2000–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/ppd/gas-combustivel-por-refinaria.csv",
                "format": "CSV",
                "period": "2000-2026",
                "updated": "2026-05-27",
            },
            {
                "name": "Derivados por Central Petroquímica (2001–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/ppd/derivados-central-petroquimica.csv",
                "format": "CSV",
                "period": "2001-2026",
                "updated": "2026-05-27",
            },
            {
                "name": "Derivados de Xisto (2001–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/ppd/derivados-xisto.csv",
                "format": "CSV",
                "period": "2001-2026",
                "updated": "2026-05-27",
            },
            {
                "name": "Derivados por Outros Produtores (2003–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/ppd/derivados-outros-produtores.csv",
                "format": "CSV",
                "period": "2003-2026",
                "updated": "2026-05-27",
            },
            {
                "name": "Metadados - Processamento e Derivados",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/ppd/metadados-processamento-petroleo-derivados.pdf",
                "format": "PDF",
                "period": None,
            },
        ],
    },

    "02_producao_logistica/16_producao_biocombustiveis": {
        "dataset": "Produção de Biocombustíveis",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/producao-de-biocombustiveis",
        "description": (
            "Dados mensais de produção de biodiesel e etanol (anidro e hidratado) por região e, "
            "até 2023, por estado e produtor. A partir de 2024, publicado apenas em nível regional "
            "por razões de confidencialidade empresarial."
        ),
        "update_frequency": "Mensal",
        "resources": [
            {
                "name": "Produção de Biodiesel por Usina e UF (2005–2023)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/pb/producao-biodiesel-2005-2023.csv",
                "format": "CSV",
                "period": "2005-2023",
            },
            {
                "name": "Produção de Biodiesel por Região (2024–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/pb/producao-biodiesel-regiao-2024-atual.csv",
                "format": "CSV",
                "period": "2024-2026",
                "updated": "2026-05-20",
            },
            {
                "name": "Produção de Etanol Anidro (2012–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/pb/producao-etanol-anidro.csv",
                "format": "CSV",
                "period": "2012-2026",
                "updated": "2026-05-20",
            },
            {
                "name": "Produção de Etanol Hidratado (2012–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/pb/producao-etanol-hidratado.csv",
                "format": "CSV",
                "period": "2012-2026",
                "updated": "2026-05-20",
            },
        ],
        "notes": (
            "A partir de 2024, dados de biodiesel são publicados apenas por Grande Região (não por empresa/UF) "
            "para proteger informações comercialmente sensíveis de pequenos produtores. "
            "Campos: Ano, Mês, Região, UF (até 2023), Produtor (até 2023), Volume (m³)."
        ),
    },

    "02_producao_logistica/17_vendas_derivados_biocombustiveis": {
        "dataset": "Vendas de Derivados de Petróleo e Biocombustíveis",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/vendas-de-derivados-de-petroleo-e-biocombustiveis",
        "description": (
            "Série histórica de vendas de derivados de petróleo e biocombustíveis. "
            "Uma das séries mais longas disponíveis no Brasil — 79 anos de registros (1947–2026). "
            "Inclui vendas nacionais, por segmento, por município, GLP por vasilhame e diesel por tipo."
        ),
        "update_frequency": "Mensal",
        "resources": [
            {
                "name": "Vendas de Derivados e Etanol — Nacional (1990–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/vdpb/vendas-derivados-m3-1990-atual.csv",
                "format": "CSV",
                "period": "1990-2026",
                "updated": "2026-05-29",
            },
            {
                "name": "Vendas por Segmento de Consumo (2012–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/vdpb/vendas-segmento-consumo.csv",
                "format": "CSV",
                "period": "2012-2026",
                "updated": "2026-05-29",
            },
            {
                "name": "Vendas de GLP por Vasilhame (2007–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/vdpb/vendas-glp-vasilhame.csv",
                "format": "CSV",
                "period": "2007-2026",
                "updated": "2026-05-29",
            },
            {
                "name": "Vendas de Óleo Diesel por Tipo S-500/S-10 (2013–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/vdpb/vendas-diesel-tipo.csv",
                "format": "CSV",
                "period": "2013-2026",
                "updated": "2026-05-29",
            },
            {
                "name": "Vendas de Biodiesel B100 (histórico variável)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/vdpb/vendas-biodiesel-b100.csv",
                "format": "CSV",
                "period": "variável",
                "updated": "2026-05-22",
            },
            {
                "name": "Vendas Anuais por Município (1990–2024)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/vdpb/vendas-municipio-1990-2024.csv",
                "format": "CSV",
                "period": "1990-2024",
                "updated": "2026-01-05",
            },
            {
                "name": "Dados Históricos por Estado (1947–1989)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/vdpb/vendas-historico-por-estado-1947-1989.csv",
                "format": "CSV",
                "period": "1947-1989",
            },
        ],
        "notes": (
            "ATENÇÃO: Dados 1947–1989 em toneladas métricas; dados 1990–atual em m³. "
            "NÃO concatene sem converter unidades. "
            "Conversão aproximada: gasolina ≈ 1.333 m³/t, diesel ≈ 1.176 m³/t."
        ),
    },

    "02_producao_logistica/18_movimentacao_derivados_biocombustiveis": {
        "dataset": "Movimentação de Derivados de Petróleo e Biocombustíveis",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-movimentacao-de-derivados-de-petroleo",
        "description": (
            "Comercializações mensais de derivados de petróleo e biocombustíveis realizadas pelo segmento "
            "de distribuição — reportadas pelas distribuidoras à ANP. "
            "Cobre 9 subcategorias com arquivos mensais em ZIP/CSV."
        ),
        "update_frequency": "Mensal",
        "resources": [
            {
                "name": "Movimentação — Asfaltos (arquivos mensais ZIP)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-movimentacao-de-derivados-de-petroleo",
                "format": "ZIP/CSV",
                "period": "mensal",
            },
            {
                "name": "Movimentação — Combustíveis de Aviação (arquivos mensais ZIP)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-movimentacao-de-derivados-de-petroleo",
                "format": "ZIP/CSV",
                "period": "mensal",
            },
            {
                "name": "Movimentação — Combustíveis Líquidos (arquivos mensais ZIP)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-movimentacao-de-derivados-de-petroleo",
                "format": "ZIP/CSV",
                "period": "mensal",
            },
            {
                "name": "Movimentação — GLP (arquivos mensais ZIP)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-movimentacao-de-derivados-de-petroleo",
                "format": "ZIP/CSV",
                "period": "mensal",
            },
            {
                "name": "Movimentação — Lubrificantes e Graxas (arquivos mensais ZIP)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-movimentacao-de-derivados-de-petroleo",
                "format": "ZIP/CSV",
                "period": "mensal",
            },
            {
                "name": "Movimentação — Solventes (arquivos mensais ZIP)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-movimentacao-de-derivados-de-petroleo",
                "format": "ZIP/CSV",
                "period": "mensal",
            },
            {
                "name": "Movimentação — TRR (Transportador Revendedor Retalhista)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-movimentacao-de-derivados-de-petroleo",
                "format": "ZIP/CSV",
                "period": "mensal",
            },
            {
                "name": "Movimentação — Fornecedores de Etanol (Venda Direta)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-movimentacao-de-derivados-de-petroleo",
                "format": "ZIP/CSV",
                "period": "mensal",
            },
            {
                "name": "Logística do Abastecimento Nacional (consolidado)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-movimentacao-de-derivados-de-petroleo",
                "format": "ZIP/CSV",
                "period": "mensal",
                "updated": "2026-06-01",
            },
        ],
        "notes": (
            "Cada subcategoria possui arquivos mensais individuais comprimidos em ZIP. "
            "Use lake.download('movimentacao-de-derivados-de-petroleo-e-biocombustiveis') para baixar todos."
        ),
    },

    "02_producao_logistica/19_movimentacao_terminais_aquaviarios": {
        "dataset": "Movimentação dos Terminais Aquaviários",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/movimentacao-dos-terminais-aquaviarios",
        "description": (
            "Movimentação mensal de petróleo bruto, derivados e biocombustíveis nos terminais aquaviários "
            "autorizados pela ANP. Conforme Resolução ANP 881/2022. Dados desde setembro de 2022."
        ),
        "update_frequency": "Mensal",
        "resources": [
            {
                "name": "Movimentação de Terminais Aquaviários (set/2022–presente, ~43 arquivos mensais)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/movimentacao-dos-terminais-aquaviarios",
                "format": "CSV",
                "period": "2022-09 a 2026-03",
                "updated": "2026-04-08",
            },
            {
                "name": "Metadados - Terminais Aquaviários",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/movimentacao-dos-terminais-aquaviarios",
                "format": "PDF",
                "period": None,
            },
        ],
    },

    "02_producao_logistica/20_movimentacao_gas_gasodutos": {
        "dataset": "Movimentação de Gás Natural em Gasodutos de Transporte",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-consolidados-movimentacao-de-gas-natural-em-gasodutos-de-transporte",
        "description": (
            "Dados consolidados de movimentação de gás natural na malha de gasodutos de transporte do Brasil "
            "por ponto de entrega/recebimento e transportadora. "
            "Período: jan/2021–dez/2025 (60 arquivos mensais)."
        ),
        "update_frequency": "Mensal",
        "resources": [
            {
                "name": "Movimentação de Gás em Gasodutos (jan/2021–dez/2025, 60 arquivos CSV mensais)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-consolidados-movimentacao-de-gas-natural-em-gasodutos-de-transporte",
                "format": "CSV",
                "period": "2021-2025",
            },
            {
                "name": "Metadados - Movimentação de Gás em Gasodutos",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-consolidados-movimentacao-de-gas-natural-em-gasodutos-de-transporte",
                "format": "PDF",
                "period": None,
                "updated": "2026-04",
            },
        ],
        "notes": (
            "Dados de jan–abr/2024 passaram por correção retroativa em razão de novo ponto de recepção da TBG "
            "em Guaruva/SC. Transportadoras cobertas: TBG, TAG, NTS, Gasmig, entre outras. "
            "Unidade: 1.000 m³."
        ),
    },

    "02_producao_logistica/21_importacoes_exportacoes": {
        "dataset": "Importações e Exportações",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/importacoes-e-exportacoes",
        "description": (
            "Comércio exterior mensal de petróleo, gás natural, derivados de petróleo e etanol — "
            "importações e exportações por produto e país de origem/destino. Série desde 2000."
        ),
        "update_frequency": "Mensal",
        "resources": [
            {
                "name": "Petróleo — Importações (2000–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/ie/petroleo-importacoes.csv",
                "format": "CSV",
                "period": "2000-2026",
                "updated": "2026-05-29",
            },
            {
                "name": "Petróleo — Exportações (2000–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/ie/petroleo-exportacoes.csv",
                "format": "CSV",
                "period": "2000-2026",
                "updated": "2026-05-29",
            },
            {
                "name": "Gás Natural — Importações (2000–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/ie/gas-natural-importacoes.csv",
                "format": "CSV",
                "period": "2000-2026",
                "updated": "2026-05-29",
            },
            {
                "name": "Derivados — Importações (2000–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/ie/derivados-importacoes.csv",
                "format": "CSV",
                "period": "2000-2026",
                "updated": "2026-05-29",
            },
            {
                "name": "Derivados — Exportações (2000–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/ie/derivados-exportacoes.csv",
                "format": "CSV",
                "period": "2000-2026",
                "updated": "2026-05-29",
            },
            {
                "name": "Etanol — Importações (2012–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/ie/etanol-importacoes.csv",
                "format": "CSV",
                "period": "2012-2026",
                "updated": "2026-05-29",
            },
            {
                "name": "Etanol — Exportações (2012–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/ie/etanol-exportacoes.csv",
                "format": "CSV",
                "period": "2012-2026",
                "updated": "2026-05-29",
            },
            {
                "name": "Metadados - Importações e Exportações",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/ie/metadados-importacoes-exportacoes.pdf",
                "format": "PDF",
                "period": None,
            },
        ],
        "notes": (
            "Unidades: m³ para petróleo, derivados e etanol; mil m³ para gás natural. "
            "Alguns arquivos também incluem Valor (USD). "
            "País de Origem para importações; País de Destino para exportações."
        ),
    },

    "02_producao_logistica/22_comercializacao_gas_natural": {
        "dataset": "Comercialização de Gás Natural",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/comercializacao-de-gas-natural",
        "description": (
            "Dados mensais de comercialização de gás natural com preços médios ponderados — "
            "três segmentos: distribuidoras/consumidores livres, vendas entre produtores (gás rico) "
            "e entre comercializadores (gás processado)."
        ),
        "update_frequency": "Mensal",
        "resources": [
            {
                "name": "Comercialização para Distribuidoras e Consumidores Livres",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/cgn/distribuidoras-consumidores-livres.csv",
                "format": "CSV",
                "period": "histórico–2026",
                "updated": "2026-01-15",
            },
            {
                "name": "Vendas entre Produtores (gás rico)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/cgn/vendas-entre-produtores.csv",
                "format": "CSV",
                "period": "histórico–2026",
                "updated": "2026-01-15",
            },
            {
                "name": "Vendas aos Comercializadores (gás processado)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/cgn/vendas-aos-comercializadores.csv",
                "format": "CSV",
                "period": "histórico–2026",
                "updated": "2026-01-15",
            },
            {
                "name": "Metadados - Comercialização de Gás Natural",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/cgn/metadados-comercializacao-gas-natural.pdf",
                "format": "PDF",
                "period": None,
                "updated": "2026-04",
            },
        ],
        "notes": (
            "Preços publicados de forma agregada para preservar confidencialidade comercial. "
            "Unidades: Volume em 1.000 m³; Preço em R$/1.000 m³."
        ),
    },

    "03_exploracao_producao/23_dados_ep_contratos": {
        "dataset": "Gestão de Contratos de Exploração e Produção",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/gestao-contratos-exploracao-producao-dados-e-p",
        "description": (
            "Documentação completa de contratos de E&P — poços exploratórios ativos e concluídos, "
            "concessões, blocos, operadores, histórico de descobertas e declarações de comercialidade. "
            "Acesso via Sistema CDP."
        ),
        "update_frequency": "Contínua",
        "resources": [
            {
                "name": "Poços Exploratórios (Ativos e Concluídos) — Sistema CDP",
                "url": "https://cdp.anp.gov.br/ords/r/cdp_apex/consulta-dados-publicos-cdp/",
                "format": "CSV",
                "period": "histórico–atual",
            },
            {
                "name": "Concessões e Blocos Ativos — Sistema CDP",
                "url": "https://cdp.anp.gov.br/ords/r/cdp_apex/consulta-dados-publicos-cdp/",
                "format": "CSV",
                "period": "atual",
            },
            {
                "name": "Poços com Indicações de Hidrocarbonetos — Sistema CDP",
                "url": "https://cdp.anp.gov.br/ords/r/cdp_apex/consulta-dados-publicos-cdp/",
                "format": "CSV",
                "period": "histórico–atual",
            },
            {
                "name": "Declarações de Comercialidade — Sistema CDP",
                "url": "https://cdp.anp.gov.br/ords/r/cdp_apex/consulta-dados-publicos-cdp/",
                "format": "CSV",
                "period": "histórico–atual",
            },
            {
                "name": "Metadados Gerais E&P",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/gestao-contratos-exploracao-producao-dados-e-p",
                "format": "PDF",
                "period": None,
            },
        ],
        "notes": (
            "Dados acessados via Sistema CDP (https://cdp.anp.gov.br/). "
            "Campos de poços incluem: Código ANP, Nome, Bacia, Campo, Bloco, Operador, "
            "Localização, Profundidade, Resultado."
        ),
    },

    "03_exploracao_producao/24_fase_exploracao": {
        "dataset": "Fase de Exploração (Blocos Ativos)",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/fase-exploracao",
        "description": (
            "Status mensal de contratos de E&P na fase exploratória — blocos ativos, "
            "declarações de comercialidade, PADs (Planos de Avaliação de Descobertas) "
            "em andamento e concluídos. Série desde fev/2023."
        ),
        "update_frequency": "Mensal",
        "resources": [
            {
                "name": "Blocos sob Contrato em Fase Exploratória (fev/2023–abr/2026, arquivos mensais CSV)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/fase-exploracao",
                "format": "CSV",
                "period": "2023-02 a 2026-04",
            },
            {
                "name": "Declarações de Comercialidade (arquivos mensais)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/fase-exploracao",
                "format": "CSV",
                "period": "2023-02 a 2026-04",
            },
            {
                "name": "PADs Concluídos (arquivos mensais)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/fase-exploracao",
                "format": "CSV",
                "period": "2023-02 a 2026-04",
            },
            {
                "name": "PADs em Andamento (arquivos mensais)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/fase-exploracao",
                "format": "CSV",
                "period": "2023-02 a 2026-04",
            },
        ],
    },

    "03_exploracao_producao/25_fase_desenvolvimento_producao": {
        "dataset": "Fase de Desenvolvimento e Produção",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/fase-de-desenvolvimento-e-producao",
        "description": (
            "Contratos de E&P em fase de desenvolvimento e produção. "
            "Dados históricos: offshore desde 1941, onshore desde 1983. "
            "Última atualização: 02/jun/2026."
        ),
        "update_frequency": "Mensal",
        "resources": [
            {
                "name": "Histórico Offshore — Desenvolvimento e Produção (1941–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/fdp/historico-offshore.csv",
                "format": "CSV",
                "period": "1941-2026",
                "updated": "2026-06-02",
            },
            {
                "name": "Histórico Onshore — Desenvolvimento e Produção (1983–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/fdp/historico-onshore.csv",
                "format": "CSV",
                "period": "1983-2026",
                "updated": "2026-06-02",
            },
            {
                "name": "Metadados Offshore",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/fdp/metadados-historico-offshore.pdf",
                "format": "PDF",
                "period": None,
            },
            {
                "name": "Metadados Onshore",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/fdp/metadados-historico-onshore.pdf",
                "format": "PDF",
                "period": None,
            },
        ],
    },

    "03_exploracao_producao/26_previsao_atividades_exploratorias": {
        "dataset": "Previsão de Atividades e Investimentos Exploratórios",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/previsao-de-exploracao",
        "description": (
            "Projeções de atividades exploratórias e CAPEX submetidas pelos operadores à ANP — "
            "aquisição sísmica, perfuração e operações de teste. "
            "Resolução ANP 876/2022. Última atualização: jan/2026."
        ),
        "update_frequency": "Anual",
        "resources": [
            {
                "name": "Relatório de Previsão de Atividades e Investimentos Exploratórios",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/pae/previsao-atividades-investimentos-exploratorios.csv",
                "format": "CSV",
                "period": "atual",
                "updated": "2026-01-30",
            },
            {
                "name": "Metadados - Previsão Exploratória",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/pae/metadados-previsao-exploracao.pdf",
                "format": "PDF",
                "period": None,
                "updated": "2026-03",
            },
        ],
        "notes": (
            "Campos: Operador, Bloco, Contrato, Bacia, Tipo de Atividade, Quantidade Prevista, "
            "Investimento Previsto (US$ mil) e (R$ mil), Ano de Referência. "
            "Base regulatória: Resolução ANP 876/2022."
        ),
    },

    "03_exploracao_producao/27_blocos_fase_exploratoria_encerrada": {
        "dataset": "Blocos com Fase Exploratória Encerrada",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/blocos-com-fase-exploratoria-encerrada",
        "description": (
            "Blocos exploratórios devolvidos integralmente pelos concessionários, "
            "com dados sobre empresa operadora, data de assinatura e data de devolução. "
            "Última atualização: out/2024."
        ),
        "update_frequency": "Mensal",
        "resources": [
            {
                "name": "Blocos com Fase Exploratória Encerrada — Sistema CDP",
                "url": "https://cdp.anp.gov.br/ords/r/cdp_apex/consulta-dados-publicos-cdp/",
                "format": "CSV",
                "period": "histórico–2024",
                "updated": "2024-10-08",
            },
            {
                "name": "Metadados",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/blocos-com-fase-exploratoria-encerrada",
                "format": "PDF",
                "period": None,
            },
        ],
    },

    "03_exploracao_producao/28_relacao_concessionarios": {
        "dataset": "Relação de Concessionários",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/relacao-de-concessionarios",
        "description": (
            "Contratos ativos com a ANP por rodada de licitação, fase atual, "
            "empresas signatárias e percentuais de participação. "
            "Inclui país de origem dos concessionários. Última atualização: mar/2026."
        ),
        "update_frequency": "Mensal",
        "resources": [
            {
                "name": "Relação de Concessionários — Contratos e Participações",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/rc/relacao-concessionarios.csv",
                "format": "CSV",
                "period": "atual",
                "updated": "2026-03-06",
            },
            {
                "name": "País de Origem dos Concessionários",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/rc/relacao-pais-origem-concessionarios.csv",
                "format": "CSV",
                "period": "atual",
                "updated": "2026-03-06",
            },
        ],
    },

    "03_exploracao_producao/29_rodadas_licitacoes": {
        "dataset": "Rodadas de Licitações de Petróleo e Gás Natural",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/rodadas-de-licitacoes-de-petroleo-e-gas-natural",
        "description": (
            "Histórico completo dos leilões de blocos exploratórios — Rodadas 9ª a 17ª. "
            "Inclui blocos ofertados, ofertas vencedoras (bônus de assinatura, conteúdo local) "
            "e cessões contratuais entre empresas (2001–2026)."
        ),
        "update_frequency": "Contínua (novas rodadas)",
        "resources": [
            {
                "name": "Blocos Ofertados nas Rodadas (9ª–17ª)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/rl/blocos-ofertados-rodadas.csv",
                "format": "CSV",
                "period": "2001-2026",
                "updated": "2026-03-06",
            },
            {
                "name": "Ofertas Vencedoras nas Rodadas (9ª–17ª)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/rl/ofertas-vencedoras-rodadas.csv",
                "format": "CSV",
                "period": "2001-2026",
                "updated": "2026-03-06",
            },
            {
                "name": "Processos de Cessão de Contratos (2001–2026)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/rl/processos-cessao-contratos.csv",
                "format": "CSV",
                "period": "2001-2026",
                "updated": "2026-03-06",
            },
        ],
        "notes": (
            "Campos principais em ofertas vencedoras: Rodada, Bloco, Bacia, Empresa(s), Participação (%), "
            "Bônus de Assinatura (R$ e USD), Percentual de Conteúdo Local ofertado, "
            "Percentual de Participação Especial ofertado."
        ),
    },

    "03_exploracao_producao/30_aditamento_conteudo_local": {
        "dataset": "Aditamento de Conteúdo Local",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/aditamento-conteudo-local",
        "description": (
            "Aditamentos contratuais de 2018 que permitiram às empresas de E&P modificar exigências "
            "de conteúdo local. Cobre 266 contratos com 258 blocos exploratórios e 85 campos de produção. "
            "Dataset estático."
        ),
        "update_frequency": "Estático",
        "resources": [
            {
                "name": "Planilha de Aditamento de Conteúdo Local",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/acl/aditamento-conteudo-local.csv",
                "format": "CSV",
                "period": "2018",
            },
            {
                "name": "Metadados",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/acl/metadados-aditamento-conteudo-local.pdf",
                "format": "PDF",
                "period": None,
            },
        ],
        "notes": (
            "Base regulatória: Resolução ANP 726/2018; Resolução CNPE 1/2018. "
            "Prazo do aditamento: até 10/ago/2018. "
            "Campos: Contrato, Bloco/Campo, Operador, Fase, CL Original (%), CL Aditivado (%), Tipo de Aditamento."
        ),
    },

    "03_exploracao_producao/31_fiscalizacao_conteudo_local": {
        "dataset": "Fiscalização de Conteúdo Local",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-fiscalizacao-de-conteudo-local",
        "description": (
            "Dados de supervisão do cumprimento dos percentuais de conteúdo local nos contratos de E&P "
            "(concessão, cessão onerosa e partilha de produção). "
            "Última atualização dos dados: dez/2022."
        ),
        "update_frequency": "Anual",
        "resources": [
            {
                "name": "Fiscalização CL — Exploração Rodadas 1–6",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/fcl/exploracao-rodadas-1-6.csv",
                "format": "CSV",
                "period": "Rodadas 1ª–6ª",
            },
            {
                "name": "Fiscalização CL — Exploração Rodadas 7+",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/fcl/exploracao-rodadas-7-mais.csv",
                "format": "CSV",
                "period": "Rodadas 7ª+",
            },
            {
                "name": "Fiscalização CL — Desenvolvimento Onshore (grupos de rodadas)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/fcl/desenvolvimento-onshore.csv",
                "format": "CSV",
                "period": "histórico–2022",
            },
            {
                "name": "Fiscalização CL — Desenvolvimento Offshore (grupos de rodadas)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/fcl/desenvolvimento-offshore.csv",
                "format": "CSV",
                "period": "histórico–2022",
            },
        ],
    },

    "03_exploracao_producao/32_participacoes_governamentais": {
        "dataset": "Participações Governamentais (Royalties)",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/participacoes-governamentais",
        "description": (
            "Compensações financeiras de royalties e participação especial distribuídas entre União, "
            "Estados e Municípios pelos operadores de E&P. "
            "Série 2009–2025. Inclui preços de referência usados no cálculo."
        ),
        "update_frequency": "Mensal",
        "resources": [
            {
                "name": "Royalties — Distribuição à União (2009–2025)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/pg/royalties-uniao.csv",
                "format": "CSV",
                "period": "2009-2025",
                "updated": "2026-05",
            },
            {
                "name": "Royalties — Distribuição aos Estados (2009–2025)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/pg/royalties-estados.csv",
                "format": "CSV",
                "period": "2009-2025",
                "updated": "2026-05",
            },
            {
                "name": "Royalties — Distribuição aos Municípios (2009–2025)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/pg/royalties-municipios.csv",
                "format": "CSV",
                "period": "2009-2025",
                "updated": "2026-05",
            },
            {
                "name": "Participação Especial — União",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/pg/participacao-especial-uniao.csv",
                "format": "CSV",
                "period": "variável",
                "updated": "2026-05",
            },
            {
                "name": "Participação Especial — Estados",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/pg/participacao-especial-estados.csv",
                "format": "CSV",
                "period": "variável",
                "updated": "2026-05",
            },
            {
                "name": "Participação Especial — Municípios",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/pg/participacao-especial-municipios.csv",
                "format": "CSV",
                "period": "variável",
                "updated": "2026-05",
            },
            {
                "name": "Participação Especial — por Campo Produtor",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/pg/participacao-especial-campos.csv",
                "format": "CSV",
                "period": "variável",
                "updated": "2026-05",
            },
            {
                "name": "Preços de Referência — Gás Natural (2010–2025)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/pg/precos-referencia-gas-natural.csv",
                "format": "CSV",
                "period": "2010-2025",
            },
            {
                "name": "Preços de Referência — Petróleo (2018–2025)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/pg/precos-referencia-petroleo.csv",
                "format": "CSV",
                "period": "2018-2025",
            },
            {
                "name": "Preços Mínimos — Petróleo (2009–2017, descontinuado)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/pg/precos-minimos-petroleo-2009-2017.csv",
                "format": "CSV",
                "period": "2009-2017",
            },
        ],
        "notes": (
            "Base legal: Leis 9.478/1997 e 7.990/1989; Decretos 2.705/1998 e 1/1991. "
            "Campos: Mês/Ano, Campo, Contrato, Operador, Bacia, UF, Município, "
            "Tipo de Participação, Valor (R$), Alíquota (%)."
        ),
    },

    "03_exploracao_producao/33_incidentes_seguranca_operacional": {
        "dataset": "Incidentes de Segurança Operacional em E&P",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/incidentes-seguranca-operacional",
        "description": (
            "Dados de incidentes ocorridos em atividades de E&P reportados via SISO-Incidentes. "
            "Desde nov/2025 a ANP divulga imediatamente operador e instalação ao ser notificada. "
            "Tabela relacional com 5 arquivos CSV."
        ),
        "update_frequency": "Contínua",
        "resources": [
            {
                "name": "Incidentes — Tabela Principal",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/iso/Incidentes.csv",
                "format": "CSV",
                "period": "histórico–atual",
                "updated": "2026-05-20",
            },
            {
                "name": "Incidentes — Classificação",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/iso/Incidentes-classificacao.csv",
                "format": "CSV",
                "period": "histórico–atual",
                "updated": "2026-05-20",
            },
            {
                "name": "Incidentes — Feridos e Vítimas",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/iso/Incidentes-feridos.csv",
                "format": "CSV",
                "period": "histórico–atual",
                "updated": "2026-05-20",
            },
            {
                "name": "Incidentes — Substâncias Envolvidas",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/iso/Incidentes-substancias.csv",
                "format": "CSV",
                "period": "histórico–atual",
                "updated": "2026-05-20",
            },
            {
                "name": "Incidentes — Tipos de Incidente",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/iso/Incidentes-tipo.csv",
                "format": "CSV",
                "period": "histórico–atual",
                "updated": "2026-05-20",
            },
        ],
        "notes": (
            "Base legal: Resolução ANP 882/2022; Lei 12.527/2011 (LAI). "
            "Os 5 arquivos são relacionais — use ID do Incidente como chave. "
            "Campos podem ser retroativamente atualizados enquanto investigação estiver em andamento."
        ),
    },

    "04_gas_natural/34_autorizacoes_gas_natural": {
        "dataset": "Autorizações de Gás Natural",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-autorizacoes-gas-natural",
        "description": (
            "Listagem de autorizações para construção e operação de instalações de transporte de gás natural "
            "(gasodutos, compressores, unidades de tratamento). Última atualização: abr/2025."
        ),
        "update_frequency": "Anual",
        "resources": [
            {
                "name": "Autorizações de Construção e Operação — Gás Natural (CSV)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/agn/autorizacoes-construcao-operacao-gas-natural.csv",
                "format": "CSV",
                "period": "histórico–2025",
                "updated": "2025-04-02",
            },
            {
                "name": "Autorizações de Construção e Operação — Gás Natural (XLSX)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/agn/autorizacoes-construcao-operacao-gas-natural.xlsx",
                "format": "XLSX",
                "period": "histórico–2025",
                "updated": "2025-04-02",
            },
            {
                "name": "Metadados — Autorizações de Gás Natural",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/agn/metadados-autorizacoes-gas-natural.pdf",
                "format": "PDF",
                "period": None,
                "updated": "2025-04",
            },
        ],
    },

    "05_dados_tecnicos/35_acervo_dados_tecnicos_bdep": {
        "dataset": "Acervo de Dados Técnicos (BDEP)",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/acervo-de-dados-tecnicos",
        "description": (
            "Repositório técnico do BDEP (Banco de Dados de Exploração e Produção) — "
            "dados de poços, levantamentos sísmicos, geoquímica e estudos de interpretação "
            "das bacias sedimentares brasileiras. "
            "Prazo de confidencialidade: 2–10 anos conforme tipo."
        ),
        "update_frequency": "Anual",
        "resources": [
            {
                "name": "Programas Geofísicos (CSV)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/bdep/programas-geofisicos.csv",
                "format": "CSV",
                "period": "histórico",
                "updated": "2025-10",
            },
            {
                "name": "Dados de Geoquímica",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/bdep/dados-geoquimica.csv",
                "format": "CSV",
                "period": "histórico",
                "updated": "2021-08",
            },
            {
                "name": "Levantamentos Geoquímicos",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/bdep/levantamentos-geoquimicos.csv",
                "format": "CSV",
                "period": "histórico",
                "updated": "2022-04",
            },
            {
                "name": "Estudos de Interpretação",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/bdep/estudos-interpretacao.csv",
                "format": "CSV",
                "period": "histórico",
                "updated": "2021-08",
            },
            {
                "name": "Poços Públicos — Consolidado 2019",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/bdep/pocos-publicos-2019.csv",
                "format": "CSV",
                "period": "até 2019",
            },
            {
                "name": "Poços Públicos — Consolidado 2023",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/bdep/pocos-publicos-2023.csv",
                "format": "CSV",
                "period": "até 2023",
            },
            {
                "name": "Levantamentos Sísmicos Públicos — Consolidado 2023",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/bdep/levantamentos-sismicos-publicos-2023.csv",
                "format": "CSV",
                "period": "até 2023",
            },
            {
                "name": "Dados de Poços e Sísmicos — Sistema CDP (acesso dinâmico)",
                "url": "https://cdp.anp.gov.br/ords/r/cdp_apex/consulta-dados-publicos-cdp/",
                "format": "CSV",
                "period": "contínuo",
            },
        ],
        "notes": (
            "Campos de poços: Código ANP, Nome, Bacia, Campo, Bloco, Operador, "
            "Data Início/Conclusão, Profundidade Final (m), Localização, Resultado. "
            "Prazo de confidencialidade varia por tipo de dado (sísmico, geoquímico, interpretação)."
        ),
    },

    "05_dados_tecnicos/36_dados_georreferenciados_bacias": {
        "dataset": "Dados Georreferenciados das Bacias Sedimentares",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-georreferenciados-das-bacias-sedimentares-brasileiras",
        "description": (
            "Dados geoespaciais das bacias sedimentares brasileiras — blocos, campos, poços, "
            "programas geofísicos e levantamentos geoquímicos em formato Shapefile. "
            "Sistema de coordenadas: WGS84 (EPSG:4326)."
        ),
        "update_frequency": "Mensal",
        "resources": [
            {
                "name": "Shapefile — Blocos em Contrato",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/geo/blocos-em-contrato.zip",
                "format": "SHP",
                "period": "atual",
                "updated": "2026-03",
            },
            {
                "name": "Shapefile — Campos de Produção",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/geo/campos-producao.zip",
                "format": "SHP",
                "period": "atual",
                "updated": "2026-03",
            },
            {
                "name": "Shapefile — Blocos de Rodadas Encerradas",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/geo/blocos-rodadas-encerradas.zip",
                "format": "SHP",
                "period": "histórico",
                "updated": "2026-03",
            },
            {
                "name": "Shapefile — Poços (localização georreferenciada)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/geo/pocos.zip",
                "format": "SHP",
                "period": "histórico–atual",
                "updated": "2026-03",
            },
            {
                "name": "Shapefile — Programas Geofísicos",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/geo/programas-geofisicos.zip",
                "format": "SHP",
                "period": "histórico–atual",
                "updated": "2026-03",
            },
            {
                "name": "Shapefile — Levantamentos Geoquímicos",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/geo/levantamentos-geoquimicos.zip",
                "format": "SHP",
                "period": "histórico–atual",
                "updated": "2026-03",
            },
            {
                "name": "Metadados por Shapefile (PDF)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-georreferenciados-das-bacias-sedimentares-brasileiras",
                "format": "PDF",
                "period": None,
                "updated": "2026-03",
            },
        ],
        "notes": (
            "CRS: WGS84 (EPSG:4326). Compatível com QGIS, ArcGIS, Python (geopandas), R (sf). "
            "Instalação: pip install geopandas. "
            "Uso: gdf = gpd.read_file('blocos-em-contrato.shp')"
        ),
    },

    "05_dados_tecnicos/37_amostras_rochas_fluidos": {
        "dataset": "Amostras de Rochas e Fluidos",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/amostras-de-rochas-e-fluidos",
        "description": (
            "Catálogo de amostras físicas de rocha, sedimento e fluido extraídas de poços e fundo oceânico "
            "das bacias sedimentares brasileiras, sob custódia da ANP. "
            "Inclui 7 tipos de amostra com arquivos CSV anuais (2015–2026)."
        ),
        "update_frequency": "Anual",
        "resources": [
            {
                "name": "Testemunhos de Calha (2015–2026, CSV anuais)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/amostras-de-rochas-e-fluidos",
                "format": "CSV",
                "period": "2015-2026",
            },
            {
                "name": "Testemunhos em Células (2015–2026, CSV anuais)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/amostras-de-rochas-e-fluidos",
                "format": "CSV",
                "period": "2015-2026",
            },
            {
                "name": "Testemunhos em Plugues (2015–2026, CSV anuais)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/amostras-de-rochas-e-fluidos",
                "format": "CSV",
                "period": "2015-2026",
            },
            {
                "name": "Testemunhos Laterais (2015–2026, CSV anuais)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/amostras-de-rochas-e-fluidos",
                "format": "CSV",
                "period": "2015-2026",
            },
            {
                "name": "Fluidos (2015–2026, CSV anuais)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/amostras-de-rochas-e-fluidos",
                "format": "CSV",
                "period": "2015-2026",
            },
            {
                "name": "Lâminas Bioestratigráficas (2015–2026, CSV anuais)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/amostras-de-rochas-e-fluidos",
                "format": "CSV",
                "period": "2015-2026",
            },
            {
                "name": "Seções Polidas (2015–2026, CSV anuais)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/amostras-de-rochas-e-fluidos",
                "format": "CSV",
                "period": "2015-2026",
            },
        ],
        "notes": (
            "Acesso físico às amostras requer SAA (Solicitação de Acesso a Amostras) com taxas de recuperação "
            "de custos. Base regulatória: Resolução ANP 71/2014. "
            "Campos: Código Amostra, Tipo, Poço, Bacia, Profundidade (m), Formação Geológica, Status."
        ),
    },

    "05_dados_tecnicos/38_aquisicao_processamento_dados": {
        "dataset": "Aquisição, Processamento e Estudo de Dados",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/aquisicao-procedimento-e-estudo-de-dados",
        "description": (
            "Autorizações para aquisição geofísica e métricas mensais de avaliação de dados técnicos "
            "exploratórios (sísmicos, não-sísmicos). "
            "Histórico consolidado 2004–2015; arquivos mensais 2016–abr/2026."
        ),
        "update_frequency": "Mensal",
        "resources": [
            {
                "name": "Consolidado Histórico Aquisição Geofísica (2004–2015, ZIP)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/apd/historico-2004-2015.zip",
                "format": "ZIP",
                "period": "2004-2015",
            },
            {
                "name": "Arquivos Mensais Aquisição e Avaliação (2016–abr/2026, CSV/XLSX)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/aquisicao-procedimento-e-estudo-de-dados",
                "format": "CSV/XLSX",
                "period": "2016-2026",
                "updated": "2026-04",
            },
            {
                "name": "Metadados — Aquisição, Processamento e Estudo",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/apd/metadados-aquisicao-processamento-dados.pdf",
                "format": "PDF",
                "period": None,
                "updated": "2026-03",
            },
        ],
    },

    "05_dados_tecnicos/39_resultado_poco": {
        "dataset": "Resultado de Poço",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/resultados-de-poco",
        "description": (
            "Atributos geológicos de poços — resultado (seco, com indícios, descoberta), "
            "tipo de hidrocarboneto, formação produtora e intervalos testados. "
            "Resolução ANP 699/2017. Acesso via Sistema CDP."
        ),
        "update_frequency": "Contínua",
        "resources": [
            {
                "name": "Resultado de Poços — Sistema CDP",
                "url": "https://cdp.anp.gov.br/ords/r/cdp_apex/consulta-dados-publicos-cdp/",
                "format": "CSV",
                "period": "histórico–atual",
                "updated": "2026-04-22",
            },
            {
                "name": "Metadados — Resultado de Poço",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/resultados-de-poco",
                "format": "PDF",
                "period": None,
            },
        ],
    },

    "06_pesquisa_desenvolvimento/40_pesquisa_desenvolvimento_inovacao": {
        "dataset": "Pesquisa, Desenvolvimento e Inovação (PD&I)",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-pesquisa-e-desenvolvimento-e-inovacao-pd-i",
        "description": (
            "Dados da cláusula de P&D (Art. 5º, Inciso X da Lei 9.478/1997) — "
            "obrigações e investimentos realizados pelas empresas petrolíferas em P&D, "
            "programa PRH-ANP e unidades credenciadas. "
            "Base legal: Art. 49 da Lei 9.478/1997."
        ),
        "update_frequency": "Trimestral",
        "resources": [
            {
                "name": "Obrigações de Investimento em PD&I por Empresa",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/pdi/obrigacoes-investimento-pdi-empresa.csv",
                "format": "CSV",
                "period": "atual",
                "updated": "2026-03",
            },
            {
                "name": "Investimentos do PRH-ANP (Programa de Recursos Humanos)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/pdi/investimentos-prh-anp.csv",
                "format": "CSV",
                "period": "histórico",
                "updated": "2026-01",
            },
            {
                "name": "Unidades de Pesquisa Credenciadas",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/pdi/unidades-pesquisa-credenciadas.csv",
                "format": "CSV",
                "period": "atual",
                "updated": "2025-11",
            },
            {
                "name": "Projetos RT 3-2015",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/pdi/projetos-rt-3-2015.csv",
                "format": "CSV",
                "period": "vigência RT 3/2015",
                "updated": "2026-02",
            },
            {
                "name": "Projetos RT 5-2005",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/pdi/projetos-rt-5-2005.csv",
                "format": "CSV",
                "period": "vigência RT 5/2005",
            },
        ],
    },

    "06_pesquisa_desenvolvimento/41_prestadores_servicos_apoio": {
        "dataset": "Prestadores de Serviços de Apoio Administrativo",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/prestadores-de-servicos-de-apoio-administrativo",
        "description": (
            "Terceiros prestadores de serviços de apoio administrativo contratados pela ANP "
            "(sede RJ, escritório Brasília e unidades regionais: AM, BA, MG, RS, SP). "
            "Última atualização: abr/2026."
        ),
        "update_frequency": "Anual",
        "resources": [
            {
                "name": "Dados Abertos — Prestadores de Apoio Administrativo (XLSX)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/psa/dados-abertos-apoio-adm-rj-df.xlsx",
                "format": "XLSX",
                "period": "atual",
                "updated": "2026-04-10",
            },
            {
                "name": "Metadados — Prestadores de Apoio Administrativo (PDF)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/psa/metadados-apoio-adm-rj-df.pdf",
                "format": "PDF",
                "period": None,
                "updated": "2026-04-10",
            },
        ],
    },

    "06_pesquisa_desenvolvimento/42_anuario_estatistico": {
        "dataset": "Anuário Estatístico Brasileiro do Petróleo, Gás Natural e Biocombustíveis",
        "source_url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/anuario-estatistico-brasileiro-do-petroleo-gas-natural-e-biocombustiveis",
        "description": (
            "Publicação anual que consolida dados das indústrias de petróleo, gás e biocombustíveis "
            "em janela móvel de 10 anos. Edições 2018–2025. "
            "Seções: reservas, exploração, produção, refino, biocombustíveis, abastecimento, "
            "gás natural, comércio exterior."
        ),
        "update_frequency": "Anual",
        "resources": [
            {
                "name": "Anuário Estatístico 2025 (2015–2024)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/anuario-estatistico-brasileiro-do-petroleo-gas-natural-e-biocombustiveis",
                "format": "CSV",
                "period": "2015-2024",
            },
            {
                "name": "Anuário Estatístico 2024 (2014–2023)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/anuario-estatistico-brasileiro-do-petroleo-gas-natural-e-biocombustiveis",
                "format": "CSV",
                "period": "2014-2023",
            },
            {
                "name": "Anuário Estatístico 2023 (2013–2022)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/anuario-estatistico-brasileiro-do-petroleo-gas-natural-e-biocombustiveis",
                "format": "CSV",
                "period": "2013-2022",
            },
            {
                "name": "Anuário Estatístico 2022 (2012–2021)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/anuario-estatistico-brasileiro-do-petroleo-gas-natural-e-biocombustiveis",
                "format": "CSV",
                "period": "2012-2021",
            },
            {
                "name": "Anuário Estatístico 2021 (2011–2020)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/anuario-estatistico-brasileiro-do-petroleo-gas-natural-e-biocombustiveis",
                "format": "CSV",
                "period": "2011-2020",
            },
            {
                "name": "Anuário Estatístico 2020 (2010–2019)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/anuario-estatistico-brasileiro-do-petroleo-gas-natural-e-biocombustiveis",
                "format": "CSV",
                "period": "2010-2019",
            },
            {
                "name": "Anuário Estatístico 2019 (2009–2018)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/anuario-estatistico-brasileiro-do-petroleo-gas-natural-e-biocombustiveis",
                "format": "CSV",
                "period": "2009-2018",
            },
            {
                "name": "Anuário Estatístico 2018 (2008–2017)",
                "url": "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/anuario-estatistico-brasileiro-do-petroleo-gas-natural-e-biocombustiveis",
                "format": "CSV",
                "period": "2008-2017",
            },
        ],
        "notes": (
            "Cada edição cobre uma janela móvel de 10 anos. "
            "Seções cobertas: panorama setorial, reservas, exploração, produção de petróleo/gás, "
            "refino, biocombustíveis, abastecimento e preços, gás natural, derivados, comércio exterior."
        ),
    },
}


def main():
    count = 0
    for rel_dir, catalog_data in CATALOGS.items():
        target_dir = DATA_ROOT / rel_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        catalog_path = target_dir / "catalog.json"
        catalog_path.write_text(
            json.dumps(catalog_data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(f"Written: {catalog_path}")
        count += 1
    print(f"\nCreated {count} catalog.json files")


if __name__ == "__main__":
    main()
