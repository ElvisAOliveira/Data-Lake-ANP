"""Classe base para todos os leitores de datasets da ANP."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

import pandas as pd

from ..utils.io import collect_files


class BaseReader(ABC):
    """Base para leitores de datasets ANP.

    Cada subclasse representa um dataset (ou grupo de datasets relacionados)
    e provê métodos de carregamento, filtragem e agregação específicos.

    Parameters
    ----------
    data_dir:
        Diretório raiz do data lake (contém as subpastas por grupo/dataset).
    """

    #: subdiretório relativo a data_dir onde ficam os arquivos deste dataset
    _subdir: str = ""

    def __init__(self, data_dir: Path) -> None:
        self._data_dir = Path(data_dir)
        self._dataset_dir = self._data_dir / self._subdir

    # ── Interface pública ──────────────────────────────────────────────────

    @abstractmethod
    def get(self, **kwargs: Any) -> pd.DataFrame:
        """Retorna DataFrame filtrado conforme os parâmetros fornecidos."""

    def list_files(self, extensions: tuple[str, ...] = (".csv", ".zip", ".xlsx")) -> list[Path]:
        """Lista todos os arquivos de dados disponíveis localmente."""
        return collect_files(self._dataset_dir, extensions)

    @property
    def has_data(self) -> bool:
        """True se há pelo menos um arquivo de dados baixado."""
        return bool(self.list_files())

    # ── Helpers internos ───────────────────────────────────────────────────

    def _require_data(self) -> None:
        if not self._dataset_dir.exists():
            raise FileNotFoundError(
                f"Diretório não encontrado: {self._dataset_dir}\n"
                "Execute ANPDataLake.download() ou baixe os arquivos manualmente."
            )
        if not self.has_data:
            raise FileNotFoundError(
                f"Nenhum arquivo de dados encontrado em {self._dataset_dir}.\n"
                "Execute ANPDataLake.download() para baixar os dados."
            )

    @staticmethod
    def _filter_periodo(
        df: pd.DataFrame,
        date_col: str,
        start: str | None,
        end: str | None,
    ) -> pd.DataFrame:
        if start:
            df = df[df[date_col] >= pd.Timestamp(start)]
        if end:
            df = df[df[date_col] <= pd.Timestamp(end)]
        return df

    @staticmethod
    def _filter_str_col(
        df: pd.DataFrame,
        col: str,
        values: str | list[str] | None,
    ) -> pd.DataFrame:
        if values is None or col not in df.columns:
            return df
        if isinstance(values, str):
            values = [values]
        values_upper = [v.upper() for v in values]
        return df[df[col].str.upper().isin(values_upper)]

    def __repr__(self) -> str:
        files = len(self.list_files())
        return f"{self.__class__.__name__}(dir={self._dataset_dir}, arquivos={files})"
