"""Mapeamentos geográficos brasileiros usados nos datasets da ANP."""

from __future__ import annotations

REGIOES: dict[str, list[str]] = {
    "Norte": ["AC", "AM", "AP", "PA", "RO", "RR", "TO"],
    "Nordeste": ["AL", "BA", "CE", "MA", "PB", "PE", "PI", "RN", "SE"],
    "Centro-Oeste": ["DF", "GO", "MS", "MT"],
    "Sudeste": ["ES", "MG", "RJ", "SP"],
    "Sul": ["PR", "RS", "SC"],
}

UF_PARA_REGIAO: dict[str, str] = {
    uf: regiao for regiao, ufs in REGIOES.items() for uf in ufs
}

UF_NOMES: dict[str, str] = {
    "AC": "Acre", "AL": "Alagoas", "AM": "Amazonas", "AP": "Amapá",
    "BA": "Bahia", "CE": "Ceará", "DF": "Distrito Federal",
    "ES": "Espírito Santo", "GO": "Goiás", "MA": "Maranhão",
    "MG": "Minas Gerais", "MS": "Mato Grosso do Sul", "MT": "Mato Grosso",
    "PA": "Pará", "PB": "Paraíba", "PE": "Pernambuco", "PI": "Piauí",
    "PR": "Paraná", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte",
    "RO": "Rondônia", "RR": "Roraima", "RS": "Rio Grande do Sul",
    "SC": "Santa Catarina", "SE": "Sergipe", "SP": "São Paulo",
    "TO": "Tocantins",
}

PRODUTOS_COMBUSTIVEL = [
    "GASOLINA C", "GASOLINA C COMUM", "GASOLINA C ADITIVADA",
    "ETANOL HIDRATADO", "ÓLEO DIESEL", "ÓLEO DIESEL S10",
    "ÓLEO DIESEL S500", "GNV", "GLP",
]

PRODUTOS_DERIVADOS = [
    "GASOLINA A", "GASOLINA C", "ETANOL HIDRATADO", "ETANOL ANIDRO",
    "ÓLEO DIESEL", "ÓLEO DIESEL S10", "ÓLEO DIESEL S500",
    "GLP", "QUEROSENE DE AVIAÇÃO", "GASOLINA DE AVIAÇÃO",
    "QUEROSENE ILUMINANTE", "ÓLEO COMBUSTÍVEL", "ASFALTO",
    "BIODIESEL", "NAFTA", "SOLVENTES",
]


def uf_para_regiao(uf: str) -> str | None:
    return UF_PARA_REGIAO.get(uf.upper())


def ufs_da_regiao(regiao: str) -> list[str]:
    for nome, ufs in REGIOES.items():
        if nome.lower() == regiao.lower():
            return ufs
    return []


def normalizar_uf(valor: str) -> str:
    """Normaliza siglas e nomes de estado para a sigla de 2 letras."""
    v = valor.strip().upper()
    if v in UF_NOMES:
        return v
    for sigla, nome in UF_NOMES.items():
        if nome.upper() == v:
            return sigla
    return v
