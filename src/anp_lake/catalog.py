"""Catálogo de séries temporais do Data Lake ANP — descoberta para agentes.

Este módulo expõe um **registro machine-readable** das séries temporais
disponíveis no data lake. Um agente consumidor lê o catálogo uma única vez
(`catalog_dict()`) e descobre, sem precisar carregar DataFrames nem inspecionar
docstrings, quais séries existem, em que reader/método vivem, qual a coluna de
data, qual a coluna de valor, a unidade e a semântica de agregação.

O catálogo é o insumo do motor de análise (`anp_lake.analysis.build_panel`):
cada chave do registro pode ser passada diretamente para montar um painel
alinhado pronto para correlação e ML.

Exemplos
--------
>>> from anp_lake import catalog
>>> catalog.list_series()[:3]
['precos.gasolina_c', 'precos.diesel_s10', 'precos.etanol']
>>> d = catalog.get_descriptor("producao.petroleo")
>>> d.reader, d.method, d.value_col, d.agg
('producao', 'nacional', 'volume', 'sum')
>>> import json
>>> json.dumps(catalog.catalog_dict())[:60]
'[{"key": "precos.gasolina_c", "label": "preco_gasolina_c", ...'
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


@dataclass(frozen=True)
class SeriesDescriptor:
    """Descreve uma série temporal acessível por um reader do data lake.

    Atributos
    ---------
    key:
        Identificador estável da série, ex.: ``"precos.gasolina_c"``.
    label:
        Nome da coluna no painel montado, ex.: ``"preco_gasolina_c"``.
    reader:
        Nome do atributo reader no ``ANPDataLake``, ex.: ``"precos"``.
    method:
        Método do reader que devolve a série, ex.: ``"serie_temporal"``.
    default_kwargs:
        Argumentos fixos para a chamada, ex.: ``{"produto": "GASOLINA C"}``.
    date_col:
        Coluna de data devolvida: ``"periodo"`` (já é ``pd.Period`` agregado)
        ou ``"data"`` (datetime em granularidade de linha).
    value_col:
        Coluna numérica de valor da série.
    freq:
        Cadência nativa (informativa): ``"W"`` semanal, ``"ME"`` mensal etc.
    unit:
        Unidade do valor, ex.: ``"R$/L"``, ``"m3"``, ``"%"``, ``"R$"``.
    needs_aggregation:
        ``True`` se ``date_col == "data"`` (linhas precisam ser colapsadas por
        período). ``False`` se a série já vem agregada por ``periodo``.
    agg:
        Como colapsar/reamostrar para um valor por período. ``"sum"`` para
        fluxos/valores (volume, R$); ``"mean"`` para grandezas intensivas
        (preço, taxa %). **Campo de maior risco de correção** — definido aqui,
        nunca inferido.
    description:
        Descrição de uma linha, legível por agente.
    """

    key: str
    label: str
    reader: str
    method: str
    date_col: Literal["periodo", "data"]
    value_col: str
    freq: str
    unit: str
    needs_aggregation: bool
    agg: Literal["sum", "mean"]
    description: str
    default_kwargs: dict = field(default_factory=dict)


# ── Registro de séries ──────────────────────────────────────────────────────
# Adicionar uma série = acrescentar uma entrada. Mantido data-driven de
# propósito. Apenas séries cuja semântica sum/mean é inequívoca entram aqui;
# séries de estoque ambíguas (ex.: capacidade de tancagem) podem ser montadas
# via spec explícito em build_panel.

_REGISTRY: list[SeriesDescriptor] = [
    # ── Preços de combustíveis (DS01) — grandezas intensivas → mean ──────────
    SeriesDescriptor(
        key="precos.gasolina_c", label="preco_gasolina_c",
        reader="precos", method="serie_temporal",
        default_kwargs={"produto": "GASOLINA C"},
        date_col="periodo", value_col="preco_medio",
        freq="ME", unit="R$/L", needs_aggregation=False, agg="mean",
        description="Preço médio nacional de venda da gasolina C (DS01)."),
    SeriesDescriptor(
        key="precos.diesel_s10", label="preco_diesel_s10",
        reader="precos", method="serie_temporal",
        default_kwargs={"produto": "ÓLEO DIESEL S10"},
        date_col="periodo", value_col="preco_medio",
        freq="ME", unit="R$/L", needs_aggregation=False, agg="mean",
        description="Preço médio nacional de venda do óleo diesel S10 (DS01)."),
    SeriesDescriptor(
        key="precos.etanol", label="preco_etanol",
        reader="precos", method="serie_temporal",
        default_kwargs={"produto": "ETANOL HIDRATADO"},
        date_col="periodo", value_col="preco_medio",
        freq="ME", unit="R$/L", needs_aggregation=False, agg="mean",
        description="Preço médio nacional de venda do etanol hidratado (DS01)."),
    SeriesDescriptor(
        key="precos.glp", label="preco_glp",
        reader="precos", method="serie_temporal",
        default_kwargs={"produto": "GLP"},
        date_col="periodo", value_col="preco_medio",
        freq="ME", unit="R$/kg", needs_aggregation=False, agg="mean",
        description="Preço médio nacional de venda do GLP (DS01)."),

    # ── Produção de petróleo e gás (DS13) — fluxos → sum ─────────────────────
    SeriesDescriptor(
        key="producao.petroleo", label="producao_petroleo",
        reader="producao", method="nacional",
        default_kwargs={"produto": "petroleo"},
        date_col="periodo", value_col="volume",
        freq="ME", unit="m3", needs_aggregation=False, agg="sum",
        description="Produção nacional de petróleo (DS13)."),
    SeriesDescriptor(
        key="producao.gas_natural", label="producao_gas_natural",
        reader="producao", method="nacional",
        default_kwargs={"produto": "gas_natural"},
        date_col="periodo", value_col="volume",
        freq="ME", unit="1000 m3", needs_aggregation=False, agg="sum",
        description="Produção nacional de gás natural (DS13)."),

    # ── Vendas de derivados (DS17) — fluxos row-level → sum ───────────────────
    SeriesDescriptor(
        key="vendas.diesel", label="vendas_diesel",
        reader="vendas", method="get",
        default_kwargs={"produto": "ÓLEO DIESEL"},
        date_col="data", value_col="vendas_m3",
        freq="M", unit="m3", needs_aggregation=True, agg="sum",
        description="Vendas internas de óleo diesel, somadas por mês (DS17)."),
    SeriesDescriptor(
        key="vendas.gasolina_c", label="vendas_gasolina_c",
        reader="vendas", method="get",
        default_kwargs={"produto": "GASOLINA C"},
        date_col="data", value_col="vendas_m3",
        freq="M", unit="m3", needs_aggregation=True, agg="sum",
        description="Vendas internas de gasolina C, somadas por mês (DS17)."),
    SeriesDescriptor(
        key="vendas.etanol", label="vendas_etanol",
        reader="vendas", method="get",
        default_kwargs={"produto": "ETANOL HIDRATADO"},
        date_col="data", value_col="vendas_m3",
        freq="M", unit="m3", needs_aggregation=True, agg="sum",
        description="Vendas internas de etanol hidratado, somadas por mês (DS17)."),

    # ── Biocombustíveis (DS16) — fluxos → sum ─────────────────────────────────
    SeriesDescriptor(
        key="biocombustiveis.biodiesel", label="producao_biodiesel",
        reader="biocombustiveis", method="serie_nacional",
        default_kwargs={"produto": "BIODIESEL"},
        date_col="periodo", value_col="volume_m3",
        freq="ME", unit="m3", needs_aggregation=False, agg="sum",
        description="Produção nacional de biodiesel (DS16)."),
    SeriesDescriptor(
        key="biocombustiveis.etanol_hidratado", label="producao_etanol_hidratado",
        reader="biocombustiveis", method="serie_nacional",
        default_kwargs={"produto": "ETANOL HIDRATADO"},
        date_col="periodo", value_col="volume_m3",
        freq="ME", unit="m3", needs_aggregation=False, agg="sum",
        description="Produção nacional de etanol hidratado (DS16)."),

    # ── Royalties (DS32) — valor row-level → sum ──────────────────────────────
    SeriesDescriptor(
        key="participacoes.royalties", label="royalties_rs",
        reader="participacoes", method="royalties",
        default_kwargs={},
        date_col="data", value_col="valor_rs",
        freq="M", unit="R$", needs_aggregation=True, agg="sum",
        description="Royalties totais arrecadados, somados por mês (DS32)."),

    # ── Processamento/refino (DS15) — fluxo → sum ─────────────────────────────
    SeriesDescriptor(
        key="processamento.derivados", label="producao_derivados",
        reader="processamento", method="nacional",
        default_kwargs={"fonte": "derivados_refinaria"},
        date_col="periodo", value_col="volume_m3",
        freq="ME", unit="m3", needs_aggregation=False, agg="sum",
        description="Produção total de derivados em refinarias (DS15)."),

    # ── Comércio exterior (DS21) — fluxos → sum ───────────────────────────────
    SeriesDescriptor(
        key="comex.balanca_petroleo", label="balanca_petroleo",
        reader="comercio_exterior", method="balanca_comercial",
        default_kwargs={"produto": "petroleo"},
        date_col="periodo", value_col="saldo",
        freq="YE", unit="m3", needs_aggregation=False, agg="sum",
        description="Saldo comercial (exportações − importações) de petróleo (DS21)."),
    SeriesDescriptor(
        key="comex.import_petroleo", label="import_petroleo",
        reader="comercio_exterior", method="serie_temporal",
        default_kwargs={"produto": "petroleo", "tipo": "importacoes"},
        date_col="periodo", value_col="volume",
        freq="YE", unit="m3", needs_aggregation=False, agg="sum",
        description="Volume de importação de petróleo (DS21)."),

    # ── Gás natural (DS20) — fluxo row-level → sum ────────────────────────────
    SeriesDescriptor(
        key="gas.movimentacao", label="mov_gas_gasodutos",
        reader="gas", method="movimentacao",
        default_kwargs={},
        date_col="data", value_col="volume_m3",
        freq="M", unit="m3", needs_aggregation=True, agg="sum",
        description="Volume de gás natural movimentado em gasodutos (DS20)."),

    # ── Logística (DS18) — fluxo row-level → sum ──────────────────────────────
    SeriesDescriptor(
        key="logistica.mov_derivados", label="mov_derivados",
        reader="logistica", method="movimentacao",
        default_kwargs={},
        date_col="data", value_col="volume_m3",
        freq="M", unit="m3", needs_aggregation=True, agg="sum",
        description="Movimentação de derivados por duto/modal (DS18)."),

    # ── Qualidade PMQC (DS09) — taxa intensiva → mean ─────────────────────────
    SeriesDescriptor(
        key="pmqc.conformidade_gasolina", label="conformidade_gasolina",
        reader="pmqc", method="evolucao_conformidade",
        default_kwargs={"produto": "GASOLINA C"},
        date_col="periodo", value_col="taxa_conformidade_pct",
        freq="ME", unit="%", needs_aggregation=False, agg="mean",
        description="Taxa de conformidade da gasolina C em postos (DS09)."),
]

_BY_KEY: dict[str, SeriesDescriptor] = {d.key: d for d in _REGISTRY}


# ── API pública ───────────────────────────────────────────────────────────────

def list_series() -> list[str]:
    """Retorna todas as chaves de série disponíveis no catálogo."""
    return [d.key for d in _REGISTRY]


def get_descriptor(key: str) -> SeriesDescriptor:
    """Retorna o descritor de uma série pela chave.

    Raises
    ------
    KeyError
        Se a chave não existir — a mensagem lista as chaves válidas.
    """
    try:
        return _BY_KEY[key]
    except KeyError:
        raise KeyError(
            f"Série '{key}' não encontrada no catálogo. "
            f"Chaves válidas: {list_series()}"
        ) from None


def catalog_dict() -> list[dict]:
    """Retorna o catálogo como lista de dicts JSON-able (leitura única do agente).

    Cada item traz os campos que o agente precisa para escolher e montar séries
    sem inspecionar DataFrames: key, label, reader, method, unit, freq,
    needs_aggregation, agg e description.
    """
    return [
        {
            "key": d.key,
            "label": d.label,
            "reader": d.reader,
            "method": d.method,
            "value_col": d.value_col,
            "unit": d.unit,
            "freq": d.freq,
            "needs_aggregation": d.needs_aggregation,
            "agg": d.agg,
            "description": d.description,
        }
        for d in _REGISTRY
    ]
