"""Leitor para DS09 — PMQC (Programa de Monitoramento da Qualidade dos Combustíveis).

Resultados mensais de conformidade de gasolina, etanol e diesel em postos
varejistas de todo o Brasil (2016–atual).

Exemplos
--------
>>> lake = ANPDataLake()
>>> df = lake.pmqc.get(produto="GASOLINA C", uf="SP")
>>> df = lake.pmqc.taxa_conformidade_por_estado(produto="ÓLEO DIESEL S10")
>>> df = lake.pmqc.evolucao_conformidade("GASOLINA C")
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import pandas as pd

from .base import BaseReader
from ..utils.io import read_anp_csv


class PMQCReader(BaseReader):
    """Leitor do Programa de Monitoramento da Qualidade dos Combustíveis (DS09)."""

    _subdir = "01_precos_abastecimento/09_pmqc_qualidade_combustiveis"

    def get(
        self,
        produto: str | list[str] | None = None,
        uf: str | list[str] | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Resultados de conformidade do PMQC com filtros.

        Parameters
        ----------
        produto:
            Ex: ``"GASOLINA C"``, ``"ETANOL HIDRATADO"``,
            ``"ÓLEO DIESEL S10"``, ``"ÓLEO DIESEL S500"``.
        uf:
            Sigla(s) de estado.
        start / end:
            Intervalo mensal. Ex: ``"2022-01"`` a ``"2024-12"``.

        Returns
        -------
        pd.DataFrame
            Colunas: ano, mes, data, uf, municipio, produto, cnpj_posto,
            bandeira, resultado (CONFORME/NÃO CONFORME)
        """
        self._require_data()
        files = self.list_files(extensions=(".csv",))
        if not files:
            raise FileNotFoundError("Nenhum arquivo PMQC encontrado.")

        frames = []
        for path in files:
            try:
                df = read_anp_csv(path)
                df = self._clean(df)
                if produto:
                    df = self._filter_str_col(df, "produto", produto)
                if uf:
                    df = self._filter_str_col(df, "uf", uf)
                if start and "data" in df.columns:
                    if df["data"].max() < pd.Timestamp(start):
                        continue
                if end and "data" in df.columns:
                    if df["data"].min() > pd.Timestamp(end):
                        continue
                frames.append(df)
            except Exception as exc:
                import warnings
                warnings.warn(f"Erro ao ler {path.name}: {exc}")

        if not frames:
            return pd.DataFrame()

        df = pd.concat(frames, ignore_index=True)
        if start and "data" in df.columns:
            df = df[df["data"] >= pd.Timestamp(start)]
        if end and "data" in df.columns:
            df = df[df["data"] <= pd.Timestamp(end)]
        return df.reset_index(drop=True)

    def taxa_conformidade_por_estado(
        self,
        produto: str | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Taxa de conformidade (%) por estado e produto.

        Returns
        -------
        pd.DataFrame
            Colunas: uf, produto, n_amostras, n_conformes, taxa_conformidade_pct
        """
        df = self.get(produto=produto, start=start, end=end)
        if df.empty or "resultado" not in df.columns:
            return pd.DataFrame()

        df["conforme"] = df["resultado"].str.upper().str.contains("CONFORME", na=False)
        grp = [c for c in ("uf", "produto") if c in df.columns]
        resultado = (
            df.groupby(grp, observed=True)
            .agg(n_amostras=("conforme", "count"), n_conformes=("conforme", "sum"))
            .reset_index()
        )
        resultado["taxa_conformidade_pct"] = (
            resultado["n_conformes"] / resultado["n_amostras"] * 100
        ).round(2)
        return resultado.sort_values("taxa_conformidade_pct", ascending=False)

    def evolucao_conformidade(
        self,
        produto: str,
        uf: str | None = None,
        freq: Literal["ME", "QE", "YE"] = "ME",
    ) -> pd.DataFrame:
        """Evolução temporal da taxa de conformidade para o produto/estado.

        Returns
        -------
        pd.DataFrame
            Colunas: periodo, n_amostras, n_conformes, taxa_conformidade_pct
        """
        df = self.get(produto=produto, uf=uf)
        if df.empty or "resultado" not in df.columns:
            return pd.DataFrame()

        df["conforme"] = df["resultado"].str.upper().str.contains("CONFORME", na=False)
        df["periodo"] = df["data"].dt.to_period(freq)
        return (
            df.groupby("periodo")
            .agg(n_amostras=("conforme", "count"), n_conformes=("conforme", "sum"))
            .assign(taxa_conformidade_pct=lambda x: (x["n_conformes"] / x["n_amostras"] * 100).round(2))
            .reset_index()
        )

    def ranking_bandeiras(
        self,
        produto: str,
        start: str | None = None,
        end: str | None = None,
        top_n: int = 15,
    ) -> pd.DataFrame:
        """Ranking de bandeiras por taxa de conformidade para o produto.

        Returns
        -------
        pd.DataFrame
            Colunas: bandeira, n_amostras, taxa_conformidade_pct
        """
        df = self.get(produto=produto, start=start, end=end)
        if df.empty or "bandeira" not in df.columns or "resultado" not in df.columns:
            return pd.DataFrame()

        df["conforme"] = df["resultado"].str.upper().str.contains("CONFORME", na=False)
        return (
            df.groupby("bandeira", observed=True)
            .agg(n_amostras=("conforme", "count"), n_conformes=("conforme", "sum"))
            .assign(taxa_conformidade_pct=lambda x: (x["n_conformes"] / x["n_amostras"] * 100).round(2))
            .reset_index()
            .sort_values("taxa_conformidade_pct", ascending=False)
            .head(top_n)
        )

    # ── Internos ───────────────────────────────────────────────────────────

    def _clean(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Ano": "ano", "Mês": "mes",
            "Estado": "uf", "Município": "municipio",
            "Municipio": "municipio",
            "Produto": "produto",
            "CNPJ": "cnpj_posto", "Bandeira": "bandeira",
            "Resultado": "resultado",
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

        for col in ("produto", "uf", "bandeira", "resultado"):
            if col in df.columns:
                df[col] = df[col].str.strip().str.upper().astype("category")

        return df
