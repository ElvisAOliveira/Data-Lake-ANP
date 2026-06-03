"""Leitor para DS40, DS41 e DS42 — P&D, Prestadores de Serviços e Anuário Estatístico.

DS40 — Pesquisa, Desenvolvimento e Inovação (PD&I):
    Obrigações de investimento das empresas petrolíferas, programa PRH-ANP,
    unidades de pesquisa credenciadas e projetos por regulamento técnico.

DS41 — Prestadores de Serviços de Apoio Administrativo:
    Terceiros prestadores de serviços contratados pela ANP em todas as suas
    unidades (RJ, Brasília e regionais).

DS42 — Anuário Estatístico Brasileiro do Petróleo, Gás Natural e Biocombustíveis:
    Publicação anual em janela móvel de 10 anos cobrindo reservas, exploração,
    produção, refino, biocombustíveis, abastecimento, gás natural e comércio
    exterior (edições 2018–2025).

Exemplos
--------
>>> lake = ANPDataLake()
>>> df = lake.pesquisa.obrigacoes_pdi(empresa="PETROBRAS")
>>> df = lake.pesquisa.unidades_pesquisa(uf="RJ")
>>> df = lake.pesquisa.prestadores_servicos(situacao="Vigente")
>>> df = lake.pesquisa.anuario_listagem()
>>> df = lake.pesquisa.anuario_tabela(edicao=2025, tabela="producao")
>>> df = lake.pesquisa.investimento_pdi_por_empresa()
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pandas as pd

from .base import BaseReader
from ..utils.io import read_anp_csv, read_anp_xlsx

# ── Constantes de subdiretório ────────────────────────────────────────────────

_DS40_SUBDIR = "40_pesquisa_desenvolvimento_inovacao"
_DS41_SUBDIR = "41_prestadores_servicos_apoio"
_DS42_SUBDIR = "42_anuario_estatistico"

# ── Mapeamentos de renomeação — DS40 obrigações ───────────────────────────────

_PDI_RENAME: dict[str, str] = {
    # Empresa
    "Empresa": "empresa",
    "EMPRESA": "empresa",
    "Razão Social": "empresa",
    "Razao Social": "empresa",
    # CNPJ
    "CNPJ": "cnpj",
    # Ano
    "Ano": "ano",
    "ANO": "ano",
    "Ano de Referência": "ano",
    "Ano Referencia": "ano",
    # Receita Bruta
    "Receita Bruta (R$)": "receita_bruta_rs",
    "Receita Bruta": "receita_bruta_rs",
    "RECEITA BRUTA (R$)": "receita_bruta_rs",
    # Obrigação %
    "Obrigação (%)": "obrigacao_pct",
    "Obrigacao (%)": "obrigacao_pct",
    "Percentual de Obrigação (%)": "obrigacao_pct",
    "Percentual Obrigação (%)": "obrigacao_pct",
    "% Obrigação": "obrigacao_pct",
    # Valor Obrigatório
    "Valor Obrigatório (R$)": "valor_obrigatorio_rs",
    "Valor Obrigatorio (R$)": "valor_obrigatorio_rs",
    "VALOR OBRIGATÓRIO (R$)": "valor_obrigatorio_rs",
    "Valor de Investimento Obrigatório (R$)": "valor_obrigatorio_rs",
    # Valor Investido
    "Valor Investido (R$)": "valor_investido_rs",
    "VALOR INVESTIDO (R$)": "valor_investido_rs",
    "Total Investido (R$)": "valor_investido_rs",
    # Superávit/Déficit
    "Superávit/Déficit (R$)": "superavit_deficit_rs",
    "Superavit/Deficit (R$)": "superavit_deficit_rs",
    "SUPERÁVIT/DÉFICIT (R$)": "superavit_deficit_rs",
    "Saldo (R$)": "superavit_deficit_rs",
}

_PDI_FINAL_COLS = [
    "empresa", "cnpj", "ano",
    "receita_bruta_rs", "obrigacao_pct",
    "valor_obrigatorio_rs", "valor_investido_rs", "superavit_deficit_rs",
]

# ── Mapeamentos de renomeação — DS40 unidades credenciadas ────────────────────

_UNIDADES_RENAME: dict[str, str] = {
    # Instituição
    "Instituição": "instituicao",
    "Instituicao": "instituicao",
    "Nome da Instituição": "instituicao",
    "Nome": "instituicao",
    # Sigla
    "Sigla": "sigla",
    "SIGLA": "sigla",
    # UF
    "UF": "uf",
    "Estado": "uf",
    # Tipo
    "Tipo": "tipo",
    "TIPO": "tipo",
    "Tipo de Instituição": "tipo",
    "Tipo de Instituicao": "tipo",
    # Áreas Temáticas
    "Áreas Temáticas": "areas_tematicas",
    "Areas Tematicas": "areas_tematicas",
    "Área Temática": "areas_tematicas",
    "Area Tematica": "areas_tematicas",
    "Linhas de Pesquisa": "areas_tematicas",
    # Data de Credenciamento
    "Data de Credenciamento": "credenciamento_data",
    "Data Credenciamento": "credenciamento_data",
    "Credenciamento": "credenciamento_data",
    "Data": "credenciamento_data",
}

_UNIDADES_FINAL_COLS = [
    "instituicao", "sigla", "uf", "tipo",
    "areas_tematicas", "credenciamento_data",
]

# ── Mapeamentos de renomeação — DS41 prestadores ──────────────────────────────

_PRESTADORES_RENAME: dict[str, str] = {
    # CNPJ
    "CNPJ": "cnpj",
    # Empresa / Razão Social
    "Razão Social": "empresa",
    "Razao Social": "empresa",
    "RAZÃO SOCIAL": "empresa",
    "Empresa": "empresa",
    "Nome": "empresa",
    # Objeto
    "Objeto do Contrato": "objeto",
    "Objeto": "objeto",
    "OBJETO": "objeto",
    "Descrição do Objeto": "objeto",
    # Valor
    "Valor (R$)": "valor_rs",
    "Valor": "valor_rs",
    "VALOR (R$)": "valor_rs",
    "Valor Global (R$)": "valor_rs",
    # Vigência Início
    "Vigência Início": "vigencia_inicio",
    "Vigencia Inicio": "vigencia_inicio",
    "Início da Vigência": "vigencia_inicio",
    "Data Início": "vigencia_inicio",
    "Data de Início": "vigencia_inicio",
    # Vigência Fim
    "Vigência Fim": "vigencia_fim",
    "Vigencia Fim": "vigencia_fim",
    "Fim da Vigência": "vigencia_fim",
    "Data Fim": "vigencia_fim",
    "Data de Término": "vigencia_fim",
    # Situação
    "Situação": "situacao",
    "Situacao": "situacao",
    "SITUAÇÃO": "situacao",
    "Status": "situacao",
}

_PRESTADORES_FINAL_COLS = [
    "cnpj", "empresa", "objeto",
    "valor_rs", "vigencia_inicio", "vigencia_fim", "situacao",
]

# ── Mapa de período por edição (do catálogo) ──────────────────────────────────

_ANUARIO_PERIODOS: dict[int, str] = {
    2025: "2015-2024",
    2024: "2014-2023",
    2023: "2013-2022",
    2022: "2012-2021",
    2021: "2011-2020",
    2020: "2010-2019",
    2019: "2009-2018",
    2018: "2008-2017",
}


class PesquisaReader(BaseReader):
    """Leitor de P&D, prestadores de serviços e anuário estatístico (DS40, DS41, DS42).

    Agrega dados de obrigações de investimento em PD&I, unidades de pesquisa
    credenciadas pela ANP, prestadores de serviços de apoio administrativo e
    o Anuário Estatístico Brasileiro do Petróleo, Gás Natural e Biocombustíveis.
    """

    _subdir = "06_pesquisa_desenvolvimento"

    # ── Propriedades de diretório ──────────────────────────────────────────

    @property
    def _dir_ds40(self) -> Path:
        return self._dataset_dir / _DS40_SUBDIR

    @property
    def _dir_ds41(self) -> Path:
        return self._dataset_dir / _DS41_SUBDIR

    @property
    def _dir_ds42(self) -> Path:
        return self._dataset_dir / _DS42_SUBDIR

    # ── API pública ────────────────────────────────────────────────────────

    def get(self, **kwargs) -> pd.DataFrame:
        """Delega para obrigacoes_pdi(). Aceita os mesmos parâmetros.

        Parameters
        ----------
        **kwargs:
            Repassados para :meth:`obrigacoes_pdi`.

        Returns
        -------
        pd.DataFrame
            Ver :meth:`obrigacoes_pdi`.
        """
        return self.obrigacoes_pdi(**kwargs)

    def obrigacoes_pdi(
        self,
        empresa: str | list[str] | None = None,
        start: int | str | None = None,
        end: int | str | None = None,
    ) -> pd.DataFrame:
        """Obrigações e investimentos em PD&I por empresa (DS40).

        Lê ``obrigacoes-investimento-pdi.csv`` (ou variantes de nome) do
        subdiretório ``40_pesquisa_desenvolvimento_inovacao``.

        Parameters
        ----------
        empresa:
            Razão social da empresa. Ex: ``"PETROBRAS"`` ou
            ``["PETROBRAS", "SHELL"]``. Comparação case-insensitive.
        start:
            Ano de início (inclusive). Ex: ``2018`` ou ``"2018"``.
        end:
            Ano de fim (inclusive). Ex: ``2023`` ou ``"2023"``.

        Returns
        -------
        pd.DataFrame
            Colunas: empresa, cnpj, ano, receita_bruta_rs, obrigacao_pct,
            valor_obrigatorio_rs, valor_investido_rs, superavit_deficit_rs
        """
        path = self._find_file(
            self._dir_ds40,
            patterns=("obrigacoes-investimento-pdi*.csv", "obrigacoes*.csv"),
            dataset_label="DS40 — Obrigações PD&I",
        )
        df = read_anp_csv(path)
        df = self._clean_pdi(df)

        df = self._filter_str_col(df, "empresa", empresa)

        if start is not None and "ano" in df.columns:
            df = df[df["ano"] >= int(start)]
        if end is not None and "ano" in df.columns:
            df = df[df["ano"] <= int(end)]

        return df.reset_index(drop=True)

    def unidades_pesquisa(
        self,
        uf: str | list[str] | None = None,
        tipo: str | list[str] | None = None,
    ) -> pd.DataFrame:
        """Unidades de pesquisa credenciadas pela ANP (DS40).

        Lê ``unidades-pesquisa-credenciadas.csv`` do subdiretório
        ``40_pesquisa_desenvolvimento_inovacao``.

        Parameters
        ----------
        uf:
            Sigla(s) de estado. Ex: ``"RJ"`` ou ``["RJ", "SP"]``.
        tipo:
            Tipo de instituição. Ex: ``"Universidade"`` ou ``"Instituto"``.

        Returns
        -------
        pd.DataFrame
            Colunas: instituicao, sigla, uf, tipo, areas_tematicas,
            credenciamento_data
        """
        path = self._find_file(
            self._dir_ds40,
            patterns=("unidades-pesquisa-credenciadas*.csv", "unidades*.csv"),
            dataset_label="DS40 — Unidades de Pesquisa Credenciadas",
        )
        df = read_anp_csv(path)
        df = self._clean_unidades(df)

        df = self._filter_str_col(df, "uf", uf)
        df = self._filter_str_col(df, "tipo", tipo)

        return df.reset_index(drop=True)

    def prestadores_servicos(
        self,
        uf: str | list[str] | None = None,
        situacao: str | list[str] | None = None,
    ) -> pd.DataFrame:
        """Prestadores de serviços de apoio administrativo da ANP (DS41).

        Lê o arquivo XLSX (ou CSV) do subdiretório
        ``41_prestadores_servicos_apoio``.

        Parameters
        ----------
        uf:
            Sigla(s) de UF da unidade contratante. Ex: ``"RJ"``.
            Nota: esta coluna pode não estar presente em todos os arquivos.
        situacao:
            Situação do contrato. Ex: ``"Vigente"`` ou ``"Encerrado"``.

        Returns
        -------
        pd.DataFrame
            Colunas: cnpj, empresa, objeto, valor_rs, vigencia_inicio,
            vigencia_fim, situacao
        """
        path = self._find_file(
            self._dir_ds41,
            patterns=(
                "prestadores*.xlsx",
                "dados-abertos*.xlsx",
                "*.xlsx",
                "prestadores*.csv",
                "*.csv",
            ),
            dataset_label="DS41 — Prestadores de Serviços",
        )
        df = (
            read_anp_xlsx(path)
            if path.suffix.lower() in (".xlsx", ".xls")
            else read_anp_csv(path)
        )
        df = self._clean_prestadores(df)

        if uf is not None:
            df = self._filter_str_col(df, "uf", uf)
        df = self._filter_str_col(df, "situacao", situacao)

        return df.reset_index(drop=True)

    def anuario_listagem(self) -> pd.DataFrame:
        """Lista os ZIPs do Anuário Estatístico disponíveis localmente (DS42).

        Não descompacta — apenas inspeciona o diretório local.

        Returns
        -------
        pd.DataFrame
            Colunas: edicao (int), arquivo (str), periodo_coberto (str).
            Ordenado por edição decrescente.

        Examples
        --------
        >>> df = lake.pesquisa.anuario_listagem()
        # edicao  arquivo                  periodo_coberto
        # 2025    anuario-ANP-2025.zip     2015-2024
        """
        if not self._dir_ds42.exists():
            raise FileNotFoundError(
                f"Diretório DS42 não encontrado: {self._dir_ds42}\n"
                "Execute ANPDataLake.download() para baixar os dados do Anuário Estatístico."
            )

        zips = sorted(self._dir_ds42.glob("*.zip"), reverse=True)
        if not zips:
            return pd.DataFrame(columns=["edicao", "arquivo", "periodo_coberto"])

        rows = []
        for path in zips:
            edicao = self._parse_edicao(path.name)
            periodo = _ANUARIO_PERIODOS.get(edicao, "") if edicao else ""
            rows.append(
                {
                    "edicao": edicao,
                    "arquivo": path.name,
                    "periodo_coberto": periodo,
                }
            )

        df = pd.DataFrame(rows)
        df["edicao"] = pd.to_numeric(df["edicao"], errors="coerce").astype("Int32")
        return df.sort_values("edicao", ascending=False).reset_index(drop=True)

    def anuario_tabela(
        self,
        edicao: int | None = None,
        tabela: str | None = None,
    ) -> pd.DataFrame:
        """Lê uma tabela específica do Anuário Estatístico (DS42).

        Descompacta o ZIP da edição solicitada (em memória) e retorna a tabela
        como DataFrame. Se ``tabela`` for None, retorna um DataFrame com a lista
        de arquivos disponíveis dentro do ZIP.

        Parameters
        ----------
        edicao:
            Ano da edição. Ex: ``2025``. Se None, usa a edição mais recente
            disponível localmente.
        tabela:
            Nome parcial ou completo do arquivo dentro do ZIP (case-insensitive).
            Ex: ``"producao"``, ``"reservas"``. Se None, lista os arquivos.

        Returns
        -------
        pd.DataFrame
            Se ``tabela`` é None: DataFrame com coluna ``arquivo`` listando os
            CSVs/Excel dentro do ZIP.
            Caso contrário: conteúdo da tabela solicitada.
            Retorna DataFrame vazio com mensagem informativa se tabela não for
            encontrada.
        """
        if not self._dir_ds42.exists():
            raise FileNotFoundError(
                f"Diretório DS42 não encontrado: {self._dir_ds42}\n"
                "Execute ANPDataLake.download() para baixar os dados do Anuário Estatístico."
            )

        zips = sorted(self._dir_ds42.glob("*.zip"), reverse=True)
        if not zips:
            raise FileNotFoundError(
                f"Nenhum ZIP do Anuário encontrado em {self._dir_ds42}.\n"
                "Execute ANPDataLake.download() para baixar os dados."
            )

        # Seleciona o ZIP da edição
        if edicao is None:
            zip_path = zips[0]
        else:
            zip_path = self._find_anuario_zip(zips, edicao)
            if zip_path is None:
                edicoes = [self._parse_edicao(z.name) for z in zips]
                raise FileNotFoundError(
                    f"Anuário da edição {edicao} não encontrado localmente.\n"
                    f"Edições disponíveis: {sorted(e for e in edicoes if e)}.\n"
                    "Execute ANPDataLake.download() para baixar outros anos."
                )

        with zipfile.ZipFile(zip_path) as zf:
            members = [
                m for m in zf.namelist()
                if not m.endswith("/")
                and Path(m).suffix.lower() in (".csv", ".xlsx", ".xls")
            ]

            # Modo listagem
            if tabela is None:
                return pd.DataFrame({"arquivo": sorted(members)})

            # Busca case-insensitive pelo nome parcial
            tabela_lower = tabela.lower()
            matches = [
                m for m in members
                if tabela_lower in Path(m).name.lower()
            ]

            if not matches:
                return pd.DataFrame(
                    columns=["_aviso"],
                    data=[[
                        f"Tabela '{tabela}' não encontrada no ZIP {zip_path.name}. "
                        f"Arquivos disponíveis: {sorted(members)}"
                    ]],
                )

            # Usa o primeiro match
            member = matches[0]
            suffix = Path(member).suffix.lower()
            with zf.open(member) as f:
                raw = f.read()

            if suffix == ".csv":
                try:
                    return pd.read_csv(
                        io.BytesIO(raw),
                        sep=";",
                        decimal=",",
                        thousands=".",
                        encoding="utf-8",
                        low_memory=False,
                    )
                except UnicodeDecodeError:
                    return pd.read_csv(
                        io.BytesIO(raw),
                        sep=";",
                        decimal=",",
                        thousands=".",
                        encoding="latin-1",
                        low_memory=False,
                    )
            else:
                return pd.read_excel(io.BytesIO(raw))

    def investimento_pdi_por_empresa(self) -> pd.DataFrame:
        """Perfil de investimento em PD&I por empresa, agregado histórico (DS40).

        Agrega :meth:`obrigacoes_pdi` por empresa calculando total obrigatório,
        total investido, cobertura percentual e número de anos com dados.
        Útil para dimensionar o mercado de P&D e identificar lacunas de
        conformidade.

        Returns
        -------
        pd.DataFrame
            Colunas: empresa, total_obrigatorio_rs, total_investido_rs,
            cobertura_pct (investido/obrigatório × 100), n_anos.
            Ordenado por total_obrigatorio_rs decrescente.
        """
        df = self.obrigacoes_pdi()
        if df.empty:
            return pd.DataFrame(
                columns=[
                    "empresa", "total_obrigatorio_rs", "total_investido_rs",
                    "cobertura_pct", "n_anos",
                ]
            )

        grp = (
            df.groupby("empresa", observed=True)
            .agg(
                total_obrigatorio_rs=("valor_obrigatorio_rs", "sum"),
                total_investido_rs=("valor_investido_rs", "sum"),
                n_anos=("ano", "nunique"),
            )
            .reset_index()
        )

        grp["cobertura_pct"] = (
            grp["total_investido_rs"]
            .div(grp["total_obrigatorio_rs"].replace(0, pd.NA))
            .mul(100)
            .round(2)
        )

        return (
            grp.sort_values("total_obrigatorio_rs", ascending=False)
            .reset_index(drop=True)
        )

    # ── list_files override ────────────────────────────────────────────────

    def list_files(
        self,
        extensions: tuple[str, ...] = (".csv", ".xlsx", ".xls", ".zip"),
    ) -> list[Path]:
        """Lista arquivos de dados disponíveis nos três subdiretórios (DS40–42).

        Sobrescreve o comportamento padrão do :class:`BaseReader` para varrer
        ``40_pesquisa_desenvolvimento_inovacao``,
        ``41_prestadores_servicos_apoio`` e ``42_anuario_estatistico``.
        """
        found: list[Path] = []
        for subdir in (_DS40_SUBDIR, _DS41_SUBDIR, _DS42_SUBDIR):
            target = self._dataset_dir / subdir
            if target.exists():
                for ext in extensions:
                    found.extend(sorted(target.rglob(f"*{ext}")))
        return sorted(set(found))

    # ── Internos — localização de arquivos ────────────────────────────────

    def _find_file(
        self,
        directory: Path,
        patterns: tuple[str, ...],
        dataset_label: str,
    ) -> Path:
        """Localiza o primeiro arquivo que casa com qualquer dos padrões glob."""
        if not directory.exists():
            raise FileNotFoundError(
                f"Diretório não encontrado: {directory}\n"
                f"Execute ANPDataLake.download() para baixar os dados de {dataset_label}."
            )
        for pattern in patterns:
            matches = sorted(directory.glob(pattern))
            if matches:
                return matches[0]
        raise FileNotFoundError(
            f"Arquivo de {dataset_label} não encontrado em {directory}.\n"
            "Execute ANPDataLake.download() para baixar os dados."
        )

    @staticmethod
    def _parse_edicao(filename: str) -> int | None:
        """Extrai o ano de edição de um nome de arquivo como 'anuario-ANP-2025.zip'."""
        import re
        m = re.search(r"(\d{4})", filename)
        return int(m.group(1)) if m else None

    @staticmethod
    def _find_anuario_zip(zips: list[Path], edicao: int) -> Path | None:
        """Retorna o ZIP que corresponde à edição solicitada, ou None."""
        for z in zips:
            if str(edicao) in z.name:
                return z
        return None

    # ── Internos — limpeza de dados ───────────────────────────────────────

    def _clean_pdi(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normaliza DataFrame bruto de obrigações PD&I (DS40)."""
        df = df.rename(
            columns={k: v for k, v in _PDI_RENAME.items() if k in df.columns}
        )

        for col in _PDI_FINAL_COLS:
            if col not in df.columns:
                df[col] = pd.NA

        # Texto
        for col in ("cnpj",):
            if col in df.columns:
                df[col] = (
                    df[col].astype(str).str.strip()
                    .replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})
                )

        # Empresa: category
        if "empresa" in df.columns:
            df["empresa"] = (
                df["empresa"].astype(str).str.strip()
                .replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})
                .astype("category")
            )

        # Ano
        if "ano" in df.columns:
            df["ano"] = pd.to_numeric(df["ano"], errors="coerce").astype("Int32")

        # Colunas monetárias
        for col in (
            "receita_bruta_rs",
            "valor_obrigatorio_rs",
            "valor_investido_rs",
            "superavit_deficit_rs",
        ):
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        # Percentual
        if "obrigacao_pct" in df.columns:
            df["obrigacao_pct"] = pd.to_numeric(df["obrigacao_pct"], errors="coerce")

        return df[_PDI_FINAL_COLS]

    def _clean_unidades(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normaliza DataFrame bruto de unidades de pesquisa credenciadas (DS40)."""
        df = df.rename(
            columns={k: v for k, v in _UNIDADES_RENAME.items() if k in df.columns}
        )

        for col in _UNIDADES_FINAL_COLS:
            if col not in df.columns:
                df[col] = pd.NA

        # Texto livre
        for col in ("instituicao", "sigla", "areas_tematicas"):
            if col in df.columns:
                df[col] = (
                    df[col].astype(str).str.strip()
                    .replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})
                )

        # UF: uppercase + category
        if "uf" in df.columns:
            df["uf"] = (
                df["uf"].astype(str).str.strip().str.upper()
                .replace({"NAN": pd.NA, "NONE": pd.NA, "": pd.NA})
                .astype("category")
            )

        # Tipo: category
        if "tipo" in df.columns:
            df["tipo"] = (
                df["tipo"].astype(str).str.strip()
                .replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})
                .astype("category")
            )

        # Data de credenciamento
        if "credenciamento_data" in df.columns:
            df["credenciamento_data"] = pd.to_datetime(
                df["credenciamento_data"], dayfirst=True, errors="coerce"
            )

        return df[_UNIDADES_FINAL_COLS]

    def _clean_prestadores(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normaliza DataFrame bruto de prestadores de serviços (DS41)."""
        df = df.rename(
            columns={k: v for k, v in _PRESTADORES_RENAME.items() if k in df.columns}
        )

        for col in _PRESTADORES_FINAL_COLS:
            if col not in df.columns:
                df[col] = pd.NA

        # Texto livre
        for col in ("cnpj", "empresa", "objeto"):
            if col in df.columns:
                df[col] = (
                    df[col].astype(str).str.strip()
                    .replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})
                )

        # Valor monetário
        if "valor_rs" in df.columns:
            df["valor_rs"] = pd.to_numeric(df["valor_rs"], errors="coerce")

        # Datas de vigência
        for col in ("vigencia_inicio", "vigencia_fim"):
            if col in df.columns:
                df[col] = pd.to_datetime(
                    df[col], dayfirst=True, errors="coerce"
                )

        # Situação: category
        if "situacao" in df.columns:
            df["situacao"] = (
                df["situacao"].astype(str).str.strip()
                .replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})
                .astype("category")
            )

        return df[_PRESTADORES_FINAL_COLS]
