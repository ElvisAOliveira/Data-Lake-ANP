"""Leitor para DS13/DS14 — Produção de Petróleo e Gás Natural.

DS13: produção por estado e localização (1997–atual).
DS14: produção por poço individual (2005–atual).

Exemplos
--------
>>> lake = ANPDataLake()
>>> df = lake.producao.por_estado(produto="petroleo", start="2010-01")
>>> df = lake.producao.presal_vs_total()
>>> df = lake.producao.por_poco(bacia="Santos", operador="PETROBRAS")
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import pandas as pd

from .base import BaseReader
from ..utils.io import read_anp_csv, read_anp_zip


_ESTADO_FILES = {
    "petroleo":        "producao-petroleo-m3.csv",
    "lgn":             "producao-lgn-m3.csv",
    "gas_natural":     "producao-gas-natural-1000m3.csv",
    "reinjecao_gas":   "reinjecao-gn-1000m3.csv",
    "queima_perda":    "queima-e-perda-gn-1000m3.csv",
    "consumo_proprio": "consumo-proprio-gn1000m3.csv",
    "gas_disponivel":  "gn-disponivel-1000m3.csv",
}

_ESTADO_UNITS = {
    "petroleo": "m³", "lgn": "m³",
    "gas_natural": "1.000 m³", "reinjecao_gas": "1.000 m³",
    "queima_perda": "1.000 m³", "consumo_proprio": "1.000 m³",
    "gas_disponivel": "1.000 m³",
}


class ProducaoReader(BaseReader):
    """Leitor de dados de produção de petróleo e gás natural (DS13/DS14)."""

    _subdir = "02_producao_logistica/13_producao_petroleo_gas_por_estado"

    # ── Por estado (DS13) ──────────────────────────────────────────────────

    def get(
        self,
        produto: Literal[
            "petroleo", "lgn", "gas_natural", "reinjecao_gas",
            "queima_perda", "consumo_proprio", "gas_disponivel"
        ] = "petroleo",
        uf: str | list[str] | None = None,
        localizacao: Literal["Terra", "Mar"] | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Produção mensal por estado para o produto selecionado.

        Parameters
        ----------
        produto:
            Um dos sete produtos disponíveis no DS13. Default: ``"petroleo"``.
        uf:
            Sigla(s) de estado. Ex: ``"RJ"`` ou ``["RJ", "SP", "AM"]``
        localizacao:
            Filtrar por ``"Terra"`` (onshore) ou ``"Mar"`` (offshore).
        start / end:
            Intervalo temporal, ex: ``"2010-01"`` a ``"2024-12"``.

        Returns
        -------
        pd.DataFrame
            Colunas: ano, mes, data, regiao, uf, localizacao, volume, unidade
        """
        self._require_data()
        filename = _ESTADO_FILES.get(produto)
        if not filename:
            raise ValueError(
                f"produto='{produto}' inválido. "
                f"Opções: {list(_ESTADO_FILES)}"
            )

        path = self._dataset_dir / filename
        if not path.exists():
            raise FileNotFoundError(
                f"Arquivo não encontrado: {path}\n"
                "Execute ANPDataLake.download() para baixar os dados."
            )

        df = read_anp_csv(path)
        df = self._clean_estado(df, produto)

        df = self._filter_str_col(df, "uf", uf)
        if localizacao and "localizacao" in df.columns:
            df = df[df["localizacao"].str.lower() == localizacao.lower()]
        if start:
            df = df[df["data"] >= pd.Timestamp(start)]
        if end:
            df = df[df["data"] <= pd.Timestamp(end)]

        return df.reset_index(drop=True)

    def por_estado(
        self,
        produto: str = "petroleo",
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Produção total (terra + mar) agrupada por UF e período."""
        df = self.get(produto=produto, start=start, end=end)
        if df.empty:
            return df

        return (
            df.groupby(["data", "uf", "regiao"], observed=True)["volume"]
            .sum()
            .reset_index()
        )

    def nacional(
        self,
        produto: str = "petroleo",
        freq: Literal["ME", "QE", "YE"] = "ME",
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Série temporal de produção nacional agregada.

        Returns
        -------
        pd.DataFrame
            Colunas: periodo, volume, unidade
        """
        df = self.get(produto=produto, start=start, end=end)
        if df.empty:
            return df

        df["periodo"] = df["data"].dt.to_period(freq)
        resultado = (
            df.groupby("periodo")["volume"]
            .sum()
            .reset_index()
        )
        resultado["unidade"] = _ESTADO_UNITS.get(produto, "")
        return resultado

    def presal_vs_total(
        self,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Participação do pré-sal na produção total de petróleo por mês.

        Usa localização como proxy: 'Mar' ≈ offshore (inclui pré-sal).
        Para granularidade real de pré-sal, use ProducaoPoco.
        """
        df_total = self.get("petroleo", start=start, end=end)
        if df_total.empty:
            return pd.DataFrame()

        resultado = (
            df_total.groupby(["data", "localizacao"], observed=True)["volume"]
            .sum()
            .unstack(fill_value=0)
            .reset_index()
        )
        resultado.columns.name = None
        total_cols = [c for c in resultado.columns if c != "data"]
        resultado["total"] = resultado[total_cols].sum(axis=1)
        if "Mar" in resultado.columns:
            resultado["pct_mar"] = (resultado["Mar"] / resultado["total"] * 100).round(2)
        return resultado

    def ranking_estados(
        self,
        produto: str = "petroleo",
        start: str | None = None,
        end: str | None = None,
        top_n: int = 10,
    ) -> pd.DataFrame:
        """Ranking de estados por volume total produzido no período."""
        df = self.por_estado(produto=produto, start=start, end=end)
        if df.empty:
            return df

        return (
            df.groupby("uf", observed=True)["volume"]
            .sum()
            .reset_index()
            .sort_values("volume", ascending=False)
            .head(top_n)
        )

    # ── Por poço (DS14) ────────────────────────────────────────────────────

    def por_poco(
        self,
        bacia: str | list[str] | None = None,
        operador: str | list[str] | None = None,
        uf: str | list[str] | None = None,
        localizacao: Literal["Terra", "Mar", "Pré-Sal"] | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Produção por poço individual (DS14).

        Requer que os arquivos do DS14 estejam disponíveis em
        ``14_producao_petroleo_gas_por_poco/``.
        """
        poco_dir = self._data_dir / "02_producao_logistica/14_producao_petroleo_gas_por_poco"
        if not poco_dir.exists():
            raise FileNotFoundError(f"Diretório DS14 não encontrado: {poco_dir}")

        files = list(poco_dir.glob("*.zip")) + list(poco_dir.glob("*.csv"))
        if not files:
            raise FileNotFoundError("Nenhum arquivo encontrado no DS14.")

        frames = []
        for path in sorted(files):
            try:
                df = (
                    read_anp_zip(path)
                    if path.suffix.lower() == ".zip"
                    else read_anp_csv(path)
                )
                frames.append(self._clean_poco(df))
            except Exception as exc:
                import warnings
                warnings.warn(f"Erro ao ler {path.name}: {exc}")

        if not frames:
            return pd.DataFrame()

        df = pd.concat(frames, ignore_index=True)
        df = self._filter_str_col(df, "bacia", bacia)
        df = self._filter_str_col(df, "operador", operador)
        df = self._filter_str_col(df, "uf", uf)
        if localizacao and "localizacao" in df.columns:
            df = df[df["localizacao"].str.lower() == localizacao.lower()]
        if start and "data" in df.columns:
            df = df[df["data"] >= pd.Timestamp(start)]
        if end and "data" in df.columns:
            df = df[df["data"] <= pd.Timestamp(end)]

        return df.reset_index(drop=True)

    # ── Internos ───────────────────────────────────────────────────────────

    def _clean_estado(self, df: pd.DataFrame, produto: str) -> pd.DataFrame:
        rename = {
            "Ano": "ano", "Mês": "mes",
            "Grande Região": "regiao",
            "Unidade da Federação": "uf",
            "Localização": "localizacao",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})

        # a coluna de volume é qualquer coluna que não seja as de metadados
        meta_cols = {"ano", "mes", "regiao", "uf", "localizacao"}
        volume_col = next((c for c in df.columns if c not in meta_cols), None)
        if volume_col:
            df = df.rename(columns={volume_col: "volume"})
            df["volume"] = pd.to_numeric(df["volume"], errors="coerce")

        df["unidade"] = _ESTADO_UNITS.get(produto, "")

        for col in ("ano", "mes"):
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int32")

        if "ano" in df.columns and "mes" in df.columns:
            df["data"] = pd.to_datetime(
                df["ano"].astype(str) + "-" + df["mes"].astype(str).str.zfill(2),
                format="%Y-%m", errors="coerce",
            )

        for col in ("uf", "regiao", "localizacao"):
            if col in df.columns:
                df[col] = df[col].astype("category")

        return df

    def _clean_poco(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Período": "periodo", "Campo": "campo", "Poço": "poco",
            "Bacia": "bacia", "Estado": "uf", "Operador": "operador",
            "Localização": "localizacao",
            "Petróleo (bbl/d)": "oleo_bbl_d",
            "Gás (Mm³/d)": "gas_mm3_d",
            "Grau API": "grau_api",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})

        if "periodo" in df.columns:
            df["data"] = pd.to_datetime(df["periodo"], format="%m/%Y", errors="coerce")

        for col in ("oleo_bbl_d", "gas_mm3_d", "grau_api"):
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        for col in ("bacia", "uf", "localizacao", "operador"):
            if col in df.columns:
                df[col] = df[col].astype("category")

        return df
