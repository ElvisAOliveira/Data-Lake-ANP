"""Tests for the 18-item patch sprint (P0–P3).

All tests are offline: they use in-memory bytes / tmp directories so no
network access or downloaded data is required.
"""

from __future__ import annotations

import io
import os
import struct
import tempfile
from pathlib import Path

import pandas as pd
import pytest


# ── P0.1 / P0.3 — download: headers ──────────────────────────────────────────

def test_downloader_uses_browser_ua():
    from anp_lake.download import _USER_AGENT
    assert "Mozilla" in _USER_AGENT, "User-Agent deve ser browser-style"


def test_downloader_headers_no_key(monkeypatch):
    monkeypatch.delenv("DADOS_GOV_API_KEY", raising=False)
    from anp_lake.download import ANPDownloader
    d = ANPDownloader(Path("/tmp"))
    headers = d._build_headers()
    assert "Mozilla" in headers["User-Agent"]
    assert "chave-api-dados-abertos" not in headers


def test_downloader_headers_with_key(monkeypatch):
    monkeypatch.setenv("DADOS_GOV_API_KEY", "abc123")
    from anp_lake.download import ANPDownloader
    d = ANPDownloader(Path("/tmp"))
    headers = d._build_headers()
    assert headers.get("chave-api-dados-abertos") == "abc123"


# ── P1.4 — Lake alias ──────────────────────────────────────────────────────────

def test_lake_alias():
    from anp_lake import Lake, ANPDataLake
    assert Lake is ANPDataLake


# ── P1.7 — dialect sniffer ─────────────────────────────────────────────────────

def test_sniff_separator_semicolon():
    from anp_lake.utils.io import _sniff_separator
    raw = b"UF;Produto;Volume\nSP;DIESEL;1000\nRJ;DIESEL;900\n"
    assert _sniff_separator(raw, "utf-8") == ";"


def test_sniff_separator_comma():
    from anp_lake.utils.io import _sniff_separator
    raw = b"UF,Produto,Volume\nSP,DIESEL,1000\nRJ,DIESEL,900\n"
    assert _sniff_separator(raw, "utf-8") == ","


def test_read_anp_csv_comma_sep(tmp_path):
    from anp_lake.utils.io import read_anp_csv
    f = tmp_path / "test.csv"
    f.write_text("UF,Produto,Volume\nSP,DIESEL,1000\nRJ,DIESEL,900\n", encoding="utf-8")
    df = read_anp_csv(f)
    assert list(df.columns) == ["UF", "Produto", "Volume"]
    assert len(df) == 2


# ── P1.8 — magic bytes / XLSX-as-CSV ──────────────────────────────────────────

def test_is_binary_xlsx_true(tmp_path):
    from anp_lake.utils.io import _is_binary_xlsx
    # mínimo válido: um arquivo ZIP (PK\x03\x04)
    f = tmp_path / "dados.csv"
    # build a minimal valid zip
    import zipfile, io as _io
    buf = _io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("sheet.xml", "<root/>")
    f.write_bytes(buf.getvalue())
    assert _is_binary_xlsx(f) is True


def test_is_binary_xlsx_false(tmp_path):
    from anp_lake.utils.io import _is_binary_xlsx
    f = tmp_path / "real.csv"
    f.write_text("col1;col2\n1;2\n", encoding="utf-8")
    assert _is_binary_xlsx(f) is False


def test_read_anp_csv_routes_xlsx_magic(tmp_path):
    """read_anp_csv deve rotear para read_anp_xlsx quando detectar magic XLSX."""
    import zipfile, io as _io
    from anp_lake.utils.io import read_anp_csv

    # cria um XLSX mínimo (arquivo zip com planilha simples)
    # usando openpyxl para garantir OOXML válido
    try:
        import openpyxl
    except ImportError:
        pytest.skip("openpyxl não instalado")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["UF", "Volume"])
    ws.append(["SP", 1000])
    buf = _io.BytesIO()
    wb.save(buf)

    f = tmp_path / "movimentacao.csv"  # extensão .csv mas conteúdo XLSX
    f.write_bytes(buf.getvalue())

    df = read_anp_csv(f)
    assert "UF" in df.columns
    assert len(df) >= 1


# ── P1.5 — glob resolution para DS13 ──────────────────────────────────────────

