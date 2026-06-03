"""Leitor para datasets de E&P — Exploração e Produção.

Cobre:
- DS23: Dados E&P / CDP — poços exploratórios, declarações de comercialidade
- DS24: Fase de Exploração (blocos ativos)
- DS25: Fase de Desenvolvimento de Produção (offshore/onshore)
- DS26: Previsão de Atividades Exploratórias (CAPEX)
- DS27: Blocos com Fase Exploratória Encerrada
- DS28: Relação de Concessionários
- DS29: Rodadas de Licitações
- DS30: Aditamentos de Conteúdo Local
- DS31: Fiscalização de Conteúdo Local
- DS33: Incidentes de Segurança Operacional
- DS39: Resultado de Poço (taxa de sucesso exploratório)

Exemplos
--------
>>> lake = ANPDataLake()
>>> df = lake.ep.concessionarios(pais_origem="Brasil")
>>> df = lake.ep.rodadas(rodada=17)
>>> df = lake.ep.incidentes(operador="PETROBRAS", start="2020-01")
>>> df = lake.ep.pocos_exploratorios(bacia="Campos")
>>> df = lake.ep.fase_desenvolvimento(modalidade="offshore")
>>> df = lake.ep.blocos_encerrados(bacia="Sergipe-Alagoas")
>>> df = lake.ep.taxa_sucesso_por_bacia()
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .base import BaseReader
from ..utils.io import read_anp_csv


class EPReader(BaseReader):
    """Leitor de dados de Exploração e Produção (E&P)."""

    _subdir = "03_exploracao_producao"

    def get(self, **kwargs) -> pd.DataFrame:
        """Wrapper genérico — retorna concessionários por padrão."""
        return self.concessionarios(**kwargs)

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

    def resultado_poco(
        self,
        bacia: str | list[str] | None = None,
        resultado: str | list[str] | None = None,
    ) -> pd.DataFrame:
        """Taxa de sucesso exploratório por poço e bacia (DS39).

        Parameters
        ----------
        bacia:
            Filtra por bacia sedimentar. Ex: ``"Campos"`` ou ``["Campos", "Santos"]``.
        resultado:
            Filtra por resultado. Valores típicos: ``"Seco"``,
            ``"Com indícios"`` ou ``"Descoberta comercial"``.

        Returns
        -------
        pd.DataFrame
            Colunas: poco, bacia, operador, resultado, data, profundidade_m
        """
        path = (
            self._data_dir / "05_dados_tecnicos"
            / "39_resultado_poco" / "resultado-poco.csv"
        )
        self._check_file(path)
        df = read_anp_csv(path)
        df = self._clean_resultado_poco(df)
        df = self._filter_str_col(df, "bacia", bacia)
        df = self._filter_str_col(df, "resultado", resultado)
        return df.reset_index(drop=True)

    def taxa_sucesso_por_bacia(self) -> pd.DataFrame:
        """Percentual de poços com descoberta comercial por bacia sedimentar (DS39).

        Útil como prior para estimar valor esperado de blocos inexplorados.

        Returns
        -------
        pd.DataFrame
            Colunas: bacia, total_pocos, descobertas, sucesso_pct
        """
        df = self.resultado_poco()
        if df.empty:
            return df
        tab = (
            df.groupby("bacia")["resultado"]
            .value_counts()
            .unstack(fill_value=0)
            .reset_index()
        )
        tab.columns.name = None
        descoberta_cols = [c for c in tab.columns if "descoberta" in str(c).lower() or "comercial" in str(c).lower()]
        tab["total_pocos"] = tab.drop(columns="bacia").sum(axis=1)
        tab["descobertas"] = tab[descoberta_cols].sum(axis=1) if descoberta_cols else 0
        tab["sucesso_pct"] = (tab["descobertas"] / tab["total_pocos"] * 100).round(1)
        return tab[["bacia", "total_pocos", "descobertas", "sucesso_pct"]].sort_values(
            "sucesso_pct", ascending=False
        ).reset_index(drop=True)

    def conteudo_local(
        self,
        operador: str | list[str] | None = None,
        tipo: str | None = None,
    ) -> pd.DataFrame:
        """Conformidade de conteúdo local: aditamentos (DS30) e fiscalização (DS31).

        Parameters
        ----------
        operador:
            Filtra por nome de operador.
        tipo:
            ``"aditamento"`` (DS30), ``"fiscalizacao"`` (DS31), ou None (ambos).

        Returns
        -------
        pd.DataFrame
            Colunas: operador, contrato, cl_obrigatorio_pct, cl_realizado_pct,
            gap_cl (positivo = abaixo da cota → risco de multa), tipo
        """
        dfs = []
        if tipo in (None, "aditamento"):
            p = (
                self._data_dir / self._subdir
                / "30_aditamento_conteudo_local" / "aditamento-conteudo-local.csv"
            )
            if p.exists():
                dfs.append(self._clean_conteudo_local(read_anp_csv(p), "aditamento"))

        if tipo in (None, "fiscalizacao"):
            for fname in ("desenvolvimento-offshore.csv", "desenvolvimento-terrestre.csv"):
                p = (
                    self._data_dir / self._subdir
                    / "31_fiscalizacao_conteudo_local" / fname
                )
                if p.exists():
                    dfs.append(self._clean_conteudo_local(read_anp_csv(p), "fiscalizacao"))

        if not dfs:
            raise FileNotFoundError(
                f"Arquivos de conteúdo local não encontrados em {self._data_dir / self._subdir}.\n"
                "Execute ANPDataLake.download() para baixar os dados."
            )
        out = pd.concat(dfs, ignore_index=True)
        return self._filter_str_col(out, "operador", operador)

    # ── DS23 — Dados E&P / CDP ────────────────────────────────────────────

    def pocos_exploratorios(
        self,
        bacia: str | list[str] | None = None,
        status: str | list[str] | None = None,
    ) -> pd.DataFrame:
        """Poços exploratórios ativos e concluídos — Sistema CDP (DS23).

        Returns
        -------
        pd.DataFrame
            Colunas: poco, bacia, operador, tipo, status, latitude, longitude,
            profundidade_m, data_inicio, data_conclusao
        """
        path = self._data_dir / self._subdir / "23_dados_ep_contratos" / "pocos-exploratorios.csv"
        self._check_file(path)
        df = read_anp_csv(path)
        df = self._clean_poco_cdp(df)
        df = self._filter_str_col(df, "bacia", bacia)
        df = self._filter_str_col(df, "status", status)
        return df.reset_index(drop=True)

    def declaracoes_comercialidade(
        self,
        bacia: str | list[str] | None = None,
        operador: str | list[str] | None = None,
    ) -> pd.DataFrame:
        """Declarações de Comercialidade (descobertas) — Sistema CDP (DS23).

        Returns
        -------
        pd.DataFrame
            Colunas: bloco, bacia, operador, data_declaracao, acumulacao, fluido
        """
        path = self._data_dir / self._subdir / "23_dados_ep_contratos" / "declaracoes-comercialidade.csv"
        self._check_file(path)
        df = read_anp_csv(path)
        rename = {
            "Bloco": "bloco", "Bacia": "bacia", "Operador": "operador",
            "Data da Declaração": "data_declaracao", "Data Declaração": "data_declaracao",
            "Acumulação": "acumulacao", "Fluido": "fluido",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
        if "data_declaracao" in df.columns:
            df["data_declaracao"] = pd.to_datetime(df["data_declaracao"], errors="coerce")
        for col in ("bacia", "operador", "fluido"):
            if col in df.columns:
                df[col] = df[col].astype("category")
        df = self._filter_str_col(df, "bacia", bacia)
        return self._filter_str_col(df, "operador", operador).reset_index(drop=True)

    # ── DS25 — Fase de Desenvolvimento de Produção ────────────────────────

    def fase_desenvolvimento(
        self,
        modalidade: str | None = None,
        bacia: str | list[str] | None = None,
        operador: str | list[str] | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Histórico de blocos/campos em fase de desenvolvimento (DS25).

        Parameters
        ----------
        modalidade:
            ``"offshore"`` | ``"onshore"`` | None (ambos).

        Returns
        -------
        pd.DataFrame
            Colunas: contrato, bloco, bacia, operador, modalidade, data_inicio,
            data_fim, situacao
        """
        base = self._data_dir / self._subdir / "25_fase_desenvolvimento_producao"
        files: dict[str, Path] = {}
        for fname in base.glob("*.csv") if base.exists() else []:
            if "offshore" in fname.name.lower():
                files["offshore"] = fname
            elif "onshore" in fname.name.lower():
                files["onshore"] = fname
            else:
                files.setdefault("outros", fname)

        if not files:
            raise FileNotFoundError(
                f"Arquivos DS25 não encontrados em {base}.\n"
                "Execute ANPDataLake.download() para baixar os dados."
            )

        mods = (
            {modalidade.lower(): files[modalidade.lower()]}
            if modalidade and modalidade.lower() in files
            else files
        )
        dfs = []
        for mod, path in mods.items():
            df = read_anp_csv(path)
            df = self._clean_fase_desenvolvimento(df)
            df["modalidade"] = mod
            dfs.append(df)

        out = pd.concat(dfs, ignore_index=True)
        out = self._filter_str_col(out, "bacia", bacia)
        out = self._filter_str_col(out, "operador", operador)
        if start or end:
            if "data_inicio" in out.columns:
                out = self._filter_periodo(out, "data_inicio", start, end)
        return out.reset_index(drop=True)

    # ── DS27 — Blocos com Fase Exploratória Encerrada ─────────────────────

    def blocos_encerrados(
        self,
        bacia: str | list[str] | None = None,
        rodada: int | list[int] | None = None,
    ) -> pd.DataFrame:
        """Blocos que tiveram a fase exploratória encerrada (DS27).

        Útil para análise retrospectiva de rodadas e benchmarking de IRR.

        Returns
        -------
        pd.DataFrame
            Colunas: bloco, bacia, rodada, empresa, area_km2, data_encerramento, motivo
        """
        path = self._data_dir / self._subdir / "27_blocos_fase_exploratoria_encerrada"
        files = list(path.glob("*.csv")) if path.exists() else []
        if not files:
            raise FileNotFoundError(
                f"Arquivo DS27 não encontrado em {path}.\n"
                "Execute ANPDataLake.download() para baixar os dados."
            )
        df = pd.concat([read_anp_csv(f) for f in files], ignore_index=True)
        rename = {
            "Bloco": "bloco", "Bacia": "bacia", "Rodada": "rodada",
            "Empresa": "empresa", "Área (km²)": "area_km2",
            "Data de Encerramento": "data_encerramento",
            "Data Encerramento": "data_encerramento",
            "Motivo": "motivo",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
        if "rodada" in df.columns:
            df["rodada"] = pd.to_numeric(df["rodada"], errors="coerce")
        if "area_km2" in df.columns:
            df["area_km2"] = pd.to_numeric(df["area_km2"], errors="coerce")
        if "data_encerramento" in df.columns:
            df["data_encerramento"] = pd.to_datetime(df["data_encerramento"], errors="coerce")
        for col in ("bacia", "empresa", "motivo"):
            if col in df.columns:
                df[col] = df[col].astype("category")

        df = self._filter_str_col(df, "bacia", bacia)
        if rodada is not None:
            rodadas = [rodada] if isinstance(rodada, int) else rodada
            df = df[df["rodada"].isin(rodadas)]
        return df.reset_index(drop=True)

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

    def _clean_resultado_poco(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Poço": "poco", "Nome do Poço": "poco",
            "Bacia Sedimentar": "bacia", "Bacia": "bacia",
            "Operador": "operador",
            "Resultado": "resultado",
            "Data de Conclusão": "data", "Data": "data",
            "Profundidade Total (m)": "profundidade_m",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
        if "data" in df.columns:
            df["data"] = pd.to_datetime(df["data"], errors="coerce")
        if "profundidade_m" in df.columns:
            df["profundidade_m"] = pd.to_numeric(df["profundidade_m"], errors="coerce")
        for col in ("bacia", "resultado", "operador"):
            if col in df.columns:
                df[col] = df[col].astype("category")
        return df

    def _clean_conteudo_local(self, df: pd.DataFrame, tipo: str) -> pd.DataFrame:
        rename = {
            "Operador": "operador",
            "Contrato": "contrato",
            "Percentual de CL Obrigatório (%)": "cl_obrigatorio_pct",
            "Percentual de CL Realizado (%)": "cl_realizado_pct",
            "Fase": "fase",
            "Etapa": "etapa",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
        for col in ("cl_obrigatorio_pct", "cl_realizado_pct"):
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        if "cl_obrigatorio_pct" in df.columns and "cl_realizado_pct" in df.columns:
            df["gap_cl"] = df["cl_obrigatorio_pct"] - df["cl_realizado_pct"].fillna(0)
        df["tipo"] = tipo
        return df

    def _clean_poco_cdp(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Poço": "poco", "Nome Poço": "poco",
            "Bacia": "bacia", "Bacia Sedimentar": "bacia",
            "Operador": "operador",
            "Tipo": "tipo", "Tipo de Poço": "tipo",
            "Situação": "status", "Status": "status",
            "Latitude": "latitude", "Longitude": "longitude",
            "Profundidade Total (m)": "profundidade_m",
            "Data de Início": "data_inicio", "Data Início": "data_inicio",
            "Data de Conclusão": "data_conclusao",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
        for col in ("latitude", "longitude", "profundidade_m"):
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        for col in ("data_inicio", "data_conclusao"):
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors="coerce")
        for col in ("bacia", "operador", "tipo", "status"):
            if col in df.columns:
                df[col] = df[col].astype("category")
        return df

    def _clean_fase_desenvolvimento(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Número do Contrato": "contrato", "Contrato": "contrato",
            "Bloco": "bloco", "Bacia": "bacia", "Operador": "operador",
            "Data de Início": "data_inicio", "Data Início": "data_inicio",
            "Data de Fim": "data_fim",
            "Situação": "situacao", "Status": "situacao",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
        for col in ("data_inicio", "data_fim"):
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors="coerce")
        for col in ("bacia", "operador", "situacao"):
            if col in df.columns:
                df[col] = df[col].astype("category")
        return df

    @staticmethod
    def _find_id_col(df: pd.DataFrame) -> str | None:
        for col in df.columns:
            if "id" in col.lower() and "incidente" in col.lower():
                return col
        return None
