"""Utilitários de I/O para leitura dos CSVs da ANP."""

from __future__ import annotations

import zipfile
from pathlib import Path
from typing import Any

import chardet
import pandas as pd


_ANP_CSV_DEFAULTS: dict[str, Any] = {
    "sep": ";",
    "decimal": ",",
    "thousands": ".",
    "low_memory": False,
}

_XLSX_EXTENSIONS = frozenset((".xlsx", ".xls"))

# Assinatura dos formatos binários
_OOXML_MAGIC = b"PK\x03\x04"   # ZIP/OOXML — XLSX mascarado como .csv
_XLS_MAGIC   = b"\xd0\xcf\x11\xe0"  # OLE2 compound — XLS antigo


def _sniff_separator(raw: bytes, encoding: str) -> str:
    """Detecta o separador de campo (';' ou ',') a partir das primeiras linhas."""
    try:
        head = raw[:4096].decode(encoding, errors="replace")
    except Exception:
        return ";"
    first_lines = head.splitlines()[:5]
    semicolons = sum(line.count(";") for line in first_lines)
    commas     = sum(line.count(",") for line in first_lines)
    return "," if commas > semicolons else ";"


def _is_binary_xlsx(path: Path) -> bool:
    """True se o arquivo começa com a assinatura OOXML (ZIP), independente da extensão."""
    try:
        magic = path.read_bytes()[:4]
        return magic == _OOXML_MAGIC
    except Exception:
        return False


def detect_encoding(path: Path, sample_bytes: int = 32_768) -> str:
    raw = path.read_bytes()[:sample_bytes]
    result = chardet.detect(raw)
    enc = result.get("encoding") or "utf-8"
    # normaliza variantes comuns
    return enc.lower().replace("iso-8859-1", "latin-1").replace("windows-1252", "latin-1")


def read_anp_csv(path: Path | str, **kwargs: Any) -> pd.DataFrame:
    """Lê um CSV da ANP detectando encoding e separador automaticamente.

    Se o arquivo tiver assinatura OOXML (arquivo XLSX nomeado como .csv —
    ocorre no DS19), roteia para ``read_anp_xlsx`` transparentemente.

    Aplica os defaults do formato ANP (sep=';', decimal=',') mas permite
    sobrescrever qualquer argumento via kwargs.
    """
    path = Path(path)  # aceita strings de glob.glob()

    # P1.8 — DS19: XLSX mascarado como .csv
    if _is_binary_xlsx(path):
        return read_anp_xlsx(path)

    raw = path.read_bytes()
    enc = detect_encoding(path)

    # P1.7 — dialeto: sniffer de separador
    if "sep" not in kwargs:
        kwargs = {"sep": _sniff_separator(raw, enc), **kwargs}

    params = {**_ANP_CSV_DEFAULTS, "encoding": enc, **kwargs}
    try:
        return pd.read_csv(path, **params)
    except UnicodeDecodeError:
        params["encoding"] = "latin-1"
        return pd.read_csv(path, **params)


def read_anp_zip(path: Path, pattern: str = "*.csv", **kwargs: Any) -> pd.DataFrame:
    """Lê CSVs dentro de um ZIP da ANP, concatenando todos os arquivos que casam com pattern."""
    frames: list[pd.DataFrame] = []
    with zipfile.ZipFile(path) as zf:
        for name in zf.namelist():
            if Path(name).match(pattern):
                with zf.open(name) as f:
                    enc = chardet.detect(f.read(32_768)).get("encoding") or "utf-8"
                with zf.open(name) as f:
                    params = {**_ANP_CSV_DEFAULTS, "encoding": enc, **kwargs}
                    try:
                        frames.append(pd.read_csv(f, **params))
                    except UnicodeDecodeError:
                        params["encoding"] = "latin-1"
                        with zf.open(name) as f2:
                            frames.append(pd.read_csv(f2, **params))
    if not frames:
        raise FileNotFoundError(f"Nenhum arquivo '{pattern}' encontrado em {path}")
    return pd.concat(frames, ignore_index=True)


