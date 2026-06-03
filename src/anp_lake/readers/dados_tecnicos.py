"""Leitor para dados técnicos de E&P.

Cobre:
- DS35: Acervo de Dados Técnicos do BDEP (poços públicos, sísmica, geoquímica,
  programas geofísicos)
- DS36: Dados Georreferenciados de Bacias (shapefiles — requer geopandas)
- DS37: Amostras de Rochas e Fluidos (testemunhos, plugues, fluidos, lâminas,
  seções polidas)
- DS38: Aquisição e Processamento de Dados Sísmicos (mensal, CSV/XLSX)

Exemplos
--------
>>> lake = ANPDataLake()
>>> df = lake.dados_tecnicos.pocos_publicos(bacia="Campos")
>>> df = lake.dados_tecnicos.sismica_publica(bacia="Santos")
>>> gdf = lake.dados_tecnicos.blocos_gdf(tipo="em_contrato")
>>> df = lake.dados_tecnicos.amostras(tipo="plugues", start="2018")
>>> df = lake.dados_tecnicos.aquisicao_sismica(start="2020-01")
"""

from __future__ import annotations

import glob
import warnings
from pathlib import Path
from typing import Literal

import pandas as pd

from .base import BaseReader
from ..utils.io import read_anp_csv


_TipoBloco = Literal["em_contrato", "campos_producao", "rodadas_encerradas", "pocos"]
_TipoAmostra = Literal[
    "calha", "celulas", "plugues", "laterais", "fluidos", "laminas", "secoes"
]

_BLOCO_FILES: dict[str, str] = {
    "em_contrato":       "blocos-em-contrato.shp",
    "campos_producao":   "campos-de-producao.shp",
    "rodadas_encerradas": "blocos-rodadas-encerradas.shp",
    "pocos":             "pocos.shp",
}

# Prefixos de padrão para os tipos de amostra DS37
_AMOSTRA_PREFIXES: dict[str, list[str]] = {
    "calha":    ["testemunhos-calha", "amostras-calha"],
    "celulas":  ["testemunhos-celulas", "amostras-celulas"],
    "plugues":  ["testemunhos-plugues", "amostras-plugues"],
    "laterais": ["testemunhos-laterais", "amostras-laterais"],
    "fluidos":  ["fluidos", "amostras-fluidos"],
    "laminas":  ["laminas-bioestratigraficas", "amostras-laminas"],
    "secoes":   ["secoes-polidas", "amostras-secoes"],
}