def test_resolve_estado_file_glob(tmp_path):
    from anp_lake.readers.producao import ProducaoReader

    # cria estrutura de diretório DS13 com nome de arquivo não-padrão
    ds13_dir = tmp_path / "02_producao_logistica" / "13_producao_petroleo_gas_por_estado"
    ds13_dir.mkdir(parents=True)
    # arquivo com nome alternativo (republication)
    (ds13_dir / "producao-petroleo-m3-2024.csv").write_text(
        "Ano;Mês;Unidade da Federação;Localização;vol\n2024;1;RJ;Mar;100\n",
        encoding="utf-8",
    )
    reader = ProducaoReader(tmp_path)
    path = reader._resolve_estado_file("petroleo")
    assert path.exists()
    assert "petroleo" in path.name.lower()


def test_resolve_estado_file_legacy_fallback(tmp_path):
    from anp_lake.readers.producao import ProducaoReader, _ESTADO_FILES

    ds13_dir = tmp_path / "02_producao_logistica" / "13_producao_petroleo_gas_por_estado"
    ds13_dir.mkdir(parents=True)
    # usa exatamente o nome legado
    legacy_name = _ESTADO_FILES["petroleo"]
    (ds13_dir / legacy_name).write_text(
        "Ano;Mês;Unidade da Federação;Localização;vol\n2023;12;AM;Terra;50\n",
        encoding="utf-8",
    )
    reader = ProducaoReader(tmp_path)
    path = reader._resolve_estado_file("petroleo")
    assert path.name == legacy_name


def test_resolve_estado_file_missing_raises(tmp_path):
    from anp_lake.readers.producao import ProducaoReader

    ds13_dir = tmp_path / "02_producao_logistica" / "13_producao_petroleo_gas_por_estado"
    ds13_dir.mkdir(parents=True)  # dir existe mas sem arquivos
    reader = ProducaoReader(tmp_path)
    with pytest.raises(FileNotFoundError):
        reader._resolve_estado_file("petroleo")


# ── P1.6 — DS14 dynamic header detection ──────────────────────────────────────

def test_parse_poco_csv_no_preamble():
    from anp_lake.readers.producao import ProducaoReader

    csv_content = (
        "Período;Campo;Poço;Bacia;Estado;Operador;Petróleo (bbl/d)\n"
        "01/2021;TUPI;1-BRSA-001;Santos;RJ;PETROBRAS;12500\n"
    ).encode("utf-8")
    df = ProducaoReader._parse_poco_csv(csv_content, "test.csv")
    assert "Período" in df.columns or "Período" in df.columns
    assert len(df) == 1


def test_parse_poco_csv_sigep_preamble():
    """Preâmbulo SIGEP antes do cabeçalho real deve ser detectado e ignorado."""
    from anp_lake.readers.producao import ProducaoReader

    preamble = "SIGEP-ANP\nRELATÓRIO OPERACIONAL\nData de extração: 15/03/2016\n\n"
    header = "Período;Campo;Poço;Bacia;Estado;Operador;Petróleo (bbl/d)\n"
    data = "01/2016;RONCADOR;1-BRSA-500;Campos;RJ;PETROBRAS;8000\n"
    csv_content = (preamble + header + data).encode("latin-1")

    df = ProducaoReader._parse_poco_csv(csv_content, "producao-poco-2016.csv")
    assert len(df) == 1
    assert "Período" in df.columns or "Poço" in df.columns


# ── P2.11 — days_of_cover segmento filter ─────────────────────────────────────

def test_days_of_cover_segmento_filter(tmp_path):
    from anp_lake.readers.logistica import LogisticaReader

    # Cria arquivos DS06 e DS18 mínimos
    ds06 = tmp_path / "01_precos_abastecimento" / "06_tancagem_abastecimento_nacional"
    ds18 = tmp_path / "02_producao_logistica" / "18_movimentacao_derivados_biocombustiveis"
    ds06.mkdir(parents=True)
    ds18.mkdir(parents=True)

    # DS06 com dois segmentos
    (ds06 / "tancagem.csv").write_text(
        "Competência;UF;Produto;Segmento;Capacidade Total (m³)\n"
        "01/2024;SP;DIESEL;TERMINAL;50000\n"
        "01/2024;SP;ETANOL;USINA;200000\n",
        encoding="utf-8",
    )
    (ds18 / "movimentacao.csv").write_text(
        "Competência;UF;Produto;Modal;Volume (m³)\n"
        "01/2024;SP;DIESEL;Rodoviário;10000\n",
        encoding="utf-8",
    )

    reader = LogisticaReader(tmp_path)
    # sem filtro: capacidade inclui usina (250000)
    doc_all = reader.days_of_cover("DIESEL", uf="SP")
    # com filtro: apenas TERMINAL (50000)
    doc_term = reader.days_of_cover("DIESEL", uf="SP",
                                    segmentos_distribuicao=["TERMINAL"])
    assert not doc_all.empty
    assert not doc_term.empty
    assert doc_term["capacidade_m3"].iloc[0] < doc_all["capacidade_m3"].iloc[0]


