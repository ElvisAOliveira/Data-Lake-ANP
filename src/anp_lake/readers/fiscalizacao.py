"""Leitor para DS02 e DS08 — Fiscalização e Multas do Abastecimento.

DS02 — Ações de Fiscalização do Abastecimento (1998–atual):
    Autuações lavradas pela ANP contra postos revendedores em todo o Brasil,
    cobrindo infrações, tipo de ação fiscal e resultado.

DS08 — Multas Aplicadas pelo Abastecimento (2016–atual):
    Valores de multas definitivamente aplicados pela ANP por processo
    administrativo, com CNPJ, empresa, valor e tipo de infração.

Exemplos
--------
>>> lake = ANPDataLake()
>>> df = lake.fiscalizacao.autuacoes(uf="SP", start="2020-01-01")
>>> df = lake.fiscalizacao.multas(cnpj="00.000.000/0001-00")
>>> df = lake.fiscalizacao.perfil_risco()
"""

from __future__ import annotations

import warnings
from pathlib import Path

import pandas as pd

from .base import BaseReader
from ..utils.io import read_anp_csv, read_anp_xlsx

# ── Mapeamentos de renomeação ─────────────────────────────────────────────────

# DS02 — múltiplas variações de nomes de colunas encontradas nos CSVs históricos
_AUTUACOES_RENAME: dict[str, str] = {
    # UF
    "UF": "uf",
    "Estado": "uf",
    # Município
    "Município": "municipio",
    "Municipio": "municipio",
    "MUNICÍPIO": "municipio",
    # CNPJ
    "CNPJ": "cnpj",
    # Razão Social / Empresa
    "Razão Social": "empresa",
    "Razao Social": "empresa",
    "RAZÃO SOCIAL": "empresa",
    "Razão social": "empresa",
    # Bandeira
    "Bandeira": "bandeira",
    "BANDEIRA": "bandeira",
    # Data
    "Data": "data",
    "DATA": "data",
    "Data da Ação": "data",
    "Data Ação": "data",
    # Tipo de Infração
    "Tipo de Infração": "tipo_infracao",
    "Tipo de Infracao": "tipo_infracao",
    "TIPO DE INFRAÇÃO": "tipo_infracao",
    "Tipo Infração": "tipo_infracao",
    "Tipo Infracao": "tipo_infracao",
    # Resultado
    "Resultado": "resultado",
    "RESULTADO": "resultado",
    # Auto de Infração
    "Auto de Infração": "auto_infracao",
    "Auto de Infracao": "auto_infracao",
    "AUTO DE INFRAÇÃO": "auto_infracao",
    "Auto Infração": "auto_infracao",
    "Auto Infracao": "auto_infracao",
    "Número do Auto": "auto_infracao",
    "Nº do Auto": "auto_infracao",
}

_AUTUACOES_FINAL_COLS = [
    "uf", "municipio", "cnpj", "empresa", "bandeira",
    "data", "tipo_infracao", "resultado", "auto_infracao",
]

# DS08 — multas
_MULTAS_RENAME: dict[str, str] = {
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
    # Município
    "Município": "municipio",
    "Municipio": "municipio",
    "MUNICÍPIO": "municipio",
    # Processo
    "Processo": "processo",
    "PROCESSO": "processo",
    "Nº Processo": "processo",
    "Número Processo": "processo",
    # Data Decisão
    "Data Decisão": "data_decisao",
    "Data Decisao": "data_decisao",
    "DATA DECISÃO": "data_decisao",
    "Data da Decisão": "data_decisao",
    "Data da Decisao": "data_decisao",
    # Valor
    "Valor (R$)": "valor_rs",
    "Valor(R$)": "valor_rs",
    "VALOR (R$)": "valor_rs",
    "Valor": "valor_rs",
    "Valor R$": "valor_rs",
    # Tipo de Infração
    "Tipo de Infração": "tipo_infracao",
    "Tipo de Infracao": "tipo_infracao",
    "TIPO DE INFRAÇÃO": "tipo_infracao",
    "Tipo Infração": "tipo_infracao",
    "Tipo Infracao": "tipo_infracao",
}

