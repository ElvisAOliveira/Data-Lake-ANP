"""Leitor para DS32 — Participações Governamentais (Royalties e Participação Especial).

Distribuição de royalties e participação especial entre União, estados e
municípios por campo produtor (2009–atual).

Exemplos
--------
>>> lake = ANPDataLake()
>>> df = lake.participacoes.royalties(uf="RJ", start="2020-01")
>>> df = lake.participacoes.ranking_campos(top_n=20, ano=2023)
>>> df = lake.participacoes.distribuicao_entes(ano=2023)
"""

from __future__ import annotations

from typing import Literal

import pandas as pd

from .base import BaseReader
from ..utils.io import read_anp_csv


_TipoEnte = Literal["uniao", "estados", "municipios"]
_TipoParticipacao = Literal["royalties", "participacao_especial"]

_FILE_MAP: dict[str, str] = {
    "royalties_uniao":      "royalties-uniao.csv",
    "royalties_estados":    "royalties-estados.csv",
    "royalties_municipios": "royalties-municipios.csv",
    "pe_uniao":             "participacao-especial-uniao.csv",
    "pe_estados":           "participacao-especial-estados.csv",
    "pe_municipios":        "participacao-especial-municipios.csv",
    "pe_campos":            "participacao-especial-campos.csv",
    "preco_ref_gas":        "precos-referencia-gas.csv",
    "preco_ref_petroleo":   "precos-referencia-petroleo.csv",
}


