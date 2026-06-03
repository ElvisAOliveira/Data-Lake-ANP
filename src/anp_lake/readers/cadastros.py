"""Leitor para datasets cadastrais da ANP (DS03, DS04, DS05, DS12).

DS03 — Cadastro de Revendedores Varejistas de Combustíveis Automotivos:
    Postos revendedores autorizados pela ANP em todo o Brasil.

DS04 — Cadastro de Revendas de GLP:
    Revendedores de Gás Liquefeito de Petróleo (GLP) regulados pela ANP.

DS05 — Pontos de Abastecimento Autorizados:
    Dados servidos via sistema SPA online; arquivo CSV pode não existir localmente.
    Acesse em: https://spa.anp.gov.br/

DS12 — Distribuidores de Combustíveis Líquidos:
    Distribuidores autorizados, contratos de cessão de espaço e agentes
    inutilizadores de botijões de GLP.

Exemplos
--------
>>> lake = ANPDataLake()
>>> df = lake.cadastros.revendedores(uf="SP", apenas_ativas=True)
>>> df = lake.cadastros.revendas_glp(uf="RJ", bandeira="ULTRAGAZ")
>>> df = lake.cadastros.distribuidores(produto="GASOLINA")
>>> df = lake.cadastros.inutilizadores_glp(uf="MG")
>>> resumo = lake.cadastros.resumo_mercado(uf="SP")
"""

from __future__ import annotations

import warnings
from pathlib import Path

import pandas as pd

from .base import BaseReader
from ..utils.io import read_anp_csv


# ── DS03 — Revendedores Varejistas ───────────────────────────────────────────

_REVENDEDORES_RENAME: dict[str, str] = {
    # CNPJ
    "CNPJ": "cnpj",
    # Razão Social / Empresa
    "Razão Social": "empresa",
    "Razao Social": "empresa",
    "RAZÃO SOCIAL": "empresa",
    "Razão social": "empresa",
    "Nome Empresarial": "empresa",
    # Nome Fantasia
    "Nome Fantasia": "nome_fantasia",
    "NOME FANTASIA": "nome_fantasia",
    # Bandeira
    "Bandeira": "bandeira",
    "BANDEIRA": "bandeira",
    # UF
    "UF": "uf",
    "Estado": "uf",
    "ESTADO": "uf",
    # Município
    "Município": "municipio",
    "Municipio": "municipio",
    "MUNICÍPIO": "municipio",
    # Logradouro
    "Logradouro": "logradouro",
    "LOGRADOURO": "logradouro",
    "Endereço": "logradouro",
    # Número
    "Número": "numero",
    "Numero": "numero",
    "NÚMERO": "numero",
    # CEP
    "CEP": "cep",
    # Situação
    "Situação": "situacao",
    "Situacao": "situacao",
    "SITUAÇÃO": "situacao",
    # Data Cadastro
    "Data Cadastro": "data_cadastro",
    "Data de Cadastro": "data_cadastro",
    "DATA CADASTRO": "data_cadastro",
    "Data Autorização": "data_cadastro",
    "Data de Autorização": "data_cadastro",
}

_REVENDEDORES_FINAL_COLS = [
    "cnpj", "empresa", "nome_fantasia", "bandeira",
    "uf", "municipio", "cep", "situacao", "data_cadastro",
]


# ── DS04 — Revendas de GLP ────────────────────────────────────────────────────

_REVENDAS_GLP_RENAME: dict[str, str] = {
    # CNPJ
    "CNPJ": "cnpj",
    # Razão Social / Empresa
    "Razão Social": "empresa",
    "Razao Social": "empresa",
    "RAZÃO SOCIAL": "empresa",
    "Razão social": "empresa",
    "Nome Empresarial": "empresa",
    # Nome Fantasia
    "Nome Fantasia": "nome_fantasia",
    "NOME FANTASIA": "nome_fantasia",
    # UF
    "UF": "uf",
    "Estado": "uf",
    "ESTADO": "uf",
    # Município
    "Município": "municipio",
    "Municipio": "municipio",
    "MUNICÍPIO": "municipio",
    # Bandeira
    "Bandeira": "bandeira",
    "BANDEIRA": "bandeira",
    # Situação
    "Situação": "situacao",
    "Situacao": "situacao",
    "SITUAÇÃO": "situacao",
}

