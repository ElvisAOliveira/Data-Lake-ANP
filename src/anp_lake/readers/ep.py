"""Leitor para datasets de E&P — Exploração e Produção.

Cobre:
- DS28: Relação de Concessionários
- DS29: Rodadas de Licitações
- DS24: Fase de Exploração (blocos ativos)
- DS33: Incidentes de Segurança Operacional

Exemplos
--------
>>> lake = ANPDataLake()
>>> df = lake.ep.concessionarios(pais_origem="Brasil")
>>> df = lake.ep.rodadas(rodada=17)
>>> df = lake.ep.incidentes(operador="PETROBRAS", start="2020-01")
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .base import BaseReader
from ..utils.io import read_anp_csv


class EPReader(BaseReader):
    """Leitor de dados de Exploração e Produção (E&P)."""

    _subdir = "03_exploracao_producao"

    def concessionarios(
        self,
        operador: str | list[str] | None = None,
        bacia: str | list[str] | None = None,
        pais_origem: str | list[str] | None = None,
    ) -> pd.DataFrame:
        """Contratos ativos com empresas concessionárias (DS28).

        Returns
        -------
        pd.DataFrame
            Colunas: contrato, bloco, rodada, empresa, cnpj, participacao_pct,
            e_operador, fase_atual, bacia
        """
        path = self._data_dir / self._subdir / "28_relacao_concessionarios/relacao-concessionarios.csv"
        self._check_file(path)

        df = read_anp_csv(path)
        df = self._clean_concessionarios(df)
        df = self._filter_str_col(df, "empresa", operador)
        df = self._filter_str_col(df, "bacia", bacia)

        if pais_origem and "pais_origem" in df.columns:
            df = self._filter_str_col(df, "pais_origem", pais_origem)

        return df.reset_index(drop=True)

    def rodadas(
        self,
        rodada: int | list[int] | None = None,
        bacia: str | list[str] | None = None,
        apenas_vencedoras: bool = False,
    ) -> pd.DataFrame:
        """Blocos ofertados e ofertas vencedoras nas rodadas de licitação (DS29).

        Parameters
        ----------
        rodada:
            Número(s) da rodada. Ex: ``17`` ou ``[14, 15, 16, 17]``.
        apenas_vencedoras:
            Se True, retorna apenas blocos que receberam oferta vencedora.

        Returns
        -------
        pd.DataFrame
            Colunas: rodada, bloco, bacia, area_km2, empresa, bonus_rs,
            cl_ofertado_pct (conteúdo local)
        """
        subdir = self._data_dir / self._subdir / "29_rodadas_licitacoes"
        filename = "ofertas-vencedoras-rodadas.csv" if apenas_vencedoras else "blocos-ofertados-rodadas.csv"
        path = subdir / filename
        self._check_file(path)

        df = read_anp_csv(path)
        df = self._clean_rodadas(df)

        if rodada is not None:
            if isinstance(rodada, int):
                rodada = [rodada]
            if "rodada" in df.columns:
                df = df[df["rodada"].isin(rodada)]

        df = self._filter_str_col(df, "bacia", bacia)
        return df.reset_index(drop=True)

    def blocos_ativos(
        self,
        bacia: str | list[str] | None = None,
        operador: str | list[str] | None = None,
        ano_mes: str | None = None,
    ) -> pd.DataFrame:
        """Blocos com fase exploratória ativa (DS24).

        Parameters
        ----------
        ano_mes:
            Competência no formato ``"AAAA-MM"``. Se None, carrega o arquivo
            mais recente disponível.
        """
        subdir = self._data_dir / self._subdir / "24_fase_exploracao"
        if not subdir.exists():
            raise FileNotFoundError(f"Diretório DS24 não encontrado: {subdir}")

        if ano_mes:
            y, m = ano_mes.split("-")
            pattern = f"blocos-sob-contrato-{y}-{m.zfill(2)}.csv"
            files = [subdir / pattern]
        else:
            files = sorted(subdir.glob("blocos-sob-contrato-*.csv"))

        if not files or not files[-1].exists():
            raise FileNotFoundError(
                "Arquivo de blocos ativos não encontrado. "
                "Baixe o DS24 via ANPDataLake.download()."
            )

        df = read_anp_csv(files[-1])
        df = self._clean_blocos(df)
        df = self._filter_str_col(df, "bacia", bacia)
        df = self._filter_str_col(df, "operador", operador)
        return df.reset_index(drop=True)

    def incidentes(
        self,
        operador: str | list[str] | None = None,
        uf: str | list[str] | None = None,
        localizacao: str | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Incidentes de segurança operacional em E&P (DS33).

        Carrega os 5 arquivos relacionais e faz join pelo ID do incidente.

        Returns
        -------
        pd.DataFrame
            Tabela principal (Incidentes.csv) com dados de feridos e
            classificações já integrados.
        """
        subdir = self._data_dir / self._subdir / "33_incidentes_seguranca_operacional"
        main_path = subdir / "Incidentes.csv"
        self._check_file(main_path)

        df = read_anp_csv(main_path)
        df = self._clean_incidentes(df)

        # join com feridos, se disponível
        feridos_path = subdir / "Incidentes-feridos.csv"
        if feridos_path.exists():
            try:
                feridos = read_anp_csv(feridos_path)
                id_col = self._find_id_col(feridos)
                if id_col:
                    feridos_agg = feridos.groupby(id_col).size().reset_index(name="n_feridos")
                    df = df.merge(feridos_agg, on=id_col, how="left")
                    df["n_feridos"] = df["n_feridos"].fillna(0).astype(int)
            except Exception:
                pass

        df = self._filter_str_col(df, "operador", operador)
        df = self._filter_str_col(df, "uf", uf)
        if localizacao and "localizacao" in df.columns:
            df = df[df["localizacao"].str.lower() == localizacao.lower()]
        if start and "data" in df.columns:
            df = df[df["data"] >= pd.Timestamp(start)]
        if end and "data" in df.columns:
            df = df[df["data"] <= pd.Timestamp(end)]

        return df.reset_index(drop=True)

    def previsao_investimentos(self) -> pd.DataFrame:
        """Previsão de atividades e CAPEX exploratório por operador (DS26)."""
        path = (
            self._data_dir / self._subdir
            / "26_previsao_atividades_exploratorias/previsao-investimentos-exploratorios.csv"
        )
        self._check_file(path)
        df = read_anp_csv(path)
        for col in df.columns:
            if "usd" in col.lower() or "investimento" in col.lower():
                df[col] = pd.to_numeric(df[col], errors="coerce")
        return df

    # ── Internos ───────────────────────────────────────────────────────────

    @staticmethod
    def _check_file(path: Path) -> None:
        if not path.exists():
            raise FileNotFoundError(
                f"Arquivo não encontrado: {path}\n"
                "Execute ANPDataLake.download() para baixar os dados."
            )

    def _clean_concessionarios(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Número do Contrato": "contrato", "Bloco": "bloco",
            "Rodada": "rodada", "Empresa": "empresa", "CNPJ": "cnpj",
            "Participação (%)": "participacao_pct", "Operador": "e_operador",
            "Fase Atual": "fase_atual", "Bacia": "bacia",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
        if "participacao_pct" in df.columns:
            df["participacao_pct"] = pd.to_numeric(df["participacao_pct"], errors="coerce")
        for col in ("bacia", "fase_atual"):
            if col in df.columns:
                df[col] = df[col].astype("category")
        return df

    def _clean_rodadas(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Rodada": "rodada", "Bloco": "bloco", "Bacia": "bacia",
            "Área (km²)": "area_km2",
            "Bônus de Assinatura (R$)": "bonus_rs",
            "Conteúdo Local (%)": "cl_ofertado_pct",
            "Empresa": "empresa",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
        for col in ("rodada", "area_km2", "bonus_rs", "cl_ofertado_pct"):
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        return df

    def _clean_blocos(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Competência": "competencia", "Número do Contrato": "contrato",
            "Bloco": "bloco", "Bacia": "bacia", "Operador": "operador",
            "Fase Exploratória": "fase", "Data de Vencimento": "vencimento",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
        for col in ("bacia", "operador", "fase"):
            if col in df.columns:
                df[col] = df[col].astype("category")
        return df

    def _clean_incidentes(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Operador": "operador", "Instalação": "instalacao",
            "Estado": "uf", "Localização": "localizacao",
            "Data": "data", "Tipo de Incidente": "tipo",
            "Descrição": "descricao",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
        if "data" in df.columns:
            df["data"] = pd.to_datetime(df["data"], errors="coerce")
        for col in ("operador", "uf", "localizacao", "tipo"):
            if col in df.columns:
                df[col] = df[col].astype("category")
        return df

    @staticmethod
    def _find_id_col(df: pd.DataFrame) -> str | None:
        for col in df.columns:
            if "id" in col.lower() and "incidente" in col.lower():
                return col
        return None