_MULTAS_FINAL_COLS = [
    "cnpj", "empresa", "uf", "municipio",
    "processo", "data_decisao", "valor_rs", "tipo_infracao",
]


class FiscalizacaoReader(BaseReader):
    """Leitor de fiscalização e multas do abastecimento — DS02 e DS08.

    Agrega dados de autuações (ações de fiscalização 1998–atual) e multas
    aplicadas (2016–atual) para análise de conformidade de postos revendedores.
    """

    _subdir = "01_precos_abastecimento"

    # Subdirs relativos a _subdir
    _AUTUACOES_SUBDIR = "02_acoes_fiscalizacao_abastecimento"
    _MULTAS_SUBDIR = "08_multas_aplicadas"

    # ── API pública ────────────────────────────────────────────────────────

    def get(self, **kwargs) -> pd.DataFrame:
        """Delega para autuacoes(). Aceita os mesmos parâmetros.

        Parameters
        ----------
        **kwargs:
            Repassados para :meth:`autuacoes`.

        Returns
        -------
        pd.DataFrame
            Ver :meth:`autuacoes`.
        """
        return self.autuacoes(**kwargs)

    def autuacoes(
        self,
        uf: str | list[str] | None = None,
        municipio: str | list[str] | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Ações de fiscalização lavradas pela ANP (DS02).

        Lê todos os CSVs do subdiretório ``02_acoes_fiscalizacao_abastecimento``,
        normaliza e concatena os dados históricos (1998–2018) com os dados
        mais recentes (a partir de 2019).

        Parameters
        ----------
        uf:
            Sigla(s) de estado. Ex: ``"SP"`` ou ``["SP", "RJ"]``.
        municipio:
            Nome(s) de município. Ex: ``"São Paulo"``.
        start:
            Data de início (inclusive). Ex: ``"2020-01-01"``.
        end:
            Data de fim (inclusive). Ex: ``"2024-12-31"``.

        Returns
        -------
        pd.DataFrame
            Colunas: uf, municipio, cnpj, empresa, bandeira, data,
            tipo_infracao, resultado, auto_infracao
        """
        autuacoes_dir = self._dataset_dir / self._AUTUACOES_SUBDIR
        files = self._collect_subdir_files(autuacoes_dir, "DS02 — Ações de Fiscalização")

        frames = []
        for path in files:
            try:
                df = (
                    read_anp_xlsx(path)
                    if path.suffix.lower() in (".xlsx", ".xls")
                    else read_anp_csv(path)
                )
                df = self._clean_autuacoes(df)
                frames.append(df)
            except Exception as exc:
                warnings.warn(f"Erro ao ler {path.name}: {exc}")

        if not frames:
            return pd.DataFrame(columns=_AUTUACOES_FINAL_COLS)

        df = pd.concat(frames, ignore_index=True)
        df = df.drop_duplicates()

        df = self._filter_str_col(df, "uf", uf)
        df = self._filter_str_col(df, "municipio", municipio)
        df = self._filter_periodo(df, "data", start, end)

        return df.reset_index(drop=True)

    def multas(
        self,
        uf: str | list[str] | None = None,
        cnpj: str | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Multas aplicadas pela ANP ao setor de abastecimento (DS08).

        Lê todos os CSVs anuais do subdiretório ``08_multas_aplicadas``
        (glob ``*.csv``) e os concatena.

        Parameters
        ----------
        uf:
            Sigla(s) de estado. Ex: ``"MG"``.
        cnpj:
            CNPJ exato (com ou sem pontuação — comparação normalizada).
        start:
            Data de início da decisão (inclusive). Ex: ``"2020-01-01"``.
        end:
            Data de fim da decisão (inclusive). Ex: ``"2024-12-31"``.

        Returns
        -------
        pd.DataFrame
            Colunas: cnpj, empresa, uf, municipio, processo, data_decisao,
            valor_rs, tipo_infracao
        """
        multas_dir = self._dataset_dir / self._MULTAS_SUBDIR
        files = self._collect_subdir_files(multas_dir, "DS08 — Multas Aplicadas")

        frames = []
        for path in files:
            try:
                df = (
                    read_anp_xlsx(path)
                    if path.suffix.lower() in (".xlsx", ".xls")
                    else read_anp_csv(path)
                )
                df = self._clean_multas(df)
                frames.append(df)
            except Exception as exc:
                warnings.warn(f"Erro ao ler {path.name}: {exc}")

        if not frames:
            return pd.DataFrame(columns=_MULTAS_FINAL_COLS)

        df = pd.concat(frames, ignore_index=True)
        df = df.drop_duplicates()

        df = self._filter_str_col(df, "uf", uf)

        if cnpj is not None:
            cnpj_norm = self._normalize_cnpj(cnpj)
            if "cnpj" in df.columns:
                df = df[df["cnpj"].apply(self._normalize_cnpj) == cnpj_norm]

        df = self._filter_periodo(df, "data_decisao", start, end)

        return df.reset_index(drop=True)

    def perfil_risco(
        self,
        cnpj: str | list[str] | None = None,
    ) -> pd.DataFrame:
        """Perfil de risco por empresa: autuações + multas combinadas.

        Agrega dados de :meth:`autuacoes` e :meth:`multas`, agrupando por
        CNPJ e empresa para fornecer um panorama consolidado útil em due
        diligence de distribuidoras e revendedoras de combustíveis.

        Parameters
        ----------
        cnpj:
            CNPJ(s) específico(s) a filtrar. Se None, retorna todos.

        Returns
        -------
        pd.DataFrame
            Colunas: cnpj, empresa, n_autuacoes, n_multas,
            valor_total_multas_rs, ufs_autuadas
            Ordenado por n_autuacoes decrescente.
        """
        df_aut = self.autuacoes()
        df_mul = self.multas()

        # ── Agrega autuações ──────────────────────────────────────────────
        if not df_aut.empty and "cnpj" in df_aut.columns:
            aut_grp = (
                df_aut.groupby("cnpj", observed=True)
                .agg(
                    empresa=("empresa", lambda s: s.dropna().mode().iloc[0] if not s.dropna().empty else pd.NA),
                    n_autuacoes=("cnpj", "count"),
                    ufs_autuadas=(
                        "uf",
                        lambda s: ", ".join(sorted(s.dropna().astype(str).unique())),
                    ),
                )
                .reset_index()
            )
        else:
            aut_grp = pd.DataFrame(
                columns=["cnpj", "empresa", "n_autuacoes", "ufs_autuadas"]
            )

        # ── Agrega multas ─────────────────────────────────────────────────
        if not df_mul.empty and "cnpj" in df_mul.columns:
            mul_grp = (
                df_mul.groupby("cnpj", observed=True)
                .agg(
                    n_multas=("cnpj", "count"),
                    valor_total_multas_rs=("valor_rs", "sum"),
                )
                .reset_index()
            )
        else:
            mul_grp = pd.DataFrame(
                columns=["cnpj", "n_multas", "valor_total_multas_rs"]
            )

        # ── Combina ───────────────────────────────────────────────────────
        if aut_grp.empty and mul_grp.empty:
            return pd.DataFrame(
                columns=[
                    "cnpj", "empresa", "n_autuacoes", "n_multas",
                    "valor_total_multas_rs", "ufs_autuadas",
                ]
            )

        result = pd.merge(aut_grp, mul_grp, on="cnpj", how="outer")

        result["n_autuacoes"] = pd.to_numeric(
            result["n_autuacoes"], errors="coerce"
        ).fillna(0).astype(int)
        result["n_multas"] = pd.to_numeric(
            result["n_multas"], errors="coerce"
        ).fillna(0).astype(int)
        result["valor_total_multas_rs"] = pd.to_numeric(
            result["valor_total_multas_rs"], errors="coerce"
        ).fillna(0.0)

        # Filtra por CNPJ se solicitado
        if cnpj is not None:
            if isinstance(cnpj, str):
                cnpj = [cnpj]
            cnpj_norms = {self._normalize_cnpj(c) for c in cnpj}
            result = result[
                result["cnpj"].apply(self._normalize_cnpj).isin(cnpj_norms)
            ]

        result = result[
            ["cnpj", "empresa", "n_autuacoes", "n_multas",
             "valor_total_multas_rs", "ufs_autuadas"]
        ]
        return (
            result
            .sort_values("n_autuacoes", ascending=False)
            .reset_index(drop=True)
        )

    def list_files(
        self,
        extensions: tuple[str, ...] = (".csv", ".zip", ".xlsx"),
    ) -> list[Path]:
        """Lista arquivos de dados disponíveis nos dois subdiretórios (DS02 e DS08).

        Sobrescreve o comportamento padrão do :class:`BaseReader` para varrer
        tanto ``02_acoes_fiscalizacao_abastecimento`` quanto ``08_multas_aplicadas``.
        """
        found: list[Path] = []
        for subdir in (self._AUTUACOES_SUBDIR, self._MULTAS_SUBDIR):
            target = self._dataset_dir / subdir
            if target.exists():
                for ext in extensions:
                    found.extend(sorted(target.rglob(f"*{ext}")))
        return sorted(set(found))

    # ── Internos ───────────────────────────────────────────────────────────

    def _collect_subdir_files(
        self,
        directory: Path,
        dataset_label: str,
    ) -> list[Path]:
        """Coleta arquivos de dados de um subdiretório, levantando FileNotFoundError se vazio."""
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

    def _clean_autuacoes(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normaliza um DataFrame bruto de autuações (DS02)."""
        df = df.rename(
            columns={k: v for k, v in _AUTUACOES_RENAME.items() if k in df.columns}
        )

        # Garante que todas as colunas esperadas existam
        for col in _AUTUACOES_FINAL_COLS:
            if col not in df.columns:
                df[col] = pd.NA

        # Texto: strip + upper para campos categóricos/identificadores
        for col in ("cnpj", "empresa", "municipio", "resultado", "auto_infracao"):
            if col in df.columns:
                df[col] = (
                    df[col].astype(str).str.strip()
                    .replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})
                )

        # UF em uppercase + category
        if "uf" in df.columns:
            df["uf"] = (
                df["uf"].astype(str).str.strip().str.upper()
                .replace({"NAN": pd.NA, "NONE": pd.NA, "": pd.NA})
                .astype("category")
            )

        # Categoria
        for col in ("tipo_infracao", "bandeira"):
            if col in df.columns:
                df[col] = (
                    df[col].astype(str).str.strip().str.upper()
                    .replace({"NAN": pd.NA, "NONE": pd.NA, "": pd.NA})
                    .astype("category")
                )

        # Data
        if "data" in df.columns:
            df["data"] = pd.to_datetime(df["data"], dayfirst=True, errors="coerce")

        return df[_AUTUACOES_FINAL_COLS]

    def _clean_multas(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normaliza um DataFrame bruto de multas (DS08)."""
        df = df.rename(
            columns={k: v for k, v in _MULTAS_RENAME.items() if k in df.columns}
        )

        # Garante que todas as colunas esperadas existam
        for col in _MULTAS_FINAL_COLS:
            if col not in df.columns:
                df[col] = pd.NA

        # Texto
        for col in ("cnpj", "empresa", "municipio", "processo"):
            if col in df.columns:
                df[col] = (
                    df[col].astype(str).str.strip()
                    .replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})
                )

        # UF em uppercase + category
        if "uf" in df.columns:
            df["uf"] = (
                df["uf"].astype(str).str.strip().str.upper()
                .replace({"NAN": pd.NA, "NONE": pd.NA, "": pd.NA})
                .astype("category")
            )

        # Categoria
        if "tipo_infracao" in df.columns:
            df["tipo_infracao"] = (
                df["tipo_infracao"].astype(str).str.strip().str.upper()
                .replace({"NAN": pd.NA, "NONE": pd.NA, "": pd.NA})
                .astype("category")
            )

        # Data da decisão
        if "data_decisao" in df.columns:
            df["data_decisao"] = pd.to_datetime(
                df["data_decisao"], dayfirst=True, errors="coerce"
            )

        # Valor numérico
        if "valor_rs" in df.columns:
            df["valor_rs"] = pd.to_numeric(df["valor_rs"], errors="coerce")

        return df[_MULTAS_FINAL_COLS]

    @staticmethod
    def _normalize_cnpj(cnpj: str) -> str:
        """Remove pontuação de um CNPJ para comparação normalizada."""
        if pd.isna(cnpj):
            return ""
        return "".join(ch for ch in str(cnpj) if ch.isdigit())
