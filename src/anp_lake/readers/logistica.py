"""Leitor para infraestrutura logística de combustíveis.

Cobre:
- DS06: Tancagem — capacidade de armazenagem em postos varejistas (mensal)
- DS07: Capacidade de armazenagem em terminais de distribuição (snapshot)
- DS18: Movimentação de derivados e biocombustíveis por duto/modal (mensal)
- DS19: Movimentação em terminais aquaviários (set/2022–, mensal)

Exemplos
--------
>>> lake = ANPDataLake()
>>> df = lake.logistica.tancagem(uf="SP", start="2023-01")
>>> df = lake.logistica.terminais(produto="ÓLEO DIESEL")
>>> df = lake.logistica.aquaviario(start="2023-01")
>>> df = lake.logistica.days_of_cover(produto="ÓLEO DIESEL")
"""

from __future__ import annotations

import glob
from pathlib import Path

import pandas as pd

from .base import BaseReader
from ..utils.io import read_anp_csv, read_anp_xlsx


class LogisticaReader(BaseReader):
    """Leitor para infraestrutura logística (DS06, DS07, DS18, DS19)."""

    # Datasets principal para has_data/list_files
    _subdir = "01_precos_abastecimento"

    # ── Diretórios dos 4 datasets ─────────────────────────────────────────
    @property
    def _dir_tancagem(self) -> Path:
        return self._data_dir / "01_precos_abastecimento" / "06_tancagem_abastecimento_nacional"

    @property
    def _dir_terminais(self) -> Path:
        return self._data_dir / "01_precos_abastecimento" / "07_capacidade_armazenagem_terminais"

    @property
    def _dir_movimentacao(self) -> Path:
        return self._data_dir / "02_producao_logistica" / "18_movimentacao_derivados_biocombustiveis"

    @property
    def _dir_aquaviario(self) -> Path:
        return self._data_dir / "02_producao_logistica" / "19_movimentacao_terminais_aquaviarios"

    def get(self, **kwargs) -> pd.DataFrame:
        """Retorna movimentação de derivados (DS18) por padrão."""
        return self.movimentacao(**kwargs)

    # ── DS06 — Tancagem ───────────────────────────────────────────────────

    def tancagem(
        self,
        uf: str | list[str] | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Capacidade de tancagem (armazenagem) por UF ao longo do tempo (DS06).

        Returns
        -------
        pd.DataFrame
            Colunas: data, uf, produto, capacidade_m3
        """
        files = sorted(glob.glob(str(self._dir_tancagem / "*.csv")))
        if not files:
            raise FileNotFoundError(
                f"Arquivos DS06 não encontrados em {self._dir_tancagem}.\n"
                "Execute lake.download('tancagem-do-abastecimento-nacional')"
            )
        df = pd.concat([read_anp_csv(f) for f in files], ignore_index=True)
        df = self._clean_tancagem(df)
        if start or end:
            df = self._filter_periodo(df, "data", start, end)
        return self._filter_str_col(df, "uf", uf).reset_index(drop=True)

    # ── DS07 — Terminais ──────────────────────────────────────────────────

    def terminais(
        self,
        uf: str | list[str] | None = None,
        produto: str | list[str] | None = None,
    ) -> pd.DataFrame:
        """Capacidade de armazenagem em terminais de distribuição (DS07).

        Returns
        -------
        pd.DataFrame
            Colunas: empresa, terminal, uf, produto, capacidade_m3
        """
        # tenta CSV primeiro, depois XLSX (o catálogo DS07 tem ambos os formatos)
        base_csv = self._dir_terminais / "capacidade-armazenagem-terminais.csv"
        if self._dir_terminais.exists():
            xlsx_files = sorted(self._dir_terminais.glob("*.xlsx"))
            csv_files = sorted(self._dir_terminais.glob("*.csv"))
        else:
            xlsx_files, csv_files = [], []
        candidates = [base_csv, *xlsx_files, *csv_files]
        path = next((p for p in candidates if p.exists()), None)
        if path is None:
            raise FileNotFoundError(
                f"Arquivo DS07 não encontrado em {self._dir_terminais}.\n"
                "Execute lake.download('capacidade-de-armazenagem-de-terminais')"
            )
        raw = (
            read_anp_xlsx(path)
            if path.suffix.lower() in (".xlsx", ".xls")
            else read_anp_csv(path)
        )
        df = self._clean_terminais(raw)
        df = self._filter_str_col(df, "uf", uf)
        return self._filter_str_col(df, "produto", produto).reset_index(drop=True)

    # ── DS18 — Movimentação de derivados ──────────────────────────────────

    def movimentacao(
        self,
        produto: str | list[str] | None = None,
        uf: str | list[str] | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Movimentação de derivados e biocombustíveis por modal/duto (DS18).

        Returns
        -------
        pd.DataFrame
            Colunas: data, uf, produto, modal, volume_m3
        """
        files = sorted(glob.glob(str(self._dir_movimentacao / "*.csv")))
        if not files:
            raise FileNotFoundError(
                f"Arquivos DS18 não encontrados em {self._dir_movimentacao}.\n"
                "Execute lake.download('movimentacao-de-derivados-de-petroleo-e-biocombustiveis')"
            )
        df = pd.concat([read_anp_csv(f) for f in files], ignore_index=True)
        df = self._clean_movimentacao(df)
        if start or end:
            df = self._filter_periodo(df, "data", start, end)
        df = self._filter_str_col(df, "produto", produto)
        return self._filter_str_col(df, "uf", uf).reset_index(drop=True)

    # ── DS19 — Terminais aquaviários ──────────────────────────────────────

    def aquaviario(
        self,
        terminal: str | list[str] | None = None,
        produto: str | list[str] | None = None,
        operacao: str | list[str] | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Movimentação em terminais aquaviários portuários (DS19, set/2022–).

        Parameters
        ----------
        operacao:
            Filtra por tipo de operação, ex: ``"Recebimento"`` ou ``"Expedição"``.

        Returns
        -------
        pd.DataFrame
            Colunas: data, terminal, produto, operacao, volume_m3
        """
        files = sorted(glob.glob(str(self._dir_aquaviario / "*.csv")))
        if not files:
            raise FileNotFoundError(
                f"Arquivos DS19 não encontrados em {self._dir_aquaviario}.\n"
                "Execute lake.download('movimentacao-de-terminais-aquaviarios')"
            )
        df = pd.concat([read_anp_csv(f) for f in files], ignore_index=True)
        df = self._clean_aquaviario(df)
        if start or end:
            df = self._filter_periodo(df, "data", start, end)
        df = self._filter_str_col(df, "terminal", terminal)
        df = self._filter_str_col(df, "produto", produto)
        return self._filter_str_col(df, "operacao", operacao).reset_index(drop=True)

    # ── Análise derivada ──────────────────────────────────────────────────

    def days_of_cover(
        self,
        produto: str = "ÓLEO DIESEL",
        uf: str | list[str] | None = None,
        segmentos_distribuicao: list[str] | None = None,
    ) -> pd.DataFrame:
        """Relação capacidade/fluxo (dias de cobertura) por UF.

        Combina tancagem (DS06) com movimentação (DS18) para estimar
        quantos dias de estoque cada estado suporta sem reabastecimento.

        Parameters
        ----------
        segmentos_distribuicao:
            P2.11 — filtra a tancagem por segmento, para isolar apenas a
            capacidade de distribuição varejista. Valores típicos: ``"TERMINAL"``,
            ``"BASES DO RAMO"``, ``"BASE DE DISTRIBUIÇÃO"``.
            Se ``None`` (default), usa toda a tancagem — **atenção**: inclui
            plantas de etanol, refinarias e polos de gás, o que superestima
            a capacidade efetiva de distribuição de combustíveis automotivos.
            Passe ``segmentos_distribuicao=["TERMINAL", "BASE DE DISTRIBUIÇÃO"]``
            para uma estimativa mais próxima da realidade.

        Returns
        -------
        pd.DataFrame
            Colunas: uf, capacidade_m3, mov_mensal_m3, days_of_cover
            Ordenado do menor para o maior days_of_cover (maior risco primeiro).
        """
        tanc = self.tancagem(uf=uf)
        mov  = self.movimentacao(produto=produto, uf=uf)

        if tanc.empty or "uf" not in tanc.columns or "capacidade_m3" not in tanc.columns:
            raise ValueError("Dados de tancagem (DS06) insuficientes ou colunas ausentes.")
        if mov.empty or "uf" not in mov.columns or "volume_m3" not in mov.columns:
            raise ValueError("Dados de movimentação (DS18) insuficientes ou colunas ausentes.")

        # P2.11 — filtro de segmento (opcional) para excluir tancagem não-varejista
        if segmentos_distribuicao and "segmento" in tanc.columns:
            segs_upper = [s.upper() for s in segmentos_distribuicao]
            tanc = tanc[tanc["segmento"].str.upper().isin(segs_upper)]

        tanc_uf = tanc.groupby("uf")["capacidade_m3"].sum().rename("capacidade_m3")
        mov_uf  = mov.groupby("uf")["volume_m3"].mean().rename("mov_mensal_m3")

        merged = pd.DataFrame({"capacidade_m3": tanc_uf, "mov_mensal_m3": mov_uf}).dropna()
        merged["days_of_cover"] = (merged["capacidade_m3"] / merged["mov_mensal_m3"] * 30).round(1)
        return merged.reset_index().sort_values("days_of_cover").reset_index(drop=True)

    def ranking_terminais_aquaviarios(
        self,
        produto: str | None = None,
        top_n: int = 10,
    ) -> pd.DataFrame:
        """Ranking de terminais aquaviários por volume total movimentado (DS19).

        Returns
        -------
        pd.DataFrame
            Colunas: rank, terminal, volume_total_m3, share_pct
        """
        df = self.aquaviario(produto=produto)
        if df.empty or "terminal" not in df.columns or "volume_m3" not in df.columns:
            return pd.DataFrame()
        rank = (
            df.groupby("terminal")["volume_m3"]
            .sum()
            .sort_values(ascending=False)
            .head(top_n)
            .reset_index()
        )
        rank.columns = ["terminal", "volume_total_m3"]
        rank["share_pct"] = (rank["volume_total_m3"] / rank["volume_total_m3"].sum() * 100).round(1)
        rank.insert(0, "rank", range(1, len(rank) + 1))
        return rank

    # ── list_files override (spans 2 grupos) ─────────────────────────────

    def list_files(self, extensions: tuple[str, ...] = (".csv", ".zip", ".xlsx")) -> list[Path]:
        paths: list[Path] = []
        for d in (self._dir_tancagem, self._dir_terminais,
                  self._dir_movimentacao, self._dir_aquaviario):
            if d.exists():
                paths.extend(p for p in d.iterdir() if p.suffix in extensions)
        return paths

    # ── Cleaning ──────────────────────────────────────────────────────────

    def _clean_tancagem(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Competência": "data", "Data": "data",
            "UF": "uf", "Estado": "uf",
            "Produto": "produto",
            "Capacidade Total (m³)": "capacidade_m3",
            "Capacidade (m³)": "capacidade_m3",
            # P2.11 — segmento presente em algumas edições
            "Segmento": "segmento", "Tipo de Instalação": "segmento",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
        if "data" in df.columns:
            df["data"] = pd.to_datetime(df["data"], errors="coerce")
        if "capacidade_m3" in df.columns:
            df["capacidade_m3"] = pd.to_numeric(df["capacidade_m3"], errors="coerce")
        for col in ("uf", "produto", "segmento"):
            if col in df.columns:
                df[col] = df[col].astype("category")
        df.attrs["unit"] = "m³"
        return df

    def _clean_terminais(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "UF": "uf", "Estado": "uf",
            "Produto": "produto",
            "Terminal": "terminal",
            "Empresa": "empresa",
            "Capacidade Total (m³)": "capacidade_m3",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
        if "capacidade_m3" in df.columns:
            df["capacidade_m3"] = pd.to_numeric(df["capacidade_m3"], errors="coerce")
        for col in ("uf", "produto"):
            if col in df.columns:
                df[col] = df[col].astype("category")
        return df

    def _clean_movimentacao(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Competência": "data", "Data": "data",
            "UF": "uf", "Estado": "uf",
            "Produto": "produto",
            "Volume (m³)": "volume_m3", "Volume (m3)": "volume_m3",
            "Volume": "volume_m3",
            # P2.12 — DS18 publica volumes em litros em algumas edições
            "Volume (l)": "_volume_litros", "Volume (litros)": "_volume_litros",
            "Modal": "modal",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
        if "data" in df.columns:
            df["data"] = pd.to_datetime(df["data"], errors="coerce")
        # P2.12 — normaliza litros → m³ (1 m³ = 1 000 litros)
        if "_volume_litros" in df.columns:
            df["volume_m3"] = pd.to_numeric(df["_volume_litros"], errors="coerce") / 1_000
            df = df.drop(columns=["_volume_litros"])
        elif "volume_m3" in df.columns:
            df["volume_m3"] = pd.to_numeric(df["volume_m3"], errors="coerce")
        for col in ("produto", "uf", "modal"):
            if col in df.columns:
                df[col] = df[col].astype("category")
        df.attrs["unit"] = "m³"
        return df

    def _clean_aquaviario(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Competência": "data", "Data": "data",
            "Terminal": "terminal",
            "Produto": "produto",
            "Volume (m³)": "volume_m3", "Volume": "volume_m3",
            "Operação": "operacao",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
        if "data" in df.columns:
            df["data"] = pd.to_datetime(df["data"], errors="coerce")
        if "volume_m3" in df.columns:
            df["volume_m3"] = pd.to_numeric(df["volume_m3"], errors="coerce")
        for col in ("terminal", "produto", "operacao"):
            if col in df.columns:
                df[col] = df[col].astype("category")
        return df
