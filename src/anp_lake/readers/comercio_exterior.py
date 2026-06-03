"""Leitor para DS21 — Importações e Exportações de Petróleo, Derivados e Etanol.

Série mensal de comércio exterior desde 2000, com origem/destino por país.

Exemplos
--------
>>> lake = ANPDataLake()
>>> df = lake.comercio_exterior.get(produto="petroleo", tipo="importacoes")
>>> df = lake.comercio_exterior.balanca_comercial(start="2020-01")
>>> df = lake.comercio_exterior.principais_parceiros("petroleo", "importacoes")
"""

from __future__ import annotations

from typing import Literal

import pandas as pd

from .base import BaseReader
from ..utils.io import read_anp_csv


_Produto = Literal["petroleo", "gas_natural", "derivados", "etanol"]
_Tipo = Literal["importacoes", "exportacoes"]

_FILE_MAP: dict[str, str] = {
    "petroleo_importacoes":    "petroleo-importacoes.csv",
    "petroleo_exportacoes":    "petroleo-exportacoes.csv",
    "gas_natural_importacoes": "gas-natural-importacoes.csv",
    "derivados_importacoes":   "derivados-importacoes.csv",
    "derivados_exportacoes":   "derivados-exportacoes.csv",
    "etanol_importacoes":      "etanol-importacoes.csv",
    "etanol_exportacoes":      "etanol-exportacoes.csv",
}

_UNITS: dict[str, str] = {
    "petroleo": "m³",
    "gas_natural": "mil m³",
    "derivados": "m³",
    "etanol": "m³",
}


class ComercioExteriorReader(BaseReader):
    """Leitor de importações e exportações de petróleo, derivados e etanol (DS21)."""

    _subdir = "02_producao_logistica/21_importacoes_exportacoes"

    def get(
        self,
        produto: _Produto = "petroleo",
        tipo: _Tipo = "importacoes",
        pais: str | list[str] | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Dados de importação ou exportação com filtros.

        Parameters
        ----------
        produto:
            ``"petroleo"``, ``"gas_natural"``, ``"derivados"`` ou ``"etanol"``.
            (gas_natural disponível apenas para importações.)
        tipo:
            ``"importacoes"`` ou ``"exportacoes"``.
        pais:
            País(es) de origem/destino. Ex: ``"Estados Unidos"``.
        start / end:
            Intervalo temporal. Ex: ``"2015-01"`` a ``"2024-12"``.

        Returns
        -------
        pd.DataFrame
            Colunas: ano, mes, data, pais, produto, volume, unidade
        """
        self._require_data()
        key = f"{produto}_{tipo}"
        filename = _FILE_MAP.get(key)
        if not filename:
            raise ValueError(
                f"Combinação produto='{produto}' + tipo='{tipo}' não disponível.\n"
                f"Disponíveis: {list(_FILE_MAP)}"
            )

        path = self._dataset_dir / filename
        if not path.exists():
            raise FileNotFoundError(f"Arquivo não encontrado: {path}")

        df = read_anp_csv(path)
        df = self._clean(df, produto)
        df = self._filter_str_col(df, "pais", pais)
        if start and "data" in df.columns:
            df = df[df["data"] >= pd.Timestamp(start)]
        if end and "data" in df.columns:
            df = df[df["data"] <= pd.Timestamp(end)]
        return df.reset_index(drop=True)

    def balanca_comercial(
        self,
        produto: _Produto = "petroleo",
        freq: Literal["ME", "QE", "YE"] = "YE",
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Balanço comercial (exportações - importações) por período.

        Returns
        -------
        pd.DataFrame
            Colunas: periodo, importacoes, exportacoes, saldo, cobertura_pct
        """
        imp = self.get(produto=produto, tipo="importacoes", start=start, end=end)
        exp = self.get(produto=produto, tipo="exportacoes", start=start, end=end)

        if imp.empty and exp.empty:
            return pd.DataFrame()

        def agg(df: pd.DataFrame, label: str) -> pd.DataFrame:
            if df.empty:
                return pd.DataFrame(columns=["periodo", label])
            df["periodo"] = df["data"].dt.to_period(freq)
            return df.groupby("periodo")["volume"].sum().reset_index().rename(
                columns={"volume": label}
            )

        df_imp = agg(imp, "importacoes")
        df_exp = agg(exp, "exportacoes")

        if df_imp.empty:
            result = df_exp.assign(importacoes=0)
        elif df_exp.empty:
            result = df_imp.assign(exportacoes=0)
        else:
            result = df_imp.merge(df_exp, on="periodo", how="outer").fillna(0)

        result["saldo"] = result["exportacoes"] - result["importacoes"]
        result["cobertura_pct"] = (
            result["exportacoes"] / result["importacoes"].replace(0, float("nan")) * 100
        ).round(2)
        return result.sort_values("periodo").reset_index(drop=True)

    def principais_parceiros(
        self,
        produto: _Produto = "petroleo",
        tipo: _Tipo = "importacoes",
        start: str | None = None,
        end: str | None = None,
        top_n: int = 15,
    ) -> pd.DataFrame:
        """Ranking de países parceiros por volume total de comércio.

        Returns
        -------
        pd.DataFrame
            Colunas: pais, volume_total, share_pct, rank
        """
        df = self.get(produto=produto, tipo=tipo, start=start, end=end)
        if df.empty or "pais" not in df.columns:
            return pd.DataFrame()

        total = df["volume"].sum()
        return (
            df.groupby("pais", observed=True)["volume"]
            .sum().reset_index()
            .rename(columns={"volume": "volume_total"})
            .assign(share_pct=lambda x: (x["volume_total"] / total * 100).round(2))
            .sort_values("volume_total", ascending=False)
            .head(top_n)
            .assign(rank=lambda x: range(1, len(x) + 1))
        )

    def serie_temporal(
        self,
        produto: _Produto = "petroleo",
        tipo: _Tipo = "importacoes",
        freq: Literal["ME", "QE", "YE"] = "YE",
        pais: str | None = None,
    ) -> pd.DataFrame:
        """Série temporal de volume de importação ou exportação.

        Returns
        -------
        pd.DataFrame
            Colunas: periodo, volume, unidade
        """
        df = self.get(produto=produto, tipo=tipo, pais=pais)
        if df.empty:
            return pd.DataFrame()

        df["periodo"] = df["data"].dt.to_period(freq)
        resultado = df.groupby("periodo")["volume"].sum().reset_index()
        resultado["unidade"] = _UNITS.get(produto, "")
        return resultado

    # ── Internos ───────────────────────────────────────────────────────────

    def _clean(self, df: pd.DataFrame, produto: str) -> pd.DataFrame:
        rename = {
            "Ano": "ano", "Mês": "mes",
            "País de Origem": "pais", "País de Destino": "pais",
            "País": "pais",
            "Produto": "produto_detalhe",
            "Volume (m³)": "volume",
            "Volume (mil m³)": "volume",
            "Valor (US$)": "valor_usd",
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

        for num_col in ("volume", "valor_usd"):
            if num_col in df.columns:
                df[num_col] = pd.to_numeric(df[num_col], errors="coerce")

        df["unidade"] = _UNITS.get(produto, "")

        for col in ("pais", "produto_detalhe"):
            if col in df.columns:
                df[col] = df[col].astype("category")

        return df