class DadosTecnicosReader(BaseReader):
    """Leitor de dados técnicos de E&P (DS35, DS36, DS37, DS38)."""

    _subdir = "05_dados_tecnicos"

    # ── Diretórios dos 4 datasets ──────────────────────────────────────────

    @property
    def _dir_bdep(self) -> Path:
        return self._dataset_dir / "35_acervo_dados_tecnicos_bdep"

    @property
    def _dir_georref(self) -> Path:
        return self._dataset_dir / "36_dados_georreferenciados_bacias"

    @property
    def _dir_amostras(self) -> Path:
        return self._dataset_dir / "37_amostras_rochas_fluidos"

    @property
    def _dir_aquisicao(self) -> Path:
        return self._dataset_dir / "38_aquisicao_processamento_dados"

    # ── Interface pública ──────────────────────────────────────────────────

    def get(self, **kwargs) -> pd.DataFrame:
        """Wrapper genérico — retorna poços públicos (DS35) por padrão."""
        return self.pocos_publicos(**kwargs)

    # ── DS35 — Acervo BDEP ────────────────────────────────────────────────

    def pocos_publicos(
        self,
        bacia: str | list[str] | None = None,
        operador: str | list[str] | None = None,
        tipo: str | list[str] | None = None,
    ) -> pd.DataFrame:
        """Poços públicos do acervo BDEP (DS35).

        Carrega todos os arquivos ``pocos-publicos-*.csv`` encontrados no
        diretório DS35 e concatena.  Usa o arquivo mais recente quando há
        sobreposição de dados.

        Parameters
        ----------
        bacia:
            Filtra por bacia sedimentar. Ex: ``"Campos"`` ou ``["Campos", "Santos"]``.
        operador:
            Filtra por empresa operadora.
        tipo:
            Filtra por tipo de poço. Ex: ``"Exploratório"``.

        Returns
        -------
        pd.DataFrame
            Colunas: poco, bacia, operador, tipo_poco, latitude, longitude,
            profundidade_m, data_conclusao, status
        """
        files = sorted(glob.glob(str(self._dir_bdep / "pocos-publicos-*.csv")))
        if not files:
            raise FileNotFoundError(
                f"Arquivos de poços públicos não encontrados em {self._dir_bdep}.\n"
                "Execute ANPDataLake.download() para baixar os dados do DS35."
            )

        frames = []
        for path in files:
            try:
                frames.append(read_anp_csv(path))
            except Exception as exc:
                warnings.warn(f"Erro ao ler {Path(path).name}: {exc}")

        if not frames:
            return pd.DataFrame()

        df = pd.concat(frames, ignore_index=True)
        df = df.drop_duplicates()
        df = self._clean_pocos_publicos(df)
        df = self._filter_str_col(df, "bacia", bacia)
        df = self._filter_str_col(df, "operador", operador)
        df = self._filter_str_col(df, "tipo_poco", tipo)
        return df.reset_index(drop=True)

    def sismica_publica(
        self,
        bacia: str | list[str] | None = None,
    ) -> pd.DataFrame:
        """Levantamentos sísmicos públicos do acervo BDEP (DS35).

        Carrega todos os arquivos ``sismica-publica-*.csv`` encontrados.

        Parameters
        ----------
        bacia:
            Filtra por bacia sedimentar.

        Returns
        -------
        pd.DataFrame
            Colunas: levantamento, bacia, empresa, tipo, km_2d, km2_3d,
            ano_inicio, ano_fim
        """
        files = sorted(glob.glob(str(self._dir_bdep / "sismica-publica-*.csv")))
        if not files:
            raise FileNotFoundError(
                f"Arquivos de sísmica pública não encontrados em {self._dir_bdep}.\n"
                "Execute ANPDataLake.download() para baixar os dados do DS35."
            )

        frames = []
        for path in files:
            try:
                frames.append(read_anp_csv(path))
            except Exception as exc:
                warnings.warn(f"Erro ao ler {Path(path).name}: {exc}")

        if not frames:
            return pd.DataFrame()

        df = pd.concat(frames, ignore_index=True)
        df = df.drop_duplicates()
        df = self._clean_sismica(df)
        df = self._filter_str_col(df, "bacia", bacia)
        return df.reset_index(drop=True)

    def programas_geofisicos(self) -> pd.DataFrame:
        """Programas geofísicos do acervo BDEP (DS35).

        Returns
        -------
        pd.DataFrame
            DataFrame com os dados de programas geofísicos disponíveis.
        """
        path = self._dir_bdep / "programas-geofisicos.csv"
        if not path.exists():
            raise FileNotFoundError(
                f"Arquivo não encontrado: {path}\n"
                "Execute ANPDataLake.download() para baixar os dados do DS35."
            )

        df = read_anp_csv(path)
        df = self._clean_programas_geofisicos(df)
        return df.reset_index(drop=True)

    # ── DS36 — Dados Georreferenciados ────────────────────────────────────

    def blocos_gdf(
        self,
        tipo: _TipoBloco = "em_contrato",
    ):
        """Dados georreferenciados de bacias em formato GeoDataFrame (DS36).

        Requer ``geopandas`` instalado (``pip install geopandas``).

        Parameters
        ----------
        tipo:
            Shapefile a carregar:
            - ``"em_contrato"`` — blocos com contrato ativo
            - ``"campos_producao"`` — campos de produção
            - ``"rodadas_encerradas"`` — blocos de rodadas encerradas
            - ``"pocos"`` — localização de poços

        Returns
        -------
        geopandas.GeoDataFrame
            GeoDataFrame com geometrias e atributos do shapefile selecionado.

        Raises
        ------
        ImportError
            Se ``geopandas`` não estiver instalado.
        FileNotFoundError
            Se o shapefile não for encontrado.
        """
        try:
            import geopandas as gpd
        except ImportError as exc:
            raise ImportError(
                "geopandas é necessário para ler dados georreferenciados.\n"
                "Instale com: pip install geopandas"
            ) from exc

        filename = _BLOCO_FILES.get(tipo)
        if not filename:
            raise ValueError(
                f"tipo='{tipo}' inválido. Opções: {list(_BLOCO_FILES)}"
            )

        path = self._dir_georref / filename
        if not path.exists():
            raise FileNotFoundError(
                f"Shapefile não encontrado: {path}\n"
                "Execute ANPDataLake.download() para baixar os dados do DS36."
            )

        return gpd.read_file(path)

    # ── DS37 — Amostras de Rochas e Fluidos ───────────────────────────────

    def amostras(
        self,
        tipo: _TipoAmostra | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Amostras de rochas e fluidos por tipo e período (DS37).

        Os arquivos são organizados por ano e tipo de amostra
        (ex.: ``testemunhos-plugues-2022.csv``, ``fluidos-2020.csv``).

        Parameters
        ----------
        tipo:
            Tipo de amostra: ``"calha"``, ``"celulas"``, ``"plugues"``,
            ``"laterais"``, ``"fluidos"``, ``"laminas"`` ou ``"secoes"``.
            Se None, carrega todos os tipos disponíveis.
        start:
            Ano inicial de corte. Ex: ``"2018"`` ou ``"2018-01"``.
        end:
            Ano final de corte. Ex: ``"2023"`` ou ``"2023-12"``.

        Returns
        -------
        pd.DataFrame
            Colunas: poco, bacia, operador, profundidade_topo_m,
            profundidade_base_m, tipo_amostra, data, demais colunas originais.
        """
        if not self._dir_amostras.exists():
            raise FileNotFoundError(
                f"Diretório DS37 não encontrado: {self._dir_amostras}.\n"
                "Execute ANPDataLake.download() para baixar os dados do DS37."
            )

        tipos = [tipo] if tipo is not None else list(_AMOSTRA_PREFIXES)
        frames = []

        for t in tipos:
            prefixes = _AMOSTRA_PREFIXES.get(t, [t])
            for prefix in prefixes:
                matched = sorted(
                    glob.glob(str(self._dir_amostras / f"{prefix}*.csv"))
                )
                for path in matched:
                    try:
                        df = read_anp_csv(path)
                        df = self._clean_amostras(df)
                        df["tipo_amostra"] = t
                        frames.append(df)
                    except Exception as exc:
                        warnings.warn(f"Erro ao ler {Path(path).name}: {exc}")

        if not frames:
            raise FileNotFoundError(
                f"Nenhum arquivo de amostras encontrado em {self._dir_amostras}.\n"
                "Execute ANPDataLake.download() para baixar os dados do DS37."
            )

        df = pd.concat(frames, ignore_index=True)

        if start and "data" in df.columns:
            df = df[df["data"] >= pd.Timestamp(start)]
        if end and "data" in df.columns:
            df = df[df["data"] <= pd.Timestamp(end)]

        return df.reset_index(drop=True)

    # ── DS38 — Aquisição e Processamento de Dados Sísmicos ────────────────

    def aquisicao_sismica(
        self,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Aquisição e processamento de dados sísmicos por mês (DS38).

        Carrega todos os arquivos mensais ``aquisicao-geofisica-AAAA-MM.csv``
        (ou ``.xlsx``) do diretório DS38, ignorando arquivos ``.zip``.

        Parameters
        ----------
        start:
            Data inicial de corte. Ex: ``"2020-01"``.
        end:
            Data final de corte. Ex: ``"2024-12"``.

        Returns
        -------
        pd.DataFrame
            Colunas: data, empresa, bacia, tipo_dado, km_2d, km2_3d,
            n_levantamentos
        """
        if not self._dir_aquisicao.exists():
            raise FileNotFoundError(
                f"Diretório DS38 não encontrado: {self._dir_aquisicao}.\n"
                "Execute ANPDataLake.download() para baixar os dados do DS38."
            )

        csv_files = sorted(glob.glob(str(self._dir_aquisicao / "aquisicao-geofisica-*.csv")))
        xlsx_files = sorted(glob.glob(str(self._dir_aquisicao / "aquisicao-geofisica-*.xlsx")))
        all_files = csv_files + xlsx_files

        # Exclui ZIPs e outros arquivos não-tabulares
        all_files = [f for f in all_files if not f.endswith(".zip")]

        if not all_files:
            raise FileNotFoundError(
                f"Arquivos de aquisição sísmica não encontrados em {self._dir_aquisicao}.\n"
                "Execute ANPDataLake.download() para baixar os dados do DS38."
            )

        frames = []
        for path in sorted(all_files):
            p = Path(path)
            try:
                if p.suffix.lower() == ".xlsx":
                    df = pd.read_excel(path)
                else:
                    df = read_anp_csv(path)
                frames.append(self._clean_aquisicao(df))
            except Exception as exc:
                warnings.warn(f"Erro ao ler {p.name}: {exc}")

        if not frames:
            return pd.DataFrame()

        df = pd.concat(frames, ignore_index=True)

        if start and "data" in df.columns:
            df = df[df["data"] >= pd.Timestamp(start)]
        if end and "data" in df.columns:
            df = df[df["data"] <= pd.Timestamp(end)]

        return df.reset_index(drop=True)

    # ── list_files override ────────────────────────────────────────────────

    def list_files(
        self,
        extensions: tuple[str, ...] = (".csv", ".zip", ".shp", ".xlsx"),
    ) -> list[Path]:
        """Lista todos os arquivos de dados disponíveis nos 4 subdiretórios DS35–DS38."""
        paths: list[Path] = []
        for d in (self._dir_bdep, self._dir_georref, self._dir_amostras, self._dir_aquisicao):
            if d.exists():
                paths.extend(p for p in d.rglob("*") if p.is_file() and p.suffix in extensions)
        return sorted(paths)

    # ── Internos — limpeza ────────────────────────────────────────────────

    def _clean_pocos_publicos(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Poço": "poco", "Nome do Poço": "poco", "Nome": "poco",
            "Bacia Sedimentar": "bacia", "Bacia": "bacia",
            "Operador": "operador", "Empresa": "operador",
            "Tipo de Poço": "tipo_poco", "Tipo": "tipo_poco",
            "Latitude": "latitude", "Longitude": "longitude",
            "Profundidade Total (m)": "profundidade_m",
            "Profundidade (m)": "profundidade_m",
            "Data de Conclusão": "data_conclusao",
            "Data Conclusão": "data_conclusao",
            "Status": "status", "Situação": "status",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})

        for col in ("latitude", "longitude"):
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        if "profundidade_m" in df.columns:
            df["profundidade_m"] = pd.to_numeric(df["profundidade_m"], errors="coerce")

        if "data_conclusao" in df.columns:
            df["data_conclusao"] = pd.to_datetime(df["data_conclusao"], errors="coerce")

        for col in ("bacia", "operador"):
            if col in df.columns:
                df[col] = df[col].astype("category")

        return df

    def _clean_sismica(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Levantamento": "levantamento", "Nome do Levantamento": "levantamento",
            "Bacia Sedimentar": "bacia", "Bacia": "bacia",
            "Empresa": "empresa", "Operador": "empresa",
            "Tipo": "tipo", "Tipo de Dado": "tipo",
            "Extensão 2D (km)": "km_2d", "km 2D": "km_2d", "2D (km)": "km_2d",
            "Área 3D (km²)": "km2_3d", "km² 3D": "km2_3d", "3D (km²)": "km2_3d",
            "Ano de Início": "ano_inicio", "Ano Início": "ano_inicio",
            "Ano de Fim": "ano_fim", "Ano Fim": "ano_fim",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})

        for col in ("km_2d", "km2_3d", "ano_inicio", "ano_fim"):
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        for col in ("bacia",):
            if col in df.columns:
                df[col] = df[col].astype("category")

        return df

    def _clean_programas_geofisicos(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Bacia Sedimentar": "bacia", "Bacia": "bacia",
            "Empresa": "empresa", "Operador": "empresa",
            "Programa": "programa", "Nome": "programa",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})

        for col in ("bacia",):
            if col in df.columns:
                df[col] = df[col].astype("category")

        return df

    def _clean_amostras(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Poço": "poco", "Nome do Poço": "poco",
            "Bacia Sedimentar": "bacia", "Bacia": "bacia",
            "Operador": "operador", "Empresa": "operador",
            "Profundidade Topo (m)": "profundidade_topo_m",
            "Prof. Topo (m)": "profundidade_topo_m",
            "Profundidade Base (m)": "profundidade_base_m",
            "Prof. Base (m)": "profundidade_base_m",
            "Data": "data", "Data de Coleta": "data",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})

        for col in ("profundidade_topo_m", "profundidade_base_m"):
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        if "data" in df.columns:
            df["data"] = pd.to_datetime(df["data"], errors="coerce")

        for col in ("bacia", "operador"):
            if col in df.columns:
                df[col] = df[col].astype("category")

        return df

    def _clean_aquisicao(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Data": "data", "Competência": "data", "Mês/Ano": "data",
            "Empresa": "empresa", "Operador": "empresa",
            "Bacia Sedimentar": "bacia", "Bacia": "bacia",
            "Tipo de Dado": "tipo_dado", "Tipo": "tipo_dado",
            "Extensão 2D (km)": "km_2d", "km 2D": "km_2d", "2D (km)": "km_2d",
            "Área 3D (km²)": "km2_3d", "km² 3D": "km2_3d", "3D (km²)": "km2_3d",
            "Número de Levantamentos": "n_levantamentos",
            "Nº de Levantamentos": "n_levantamentos",
            "Levantamentos": "n_levantamentos",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})

        if "data" in df.columns:
            df["data"] = pd.to_datetime(df["data"], errors="coerce")

        for col in ("km_2d", "km2_3d"):
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        if "n_levantamentos" in df.columns:
            df["n_levantamentos"] = pd.to_numeric(df["n_levantamentos"], errors="coerce")

        for col in ("bacia", "empresa", "tipo_dado"):
            if col in df.columns:
                df[col] = df[col].astype("category")

        return df
