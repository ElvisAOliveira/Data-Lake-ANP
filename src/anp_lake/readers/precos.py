"""Leitor para DS01 — Série Histórica de Preços de Combustíveis e GLP.

Cobre preços semanais de postos revendedores em todo o Brasil (2004–atual).

Exemplos
--------
>>> lake = ANPDataLake()
>>> df = lake.precos.get(produto="GASOLINA C", uf="SP", start="2023-01-01")
>>> media = lake.precos.media_por_estado("GASOLINA C", start="2024-01-01")
>>> serie = lake.precos.serie_temporal("ÓLEO DIESEL S10", uf="RJ")
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import pandas as pd

from .base import BaseReader
from ..schemas import PRECOS_DTYPES, PRECOS_RENAME, apply_schema
from ..utils.io import read_anp_csv, read_anp_zip, read_anp_xlsx, collect_files


class PrecosReader(BaseReader):
    """Leitor da Série Histórica de Preços de Combustíveis e GLP (DS01).

    Os arquivos ANP são CSVs semestrais e mensais com preços coletados
    semanalmente em postos revendedores de todo o Brasil.
    """

    _subdir = "01_precos_abastecimento/01_serie_historica_precos_combustiveis"

    # ── API pública ────────────────────────────────────────────────────────

    def get(
        self,
        produto: str | list[str] | None = None,
        uf: str | list[str] | None = None,
        regiao: str | list[str] | None = None,
        bandeira: str | list[str] | None = None,
        start: str | None = None,
        end: str | None = None,
        municipio: str | list[str] | None = None,
    ) -> pd.DataFrame:
        """Retorna preços filtrados pelos critérios fornecidos.

        Parameters
        ----------
        produto:
            Ex: ``"GASOLINA C"``, ``"ÓLEO DIESEL S10"``, ``"GLP"``, ``"GNV"``
        uf:
            Sigla(s) de estado. Ex: ``"SP"`` ou ``["SP", "RJ", "MG"]``
        regiao:
            Nome da região. Ex: ``"Sudeste"``, ``"Nordeste"``
        bandeira:
            Bandeira do posto. Ex: ``"PETROBRAS"``, ``"SHELL"``, ``"BRANCA"``
        start:
            Data de início (inclusive). Ex: ``"2023-01-01"`` ou ``"2023-01"``
        end:
            Data de fim (inclusive). Ex: ``"2024-12-31"``
        municipio:
            Município(s). Ex: ``"São Paulo"``

        Returns
        -------
        pd.DataFrame
            Colunas: regiao, uf, municipio, revenda, cnpj_revenda, bandeira,
            produto, unidade, preco_venda, preco_compra, data_coleta, margem_bruta
        """
        self._require_data()
        files = self.list_files(extensions=(".csv", ".zip", ".xlsx"))
        frames = self._load_files(files, start=start, end=end)
        df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()

        if df.empty:
            return df

        df = self._filter_str_col(df, "produto", produto)
        df = self._filter_str_col(df, "uf", uf)
        df = self._filter_str_col(df, "regiao", regiao)
        df = self._filter_str_col(df, "bandeira", bandeira)
        df = self._filter_str_col(df, "municipio", municipio)
        df = self._filter_periodo(df, "data_coleta", start, end)

        if "preco_venda" in df.columns and "preco_compra" in df.columns:
            df["margem_bruta"] = df["preco_venda"] - df["preco_compra"]

        return df.reset_index(drop=True)

    def media_por_estado(
        self,
        produto: str,
        start: str | None = None,
        end: str | None = None,
        tipo: Literal["venda", "compra"] = "venda",
    ) -> pd.DataFrame:
        """Preço médio de venda (ou compra) por estado para o produto dado.

        Returns
        -------
        pd.DataFrame
            Colunas: uf, preco_medio, preco_min, preco_max, n_postos
            Ordenado por preco_medio crescente.
        """
        col = "preco_venda" if tipo == "venda" else "preco_compra"
        df = self.get(produto=produto, start=start, end=end)
        if df.empty or col not in df.columns:
            return pd.DataFrame()

        return (
            df.groupby("uf", observed=True)[col]
            .agg(
                preco_medio="mean",
                preco_min="min",
                preco_max="max",
                n_observacoes="count",
            )
            .round(4)
            .reset_index()
            .sort_values("preco_medio")
        )

    def serie_temporal(
        self,
        produto: str,
        uf: str | list[str] | None = None,
        freq: Literal["W", "ME", "QE", "YE"] = "ME",
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Série temporal de preço médio de venda por período.

        Parameters
        ----------
        produto:
            Produto a analisar.
        uf:
            Filtro por UF(s). Se None, agrega nacional.
        freq:
            Frequência de agregação: ``"W"`` semanal, ``"ME"`` mensal,
            ``"QE"`` trimestral, ``"YE"`` anual.

        Returns
        -------
        pd.DataFrame
            Colunas: periodo, preco_medio, preco_min, preco_max
        """
        df = self.get(produto=produto, uf=uf, start=start, end=end)
        if df.empty or "data_coleta" not in df.columns:
            return pd.DataFrame()

        df["periodo"] = df["data_coleta"].dt.to_period(freq)
        return (
            df.groupby("periodo")["preco_venda"]
            .agg(preco_medio="mean", preco_min="min", preco_max="max")
            .round(4)
            .reset_index()
        )

    def spread_por_produto(
        self,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Amplitude de preço (max - min) por produto e UF no período."""
        df = self.get(start=start, end=end)
        if df.empty:
            return pd.DataFrame()

        return (
            df.groupby(["produto", "uf"], observed=True)["preco_venda"]
            .agg(preco_min="min", preco_max="max")
            .assign(spread=lambda x: x["preco_max"] - x["preco_min"])
            .round(4)
            .reset_index()
            .sort_values(["produto", "spread"], ascending=[True, False])
        )

    def ranking_bandeiras(
        self,
        produto: str,
        uf: str | None = None,
        start: str | None = None,
        end: str | None = None,
        top_n: int = 10,
    ) -> pd.DataFrame:
        """Ranking de bandeiras por preço médio de venda."""
        df = self.get(produto=produto, uf=uf, start=start, end=end)
        if df.empty or "bandeira" not in df.columns:
            return pd.DataFrame()

        return (
            df.groupby("bandeira", observed=True)["preco_venda"]
            .agg(preco_medio="mean", n_postos="count")
            .round(4)
            .reset_index()
            .sort_values("preco_medio")
            .head(top_n)
        )

    @property
    def produtos_disponiveis(self) -> list[str]:
        """Lista de produtos disponíveis nos arquivos carregados."""
        df = self.get()
        if df.empty or "produto" not in df.columns:
            return []
        return sorted(df["produto"].dropna().unique().tolist())

    # ── Internos ───────────────────────────────────────────────────────────

    def _load_files(
        self,
        files: list[Path],
        start: str | None,
        end: str | None,
    ) -> list[pd.DataFrame]:
        frames = []
        start_ts = pd.Timestamp(start) if start else None
        end_ts = pd.Timestamp(end) if end else None

        for path in files:
            try:
                sfx = path.suffix.lower()
                if sfx == ".zip":
                    df = read_anp_zip(path)
                elif sfx in (".xlsx", ".xls"):
                    df = read_anp_xlsx(path)
                else:
                    df = read_anp_csv(path)
                df = self._clean(df)

                # filtro rápido por ano/mês antes de adicionar ao batch
                if "data_coleta" in df.columns:
                    if start_ts and df["data_coleta"].max() < start_ts:
                        continue
                    if end_ts and df["data_coleta"].min() > end_ts:
                        continue

                frames.append(df)
            except Exception as exc:
                import warnings
                warnings.warn(f"Não foi possível ler {path.name}: {exc}")

        return frames

    def _clean(self, df: pd.DataFrame) -> pd.DataFrame:
        df = apply_schema(df, PRECOS_DTYPES, PRECOS_RENAME)

        if "data_coleta" in df.columns:
            df["data_coleta"] = pd.to_datetime(
                df["data_coleta"], format="%d/%m/%Y", errors="coerce"
            )

        # padroniza produto para uppercase
        for col in ("produto", "uf", "regiao", "bandeira"):
            if col in df.columns:
                df[col] = df[col].str.strip().str.upper().astype("category")

        return df
