"""Leitor para o mercado de gás natural.

Cobre:
- DS20: Movimentação de gás natural por gasodutos (mensal)
- DS22: Comercialização de gás natural — 3 segmentos de mercado

Exemplos
--------
>>> lake = ANPDataLake()
>>> df = lake.gas.movimentacao(start="2020-01")
>>> df = lake.gas.comercializacao(segmento="distribuidoras")
>>> df = lake.gas.comercializacao()  # todos os segmentos
"""

from __future__ import annotations

import glob
from pathlib import Path

import pandas as pd

from .base import BaseReader
from ..utils.io import read_anp_csv, read_anp_xlsx


class GasReader(BaseReader):
    """Leitor para o mercado de gás natural (DS20 + DS22)."""

    _subdir = "02_producao_logistica"

    # ── Nomes de arquivo para DS22 por segmento ───────────────────────────
    _SEGMENTOS: dict[str, str] = {
        "distribuidoras":    "distribuidoras-consumidores-livres.csv",
        "produtores":        "vendas-entre-produtores.csv",
        "comercializadores": "vendas-aos-comercializadores.csv",
    }

    def get(
        self,
        segmento: str | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Wrapper genérico — retorna comercialização por padrão."""
        return self.comercializacao(segmento=segmento)

    # ── DS20 — Movimentação por gasodutos ─────────────────────────────────

    def movimentacao(
        self,
        start: str | None = None,
        end: str | None = None,
        gasoduto: str | list[str] | None = None,
        freq: str | None = None,
    ) -> pd.DataFrame:
        """Volume de gás natural movimentado em gasodutos por competência (DS20).

        Parameters
        ----------
        start, end:
            Período (ex: ``"2020-01"``).
        gasoduto:
            Filtra por nome de gasoduto.
        freq:
            Agrega por frequência pandas (ex: ``"YE"`` para anual). Se None,
            retorna dados mensais brutos.

        Returns
        -------
        pd.DataFrame
            Colunas: data, gasoduto, trecho, volume_m3
        """
        base = self._data_dir / self._subdir / "20_movimentacao_gas_gasodutos"
        files = sorted(glob.glob(str(base / "*.csv")))
        if not files:
            raise FileNotFoundError(
                f"Arquivos DS20 não encontrados em {base}.\n"
                "Execute lake.download('movimentacao-de-gas-natural-por-gasodutos')"
            )
        df = pd.concat([read_anp_csv(f) for f in files], ignore_index=True)
        df = self._clean_movimentacao(df)
        if start or end:
            df = self._filter_periodo(df, "data", start, end)
        df = self._filter_str_col(df, "gasoduto", gasoduto)
        if freq and "data" in df.columns and "volume_m3" in df.columns:
            df = (
                df.groupby(pd.Grouper(key="data", freq=freq))["volume_m3"]
                .sum()
                .reset_index()
            )
        return df.reset_index(drop=True)

    # ── DS22 — Comercialização ────────────────────────────────────────────

    def comercializacao(
        self,
        segmento: str | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Volume e preço médio de comercialização de gás natural (DS22).

        Parameters
        ----------
        segmento:
            ``"distribuidoras"`` | ``"produtores"`` | ``"comercializadores"``
            | None (todos os três).
        start, end:
            Filtra por competência quando a coluna ``data`` estiver presente.

        Returns
        -------
        pd.DataFrame
            Colunas: segmento, ano, mes, volume_1000m3, preco_medio_rs
        """
        base = self._data_dir / self._subdir / "22_comercializacao_gas_natural"

        if segmento is not None:
            segmento = segmento.lower()
            if segmento not in self._SEGMENTOS:
                raise ValueError(
                    f"segmento deve ser um de {list(self._SEGMENTOS)}. "
                    f"Recebido: '{segmento}'"
                )
            segs = {segmento: self._SEGMENTOS[segmento]}
        else:
            segs = self._SEGMENTOS

        dfs = []
        for seg, fname in segs.items():
            path = base / fname
            if path.exists():
                df = read_anp_csv(path)
                df["segmento"] = seg
                dfs.append(self._clean_comercializacao(df))

        if not dfs:
            raise FileNotFoundError(
                f"Arquivos DS22 não encontrados em {base}.\n"
                "Execute lake.download('comercializacao-de-gas-natural')"
            )
        out = pd.concat(dfs, ignore_index=True)
        if start or end:
            out = self._filter_periodo(out, "data", start, end)
        return out.reset_index(drop=True)

    def spread_segmentos(self) -> pd.DataFrame:
        """Diferencial de preço entre segmentos por competência.

        O spread upstream/distribuição aproxima a margem de processamento
        + transporte — insumo para valuation de midstream.

        Returns
        -------
        pd.DataFrame
            Colunas: ano, mes, preco_distribuidoras, preco_produtores,
            spread_rs (distribuidoras − produtores)
        """
        df = self.comercializacao()
        if df.empty or "preco_medio_rs" not in df.columns:
            return pd.DataFrame()

        pivot = (
            df.pivot_table(
                index=["ano", "mes"],
                columns="segmento",
                values="preco_medio_rs",
                aggfunc="mean",
            )
            .reset_index()
        )
        pivot.columns.name = None
        if "distribuidoras" in pivot.columns and "produtores" in pivot.columns:
            pivot["spread_rs"] = pivot["distribuidoras"] - pivot["produtores"]
        return pivot

    # ── list_files override ───────────────────────────────────────────────

    # ── DS34 — Autorizações de Gás Natural ───────────────────────────────

    def autorizacoes(
        self,
        uf: str | list[str] | None = None,
        empresa: str | list[str] | None = None,
        situacao: str | list[str] | None = None,
    ) -> pd.DataFrame:
        """Autorizações de construção e operação de instalações de gás natural (DS34).

        Cobre dutos, UTPs, compressores e instalações de processamento
        autorizadas pela ANP.

        Returns
        -------
        pd.DataFrame
            Colunas: empresa, cnpj, uf, municipio, tipo_instalacao,
            numero_autorizacao, data_autorizacao, situacao
        """
        base = self._data_dir / "04_gas_natural" / "34_autorizacoes_gas_natural"
        files = (
            list(base.glob("*.csv")) + list(base.glob("*.xlsx")) + list(base.glob("*.xls"))
            if base.exists() else []
        )
        if not files:
            raise FileNotFoundError(
                f"Arquivos DS34 não encontrados em {base}.\n"
                "Execute lake.download('autorizacoes-de-gas-natural')"
            )
        frames = []
        for f in files:
            frames.append(
                read_anp_xlsx(f) if f.suffix.lower() in (".xlsx", ".xls") else read_anp_csv(f)
            )
        df = pd.concat(frames, ignore_index=True)
        df = self._clean_autorizacoes(df)
        df = self._filter_str_col(df, "uf", uf)
        df = self._filter_str_col(df, "empresa", empresa)
        return self._filter_str_col(df, "situacao", situacao).reset_index(drop=True)

    # ── list_files override ───────────────────────────────────────────────

    def list_files(self, extensions: tuple[str, ...] = (".csv", ".zip", ".xlsx")) -> list[Path]:
        paths: list[Path] = []
        for subdir, sub in [
            (self._subdir, "20_movimentacao_gas_gasodutos"),
            (self._subdir, "22_comercializacao_gas_natural"),
            ("04_gas_natural", "34_autorizacoes_gas_natural"),
        ]:
            d = self._data_dir / subdir / sub
            if d.exists():
                paths.extend(p for p in d.iterdir() if p.suffix in extensions)
        return paths

    # ── Cleaning ──────────────────────────────────────────────────────────

    def _clean_movimentacao(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Competência": "data", "Data": "data",
            "Gasoduto": "gasoduto",
            "Trecho": "trecho",
            "Volume (Mm³)": "volume_m3", "Volume (m³)": "volume_m3",
            "Volume": "volume_m3",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
        if "data" in df.columns:
            df["data"] = pd.to_datetime(df["data"], errors="coerce")
        if "volume_m3" in df.columns:
            df["volume_m3"] = pd.to_numeric(df["volume_m3"], errors="coerce")
        return df

    def _clean_autorizacoes(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Empresa": "empresa", "Razão Social": "empresa",
            "CNPJ": "cnpj",
            "UF": "uf", "Estado": "uf",
            "Município": "municipio",
            "Tipo de Instalação": "tipo_instalacao", "Tipo": "tipo_instalacao",
            "Número da Autorização": "numero_autorizacao", "Autorização": "numero_autorizacao",
            "Data da Autorização": "data_autorizacao", "Data Autorização": "data_autorizacao",
            "Situação": "situacao", "Status": "situacao",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
        if "data_autorizacao" in df.columns:
            df["data_autorizacao"] = pd.to_datetime(df["data_autorizacao"], errors="coerce")
        if "uf" in df.columns:
            df["uf"] = df["uf"].str.strip().str.upper()
        for col in ("uf", "tipo_instalacao", "situacao"):
            if col in df.columns:
                df[col] = df[col].astype("category")
        return df

    def _clean_comercializacao(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Competência": "data",
            "Ano": "ano", "Mês": "mes",
            "Volume (1.000 m³)": "volume_1000m3",
            "Volume": "volume_1000m3",
            "Preço Médio (R$/1.000 m³)": "preco_medio_rs",
            "Preço Médio": "preco_medio_rs",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
        if "data" in df.columns:
            df["data"] = pd.to_datetime(df["data"], errors="coerce")
            if "ano" not in df.columns:
                df["ano"] = df["data"].dt.year
            if "mes" not in df.columns:
                df["mes"] = df["data"].dt.month
        for col in ("volume_1000m3", "preco_medio_rs", "ano", "mes"):
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        return df