def read_anp_xlsx(path: Path, **kwargs: Any) -> pd.DataFrame:
    """Lê uma planilha Excel (.xlsx/.xls) da ANP, concatenando todas as abas com dados."""
    xl = pd.ExcelFile(path)
    frames = []
    for sheet in xl.sheet_names:
        try:
            df = pd.read_excel(xl, sheet_name=sheet, **kwargs)
            if not df.empty:
                frames.append(df)
        except Exception:
            pass
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True) if len(frames) > 1 else frames[0]


def read_anp_json(path: Path, **kwargs: Any) -> pd.DataFrame:
    """Lê um arquivo JSON da ANP, normalizando records ou arrays aninhados."""
    import json as _json

    raw = _json.loads(path.read_bytes())
    if isinstance(raw, list):
        return pd.json_normalize(raw, **kwargs)
    # tenta encontrar a chave que contém a lista de registros
    for key in ("data", "dados", "records", "results", "itens"):
        if isinstance(raw.get(key), list):
            return pd.json_normalize(raw[key], **kwargs)
    # fallback: normaliza o objeto inteiro
    return pd.json_normalize(raw, **kwargs)


def read_anp_file(path: Path, **kwargs: Any) -> pd.DataFrame:
    """Despacha para o leitor correto baseado na extensão e, quando necessário,
    na assinatura binária do arquivo (ex.: XLSX nomeado como .csv)."""
    suffix = path.suffix.lower()
    if suffix == ".zip":
        return read_anp_zip(path, **kwargs)
    if suffix in _XLSX_EXTENSIONS:
        return read_anp_xlsx(path, **kwargs)
    if suffix == ".json":
        return read_anp_json(path, **kwargs)
    # Para .csv e outros: read_anp_csv já trata magic bytes internamente
    return read_anp_csv(path, **kwargs)


def collect_files(
    directory: Path,
    extensions: tuple[str, ...] = (".csv", ".zip", ".xlsx"),
) -> list[Path]:
    """Retorna todos os arquivos com as extensões dadas, em ordem."""
    return sorted(p for ext in extensions for p in directory.rglob(f"*{ext}"))


# ── Cache Parquet (P3.16) ───────────────────────────────────────────────────────

def _parquet_available() -> bool:
    try:
        import pyarrow  # noqa: F401
        return True
    except ImportError:
        return False


def write_cache(df: pd.DataFrame, path: Path) -> Path:
    """Grava um DataFrame em cache Parquet (se pyarrow disponível) ou pickle.

    Retorna o caminho efetivamente gravado.
    """
    if _parquet_available():
        out = path.with_suffix(".parquet")
        df.to_parquet(out, index=True, engine="pyarrow")
        return out
    out = path.with_suffix(".pkl")
    df.to_pickle(out)
    return out


def read_cache(path: Path) -> pd.DataFrame | None:
    """Lê um cache gravado por ``write_cache``, tentando Parquet e pickle.

    Retorna ``None`` se nenhum cache for encontrado.
    """
    for suffix, reader in (
        (".parquet", lambda p: pd.read_parquet(p, engine="pyarrow")),
        (".pkl", pd.read_pickle),
    ):
        candidate = path.with_suffix(suffix)
        if candidate.exists():
            try:
                return reader(candidate)
            except Exception:
                continue
    return None


def parse_anp_date(series: pd.Series, format: str | None = None) -> pd.Series:
    """Converte colunas de data no formato ANP (DD/MM/AAAA ou MM/AAAA)."""
    if format:
        return pd.to_datetime(series, format=format, errors="coerce")
    # tenta inferir
    sample = series.dropna().iloc[0] if not series.dropna().empty else ""
    if isinstance(sample, str) and sample.count("/") == 2:
        return pd.to_datetime(series, format="%d/%m/%Y", errors="coerce")
    if isinstance(sample, str) and sample.count("/") == 1:
        return pd.to_datetime(series, format="%m/%Y", errors="coerce")
    return pd.to_datetime(series, errors="coerce")
