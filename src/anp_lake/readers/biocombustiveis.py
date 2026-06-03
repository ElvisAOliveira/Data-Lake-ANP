"""Leitor para DS16 — Produção de Biocombustíveis.

Biodiesel (2005–atual) e etanol anidro/hidratado (2012–atual) por região.

Exemplos
--------
>>> lake = ANPDataLake()
>>> df = lake.biocombustiveis.get(produto="BIODIESEL")
>>> df = lake.biocombustiveis.serie_nacional(produto="ETANOL HIDRATADO")
>>> df = lake.biocombustiveis.participacao_regional(ano=2023)
"""

from __future__ import annotations

from typing import Literal

import pandas as pd

from .base import BaseReader
from ..utils.io import read_anp_csv


_PRODUTOS = Literal["BIODIESEL", "ETANOL ANIDRO", "ETANOL HIDRATADO"]

_FILE_MAP = {
    "BIODIESEL_HISTORICO": "biodiesel-2005-2023.csv",
    "BIODIESEL_ATUAL":     "biodiesel-2024-atual.csv",
    "ETANOL ANIDRO":       "etanol-anidro-2012-atual.csv",
    "ETANOL HIDRATADO":    "etanol-hidratado-2012-atual.csv",
}


class BiocombustiveisReader(BaseReader):
    """Leitor de produção de biocombustíveis — biodiesel e etanol (DS16)."""

    _subdir = "02_producao_logistica/16_producao_biocombustiveis"

    def get(
        self,
        produto: _PRODUTOS | None = None,
        regiao: str | list[str] | None = None,
        uf: str | list[str] | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        """Produção de biocombustíveis com filtros.

        Parameters
        ----------
        produto:
            ``"BIODIESEL"``, ``"ETANOL ANIDRO"`` ou ``"ETANOL HIDRATADO"``.
            Se None, retorna todos os produtos disponíveis localmente.
        regiao:
            Grande região. Ex: ``"Centro-Oeste"``.
        uf:
            UF (disponível apenas para dados até 2023).
        start / end:
            Intervalo temporal. Ex: ``"2018-01"`` a ``"2023-12"``.

        Returns
        -------
        pd.DataFrame
            Colunas: ano, mes, data, regiao, uf (quando disponível),
            produto, volume_m3
        """
        self._require_data()
        frames = self._load_produto(produto, start, end)
        if not frames:
            return pd.DataFrame()

        df = pd.concat(frames, ignore_index=True)
        df = self._filter_str_col(df, "regiao", regiao)
        df = self._filter_str_col(df, "uf", uf)
        if start and "data" in df.columns:
            df = df[df["data"] >= pd.Timestamp(start)]
        if end and "data" in df.columns:
            df = df[df["data"] <= pd.Timestamp(end)]
        return df.reset_index(drop=True)

    def serie_nacional(
        self,
        produto: _PRODUTOS | None = None,
        freq: Literal["ME", "QE", "YE"] = "ME",
    ) -> pd.DataFrame:
        """Série temporal de produção nacional agregada.

        Returns
        -------
        pd.DataFrame
            Colunas: periodo, produto, volume_m3
        """
        df = self.get(produto=produto)
        if df.empty:
            return pd.DataFrame()

        df["periodo"] = df["data"].dt.to_period(freq)
        grp_cols = ["periodo", "produto"] if "produto" in df.columns else ["periodo"]
        return (
            df.groupby(grp_cols, observed=True)["volume_m3"]
            .sum()
            .reset_index()
        )

    def participacao_regional(
        self,
        produto: _PRODUTOS | None = None,
        ano: int | None = None,
    ) -> pd.DataFrame:
        """Participação percentual de cada região na produção total.

        Returns
        -------
        pd.DataFrame
            Colunas: regiao, volume_m3, share_pct  (e produto se múltiplos)
        """
        start = f"{ano}-01" if ano else None
        end = f"{ano}-12" if ano else None
        df = self.get(produto=produto, start=start, end=end)
        if df.empty:
            return pd.DataFrame()

        grp = ["regiao", "produto"] if "produto" in df.columns else ["regiao"]
        resultado = (
            df.groupby(grp, observed=True)["volume_m3"]
            .sum()
            .reset_index()
        )
        total = resultado["volume_m3"].sum()
        resultado["share_pct"] = (resultado["volume_m3"] / total * 100).round(2)
        return resultado.sort_values("volume_m3", ascending=False)

    def crescimento_anual(self, produto: _PRODUTOS | None = None) -> pd.DataFrame:
        """Taxa de crescimento anual da produção."""
        df = self.get(produto=produto)
        if df.empty:
            return pd.DataFrame()

        grp = ["ano", "produto"] if "produto" in df.columns else ["ano"]
        anual = (
            df.groupby(grp, observed=True)["volume_m3"]
            .sum()
            .reset_index()
            .sort_values(grp)
        )
        anual["crescimento_pct"] = (
            anual.groupby("produto", observed=True)["volume_m3"].pct_change() * 100
            if "produto" in anual.columns
            else anual["volume_m3"].pct_change() * 100
        )
        return anual.round(2)

    # ── Internos ───────────────────────────────────────────────────────────

    def _load_produto(
        self,
        produto: str | None,
        start: str | None,
        end: str | None,
    ) -> list[pd.DataFrame]:
        frames = []
        targets = self._resolve_files(produto)

        for key, filename in targets.items():
            path = self._dataset_dir / filename
            if not path.exists():
                continue
            try:
                df = read_anp_csv(path)
                df = self._clean(df)
                # injeta coluna produto se o arquivo não a tiver
                if "produto" not in df.columns:
                    prod_name = "BIODIESEL" if "BIODIESEL" in key else key
                    df["produto"] = prod_name
                frames.append(df)
            except Exception as exc:
                import warnings
                warnings.warn(f"Erro ao ler {filename}: {exc}")

        return frames

    def _resolve_files(self, produto: str | None) -> dict[str, str]:
        if produto is None:
            return _FILE_MAP
        p = produto.upper()
        if p == "BIODIESEL":
            return {
                "BIODIESEL_HISTORICO": _FILE_MAP["BIODIESEL_HISTORICO"],
                "BIODIESEL_ATUAL":     _FILE_MAP["BIODIESEL_ATUAL"],
            }
        if p in _FILE_MAP:
            return {p: _FILE_MAP[p]}
        raise ValueError(
            f"produto='{produto}' não reconhecido. "
            "Opções: BIODIESEL, ETANOL ANIDRO, ETANOL HIDRATADO"
        )

    def _clean(self, df: pd.DataFrame) -> pd.DataFrame:
        rename = {
            "Ano": "ano", "Mês": "mes",
            "Grande Região": "regiao",
            "Estado": "uf",
            "Produto": "produto",
            "Volume (m³)": "volume_m3",
        }
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})

        for col in ("ano", "mes"):
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int32")

        if "ano" in df.columns and "mes" in df.columns:
            df["data"] = pd.to_datetime(
                df["ano"].astype(str) + "-" + df["mes"].astype(str).str.zfill(2),
                format="%Y-%m", errors="coerce",
            )

        if "volume_m3" in df.columns:
            df["volume_m3"] = pd.to_numeric(df["volume_m3"], errors="coerce")

        for col in ("produto", "regiao", "uf"):
            if col in df.columns:
                df[col] = df[col].str.strip().str.upper().astype("category")

        # P2.14 — granularidade geográfica disponível por período:
        # até 2023: UF + Grande Região; de 2024 em diante: apenas Grande Região
        if "data" in df.columns and "ano" in df.columns:
            has_uf = "uf" in df.columns and df["uf"].notna().any()
            year_max = int(df["ano"].dropna().max()) if df["ano"].notna().any() else 0
            df["geo_grain"] = "regiao"
            if has_uf:
                # marca linhas até 2023 que tenham UF como granularidade UF
                mask_has_uf = df["uf"].notna() & (df["ano"].fillna(0) <= 2023)
                df.loc[mask_has_uf, "geo_grain"] = "uf"

        return df
