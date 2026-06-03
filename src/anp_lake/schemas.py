"""Schemas de colunas e tipos esperados para cada dataset da ANP.

Cada schema é um dict coluna → dtype pandas, usado para enforçar tipos
após a leitura dos CSVs e garantir consistência entre arquivos de períodos diferentes.
"""

from __future__ import annotations

import pandas as pd

# ── DS01 — Série Histórica de Preços ─────────────────────────────────────────

PRECOS_DTYPES: dict[str, str] = {
    "Regiao - Sigla":          "category",
    "Estado - Sigla":          "category",
    "Municipio":               "object",
    "Revenda":                 "object",
    "CNPJ da Revenda":         "object",
    "Bandeira":                "category",
    "Produto":                 "category",
    "Unidade de Medida":       "category",
    "Valor de Venda":          "Float64",
    "Valor de Compra":         "Float64",
}

PRECOS_DATE_COL = "Data da Coleta"
PRECOS_RENAME: dict[str, str] = {
    "Regiao - Sigla":    "regiao",
    "Estado - Sigla":    "uf",
    "Municipio":         "municipio",
    "Revenda":           "revenda",
    "CNPJ da Revenda":   "cnpj_revenda",
    "Bandeira":          "bandeira",
    "Produto":           "produto",
    "Unidade de Medida": "unidade",
    "Valor de Venda":    "preco_venda",
    "Valor de Compra":   "preco_compra",
    "Data da Coleta":    "data_coleta",
}

# ── DS13 — Produção de Petróleo e Gás por Estado ─────────────────────────────

PRODUCAO_ESTADO_DTYPES: dict[str, str] = {
    "Ano":                        "Int32",
    "Mês":                        "Int8",
    "Grande Região":              "category",
    "Unidade da Federação":       "category",
    "Localização":                "category",
}

PRODUCAO_ESTADO_RENAME: dict[str, str] = {
    "Ano":                  "ano",
    "Mês":                  "mes",
    "Grande Região":        "regiao",
    "Unidade da Federação": "uf",
    "Localização":          "localizacao",
}

# ── DS14 — Produção por Poço ──────────────────────────────────────────────────

PRODUCAO_POCO_DTYPES: dict[str, str] = {
    "Período":          "object",
    "Campo":            "object",
    "Poço":             "object",
    "Bacia":            "category",
    "Estado":           "category",
    "Operador":         "object",
    "Contrato":         "object",
    "Localização":      "category",
    "Petróleo (bbl/d)": "Float64",
    "Gás (Mm³/d)":      "Float64",
    "Grau API":         "Float32",
}

# ── DS16 — Produção de Biocombustíveis ───────────────────────────────────────

BIOCOMB_DTYPES: dict[str, str] = {
    "Ano":              "Int32",
    "Mês":              "Int8",
    "Grande Região":    "category",
    "Estado":           "category",
    "Produto":          "category",
    "Volume (m³)":      "Float64",
}

BIOCOMB_RENAME: dict[str, str] = {
    "Ano":           "ano",
    "Mês":           "mes",
    "Grande Região": "regiao",
    "Estado":        "uf",
    "Produto":       "produto",
    "Volume (m³)":   "volume_m3",
}

# ── DS17 — Vendas de Derivados e Biocombustíveis ──────────────────────────────

VENDAS_DTYPES: dict[str, str] = {
    "Ano":              "Int32",
    "Mês":              "Int8",
    "Grande Região":    "category",
    "Estado":           "category",
    "Produto":          "category",
    "Vendas (m³)":      "Float64",
}

VENDAS_RENAME: dict[str, str] = {
    "Ano":          "ano",
    "Mês":          "mes",
    "Grande Região":"regiao",
    "Estado":       "uf",
    "Produto":      "produto",
    "Vendas (m³)":  "vendas_m3",
}

# ── DS09 — PMQC ───────────────────────────────────────────────────────────────

PMQC_DTYPES: dict[str, str] = {
    "Ano":              "Int32",
    "Mês":              "Int8",
    "Estado":           "category",
    "Municipio":        "object",
    "Produto":          "category",
    "CNPJ":             "object",
    "Bandeira":         "category",
    "Resultado":        "category",
}

# ── DS32 — Participações Governamentais (Royalties) ───────────────────────────

ROYALTIES_DTYPES: dict[str, str] = {
    "Ano":          "Int32",
    "Mês":          "Int8",
    "Campo":        "object",
    "Operador":     "object",
    "Bacia":        "category",
    "Estado":       "category",
    "Município":    "object",
    "Valor (R$)":   "Float64",
}

ROYALTIES_RENAME: dict[str, str] = {
    "Ano":        "ano",
    "Mês":        "mes",
    "Campo":      "campo",
    "Operador":   "operador",
    "Bacia":      "bacia",
    "Estado":     "uf",
    "Município":  "municipio",
    "Valor (R$)": "valor_rs",
}


def apply_schema(
    df: pd.DataFrame,
    dtypes: dict[str, str],
    rename: dict[str, str] | None = None,
) -> pd.DataFrame:
    """Aplica schema de tipos e renomeia colunas de forma segura."""
    for col, dtype in dtypes.items():
        if col in df.columns:
            try:
                df[col] = df[col].astype(dtype)
            except (ValueError, TypeError):
                pass  # mantém o tipo original se a conversão falhar
    if rename:
        df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
    return df
