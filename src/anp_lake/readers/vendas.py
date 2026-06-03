"""Leitor para DS17 — Vendas de Derivados de Petróleo e Biocombustíveis.

Série de 79 anos (1947–atual), cobrindo volumes de venda de todos os
principais derivados por UF e município.

Exemplos
--------
>>> lake = ANPDataLake()
>>> df = lake.vendas.get(produto="GASOLINA C", uf="SP", start="2015-01")
>>> share = lake.vendas.market_share(start="2023-01", end="2023-12")
>>> sazon = lake.vendas.sazonalidade("ÓLEO DIESEL")
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import pandas as pd

from .base import BaseReader
from ..utils.io import read_anp_csv


_FILE_MAP = {
    "nacional":      "vendas-derivados-etanol.csv",
    "segmento":      "vendas-por-segmento.csv",
    "glp_vasilhame": "vendas-glp-por-vasilhame.csv",
    "diesel_tipo":   "vendas-diesel-por-tipo.csv",
    "biodiesel":     "vendas-biodiesel.csv",
    "municipio":     "vendas-por-municipio.csv",
    "historico":     "vendas-historico-por-estado-1947-1989.csv",
}


class VendasReader(BaseReader):
    """Leitor de vendas de derivados de petróleo e biocombustíveis (DS17)."""

    _subdir = "02_producao_logistica/17_vendas_derivados_biocombustiveis"

    def get(
        self,
        produto: str | list[str] | None = None,
        uf: str | list[str] | None = None,
        regiao: str | list[str] | None = None,
        start: str | None = None,
        end: str | None = None,
        fonte: Literal["nacional", "segmento", "diesel_tipo", "municipio", "historico"] = "nacional",
    ) -> pd.DataFrame:
        """Retorna dados de vendas filtrados.

        Parameters
        ----------
        produto:
            Produto ANP. Ex: ``"GASOLINA C"``, ``"ÓLEO DIESEL"``,
            ``"ETANOL HIDRATADO"``, ``"GLP"``.
        uf:
            Sigla(s) de UF. Ex: ``"SP"`` ou ``["SP", "MG"]``.
        regiao:
            Grande região. Ex: ``"Sudeste"``.
        start / end:
            Intervalo mensal. Ex: ``"2020-01"`` a ``"2024-12"``.
        fonte:
            Arquivo-fonte a usar (default: ``"nacional"`` — vendas totais).

        Returns
        -------
        pd.DataFrame
            Colunas: ano, mes, data, regiao, uf, produto, vendas_m3
        """
        self._require_data()
        filename = _FILE_MAP.get(fonte, _FILE_MAP["nacional"])
        path = self._dataset_dir / filename
        if not path.exists():
            raise FileNotFoundError(f"Arquivo não encontrado: {path}")

        df = read_anp_csv(path)
        df = self._clean(df)

        df = self._filter_str_col(df, "produto", produto)
        df = self._filter_str_col(df, "uf", uf)
        df = self._filter_str_col(df, "regiao", regiao)

        if start and "data" in df.columns:
            df = df[df["data"] >= pd.Timestamp(start)]
        if end and "data" in df.columns:
            df = df[df["data"] <= pd.Timestamp(end)]

        return df.reset_index(drop=True)

    def market_share(
        self,
        start: str | None = None,
        end: str | None = None,
        uf: str | None = None,
    ) -> pd.DataFrame:
        """Participação percentual de cada produto nas vendas totais.

        Returns
        -------
        pd.DataFrame
            Colunas: produto, volume_total_m3, share_pct
        """
        df = self.get(start=start, end=end, uf=uf)
        if df.empty or "vendas_m3" not in df.columns:
            return pd.DataFrame()

        total = df["vendas_m3"].sum()
        return (
            df.groupby("produto", observed=True)["vendas_m3"]
            .sum()
            .reset_index()
            .rename(columns={"vendas_m3": "volume_total_m3"})
            .assign(share_pct=lambda x: (x["volume_total_m3"] / total * 100).round(2))
            .sort_values("volume_total_m3", ascending=False)
        )

    def sazonalidade(
        self,
        produto: str,
        uf: str | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Índice sazonal mensal: vendas médias por mês / média geral.

        Um índice > 1 indica mês acima da média anual.

        Returns
        -------
        pd.DataFrame
            Colunas: mes, media_mensal, indice_sazonal
        """
        df = self.get(produto=produto, uf=uf, start=start, end=end)
        if df.empty or "vendas_m3" not in df.columns:
            return pd.DataFrame()

        media_mensal = df.groupby("mes", observed=False)["vendas_m3"].mean()
        media_geral = media_mensal.mean()
        return (
            media_mensal
            .reset_index()
            .rename(columns={"vendas_m3": "media_mensal"})
            .assign(indice_sazonal=lambda x: (x["media_mensal"] / media_geral).round(4))
        )

    def crescimento_anual(
        self,
        produto: str,
        uf: str | None = None,
    ) -> pd.DataFrame:
        """Taxa de crescimento anual (%) das vendas do produto.

        Returns
        -------
        pd.DataFrame
            Colunas: ano, volume_m3, crescimento_pct
        """
        df = self.get(produto=produto, uf=uf)
        if df.empty:
            return pd.DataFrame()

        anual = (
            df.groupby("ano", observed=False)["vendas_m3"]
            .sum()
            .reset_index()
            .rename(columns={"vendas_m3": "volume_m3"})
        )
        anual["crescimento_pct"] = anual["volume_m3"].pct_change() * 100
        return anual.round(2)

    def por_municipio(
        self,
        produto: str | list[str] | None = None,
        uf: str | None = None,
        ano: int | None = None,
    ) -> pd.DataFrame:
        """Vendas anuais por município (requer arquivo vendas-por-municipio.csv)."""
        df = self.get(produto=produto, uf=uf, fonte="municipio")
        if ano and "ano" in df.columns:
            df = df[df["ano"] == ano]
        return df

    # ── Internos ───────────────────────────────────────────────────────────

    def _clean(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Ano": "ano", "Mês": "mes",
            "Grande Região": "regiao",
            "Estado": "uf",
            "Produto": "produto",
            "Vendas (m³)": "vendas_m3",
            "Municípios": "municipio",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})

        for col in ("ano", "mes"):
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int32")

        if "ano" in df.columns and "mes" in df.columns:
            df["data"] = pd.to_datetime(
                df["ano"].astype(str) + "-" + df["mes"].astype(str).str.zfill(2),
                format="%Y-%m", errors="coerce",
            )

        if "vendas_m3" in df.columns:
            df["vendas_m3"] = pd.to_numeric(df["vendas_m3"], errors="coerce")

        for col in ("produto", "uf", "regiao"):
            if col in df.columns:
                df[col] = df[col].str.strip().str.upper().astype("category")

        return df
