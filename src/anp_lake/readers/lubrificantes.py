"""Leitor para DS10 e DS11 — Lubrificantes (PML e Registro).

DS10 — 10_pml_monitoramento_lubrificantes
    Resultados físico-químicos de amostras de lubrificantes coletadas no mercado
    pelo Programa de Monitoramento de Lubrificantes (PML) da ANP.
    Arquivos: CSVs semestrais ou único CSV ``pml-dados-abertos.csv`` (ou similar).

DS11 — 11_registro_oleos_graxas_lubrificantes
    Cadastro ANP de produtos lubrificantes autorizados (óleos, graxas e
    lubrificantes), atualizado semanalmente.
    Arquivo: ``registro-oleos-graxas-lubrificantes.csv`` (ou similar).

Exemplos
--------
>>> lake = ANPDataLake()
>>> df = lake.lubrificantes.pml(produto="ÓLEO DE MOTOR", uf="SP")
>>> df = lake.lubrificantes.registro(apenas_ativos=True)
>>> df = lake.lubrificantes.taxa_conformidade_pml(uf="RJ")
>>> df = lake.lubrificantes.top_nao_conformes(top_n=5)
"""

from __future__ import annotations

import warnings
from pathlib import Path

import pandas as pd

from .base import BaseReader
from ..utils.io import read_anp_csv

# ── Mapeamentos de renomeação ─────────────────────────────────────────────────

# DS10 — PML: variações de cabeçalhos encontradas nos CSVs históricos
_PML_RENAME: dict[str, str] = {
    # Produto
    "Produto": "produto",
    "PRODUTO": "produto",
    # Classificação SAE
    "Classificação SAE": "classificacao_sae",
    "Classificacao SAE": "classificacao_sae",
    "Classif. SAE": "classificacao_sae",
    "CLASSIFICAÇÃO SAE": "classificacao_sae",
    "CLASSIFICACAO SAE": "classificacao_sae",
    # Tipo de Lubrificante
    "Tipo Lubrificante": "tipo",
    "Tipo de Lubrificante": "tipo",
    "TIPO LUBRIFICANTE": "tipo",
    "TIPO DE LUBRIFICANTE": "tipo",
    "Tipo": "tipo",
    # Marca
    "Marca": "marca",
    "MARCA": "marca",
    # Fabricante
    "Fabricante": "fabricante",
    "FABRICANTE": "fabricante",
    # UF
    "UF": "uf",
    "Estado": "uf",
    "ESTADO": "uf",
    # Município
    "Município": "municipio",
    "Municipio": "municipio",
    "MUNICÍPIO": "municipio",
    "MUNICIPIO": "municipio",
    # Data de Coleta
    "Data Coleta": "data_coleta",
    "Data de Coleta": "data_coleta",
    "DATA COLETA": "data_coleta",
    "DATA DE COLETA": "data_coleta",
    # Parâmetro
    "Parâmetro": "parametro",
    "Parametro": "parametro",
    "PARÂMETRO": "parametro",
    "PARAMETRO": "parametro",
    # Resultado
    "Resultado": "resultado",
    "RESULTADO": "resultado",
    # Conformidade
    "Conformidade": "conformidade",
    "CONFORMIDADE": "conformidade",
    "Resultado Conformidade": "conformidade",
    "Resultado da Conformidade": "conformidade",
}

_PML_FINAL_COLS = [
    "produto", "classificacao_sae", "tipo", "marca", "fabricante",
    "uf", "municipio", "data_coleta", "parametro", "resultado", "conformidade",
]

# DS11 — Registro: variações de cabeçalhos
_REGISTRO_RENAME: dict[str, str] = {
    # Registro ANP
    "Registro ANP": "registro_anp",
    "Registro": "registro_anp",
    "REGISTRO ANP": "registro_anp",
    "Nº Registro": "registro_anp",
    "Número Registro": "registro_anp",
    # Produto
    "Produto": "produto",
    "PRODUTO": "produto",
    "Nome do Produto": "produto",
    # Fabricante / Importador
    "Fabricante/Importador": "fabricante",
    "Fabricante / Importador": "fabricante",
    "Fabricante": "fabricante",
    "Importador": "fabricante",
    "FABRICANTE/IMPORTADOR": "fabricante",
    "FABRICANTE": "fabricante",
    # CNPJ
    "CNPJ": "cnpj",
    "CNPJ Fabricante": "cnpj",
    "CNPJ do Fabricante": "cnpj",
    # Classificação
    "Classificação": "classificacao",
    "Classificacao": "classificacao",
    "CLASSIFICAÇÃO": "classificacao",
    "CLASSIFICACAO": "classificacao",
    # Viscosidade SAE
    "Viscosidade SAE": "viscosidade_sae",
    "Classificação SAE": "viscosidade_sae",
    "Classificacao SAE": "viscosidade_sae",
    "VISCOSIDADE SAE": "viscosidade_sae",
    "CLASSIFICAÇÃO SAE": "viscosidade_sae",
    # Situação
    "Situação": "situacao",
    "Situacao": "situacao",
    "SITUAÇÃO": "situacao",
    "SITUACAO": "situacao",
    "Status": "situacao",
    # Data de Registro
    "Data Registro": "data_registro",
    "Data de Registro": "data_registro",
    "DATA REGISTRO": "data_registro",
    "DATA DE REGISTRO": "data_registro",
}