# ── P2.12 — normalization litros → m³ in DS18 ─────────────────────────────────

def test_movimentacao_litros_to_m3(tmp_path):
    from anp_lake.readers.logistica import LogisticaReader

    ds18 = tmp_path / "02_producao_logistica" / "18_movimentacao_derivados_biocombustiveis"
    ds18.mkdir(parents=True)
    (ds18 / "mov.csv").write_text(
        "Competência;UF;Produto;Modal;Volume (l)\n"
        "01/2024;SP;GASOLINA C;Rodoviário;1000000\n",  # 1.000.000 L = 1.000 m³
        encoding="utf-8",
    )
    reader = LogisticaReader(tmp_path)
    df = reader.movimentacao()
    assert not df.empty
    assert "volume_m3" in df.columns
    assert abs(df["volume_m3"].iloc[0] - 1000.0) < 1.0


# ── P2.14 — geo_grain em biocombustíveis ──────────────────────────────────────

def test_biocombustiveis_geo_grain(tmp_path):
    from anp_lake.readers.biocombustiveis import BiocombustiveisReader

    ds16 = tmp_path / "02_producao_logistica" / "16_producao_biocombustiveis"
    ds16.mkdir(parents=True)
    (ds16 / "biodiesel-2005-2023.csv").write_text(
        "Ano;Mês;Grande Região;Estado;Produto;Volume (m³)\n"
        "2022;1;Sudeste;SP;BIODIESEL;5000\n"
        "2023;12;Sul;PR;BIODIESEL;8000\n",
        encoding="utf-8",
    )
    (ds16 / "biodiesel-2024-atual.csv").write_text(
        "Ano;Mês;Grande Região;Produto;Volume (m³)\n"
        "2024;3;Centro-Oeste;BIODIESEL;12000\n",
        encoding="utf-8",
    )
    reader = BiocombustiveisReader(tmp_path)
    df = reader.get(produto="BIODIESEL")
    assert "geo_grain" in df.columns
    assert set(df["geo_grain"]).issubset({"uf", "regiao"})
    # linhas de 2022/2023 devem ter geo_grain='uf'
    old = df[df["ano"] <= 2023]
    assert (old["geo_grain"] == "uf").all()


# ── P3.16 — Parquet cache ─────────────────────────────────────────────────────

def test_write_read_cache_pickle(tmp_path):
    """Fallback para pickle quando pyarrow não está disponível."""
    from unittest.mock import patch
    from anp_lake.utils.io import write_cache, read_cache

    df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
    base = tmp_path / "cache"

    with patch("anp_lake.utils.io._parquet_available", return_value=False):
        out = write_cache(df, base)
        assert out.suffix == ".pkl"
        loaded = read_cache(base)
    assert loaded is not None
    pd.testing.assert_frame_equal(df, loaded)


def test_write_read_cache_parquet(tmp_path):
    """Parquet quando pyarrow disponível."""
    pytest.importorskip("pyarrow")
    from anp_lake.utils.io import write_cache, read_cache

    df = pd.DataFrame({"x": [10, 20], "y": [0.5, 1.5]})
    base = tmp_path / "cache"
    out = write_cache(df, base)
    assert out.suffix == ".parquet"
    loaded = read_cache(base)
    assert loaded is not None
    pd.testing.assert_frame_equal(df, loaded)


def test_read_cache_missing(tmp_path):
    from anp_lake.utils.io import read_cache
    result = read_cache(tmp_path / "nonexistent")
    assert result is None


# ── P3.18 — data_dictionary.yaml exists and is valid YAML ─────────────────────

def test_data_dictionary_exists():
    dd_path = Path(__file__).parent.parent / "data_dictionary.yaml"
    assert dd_path.exists(), "data_dictionary.yaml não encontrado na raiz do projeto"


def test_data_dictionary_parseable():
    pytest.importorskip("yaml")
    import yaml
    dd_path = Path(__file__).parent.parent / "data_dictionary.yaml"
    with dd_path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    assert isinstance(data, dict)
    assert "DS01_precos" in data
    assert "DS14_producao_poco" in data
    assert "DS32_participacoes" in data
