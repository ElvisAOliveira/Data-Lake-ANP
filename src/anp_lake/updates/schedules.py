"""Frequências de atualização e lag de publicação por dataset da ANP.

Cada entrada define:
  - freq: frequência de geração dos dados na fonte
  - lag_days: defasagem típica entre o período de referência e a publicação
  - check_every_days: frequência recomendada para verificar atualizações
  - groups: grupos temáticos para filtragem
"""

from __future__ import annotations
from dataclasses import dataclass, field


@dataclass(frozen=True)
class DatasetSchedule:
    dataset_id: str
    freq: str                  # "weekly" | "monthly" | "quarterly" | "annual" | "continuous" | "static"
    lag_days: int              # defasagem típica em dias após o período de referência
    check_every_days: int      # com que frequência verificar por novas versões
    groups: list[str] = field(default_factory=list)
    notes: str = ""


SCHEDULES: dict[str, DatasetSchedule] = {
    # ── Grupo 1: Preços e Abastecimento ────────────────────────────────────
    "serie-historica-de-precos-de-combustiveis-e-de-glp": DatasetSchedule(
        dataset_id="serie-historica-de-precos-de-combustiveis-e-de-glp",
        freq="weekly",
        lag_days=3,
        check_every_days=7,
        groups=["precos", "abastecimento"],
        notes="Coleta semanal; arquivos semestrais e janela móvel de 4 semanas.",
    ),
    "acoes-de-fiscalizacao-do-abastecimento": DatasetSchedule(
        dataset_id="acoes-de-fiscalizacao-do-abastecimento",
        freq="monthly",
        lag_days=60,
        check_every_days=30,
        groups=["fiscalizacao", "abastecimento"],
    ),
    "dados-cadastrais-dos-revendedores-varejistas-de-combustiveis-automotivos": DatasetSchedule(
        dataset_id="dados-cadastrais-dos-revendedores-varejistas-de-combustiveis-automotivos",
        freq="continuous",
        lag_days=0,
        check_every_days=7,
        groups=["cadastro", "abastecimento"],
    ),
    "dados-cadastrais-das-revendas-de-gas-liquefeito-de-petroleo": DatasetSchedule(
        dataset_id="dados-cadastrais-das-revendas-de-gas-liquefeito-de-petroleo",
        freq="continuous",
        lag_days=0,
        check_every_days=7,
        groups=["cadastro", "abastecimento"],
    ),
    "pontos-de-abastecimento-autorizados": DatasetSchedule(
        dataset_id="pontos-de-abastecimento-autorizados",
        freq="continuous",
        lag_days=0,
        check_every_days=7,
        groups=["cadastro", "abastecimento"],
        notes="Acesso exclusivo via sistema SPA (https://spa.anp.gov.br/); sem arquivo estático.",
    ),
    "tancagem-do-abastecimento-nacional-de-combustiveis": DatasetSchedule(
        dataset_id="tancagem-do-abastecimento-nacional-de-combustiveis",
        freq="monthly",
        lag_days=45,
        check_every_days=30,
        groups=["logistica", "abastecimento"],
    ),
    "capacidade-de-armazenagem-de-terminais": DatasetSchedule(
        dataset_id="capacidade-de-armazenagem-de-terminais",
        freq="monthly",
        lag_days=60,
        check_every_days=60,
        groups=["logistica", "abastecimento"],
    ),
    "multas-aplicadas": DatasetSchedule(
        dataset_id="multas-aplicadas",
        freq="annual",
        lag_days=0,
        check_every_days=90,
        groups=["fiscalizacao"],
        notes="Arquivo por ano fiscal; publicado ao final de cada ano.",
    ),
    "pmqc-programa-de-monitoramento-da-qualidade-dos-combustiveis": DatasetSchedule(
        dataset_id="pmqc-programa-de-monitoramento-da-qualidade-dos-combustiveis",
        freq="monthly",
        lag_days=45,
        check_every_days=30,
        groups=["qualidade", "abastecimento"],
    ),
    "o-programa-de-monitoramento-dos-lubrificantes-pml": DatasetSchedule(
        dataset_id="o-programa-de-monitoramento-dos-lubrificantes-pml",
        freq="quarterly",
        lag_days=90,
        check_every_days=90,
        groups=["qualidade", "lubrificantes"],
    ),
    "registro-de-oleos-e-graxas-lubrificantes": DatasetSchedule(
        dataset_id="registro-de-oleos-e-graxas-lubrificantes",
        freq="weekly",
        lag_days=3,
        check_every_days=7,
        groups=["cadastro", "lubrificantes"],
    ),
    "dados-abertos-distribuidores-de-combustiveis-liquidos": DatasetSchedule(
        dataset_id="dados-abertos-distribuidores-de-combustiveis-liquidos",
        freq="monthly",
        lag_days=30,
        check_every_days=30,
        groups=["cadastro", "abastecimento"],
    ),

    # ── Grupo 2: Produção e Logística ──────────────────────────────────────
    "producao-de-petroleo-e-gas-natural-por-estado-e-localizacao": DatasetSchedule(
        dataset_id="producao-de-petroleo-e-gas-natural-por-estado-e-localizacao",
        freq="monthly",
        lag_days=30,
        check_every_days=30,
        groups=["producao", "petroleo", "gas"],
    ),
    "producao-de-petroleo-e-gas-natural-por-poco": DatasetSchedule(
        dataset_id="producao-de-petroleo-e-gas-natural-por-poco",
        freq="monthly",
        lag_days=60,
        check_every_days=30,
        groups=["producao", "petroleo", "gas", "ep"],
        notes="Defasagem de 2 meses. Arquivos ZIP mensais separados por localização.",
    ),
    "processamento-de-petroleo-e-producao-de-derivados": DatasetSchedule(
        dataset_id="processamento-de-petroleo-e-producao-de-derivados",
        freq="monthly",
        lag_days=30,
        check_every_days=30,
        groups=["producao", "refino", "derivados"],
    ),
    "producao-de-biocombustiveis": DatasetSchedule(
        dataset_id="producao-de-biocombustiveis",
        freq="monthly",
        lag_days=30,
        check_every_days=30,
        groups=["producao", "biocombustiveis"],
    ),
    "vendas-de-derivados-de-petroleo-e-biocombustiveis": DatasetSchedule(
        dataset_id="vendas-de-derivados-de-petroleo-e-biocombustiveis",
        freq="monthly",
        lag_days=30,
        check_every_days=30,
        groups=["vendas", "derivados", "biocombustiveis"],
    ),
    "movimentacao-de-derivados-de-petroleo-e-biocombustiveis": DatasetSchedule(
        dataset_id="movimentacao-de-derivados-de-petroleo-e-biocombustiveis",
        freq="monthly",
        lag_days=30,
        check_every_days=30,
        groups=["logistica", "derivados"],
    ),
    "movimentacao-dos-terminais-aquaviarios": DatasetSchedule(
        dataset_id="movimentacao-dos-terminais-aquaviarios",
        freq="monthly",
        lag_days=45,
        check_every_days=30,
        groups=["logistica"],
        notes="Dados disponíveis desde set/2022.",
    ),
    "movimentacao-de-gas-natural-em-gasodutos-de-transporte": DatasetSchedule(
        dataset_id="movimentacao-de-gas-natural-em-gasodutos-de-transporte",
        freq="monthly",
        lag_days=45,
        check_every_days=30,
        groups=["gas", "logistica"],
    ),
    "importacoes-e-exportacoes": DatasetSchedule(
        dataset_id="importacoes-e-exportacoes",
        freq="monthly",
        lag_days=30,
        check_every_days=30,
        groups=["comercio_exterior", "petroleo", "derivados"],
    ),
    "comercializacao-de-gas-natural": DatasetSchedule(
        dataset_id="comercializacao-de-gas-natural",
        freq="monthly",
        lag_days=45,
        check_every_days=30,
        groups=["gas", "comercio"],
    ),

    # ── Grupo 3: Exploração e Produção ─────────────────────────────────────
    "gestao-contratos-exploracao-producao-dados-e-p": DatasetSchedule(
        dataset_id="gestao-contratos-exploracao-producao-dados-e-p",
        freq="monthly",
        lag_days=30,
        check_every_days=30,
        groups=["ep", "contratos"],
    ),
    "fase-exploracao": DatasetSchedule(
        dataset_id="fase-exploracao",
        freq="monthly",
        lag_days=30,
        check_every_days=30,
        groups=["ep", "exploracao"],
    ),
    "fase-de-desenvolvimento-e-producao": DatasetSchedule(
        dataset_id="fase-de-desenvolvimento-e-producao",
        freq="monthly",
        lag_days=30,
        check_every_days=30,
        groups=["ep", "producao"],
    ),
    "previsao-de-atividades-e-investimentos-exploratorios": DatasetSchedule(
        dataset_id="previsao-de-atividades-e-investimentos-exploratorios",
        freq="annual",
        lag_days=30,
        check_every_days=90,
        groups=["ep", "exploracao", "investimentos"],
    ),
    "blocos-com-fase-exploratoria-encerrada": DatasetSchedule(
        dataset_id="blocos-com-fase-exploratoria-encerrada",
        freq="monthly",
        lag_days=30,
        check_every_days=60,
        groups=["ep", "exploracao"],
    ),
    "relacao-de-concessionarios": DatasetSchedule(
        dataset_id="relacao-de-concessionarios",
        freq="monthly",
        lag_days=30,
        check_every_days=30,
        groups=["ep", "contratos"],
    ),
    "rodadas-de-licitacoes-de-petroleo-e-gas-natural": DatasetSchedule(
        dataset_id="rodadas-de-licitacoes-de-petroleo-e-gas-natural",
        freq="static",
        lag_days=0,
        check_every_days=180,
        groups=["ep", "licitacoes"],
        notes="Atualizado apenas quando há nova rodada de licitações.",
    ),
    "aditamento-de-conteudo-local": DatasetSchedule(
        dataset_id="aditamento-de-conteudo-local",
        freq="static",
        lag_days=0,
        check_every_days=365,
        groups=["ep", "conteudo_local"],
        notes="Dataset estático — prazo do aditamento encerrado em ago/2018.",
    ),
    "fiscalizacao-de-conteudo-local": DatasetSchedule(
        dataset_id="fiscalizacao-de-conteudo-local",
        freq="annual",
        lag_days=180,
        check_every_days=180,
        groups=["ep", "conteudo_local", "fiscalizacao"],
        notes="Última atualização de dados: dez/2022.",
    ),
    "participacoes-governamentais": DatasetSchedule(
        dataset_id="participacoes-governamentais",
        freq="monthly",
        lag_days=45,
        check_every_days=30,
        groups=["fiscal", "royalties"],
    ),
    "incidentes-de-seguranca-operacional-em-e-p": DatasetSchedule(
        dataset_id="incidentes-de-seguranca-operacional-em-e-p",
        freq="continuous",
        lag_days=0,
        check_every_days=7,
        groups=["seguranca", "ep"],
        notes="Publicação imediata a partir de nov/2025. 5 arquivos CSV relacionais.",
    ),

    # ── Grupo 4: Gás Natural ────────────────────────────────────────────────
    "autorizacoes-de-gas-natural": DatasetSchedule(
        dataset_id="autorizacoes-de-gas-natural",
        freq="monthly",
        lag_days=30,
        check_every_days=30,
        groups=["gas", "autorizacoes"],
    ),

    # ── Grupo 5: Dados Técnicos ─────────────────────────────────────────────
    "acervo-de-dados-tecnicos-bdep": DatasetSchedule(
        dataset_id="acervo-de-dados-tecnicos-bdep",
        freq="annual",
        lag_days=90,
        check_every_days=90,
        groups=["tecnico", "ep"],
        notes="Dados de poços disponíveis via sistema CDP. Confidencialidade de 2-10 anos.",
    ),
    "dados-georreferenciados-das-bacias-sedimentares-brasileiras": DatasetSchedule(
        dataset_id="dados-georreferenciados-das-bacias-sedimentares-brasileiras",
        freq="monthly",
        lag_days=30,
        check_every_days=60,
        groups=["geo", "tecnico"],
        notes="Shapefiles. Requer geopandas para leitura.",
    ),
    "amostras-de-rochas-e-fluidos": DatasetSchedule(
        dataset_id="amostras-de-rochas-e-fluidos",
        freq="annual",
        lag_days=90,
        check_every_days=90,
        groups=["tecnico"],
    ),
    "aquisicao-processamento-e-estudo-de-dados": DatasetSchedule(
        dataset_id="aquisicao-processamento-e-estudo-de-dados",
        freq="monthly",
        lag_days=30,
        check_every_days=30,
        groups=["tecnico", "ep"],
    ),
    "resultado-de-poco": DatasetSchedule(
        dataset_id="resultado-de-poco",
        freq="monthly",
        lag_days=30,
        check_every_days=30,
        groups=["tecnico", "ep"],
        notes="Acesso via sistema CDP.",
    ),

    # ── Grupo 6: Pesquisa, Desenvolvimento e Administração ─────────────────
    "pesquisa-desenvolvimento-e-inovacao": DatasetSchedule(
        dataset_id="pesquisa-desenvolvimento-e-inovacao",
        freq="monthly",
        lag_days=30,
        check_every_days=30,
        groups=["pdi"],
    ),
    "prestadores-de-servicos-de-apoio-administrativo": DatasetSchedule(
        dataset_id="prestadores-de-servicos-de-apoio-administrativo",
        freq="monthly",
        lag_days=30,
        check_every_days=60,
        groups=["administracao"],
    ),
    "anuario-estatistico-brasileiro-do-petroleo-gas-natural-e-biocombustiveis": DatasetSchedule(
        dataset_id="anuario-estatistico-brasileiro-do-petroleo-gas-natural-e-biocombustiveis",
        freq="annual",
        lag_days=180,
        check_every_days=180,
        groups=["estatistica"],
        notes="Publicação anual; cobre janela móvel de 10 anos.",
    ),
}


def get_schedule(dataset_id: str) -> DatasetSchedule | None:
    return SCHEDULES.get(dataset_id)


def datasets_by_group(group: str) -> list[DatasetSchedule]:
    return [s for s in SCHEDULES.values() if group in s.groups]


def datasets_by_freq(freq: str) -> list[DatasetSchedule]:
    return [s for s in SCHEDULES.values() if s.freq == freq]


ALL_DATASET_IDS: list[str] = list(SCHEDULES.keys())
