"""
anp_lake — SDK Python para o Data Lake ANP
==========================================

Acesso simplificado a 42 datasets abertos da Agência Nacional do Petróleo,
Gás Natural e Biocombustíveis (ANP), publicados no portal dados.gov.br.

Uso rápido
----------
    from anp_lake import ANPDataLake

    lake = ANPDataLake()

    # preços semanais de combustíveis
    df = lake.precos.get(produto="GASOLINA C", uf="SP", start="2023-01")

    # produção nacional de petróleo (série mensal)
    df = lake.producao.nacional(produto="petroleo")

    # vendas de derivados por estado
    df = lake.vendas.get(produto="ÓLEO DIESEL", start="2020-01")

    # produção de biodiesel por região
    df = lake.biocombustiveis.serie_nacional(produto="BIODIESEL")

    # royalties por campo produtor
    df = lake.participacoes.ranking_campos(top_n=20, ano=2023)

    # baixar dataset diretamente
    lake.download("producao-de-petroleo-e-gas-natural-por-estado-e-localizacao")
"""

from .client import ANPDataLake

# Alias de conveniência — ambos os nomes são suportados
Lake = ANPDataLake

from . import metrics
from . import analysis
from . import catalog
from .readers import (
    BiocombustiveisReader,
    EPReader,
    ParticipacoesReader,
    PMQCReader,
    PrecosReader,
    ProducaoReader,
    VendasReader,
)
from .readers.processamento import ProcessamentoReader
from .readers.comercio_exterior import ComercioExteriorReader
from .updates import UpdateManager, UpdateReport, UpdateResult

__version__ = "0.1.0"
__author__ = "Data Lake ANP"

__all__ = [
    "ANPDataLake",
    "Lake",
    "PrecosReader",
    "ProducaoReader",
    "VendasReader",
    "BiocombustiveisReader",
    "ParticipacoesReader",
    "EPReader",
    "PMQCReader",
    "ProcessamentoReader",
    "ComercioExteriorReader",
    "UpdateManager",
    "UpdateReport",
    "UpdateResult",
    "metrics",
    "analysis",
    "catalog",
]