_REVENDAS_GLP_FINAL_COLS = [
    "cnpj", "empresa", "nome_fantasia", "uf", "municipio", "bandeira", "situacao",
]


# ── DS05 — Pontos de Abastecimento Autorizados ────────────────────────────────

_PONTOS_RENAME: dict[str, str] = {
    # CNPJ
    "CNPJ": "cnpj",
    # Razão Social / Empresa
    "Razão Social": "empresa",
    "Razao Social": "empresa",
    "RAZÃO SOCIAL": "empresa",
    "Razão social": "empresa",
    # UF
    "UF": "uf",
    "Estado": "uf",
    "ESTADO": "uf",
    # Município
    "Município": "municipio",
    "Municipio": "municipio",
    "MUNICÍPIO": "municipio",
    # Tipo
    "Tipo": "tipo",
    "TIPO": "tipo",
    "Tipo de Ponto": "tipo",
    "Tipo Ponto": "tipo",
    # Modalidade
    "Modalidade": "modalidade",
    "MODALIDADE": "modalidade",
    # Situação
    "Situação": "situacao",
    "Situacao": "situacao",
    "SITUAÇÃO": "situacao",
}

_PONTOS_FINAL_COLS = [
    "cnpj", "empresa", "uf", "municipio", "tipo", "modalidade", "situacao",
]


# ── DS12 — Distribuidores de Combustíveis Líquidos ────────────────────────────

_DISTRIBUIDORES_RENAME: dict[str, str] = {
    # CNPJ
    "CNPJ": "cnpj",
    # Razão Social / Empresa
    "Razão Social": "empresa",
    "Razao Social": "empresa",
    "RAZÃO SOCIAL": "empresa",
    "Razão social": "empresa",
    "Nome Empresarial": "empresa",
    # UF
    "UF": "uf",
    "Estado": "uf",
    "ESTADO": "uf",
    # Município
    "Município": "municipio",
    "Municipio": "municipio",
    "MUNICÍPIO": "municipio",
    # Tipo Produto
    "Tipo Produto": "tipo_produto",
    "Tipo de Produto": "tipo_produto",
    "TIPO PRODUTO": "tipo_produto",
    "Produto": "tipo_produto",
    "PRODUTO": "tipo_produto",
    # Situação
    "Situação": "situacao",
    "Situacao": "situacao",
    "SITUAÇÃO": "situacao",
}

_DISTRIBUIDORES_FINAL_COLS = [
    "cnpj", "empresa", "uf", "municipio", "tipo_produto", "situacao",
]

_INUTILIZADORES_RENAME: dict[str, str] = {
    # CNPJ
    "CNPJ": "cnpj",
    # Razão Social / Empresa
    "Razão Social": "empresa",
    "Razao Social": "empresa",
    "RAZÃO SOCIAL": "empresa",
    "Razão social": "empresa",
    "Nome Empresarial": "empresa",
    # UF
    "UF": "uf",
    "Estado": "uf",
    "ESTADO": "uf",
    # Município
    "Município": "municipio",
    "Municipio": "municipio",
    "MUNICÍPIO": "municipio",
    # Situação
    "Situação": "situacao",
    "Situacao": "situacao",
    "SITUAÇÃO": "situacao",
}

_INUTILIZADORES_FINAL_COLS = [
    "cnpj", "empresa", "uf", "municipio", "situacao",
]