_REGISTRO_FINAL_COLS = [
    "registro_anp", "produto", "fabricante", "cnpj",
    "classificacao", "viscosidade_sae", "situacao", "data_registro",
]

# ── Normalização de valores categóricos ──────────────────────────────────────

def _normaliza_conformidade(series: pd.Series) -> pd.Series:
    """Padroniza conformidade para CONFORME / NÃO CONFORME / N/A."""
    s = series.astype(str).str.strip().str.upper()
    s = s.replace({
        "NAN": "N/A",
        "NONE": "N/A",
        "": "N/A",
        "S": "CONFORME",
        "SIM": "CONFORME",
        "C": "CONFORME",
        "NAO CONFORME": "NÃO CONFORME",
        "NAO CONFORME": "NÃO CONFORME",
        "N": "NÃO CONFORME",
        "NÃO CONFORME": "NÃO CONFORME",
        "NC": "NÃO CONFORME",
    })
    # Qualquer valor que contenha "NÃO" ou "NAO" mas ainda não mapeado
    mask_nao = s.str.contains(r"N[ÃA]O", regex=True, na=False) & ~s.isin(["NÃO CONFORME"])
    s[mask_nao] = "NÃO CONFORME"
    # Valores restantes desconhecidos
    known = {"CONFORME", "NÃO CONFORME", "N/A"}
    s[~s.isin(known)] = "N/A"
    return s.astype("category")


def _normaliza_situacao(series: pd.Series) -> pd.Series:
    """Padroniza situação para ATIVO / CANCELADO / SUSPENSO."""
    s = series.astype(str).str.strip().str.upper()
    s = s.replace({
        "NAN": pd.NA,
        "NONE": pd.NA,
        "": pd.NA,
        "A": "ATIVO",
        "C": "CANCELADO",
        "S": "SUSPENSO",
    })
    return s.astype("category")