class ParticipacoesReader(BaseReader):
    """Leitor de participações governamentais — royalties e participação especial (DS32)."""

    _subdir = "03_exploracao_producao/32_participacoes_governamentais"

    def get(self, **kwargs) -> pd.DataFrame:
        """Wrapper genérico — retorna royalties por padrão."""
        return self.royalties(**kwargs)

    def royalties(
        self,
        ente: _TipoEnte | None = None,
        uf: str | list[str] | None = None,
        campo: str | list[str] | None = None,
        operador: str | list[str] | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Royalties distribuídos por campo produtor.

        Parameters
        ----------
        ente:
            Beneficiário: ``"uniao"``, ``"estados"`` ou ``"municipios"``.
            Se None, carrega os três e concatena.
        uf:
            Estado(s) beneficiário(s). Ex: ``"RJ"``, ``["RJ", "ES"]``.
        campo:
            Campo produtor. Ex: ``"TUPI"``.
        operador:
            Empresa operadora.
        start / end:
            Intervalo mensal. Ex: ``"2020-01"`` a ``"2024-12"``.

        Returns
        -------
        pd.DataFrame
            Colunas: ano, mes, data, campo, operador, bacia, uf, municipio,
            valor_rs, ente
        """
        self._require_data()
        entes = [ente] if ente else ["uniao", "estados", "municipios"]
        frames = []
        for e in entes:
            key = f"royalties_{e}"
            path = self._dataset_dir / _FILE_MAP[key]
            if not path.exists():
                continue
            try:
                df = read_anp_csv(path)
                df = self._clean(df)
                df["ente"] = e
                frames.append(df)
            except Exception as exc:
                import warnings
                warnings.warn(f"Erro ao ler royalties/{e}: {exc}")

        if not frames:
            return pd.DataFrame()

        df = pd.concat(frames, ignore_index=True)
        df = self._filter_str_col(df, "uf", uf)
        df = self._filter_str_col(df, "campo", campo)
        df = self._filter_str_col(df, "operador", operador)
        if start and "data" in df.columns:
            df = df[df["data"] >= pd.Timestamp(start)]
        if end and "data" in df.columns:
            df = df[df["data"] <= pd.Timestamp(end)]
        return df.reset_index(drop=True)

    def participacao_especial(
        self,
        fonte: Literal["campos", "estados", "municipios", "uniao"] = "campos",
        uf: str | list[str] | None = None,
        campo: str | list[str] | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Participação especial (tributo sobre campos de alta produção).

        Returns
        -------
        pd.DataFrame
            Colunas: ano, mes, data, campo, operador, bacia, uf, valor_rs
        """
        self._require_data()
        key = f"pe_{fonte}"
        path = self._dataset_dir / _FILE_MAP.get(key, "")
        if not path or not path.exists():
            raise FileNotFoundError(f"Arquivo não encontrado para fonte='{fonte}'")

        df = read_anp_csv(path)
        df = self._clean(df)
        df = self._filter_str_col(df, "uf", uf)
        df = self._filter_str_col(df, "campo", campo)
        if start and "data" in df.columns:
            df = df[df["data"] >= pd.Timestamp(start)]
        if end and "data" in df.columns:
            df = df[df["data"] <= pd.Timestamp(end)]
        return df.reset_index(drop=True)

    def ranking_campos(
        self,
        tipo: _TipoParticipacao = "royalties",
        top_n: int = 20,
        ano: int | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Ranking de campos por receita de royalties ou participação especial.

        Returns
        -------
        pd.DataFrame
            Colunas: campo, operador, bacia, valor_total_rs, rank
        """
        start_ = f"{ano}-01" if ano else start
        end_ = f"{ano}-12" if ano else end

        if tipo == "royalties":
            df = self.royalties(start=start_, end=end_)
        else:
            df = self.participacao_especial(fonte="campos", start=start_, end=end_)

        if df.empty or "valor_rs" not in df.columns:
            return pd.DataFrame()

        grp = [c for c in ("campo", "operador", "bacia") if c in df.columns]
        return (
            df.groupby(grp, observed=True)["valor_rs"]
            .sum()
            .reset_index()
            .rename(columns={"valor_rs": "valor_total_rs"})
            .sort_values("valor_total_rs", ascending=False)
            .head(top_n)
            .assign(rank=lambda x: range(1, len(x) + 1))
        )

    def distribuicao_entes(
        self,
        ano: int | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Distribuição total de royalties entre União, estados e municípios.

        Returns
        -------
        pd.DataFrame
            Colunas: ente, valor_total_rs, share_pct
        """
        start_ = f"{ano}-01" if ano else start
        end_ = f"{ano}-12" if ano else end
        df = self.royalties(start=start_, end=end_)
        if df.empty:
            return pd.DataFrame()

        resultado = (
            df.groupby("ente")["valor_rs"]
            .sum()
            .reset_index()
            .rename(columns={"valor_rs": "valor_total_rs"})
        )
        total = resultado["valor_total_rs"].sum()
        resultado["share_pct"] = (resultado["valor_total_rs"] / total * 100).round(2)
        return resultado.sort_values("valor_total_rs", ascending=False)

    def precos_referencia(
        self,
        produto: Literal["petroleo", "gas"] = "petroleo",
    ) -> pd.DataFrame:
        """Preços de referência utilizados no cálculo dos royalties.

        Returns
        -------
        pd.DataFrame
            Colunas: data, preco_referencia (USD/bbl para petróleo; R$/1.000 m³ para gás)
        """
        self._require_data()
        key = "preco_ref_petroleo" if produto == "petroleo" else "preco_ref_gas"
        path = self._dataset_dir / _FILE_MAP[key]
        if not path.exists():
            raise FileNotFoundError(f"Arquivo não encontrado: {path}")

        df = read_anp_csv(path)
        # renomear colunas genéricas
        for col in df.columns:
            if "data" in col.lower() or "mês" in col.lower() or "competência" in col.lower():
                df = df.rename(columns={col: "periodo"})
            if "preço" in col.lower() or "preco" in col.lower() or "valor" in col.lower():
                df = df.rename(columns={col: "preco_referencia"})

        if "preco_referencia" in df.columns:
            df["preco_referencia"] = pd.to_numeric(df["preco_referencia"], errors="coerce")

        return df

    # ── Internos ───────────────────────────────────────────────────────────

    def _clean(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Ano": "ano", "Mês": "mes",
            "Campo": "campo", "Contrato": "contrato",
            "Operador": "operador", "Bacia": "bacia",
            "Estado": "uf", "Município": "municipio",
            "Valor (R$)": "valor_rs",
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

        if "valor_rs" in df.columns:
            df["valor_rs"] = pd.to_numeric(df["valor_rs"], errors="coerce")

        for col in ("bacia", "uf", "operador"):
            if col in df.columns:
                df[col] = df[col].astype("category")

        return df