class CadastrosReader(BaseReader):
    """Leitor dos datasets cadastrais da ANP — DS03, DS04, DS05 e DS12.

    Cobre o registro de revendedores varejistas de combustíveis automotivos,
    revendas de GLP, pontos de abastecimento autorizados e distribuidores
    de combustíveis líquidos.

    Todos os datasets ficam em subdiretórios de ``01_precos_abastecimento``.
    """

    _subdir = "01_precos_abastecimento"

    # Subdiretórios relativos a _subdir
    _DS03_SUBDIR = "03_cadastro_revendedores_varejistas"
    _DS04_SUBDIR = "04_cadastro_revendas_glp"
    _DS05_SUBDIR = "05_pontos_abastecimento_autorizados"
    _DS12_SUBDIR = "12_distribuidores_combustiveis_liquidos"

    # Nomes de arquivo esperados (globs aplicados dentro do subdiretório)
    _DS03_GLOB = "*.csv"
    _DS04_GLOB = "*.csv"
    _DS05_GLOB = "*.csv"
    _DS12_DISTRIBUIDORES_GLOB = "planilha-aea-filiais*.csv"
    _DS12_CONTRATOS_GLOB = "ce-cr*.csv"
    _DS12_INUTILIZADORES_GLOB = "inutilizadores*.csv"

    # ── API pública ────────────────────────────────────────────────────────

    def get(self, **kwargs) -> pd.DataFrame:
        """Delega para revendedores(). Aceita os mesmos parâmetros.

        Parameters
        ----------
        **kwargs:
            Repassados para :meth:`revendedores`.

        Returns
        -------
        pd.DataFrame
            Ver :meth:`revendedores`.
        """
        return self.revendedores(**kwargs)

    def revendedores(
        self,
        uf: str | list[str] | None = None,
        municipio: str | list[str] | None = None,
        bandeira: str | list[str] | None = None,
        apenas_ativas: bool = False,
    ) -> pd.DataFrame:
        """Cadastro de revendedores varejistas de combustíveis automotivos (DS03).

        Lê o CSV do subdiretório ``03_cadastro_revendedores_varejistas``
        e retorna os postos revendedores autorizados pela ANP.

        Parameters
        ----------
        uf:
            Sigla(s) de estado. Ex: ``"SP"`` ou ``["SP", "RJ"]``.
        municipio:
            Nome(s) de município. Ex: ``"São Paulo"``.
        bandeira:
            Bandeira do posto. Ex: ``"PETROBRAS"``, ``"BRANCA"``.
        apenas_ativas:
            Se True, retorna somente empresas com situação ``"ATIVA"``.

        Returns
        -------
        pd.DataFrame
            Colunas: cnpj, empresa, nome_fantasia, bandeira, uf, municipio,
            cep, situacao, data_cadastro
        """
        ds03_dir = self._dataset_dir / self._DS03_SUBDIR
        files = self._collect_subdir_files(ds03_dir, "DS03 — Cadastro de Revendedores Varejistas")

        frames = []
        for path in files:
            try:
                df = read_anp_csv(path)
                df = self._clean_revendedores(df)
                frames.append(df)
            except Exception as exc:
                warnings.warn(f"Erro ao ler {path.name}: {exc}")

        if not frames:
            return pd.DataFrame(columns=_REVENDEDORES_FINAL_COLS)

        df = pd.concat(frames, ignore_index=True).drop_duplicates()

        df = self._filter_str_col(df, "uf", uf)
        df = self._filter_str_col(df, "municipio", municipio)
        df = self._filter_str_col(df, "bandeira", bandeira)

        if apenas_ativas and "situacao" in df.columns:
            df = df[df["situacao"].astype(str).str.upper() == "ATIVA"]

        return df.reset_index(drop=True)

    def revendas_glp(
        self,
        uf: str | list[str] | None = None,
        municipio: str | list[str] | None = None,
        bandeira: str | list[str] | None = None,
        apenas_ativas: bool = False,
    ) -> pd.DataFrame:
        """Cadastro de revendas de GLP (DS04).

        Lê o CSV do subdiretório ``04_cadastro_revendas_glp`` e retorna
        os revendedores de Gás Liquefeito de Petróleo regulados pela ANP.

        Parameters
        ----------
        uf:
            Sigla(s) de estado. Ex: ``"MG"``.
        municipio:
            Nome(s) de município.
        bandeira:
            Bandeira da revenda. Ex: ``"ULTRAGAZ"``, ``"LIQUIGÁS"``.
        apenas_ativas:
            Se True, retorna somente empresas com situação ``"ATIVA"``.

        Returns
        -------
        pd.DataFrame
            Colunas: cnpj, empresa, nome_fantasia, uf, municipio, bandeira, situacao
        """
        ds04_dir = self._dataset_dir / self._DS04_SUBDIR
        files = self._collect_subdir_files(ds04_dir, "DS04 — Cadastro de Revendas de GLP")

        frames = []
        for path in files:
            try:
                df = read_anp_csv(path)
                df = self._clean_revendas_glp(df)
                frames.append(df)
            except Exception as exc:
                warnings.warn(f"Erro ao ler {path.name}: {exc}")

        if not frames:
            return pd.DataFrame(columns=_REVENDAS_GLP_FINAL_COLS)

        df = pd.concat(frames, ignore_index=True).drop_duplicates()

        df = self._filter_str_col(df, "uf", uf)
        df = self._filter_str_col(df, "municipio", municipio)
        df = self._filter_str_col(df, "bandeira", bandeira)

        if apenas_ativas and "situacao" in df.columns:
            df = df[df["situacao"].astype(str).str.upper() == "ATIVA"]

        return df.reset_index(drop=True)

    def pontos_abastecimento(
        self,
        uf: str | list[str] | None = None,
        tipo: str | list[str] | None = None,
    ) -> pd.DataFrame:
        """Pontos de abastecimento autorizados (DS05).

        Lê o CSV do subdiretório ``05_pontos_abastecimento_autorizados``.

        .. note::
            A partir de maio/2024 os dados operacionais são servidos via sistema
            interativo (SPA). Se o arquivo local não existir, este método levanta
            ``FileNotFoundError`` com instrução para acesso online.

        Parameters
        ----------
        uf:
            Sigla(s) de estado. Ex: ``"BA"``.
        tipo:
            Tipo do ponto de abastecimento. Ex: ``"POSTO"``, ``"AVIAÇÃO"``.

        Returns
        -------
        pd.DataFrame
            Colunas: cnpj, empresa, uf, municipio, tipo, modalidade, situacao

        Raises
        ------
        FileNotFoundError
            Se nenhum arquivo CSV estiver disponível localmente.
        """
        ds05_dir = self._dataset_dir / self._DS05_SUBDIR

        if not ds05_dir.exists():
            raise FileNotFoundError(
                f"Diretório não encontrado: {ds05_dir}\n"
                "DS05 — Pontos de Abastecimento Autorizados é servido via sistema\n"
                "interativo (SPA) desde maio/2024. Acesse online em:\n"
                "  https://spa.anp.gov.br/"
            )

        files = sorted(ds05_dir.rglob(self._DS05_GLOB))
        if not files:
            raise FileNotFoundError(
                f"Nenhum arquivo CSV encontrado em {ds05_dir}.\n"
                "DS05 — Pontos de Abastecimento Autorizados é servido via sistema\n"
                "interativo (SPA) desde maio/2024. Acesse online em:\n"
                "  https://spa.anp.gov.br/"
            )

        frames = []
        for path in files:
            try:
                df = read_anp_csv(path)
                df = self._clean_pontos(df)
                frames.append(df)
            except Exception as exc:
                warnings.warn(f"Erro ao ler {path.name}: {exc}")

        if not frames:
            return pd.DataFrame(columns=_PONTOS_FINAL_COLS)

        df = pd.concat(frames, ignore_index=True).drop_duplicates()

        df = self._filter_str_col(df, "uf", uf)
        df = self._filter_str_col(df, "tipo", tipo)

        return df.reset_index(drop=True)

    def distribuidores(
        self,
        uf: str | list[str] | None = None,
        produto: str | list[str] | None = None,
    ) -> pd.DataFrame:
        """Distribuidores de combustíveis líquidos autorizados (DS12).

        Lê o arquivo ``planilha-aea-filiais*.csv`` do subdiretório
        ``12_distribuidores_combustiveis_liquidos``.

        Parameters
        ----------
        uf:
            Sigla(s) de estado. Ex: ``"RS"``.
        produto:
            Tipo de produto/combustível. Ex: ``"GASOLINA"``, ``"DIESEL"``.

        Returns
        -------
        pd.DataFrame
            Colunas: cnpj, empresa, uf, municipio, tipo_produto, situacao
        """
        ds12_dir = self._dataset_dir / self._DS12_SUBDIR
        files = self._collect_subdir_files_glob(
            ds12_dir,
            self._DS12_DISTRIBUIDORES_GLOB,
            fallback_glob="*.csv",
            dataset_label="DS12 — Distribuidores de Combustíveis Líquidos",
            exclude_globs=[self._DS12_CONTRATOS_GLOB, self._DS12_INUTILIZADORES_GLOB],
        )

        frames = []
        for path in files:
            try:
                df = read_anp_csv(path)
                df = self._clean_distribuidores(df)
                frames.append(df)
            except Exception as exc:
                warnings.warn(f"Erro ao ler {path.name}: {exc}")

        if not frames:
            return pd.DataFrame(columns=_DISTRIBUIDORES_FINAL_COLS)

        df = pd.concat(frames, ignore_index=True).drop_duplicates()

        df = self._filter_str_col(df, "uf", uf)
        df = self._filter_str_col(df, "tipo_produto", produto)

        return df.reset_index(drop=True)

    def contratos_cessao(self) -> pd.DataFrame:
        """Contratos de cessão de espaço ou carregamento homologados pela ANP (DS12).

        Lê o arquivo ``ce-cr*.csv`` do subdiretório
        ``12_distribuidores_combustiveis_liquidos`` e retorna um DataFrame
        limpo com todas as colunas disponíveis.

        Returns
        -------
        pd.DataFrame
            DataFrame com os dados brutos normalizados dos contratos.
        """
        ds12_dir = self._dataset_dir / self._DS12_SUBDIR
        files = self._collect_subdir_files_glob(
            ds12_dir,
            self._DS12_CONTRATOS_GLOB,
            fallback_glob=None,
            dataset_label="DS12 — Contratos de Cessão de Espaço",
        )

        frames = []
        for path in files:
            try:
                df = read_anp_csv(path)
                df = self._clean_generic_text(df)
                frames.append(df)
            except Exception as exc:
                warnings.warn(f"Erro ao ler {path.name}: {exc}")

        if not frames:
            return pd.DataFrame()

        return pd.concat(frames, ignore_index=True).drop_duplicates().reset_index(drop=True)

    def inutilizadores_glp(
        self,
        uf: str | list[str] | None = None,
    ) -> pd.DataFrame:
        """Agentes inutilizadores de botijões de GLP cadastrados pela ANP (DS12).

        Lê o arquivo ``inutilizadores*.csv`` do subdiretório
        ``12_distribuidores_combustiveis_liquidos``.

        Parameters
        ----------
        uf:
            Sigla(s) de estado. Ex: ``"CE"``.

        Returns
        -------
        pd.DataFrame
            Colunas: cnpj, empresa, uf, municipio, situacao
        """
        ds12_dir = self._dataset_dir / self._DS12_SUBDIR
        files = self._collect_subdir_files_glob(
            ds12_dir,
            self._DS12_INUTILIZADORES_GLOB,
            fallback_glob=None,
            dataset_label="DS12 — Agentes Inutilizadores de Botijões de GLP",
        )

        frames = []
        for path in files:
            try:
                df = read_anp_csv(path)
                df = self._clean_inutilizadores(df)
                frames.append(df)
            except Exception as exc:
                warnings.warn(f"Erro ao ler {path.name}: {exc}")

        if not frames:
            return pd.DataFrame(columns=_INUTILIZADORES_FINAL_COLS)

        df = pd.concat(frames, ignore_index=True).drop_duplicates()
        df = self._filter_str_col(df, "uf", uf)

        return df.reset_index(drop=True)

    def resumo_mercado(
        self,
        uf: str | list[str] | None = None,
    ) -> pd.DataFrame:
        """Resumo da estrutura de mercado de abastecimento por UF.

        Combina dados de DS03, DS04 e DS12 para fornecer uma visão consolidada
        do número de agentes ativos no mercado, útil para análise regulatória
        e de concorrência.

        Parameters
        ----------
        uf:
            Sigla(s) de estado. Se None, agrega todos os estados.

        Returns
        -------
        pd.DataFrame
            Colunas: uf, n_revendedores_ativos, n_revendas_glp_ativas,
            n_distribuidores
            Ordenado por uf.
        """
        # DS03 — revendedores ativos
        try:
            df_rev = self.revendedores(uf=uf, apenas_ativas=True)
        except FileNotFoundError:
            df_rev = pd.DataFrame(columns=["uf"])

        # DS04 — revendas GLP ativas
        try:
            df_glp = self.revendas_glp(uf=uf, apenas_ativas=True)
        except FileNotFoundError:
            df_glp = pd.DataFrame(columns=["uf"])

        # DS12 — distribuidores (sem filtro de situação — nem sempre presente)
        try:
            df_dist = self.distribuidores(uf=uf)
        except FileNotFoundError:
            df_dist = pd.DataFrame(columns=["uf"])

        # Conta por UF
        def _count_by_uf(df: pd.DataFrame, col_name: str) -> pd.DataFrame:
            if df.empty or "uf" not in df.columns:
                return pd.DataFrame(columns=["uf", col_name])
            return (
                df.groupby("uf", observed=True)
                .size()
                .reset_index(name=col_name)
            )

        rev_counts = _count_by_uf(df_rev, "n_revendedores_ativos")
        glp_counts = _count_by_uf(df_glp, "n_revendas_glp_ativas")
        dist_counts = _count_by_uf(df_dist, "n_distribuidores")

        # Determina conjunto de UFs
        all_ufs: set[str] = set()
        for counts in (rev_counts, glp_counts, dist_counts):
            if "uf" in counts.columns:
                all_ufs.update(counts["uf"].dropna().astype(str))

        if not all_ufs:
            return pd.DataFrame(
                columns=[
                    "uf",
                    "n_revendedores_ativos",
                    "n_revendas_glp_ativas",
                    "n_distribuidores",
                ]
            )

        base = pd.DataFrame({"uf": sorted(all_ufs)})
        result = (
            base
            .merge(rev_counts, on="uf", how="left")
            .merge(glp_counts, on="uf", how="left")
            .merge(dist_counts, on="uf", how="left")
        )

        for col in ("n_revendedores_ativos", "n_revendas_glp_ativas", "n_distribuidores"):
            result[col] = result[col].fillna(0).astype(int)

        result["uf"] = result["uf"].astype("category")

        return result.sort_values("uf").reset_index(drop=True)

    # ── list_files override ────────────────────────────────────────────────

    def list_files(
        self,
        extensions: tuple[str, ...] = (".csv", ".zip"),
    ) -> list[Path]:
        """Lista arquivos disponíveis nos quatro subdiretórios (DS03–DS05, DS12).

        Sobrescreve o comportamento padrão do :class:`BaseReader` para varrer
        ``03_cadastro_revendedores_varejistas``, ``04_cadastro_revendas_glp``,
        ``05_pontos_abastecimento_autorizados`` e
        ``12_distribuidores_combustiveis_liquidos``.
        """
        found: list[Path] = []
        for subdir in (
            self._DS03_SUBDIR,
            self._DS04_SUBDIR,
            self._DS05_SUBDIR,
            self._DS12_SUBDIR,
        ):
            target = self._dataset_dir / subdir
            if target.exists():
                for ext in extensions:
                    found.extend(sorted(target.rglob(f"*{ext}")))
        return sorted(set(found))

    # ── Helpers internos ───────────────────────────────────────────────────

    def _collect_subdir_files(
        self,
        directory: Path,
        dataset_label: str,
    ) -> list[Path]:
        """Coleta arquivos de dados de um subdiretório; levanta FileNotFoundError se vazio."""
        if not directory.exists():
            raise FileNotFoundError(
                f"Diretório não encontrado: {directory}\n"
                f"Execute ANPDataLake.download() para baixar os dados de {dataset_label}."
            )
        files = sorted(
            p for ext in ("*.csv", "*.xlsx", "*.xls")
            for p in directory.rglob(ext)
        )
        if not files:
            raise FileNotFoundError(
                f"Nenhum arquivo de dados encontrado em {directory}.\n"
                f"Execute ANPDataLake.download() para baixar os dados de {dataset_label}."
            )
        return files

    def _collect_subdir_files_glob(
        self,
        directory: Path,
        pattern: str,
        fallback_glob: str | None,
        dataset_label: str,
        exclude_globs: list[str] | None = None,
    ) -> list[Path]:
        """Coleta arquivos por glob dentro de um subdiretório.

        Tenta primeiro o *pattern* principal; se não encontrar e
        *fallback_glob* for fornecido, tenta o fallback excluindo os padrões
        listados em *exclude_globs*.
        """
        if not directory.exists():
            raise FileNotFoundError(
                f"Diretório não encontrado: {directory}\n"
                f"Execute ANPDataLake.download() para baixar os dados de {dataset_label}."
            )

        files = sorted(directory.glob(pattern))

        if not files and fallback_glob is not None:
            all_files = sorted(directory.glob(fallback_glob))
            exclude_names: set[str] = set()
            if exclude_globs:
                for excl in exclude_globs:
                    for p in directory.glob(excl):
                        exclude_names.add(p.name)
            files = [f for f in all_files if f.name not in exclude_names]

        if not files:
            raise FileNotFoundError(
                f"Nenhum arquivo correspondendo a '{pattern}' encontrado em {directory}.\n"
                f"Execute ANPDataLake.download() para baixar os dados de {dataset_label}."
            )
        return files

    # ── Limpeza — DS03 ────────────────────────────────────────────────────

    def _clean_revendedores(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normaliza DataFrame bruto de revendedores varejistas (DS03)."""
        df = df.rename(
            columns={k: v for k, v in _REVENDEDORES_RENAME.items() if k in df.columns}
        )

        for col in _REVENDEDORES_FINAL_COLS:
            if col not in df.columns:
                df[col] = pd.NA

        # Texto genérico — strip + preserve case
        for col in ("cnpj", "empresa", "nome_fantasia", "cep", "logradouro", "numero"):
            if col in df.columns:
                df[col] = (
                    df[col].astype(str).str.strip()
                    .replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})
                )

        # UF: 2 chars uppercase + category
        if "uf" in df.columns:
            df["uf"] = (
                df["uf"].astype(str).str.strip().str.upper().str[:2]
                .replace({"NA": pd.NA, "NAN": pd.NA, "NO": pd.NA, "": pd.NA})
                .astype("category")
            )

        # Município — strip
        if "municipio" in df.columns:
            df["municipio"] = (
                df["municipio"].astype(str).str.strip()
                .replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})
            )

        # Bandeira — uppercase + category
        if "bandeira" in df.columns:
            df["bandeira"] = (
                df["bandeira"].astype(str).str.strip().str.upper()
                .replace({"NAN": pd.NA, "NONE": pd.NA, "": pd.NA})
                .astype("category")
            )

        # Situação — normaliza para ATIVA/INATIVA + category
        if "situacao" in df.columns:
            df["situacao"] = (
                df["situacao"].astype(str).str.strip().str.upper()
                .replace({"NAN": pd.NA, "NONE": pd.NA, "": pd.NA})
                .astype("category")
            )

        # Data de cadastro
        if "data_cadastro" in df.columns:
            df["data_cadastro"] = pd.to_datetime(
                df["data_cadastro"], dayfirst=True, errors="coerce"
            )

        return df[_REVENDEDORES_FINAL_COLS]

    # ── Limpeza — DS04 ────────────────────────────────────────────────────

    def _clean_revendas_glp(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normaliza DataFrame bruto de revendas de GLP (DS04)."""
        df = df.rename(
            columns={k: v for k, v in _REVENDAS_GLP_RENAME.items() if k in df.columns}
        )

        for col in _REVENDAS_GLP_FINAL_COLS:
            if col not in df.columns:
                df[col] = pd.NA

        for col in ("cnpj", "empresa", "nome_fantasia"):
            if col in df.columns:
                df[col] = (
                    df[col].astype(str).str.strip()
                    .replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})
                )

        if "uf" in df.columns:
            df["uf"] = (
                df["uf"].astype(str).str.strip().str.upper().str[:2]
                .replace({"NA": pd.NA, "NAN": pd.NA, "NO": pd.NA, "": pd.NA})
                .astype("category")
            )

        if "municipio" in df.columns:
            df["municipio"] = (
                df["municipio"].astype(str).str.strip()
                .replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})
            )

        if "bandeira" in df.columns:
            df["bandeira"] = (
                df["bandeira"].astype(str).str.strip().str.upper()
                .replace({"NAN": pd.NA, "NONE": pd.NA, "": pd.NA})
                .astype("category")
            )

        if "situacao" in df.columns:
            df["situacao"] = (
                df["situacao"].astype(str).str.strip().str.upper()
                .replace({"NAN": pd.NA, "NONE": pd.NA, "": pd.NA})
                .astype("category")
            )

        return df[_REVENDAS_GLP_FINAL_COLS]

    # ── Limpeza — DS05 ────────────────────────────────────────────────────

    def _clean_pontos(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normaliza DataFrame bruto de pontos de abastecimento (DS05)."""
        df = df.rename(
            columns={k: v for k, v in _PONTOS_RENAME.items() if k in df.columns}
        )

        for col in _PONTOS_FINAL_COLS:
            if col not in df.columns:
                df[col] = pd.NA

        for col in ("cnpj", "empresa"):
            if col in df.columns:
                df[col] = (
                    df[col].astype(str).str.strip()
                    .replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})
                )

        if "uf" in df.columns:
            df["uf"] = (
                df["uf"].astype(str).str.strip().str.upper().str[:2]
                .replace({"NA": pd.NA, "NAN": pd.NA, "NO": pd.NA, "": pd.NA})
                .astype("category")
            )

        if "municipio" in df.columns:
            df["municipio"] = (
                df["municipio"].astype(str).str.strip()
                .replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})
            )

        for col in ("tipo", "modalidade", "situacao"):
            if col in df.columns:
                df[col] = (
                    df[col].astype(str).str.strip().str.upper()
                    .replace({"NAN": pd.NA, "NONE": pd.NA, "": pd.NA})
                    .astype("category")
                )

        return df[_PONTOS_FINAL_COLS]

    # ── Limpeza — DS12 ────────────────────────────────────────────────────

    def _clean_distribuidores(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normaliza DataFrame bruto de distribuidores (DS12)."""
        df = df.rename(
            columns={k: v for k, v in _DISTRIBUIDORES_RENAME.items() if k in df.columns}
        )

        for col in _DISTRIBUIDORES_FINAL_COLS:
            if col not in df.columns:
                df[col] = pd.NA

        for col in ("cnpj", "empresa"):
            if col in df.columns:
                df[col] = (
                    df[col].astype(str).str.strip()
                    .replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})
                )

        if "uf" in df.columns:
            df["uf"] = (
                df["uf"].astype(str).str.strip().str.upper().str[:2]
                .replace({"NA": pd.NA, "NAN": pd.NA, "NO": pd.NA, "": pd.NA})
                .astype("category")
            )

        if "municipio" in df.columns:
            df["municipio"] = (
                df["municipio"].astype(str).str.strip()
                .replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})
            )

        if "tipo_produto" in df.columns:
            df["tipo_produto"] = (
                df["tipo_produto"].astype(str).str.strip().str.upper()
                .replace({"NAN": pd.NA, "NONE": pd.NA, "": pd.NA})
                .astype("category")
            )

        if "situacao" in df.columns:
            df["situacao"] = (
                df["situacao"].astype(str).str.strip().str.upper()
                .replace({"NAN": pd.NA, "NONE": pd.NA, "": pd.NA})
                .astype("category")
            )

        return df[_DISTRIBUIDORES_FINAL_COLS]

    def _clean_inutilizadores(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normaliza DataFrame bruto de agentes inutilizadores de GLP (DS12)."""
        df = df.rename(
            columns={k: v for k, v in _INUTILIZADORES_RENAME.items() if k in df.columns}
        )

        for col in _INUTILIZADORES_FINAL_COLS:
            if col not in df.columns:
                df[col] = pd.NA

        for col in ("cnpj", "empresa"):
            if col in df.columns:
                df[col] = (
                    df[col].astype(str).str.strip()
                    .replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})
                )

        if "uf" in df.columns:
            df["uf"] = (
                df["uf"].astype(str).str.strip().str.upper().str[:2]
                .replace({"NA": pd.NA, "NAN": pd.NA, "NO": pd.NA, "": pd.NA})
                .astype("category")
            )

        if "municipio" in df.columns:
            df["municipio"] = (
                df["municipio"].astype(str).str.strip()
                .replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})
            )

        if "situacao" in df.columns:
            df["situacao"] = (
                df["situacao"].astype(str).str.strip().str.upper()
                .replace({"NAN": pd.NA, "NONE": pd.NA, "": pd.NA})
                .astype("category")
            )

        return df[_INUTILIZADORES_FINAL_COLS]

    def _clean_generic_text(self, df: pd.DataFrame) -> pd.DataFrame:
        """Limpeza genérica de texto: strip em todas as colunas string."""
        for col in df.select_dtypes(include="object").columns:
            df[col] = (
                df[col].astype(str).str.strip()
                .replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})
            )
        return df