class LubrificantesReader(BaseReader):
    """Leitor do PML e do Registro de Óleos, Graxas e Lubrificantes — DS10 e DS11.

    Agrega dados de conformidade de amostras coletadas no mercado (PML/DS10)
    e o cadastro oficial de produtos autorizados pela ANP (DS11).
    """

    _subdir = "01_precos_abastecimento"

    # Subdirs relativos a _subdir
    _PML_SUBDIR = "10_pml_monitoramento_lubrificantes"
    _REGISTRO_SUBDIR = "11_registro_oleos_graxas_lubrificantes"

    # ── API pública ────────────────────────────────────────────────────────

    def get(self, **kwargs) -> pd.DataFrame:
        """Delega para pml(). Aceita os mesmos parâmetros.

        Parameters
        ----------
        **kwargs:
            Repassados para :meth:`pml`.

        Returns
        -------
        pd.DataFrame
            Ver :meth:`pml`.
        """
        return self.pml(**kwargs)

    def pml(
        self,
        produto: str | list[str] | None = None,
        uf: str | list[str] | None = None,
        conformidade: str | list[str] | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Resultados do PML — Programa de Monitoramento de Lubrificantes (DS10).

        Lê todos os CSVs do subdiretório ``10_pml_monitoramento_lubrificantes``
        (CSVs únicos ou semestrais) e os concatena.

        Parameters
        ----------
        produto:
            Ex: ``"ÓLEO DE MOTOR"`` ou ``["ÓLEO DE MOTOR", "GRAXAS"]``.
        uf:
            Sigla(s) de estado. Ex: ``"SP"`` ou ``["SP", "RJ"]``.
        conformidade:
            ``"CONFORME"``, ``"NÃO CONFORME"`` ou ``"N/A"``.
        start:
            Data de início da coleta (inclusive). Ex: ``"2020-01-01"``.
        end:
            Data de fim da coleta (inclusive). Ex: ``"2024-12-31"``.

        Returns
        -------
        pd.DataFrame
            Colunas: produto, classificacao_sae, tipo, marca, fabricante,
            uf, municipio, data_coleta, parametro, resultado, conformidade
        """
        pml_dir = self._dataset_dir / self._PML_SUBDIR
        files = self._collect_subdir_files(pml_dir, "DS10 — PML Monitoramento de Lubrificantes")

        frames = []
        for path in files:
            try:
                df = read_anp_csv(path)
                df = self._clean_pml(df)
                frames.append(df)
            except Exception as exc:
                warnings.warn(f"Erro ao ler {path.name}: {exc}")

        if not frames:
            return pd.DataFrame(columns=_PML_FINAL_COLS)

        df = pd.concat(frames, ignore_index=True)
        df = df.drop_duplicates()

        df = self._filter_str_col(df, "produto", produto)
        df = self._filter_str_col(df, "uf", uf)
        if conformidade is not None:
            if isinstance(conformidade, str):
                conformidade = [conformidade]
            conformidade_upper = [v.strip().upper() for v in conformidade]
            df = df[df["conformidade"].astype(str).isin(conformidade_upper)]
        df = self._filter_periodo(df, "data_coleta", start, end)

        return df.reset_index(drop=True)

    def registro(
        self,
        produto: str | list[str] | None = None,
        fabricante: str | list[str] | None = None,
        apenas_ativos: bool = False,
    ) -> pd.DataFrame:
        """Cadastro ANP de produtos lubrificantes autorizados (DS11).

        Lê o CSV do subdiretório ``11_registro_oleos_graxas_lubrificantes``
        (arquivo único, atualizado semanalmente).

        Parameters
        ----------
        produto:
            Filtra pelo nome do produto (busca por substring, case-insensitive).
        fabricante:
            Filtra pelo nome do fabricante/importador.
        apenas_ativos:
            Se ``True``, retorna somente registros com situação ``ATIVO``.

        Returns
        -------
        pd.DataFrame
            Colunas: registro_anp, produto, fabricante, cnpj, classificacao,
            viscosidade_sae, situacao, data_registro
        """
        registro_dir = self._dataset_dir / self._REGISTRO_SUBDIR
        files = self._collect_subdir_files(
            registro_dir, "DS11 — Registro de Óleos, Graxas e Lubrificantes"
        )

        frames = []
        for path in files:
            try:
                df = read_anp_csv(path)
                df = self._clean_registro(df)
                frames.append(df)
            except Exception as exc:
                warnings.warn(f"Erro ao ler {path.name}: {exc}")

        if not frames:
            return pd.DataFrame(columns=_REGISTRO_FINAL_COLS)

        df = pd.concat(frames, ignore_index=True)
        df = df.drop_duplicates()

        df = self._filter_str_col(df, "produto", produto)
        df = self._filter_str_col(df, "fabricante", fabricante)

        if apenas_ativos and "situacao" in df.columns:
            df = df[df["situacao"].astype(str).str.upper() == "ATIVO"]

        return df.reset_index(drop=True)

    def taxa_conformidade_pml(
        self,
        produto: str | list[str] | None = None,
        uf: str | list[str] | None = None,
    ) -> pd.DataFrame:
        """Taxa de conformidade (%) por produto e UF, ordenada da pior para a melhor.

        Agrupa os resultados do :meth:`pml` por ``produto`` + ``uf`` e calcula
        o total de amostras, amostras conformes e a taxa percentual.

        Parameters
        ----------
        produto:
            Filtra o(s) produto(s) antes de agregar.
        uf:
            Filtra a(s) UF(s) antes de agregar.

        Returns
        -------
        pd.DataFrame
            Colunas: produto, uf, n_amostras, n_conformes, taxa_conformidade_pct
            Ordenado por taxa_conformidade_pct ascendente (piores primeiro).
        """
        df = self.pml(produto=produto, uf=uf)
        if df.empty or "conformidade" not in df.columns:
            return pd.DataFrame()

        df["conforme"] = df["conformidade"].astype(str).str.upper() == "CONFORME"
        grp = [c for c in ("produto", "uf") if c in df.columns]
        resultado = (
            df.groupby(grp, observed=True)
            .agg(n_amostras=("conforme", "count"), n_conformes=("conforme", "sum"))
            .reset_index()
        )
        resultado["taxa_conformidade_pct"] = (
            resultado["n_conformes"] / resultado["n_amostras"] * 100
        ).round(2)
        return resultado.sort_values("taxa_conformidade_pct", ascending=True).reset_index(drop=True)

    def top_nao_conformes(
        self,
        top_n: int = 10,
    ) -> pd.DataFrame:
        """Combinações produto + marca com maior número de não conformidades.

        Útil para avaliação de risco regulatório de marcas de lubrificantes.

        Parameters
        ----------
        top_n:
            Número de combinações a retornar.

        Returns
        -------
        pd.DataFrame
            Colunas: produto, marca, n_nao_conformes
            Ordenado por n_nao_conformes decrescente.
        """
        df = self.pml(conformidade="NÃO CONFORME")
        if df.empty:
            return pd.DataFrame(columns=["produto", "marca", "n_nao_conformes"])

        grp = [c for c in ("produto", "marca") if c in df.columns]
        if not grp:
            return pd.DataFrame(columns=["produto", "marca", "n_nao_conformes"])

        resultado = (
            df.groupby(grp, observed=True)
            .size()
            .reset_index(name="n_nao_conformes")
            .sort_values("n_nao_conformes", ascending=False)
            .head(top_n)
            .reset_index(drop=True)
        )
        return resultado

    def list_files(
        self,
        extensions: tuple[str, ...] = (".csv", ".zip"),
    ) -> list[Path]:
        """Lista arquivos disponíveis nos dois subdiretórios (DS10 e DS11).

        Sobrescreve o comportamento padrão do :class:`BaseReader` para varrer
        tanto ``10_pml_monitoramento_lubrificantes`` quanto
        ``11_registro_oleos_graxas_lubrificantes``.
        """
        found: list[Path] = []
        for subdir in (self._PML_SUBDIR, self._REGISTRO_SUBDIR):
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

    def _clean_pml(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normaliza um DataFrame bruto do PML (DS10)."""
        df = df.rename(
            columns={k: v for k, v in _PML_RENAME.items() if k in df.columns}
        )

        # Garante que todas as colunas esperadas existam
        for col in _PML_FINAL_COLS:
            if col not in df.columns:
                df[col] = pd.NA

        # Texto: strip para campos de identificação livre
        for col in ("municipio", "parametro"):
            if col in df.columns:
                df[col] = (
                    df[col].astype(str).str.strip()
                    .replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})
                )

        # Campos categóricos: strip + upper + category
        for col in ("produto", "classificacao_sae", "tipo", "marca", "fabricante"):
            if col in df.columns:
                df[col] = (
                    df[col].astype(str).str.strip().str.upper()
                    .replace({"NAN": pd.NA, "NONE": pd.NA, "": pd.NA})
                    .astype("category")
                )

        # UF: 2 caracteres, uppercase
        if "uf" in df.columns:
            df["uf"] = (
                df["uf"].astype(str).str.strip().str.upper().str[:2]
                .replace({"NA": pd.NA, "NAN": pd.NA, "NONE": pd.NA, "": pd.NA})
                .astype("category")
            )

        # Data de coleta
        if "data_coleta" in df.columns:
            df["data_coleta"] = pd.to_datetime(
                df["data_coleta"], dayfirst=True, errors="coerce"
            )

        # Resultado numérico
        if "resultado" in df.columns:
            df["resultado"] = pd.to_numeric(df["resultado"], errors="coerce")

        # Conformidade normalizada
        if "conformidade" in df.columns:
            df["conformidade"] = _normaliza_conformidade(df["conformidade"])

        return df[_PML_FINAL_COLS]

    def _clean_registro(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normaliza um DataFrame bruto do Registro de Lubrificantes (DS11)."""
        df = df.rename(
            columns={k: v for k, v in _REGISTRO_RENAME.items() if k in df.columns}
        )

        # Garante que todas as colunas esperadas existam
        for col in _REGISTRO_FINAL_COLS:
            if col not in df.columns:
                df[col] = pd.NA

        # Texto livre
        for col in ("registro_anp", "cnpj"):
            if col in df.columns:
                df[col] = (
                    df[col].astype(str).str.strip()
                    .replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})
                )

        # Campos categóricos: strip + upper + category
        for col in ("produto", "fabricante", "classificacao", "viscosidade_sae"):
            if col in df.columns:
                df[col] = (
                    df[col].astype(str).str.strip().str.upper()
                    .replace({"NAN": pd.NA, "NONE": pd.NA, "": pd.NA})
                    .astype("category")
                )

        # Situação normalizada
        if "situacao" in df.columns:
            df["situacao"] = _normaliza_situacao(df["situacao"])

        # Data de registro
        if "data_registro" in df.columns:
            df["data_registro"] = pd.to_datetime(
                df["data_registro"], dayfirst=True, errors="coerce"
            )

        return df[_REGISTRO_FINAL_COLS]
