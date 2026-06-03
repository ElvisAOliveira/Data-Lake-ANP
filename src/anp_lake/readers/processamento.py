"""Leitor para DS15 — Processamento de Petróleo e Produção de Derivados.

Dados mensais de refino por refinaria, central petroquímica, usina de xisto
e outros produtores (1990–atual).

Exemplos
--------
>>> lake = ANPDataLake()
>>> df = lake.processamento.derivados_por_refinaria(produto="GASOLINA A")
>>> df = lake.processamento.nacional(freq="YE")
>>> df = lake.processamento.ranking_refinarias(ano=2024)
"""

from __future__ import annotations

from typing import Literal

import pandas as pd

from .base import BaseReader
from ..utils.io import read_anp_csv


_FILE_MAP = {
    "processamento":          "processamento-petroleo.csv",
    "derivados_refinaria":    "derivados-por-refinaria.csv",
    "gas_combustivel":        "gas-combustivel-por-refinaria.csv",
    "derivados_petroquimica": "derivados-central-petroquimica.csv",
    "derivados_xisto":        "derivados-xisto.csv",
    "outros_produtores":      "derivados-outros-produtores.csv",
}

_SRC_LABEL = {
    "processamento":          "Refinaria",
    "derivados_refinaria":    "Refinaria",
    "gas_combustivel":        "Refinaria",
    "derivados_petroquimica": "Central Petroquímica",
    "derivados_xisto":        "Usina de Xisto",
    "outros_produtores":      "Outros Produtores",
}


class ProcessamentoReader(BaseReader):
    """Leitor de processamento de petróleo e produção de derivados (DS15)."""

    _subdir = "02_producao_logistica/15_processamento_petroleo_derivados"

    def get(
        self,
        fonte: Literal[
            "processamento", "derivados_refinaria", "gas_combustivel",
            "derivados_petroquimica", "derivados_xisto", "outros_produtores",
        ] = "derivados_refinaria",
        produto: str | list[str] | None = None,
        refinaria: str | list[str] | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Dados de processamento/produção de derivados.

        Parameters
        ----------
        fonte:
            Arquivo-fonte a usar. Default: ``"derivados_refinaria"``.
        produto:
            Produto. Ex: ``"GASOLINA A"``, ``"ÓLEO DIESEL"``, ``"GLP"``,
            ``"QUEROSENE DE AVIAÇÃO"``, ``"NAFTA"``, ``"COQUE"``.
        refinaria:
            Nome da refinaria/planta.
        start / end:
            Intervalo temporal. Ex: ``"2015-01"`` a ``"2024-12"``.

        Returns
        -------
        pd.DataFrame
            Colunas: ano, mes, data, instalacao, uf, produto, volume_m3, fonte
        """
        self._require_data()
        filename = _FILE_MAP.get(fonte)
        if not filename:
            raise ValueError(f"fonte='{fonte}' inválida. Opções: {list(_FILE_MAP)}")

        path = self._dataset_dir / filename
        if not path.exists():
            raise FileNotFoundError(f"Arquivo não encontrado: {path}")

        df = read_anp_csv(path)
        df = self._clean(df, fonte)

        df = self._filter_str_col(df, "produto", produto)
        df = self._filter_str_col(df, "instalacao", refinaria)
        if start and "data" in df.columns:
            df = df[df["data"] >= pd.Timestamp(start)]
        if end and "data" in df.columns:
            df = df[df["data"] <= pd.Timestamp(end)]

        return df.reset_index(drop=True)

    def nacional(
        self,
        fonte: str = "derivados_refinaria",
        freq: Literal["ME", "QE", "YE"] = "YE",
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Série temporal nacional de produção de derivados.

        Returns
        -------
        pd.DataFrame
            Colunas: periodo, produto, volume_m3
        """
        df = self.get(fonte=fonte, start=start, end=end)
        if df.empty:
            return pd.DataFrame()

        df["periodo"] = df["data"].dt.to_period(freq)
        grp = [c for c in ("periodo", "produto") if c in df.columns]
        return (
            df.groupby(grp, observed=True)["volume_m3"]
            .sum().reset_index()
            .sort_values(grp)
        )

    def ranking_refinarias(
        self,
        produto: str | None = None,
        ano: int | None = None,
        top_n: int = 10,
    ) -> pd.DataFrame:
        """Ranking de refinarias por volume produzido.

        Returns
        -------
        pd.DataFrame
            Colunas: instalacao, uf, volume_m3, rank
        """
        start = f"{ano}-01" if ano else None
        end = f"{ano}-12" if ano else None
        df = self.get(fonte="derivados_refinaria", produto=produto, start=start, end=end)
        if df.empty:
            return pd.DataFrame()

        grp = [c for c in ("instalacao", "uf") if c in df.columns]
        return (
            df.groupby(grp, observed=True)["volume_m3"]
            .sum().reset_index()
            .sort_values("volume_m3", ascending=False)
            .head(top_n)
            .assign(rank=lambda x: range(1, len(x) + 1))
        )

    def mix_de_derivados(
        self,
        refinaria: str | None = None,
        ano: int | None = None,
    ) -> pd.DataFrame:
        """Participação percentual de cada derivado no mix de produção.

        Returns
        -------
        pd.DataFrame
            Colunas: produto, volume_m3, share_pct
        """
        start = f"{ano}-01" if ano else None
        end = f"{ano}-12" if ano else None
        df = self.get(fonte="derivados_refinaria", refinaria=refinaria, start=start, end=end)
        if df.empty or "volume_m3" not in df.columns:
            return pd.DataFrame()

        total_vol = df["volume_m3"].sum()
        return (
            df.groupby("produto", observed=True)["volume_m3"]
            .sum().reset_index()
            .assign(share_pct=lambda x: (x["volume_m3"] / total_vol * 100).round(2))
            .sort_values("volume_m3", ascending=False)
        )

    # ── Internos ───────────────────────────────────────────────────────────

    def _clean(self, df: pd.DataFrame, fonte: str) -> pd.DataFrame:
        rename = {
            "Ano": "ano", "Mês": "mes",
            "Refinaria": "instalacao", "Central": "instalacao",
            "Produtor": "instalacao", "Instalação": "instalacao",
            "UF": "uf", "Estado": "uf",
            "Produto": "produto",
            "Volume (m³)": "volume_m3",
            "Produção (m³)": "volume_m3",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
        df["fonte"] = _SRC_LABEL.get(fonte, fonte)

        for col in ("ano", "mes"):
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int32")

        if "ano" in df.columns and "mes" in df.columns:
            df["data"] = pd.to_datetime(
                df["ano"].astype(str) + "-" + df["mes"].astype(str).str.zfill(2),
                format="%Y-%m", errors="coerce",
            )

        if "volume_m3" in df.columns:
            df["volume_m3"] = pd.to_numeric(df["volume_m3"], errors="coerce")

        for col in ("produto", "instalacao", "uf", "fonte"):
            if col in df.columns:
                df[col] = df[col].astype("category")

        return df
