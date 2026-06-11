"""
Exemplo 14 — Tese Vibra | Tranche I: Share-Gap White-Space Map
==============================================================
Mapa de alocação de capital município-a-município para o follow-on da Vibra.

A ideia central (o "edge"): bancos de investimento raciocinam com share
NACIONAL (~25%). Mas a demanda e a presença física variam radicalmente por
município. Cruzando a demanda municipal de diesel (DS17) com o footprint de
postos por BANDEIRA (DS03), reconstruímos onde a Vibra está SUB-indexada em
mercados que CRESCEM — exatamente o white-space de aquisição que não aparece
numa média nacional.

  A) Camada de DEMANDA   — DS17 vendas municipais de diesel: nível + CAGR
  B) Camada de PRESENÇA  — DS03 revendedores por bandeira: share de postos Vibra
  C) JOIN + SCORE        — percentis de (tamanho × crescimento × gap de share)
  D) Enriquecimento DS18 — volume real por distribuidora (opcional, com fallback)
  E) OUTPUTS             — ranking de alvos (CSV) + quadrante (PNG) + sumário

Saídas em: analytics/outputs/
    vibra_share_gap_municipios.csv   — tabela completa rankeada
    vibra_share_gap_top50.csv        — lista de alvos prioritários
    vibra_share_gap_quadrant.png     — quadrante demanda × share (se matplotlib)

Pré-requisito de dados (rodar 1x e commitar os CSVs):
    from anp_lake import ANPDataLake
    lake = ANPDataLake()
    lake.download("vendas-de-derivados-de-petroleo-e-biocombustiveis")
    lake.download("dados-cadastrais-dos-revendedores-varejistas-de-combustiveis-automotivos")
"""

from __future__ import annotations

import sys
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

from anp_lake import ANPDataLake
from anp_lake.utils.io import read_anp_csv

# Subdiretórios-fonte (relativos a ./data) — o script DESCOBRE o CSV dentro deles,
# então funciona independentemente do nome com que o arquivo foi salvo/baixado.
SUBDIR_DS17 = "02_producao_logistica/17_vendas_derivados_biocombustiveis"
SUBDIR_DS03 = "01_precos_abastecimento/03_cadastro_revendedores_varejistas"
SUBDIR_DS18 = "02_producao_logistica/18_movimentacao_derivados_biocombustiveis"

# ── Parâmetros (ajuste à tese) ───────────────────────────────────────────────
JANELA_CAGR      = 5          # anos para a taxa de crescimento da demanda
MIN_VOL_M3       = 5_000      # piso de demanda anual p/ um município ser "investível"
MIN_POSTOS       = 3          # piso de postos p/ o share municipal ser confiável
PESOS            = {"tamanho": 0.40, "crescimento": 0.30, "gap": 0.30}
TOP_N            = 50

# Rótulos de bandeira (a ANP variou ao longo do tempo — o passo (B) imprime
# os valores reais p/ você calibrar). Vibra já foi "BR"/"PETROBRAS DISTRIBUIDORA".
VIBRA_BANDEIRAS  = {"VIBRA", "BR", "PETROBRAS DISTRIBUIDORA", "PETROBRAS"}
BANDEIRA_BRANCA  = {"BANDEIRA BRANCA", "BRANCA", "SEM BANDEIRA"}

OUT_DIR = Path(__file__).resolve().parents[1] / "analytics" / "outputs"


# ── Utilitários ──────────────────────────────────────────────────────────────
def _ascii(s: str) -> str:
    return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()


def _norm(s: pd.Series) -> pd.Series:
    """Normaliza texto p/ join robusto: maiúsculas, sem acento, sem espaços."""
    return s.astype(str).str.upper().str.strip().map(_ascii)


def _col(df: pd.DataFrame, *keywords: str) -> str | None:
    """Acha a 1ª coluna cujo nome (sem acento, minúsculo) contém algum keyword."""
    cols = {c: _ascii(c).lower() for c in df.columns}
    for kw in keywords:
        for c, norm in cols.items():
            if kw in norm:
                return c
    return None


def _to_num(s: pd.Series) -> pd.Series:
    """Converte para número tolerando formato BR (1.234,56) e já-numérico."""
    n = pd.to_numeric(s, errors="coerce")
    if n.notna().any():
        return n
    return pd.to_numeric(
        s.astype(str).str.replace(".", "", regex=False).str.replace(",", ".", regex=False),
        errors="coerce",
    )


def _achar_csv(data_dir: Path, subdir: str, prefere: list[str]) -> Path | None:
    """Descobre o arquivo de dados dentro de um subdiretório, por conteúdo do nome.

    Robustez deliberada: o download da ANP salva com nomes legíveis (às vezes sem
    extensão), então globamos TODO arquivo, ignoramos catálogo/metadados e
    escolhemos por palavra-chave; em último caso, o maior arquivo."""
    base = data_dir / subdir
    if not base.exists():
        return None
    cand = [
        p for p in base.rglob("*")
        if p.is_file() and not p.name.startswith(".")
        and not any(t in p.name.lower() for t in ("catalog", "metadado", "readme", ".json", ".yaml"))
    ]
    if not cand:
        return None
    for kw in prefere:
        hit = [p for p in cand if kw in _ascii(p.name).lower()]
        if hit:
            return max(hit, key=lambda p: p.stat().st_size)
    return max(cand, key=lambda p: p.stat().st_size)


def _bandeira_match(serie: pd.Series, alvo: set[str]) -> pd.Series:
    """True onde a bandeira corresponde (match por substring normalizada)."""
    norm = _norm(serie)
    alvo_norm = {unicodedata.normalize("NFKD", a).encode("ascii", "ignore").decode() for a in alvo}
    padrao = "|".join(sorted(alvo_norm, key=len, reverse=True))
    return norm.str.contains(rf"\b(?:{padrao})\b", regex=True, na=False)


# ─────────────────────────────────────────────────────────────────────────────
# A) CAMADA DE DEMANDA — DS17 vendas municipais de diesel
# ─────────────────────────────────────────────────────────────────────────────
def camada_demanda(lake: ANPDataLake) -> pd.DataFrame:
    print("\n[A] Demanda municipal de diesel (DS17)…")
    path = _achar_csv(lake._data_dir, SUBDIR_DS17, prefere=["munic"])
    if path is None:
        print("\n[!] CSV de vendas municipais (DS17) não encontrado.")
        print("    Baixe e commite antes de rodar (ver docstring do arquivo).")
        sys.exit(1)
    print(f"    fonte: {path.name}")
    raw = read_anp_csv(path)

    cano, cuf, cmun, cprod, cvol = (
        _col(raw, "ano"), _col(raw, "uf", "estado"), _col(raw, "munic"),
        _col(raw, "produto"), _col(raw, "venda", "m3", "m³", "volume", "quantidade"),
    )
    faltam = [n for n, c in {"ano": cano, "uf": cuf, "municipio": cmun,
                             "produto": cprod, "volume": cvol}.items() if c is None]
    if faltam:
        sys.exit(f"[!] Colunas não detectadas em {path.name}: {faltam}\n"
                 f"    Colunas presentes: {list(raw.columns)}")

    df = pd.DataFrame({
        "ano": pd.to_numeric(raw[cano], errors="coerce").astype("Int64"),
        "uf": raw[cuf], "municipio": raw[cmun], "produto": raw[cprod].astype(str),
        "vendas_m3": _to_num(raw[cvol]),
    })
    # Diesel = motor de demanda agro/logística (S10 + S500 agregados)
    df = df[df["produto"].str.contains("DIESEL", case=False, na=False)].copy()
    if df.empty:
        sys.exit("[!] Nenhuma linha de diesel no arquivo municipal — verifique a fonte.")

    g = (
        df.groupby(["uf", "municipio", "ano"], observed=True)["vendas_m3"]
        .sum()
        .reset_index()
    )
    anos = sorted(g["ano"].dropna().unique())
    ano_fim, ano_ini = anos[-1], max(anos[0], anos[-1] - JANELA_CAGR)

    piv = g.pivot_table(index=["uf", "municipio"], columns="ano", values="vendas_m3")
    vol_fim = piv.get(ano_fim)
    vol_ini = piv.get(ano_ini)

    out = pd.DataFrame({"demanda_m3": vol_fim})
    n = max(ano_fim - ano_ini, 1)
    out["cagr_demanda"] = (vol_fim / vol_ini).pow(1 / n) - 1
    out = out.reset_index()
    out["uf"] = _norm(out["uf"]); out["municipio"] = _norm(out["municipio"])

    print(f"    janela CAGR: {ano_ini}→{ano_fim} | municípios c/ diesel: {len(out):,}")
    return out


# ─────────────────────────────────────────────────────────────────────────────
# B) CAMADA DE PRESENÇA — DS03 revendedores por bandeira
# ─────────────────────────────────────────────────────────────────────────────
def camada_presenca(lake: ANPDataLake) -> pd.DataFrame:
    print("\n[B] Footprint de postos por bandeira (DS03)…")
    path = _achar_csv(lake._data_dir, SUBDIR_DS03, prefere=["revend", "cadastro"])
    if path is None:
        print("\n[!] CSV do cadastro de revendedores (DS03) não encontrado.")
        print("    Baixe e commite antes de rodar (ver docstring do arquivo).")
        sys.exit(1)
    print(f"    fonte: {path.name}")
    raw = read_anp_csv(path)

    cband, cuf, cmun = _col(raw, "bandeira"), _col(raw, "uf", "estado"), _col(raw, "munic")
    csit = _col(raw, "situac")
    if not (cband and cuf and cmun):
        sys.exit(f"[!] Colunas não detectadas em {path.name} (bandeira/uf/municipio).\n"
                 f"    Colunas presentes: {list(raw.columns)}")

    df = pd.DataFrame({"bandeira": raw[cband].astype(str), "uf": raw[cuf], "municipio": raw[cmun]})
    if csit is not None:  # mantém apenas postos ativos, se a coluna existir
        ativo = raw[csit].astype(str).str.upper().str.contains("ATIV", na=False)
        df = df[ativo.values]

    # Diagnóstico: mostra as bandeiras reais p/ calibrar VIBRA_BANDEIRAS
    top_band = df["bandeira"].str.upper().value_counts().head(12)
    print("    bandeiras mais frequentes (calibre os rótulos se preciso):")
    for b, c in top_band.items():
        print(f"      {c:>6,}  {b}")

    df["uf"] = _norm(df["uf"]); df["municipio"] = _norm(df["municipio"])
    df["_vibra"]  = _bandeira_match(df["bandeira"], VIBRA_BANDEIRAS)
    df["_branca"] = _bandeira_match(df["bandeira"], BANDEIRA_BRANCA)

    out = (
        df.groupby(["uf", "municipio"], observed=True)
        .agg(postos_total=("bandeira", "size"),
             postos_vibra=("_vibra", "sum"),
             postos_branca=("_branca", "sum"))
        .reset_index()
    )
    out["share_postos_vibra"]  = out["postos_vibra"] / out["postos_total"]
    out["share_postos_branca"] = out["postos_branca"] / out["postos_total"]
    print(f"    municípios c/ postos: {len(out):,} | "
          f"share Vibra nacional (postos): {out['postos_vibra'].sum()/out['postos_total'].sum():.1%}")
    return out


# ─────────────────────────────────────────────────────────────────────────────
# C) JOIN + SCORE — onde está o white-space de M&A
# ─────────────────────────────────────────────────────────────────────────────
def construir_mapa(demanda: pd.DataFrame, presenca: pd.DataFrame) -> pd.DataFrame:
    print("\n[C] Cruzando demanda × presença e pontuando…")
    m = demanda.merge(presenca, on=["uf", "municipio"], how="inner")

    # Universo investível: demanda relevante + amostra mínima de postos
    m = m[(m["demanda_m3"] >= MIN_VOL_M3) & (m["postos_total"] >= MIN_POSTOS)].copy()

    # Percentis (0–1): tamanho, crescimento e GAP (= sub-indexação da Vibra)
    m["pct_tamanho"]     = m["demanda_m3"].rank(pct=True)
    m["pct_crescimento"] = m["cagr_demanda"].rank(pct=True)
    m["pct_gap"]         = (1 - m["share_postos_vibra"]).rank(pct=True)

    m["whitespace_score"] = (
        PESOS["tamanho"]     * m["pct_tamanho"]
        + PESOS["crescimento"] * m["pct_crescimento"]
        + PESOS["gap"]         * m["pct_gap"]
    )
    return m.sort_values("whitespace_score", ascending=False).reset_index(drop=True)


# ─────────────────────────────────────────────────────────────────────────────
# D) ENRIQUECIMENTO OPCIONAL — volume real por distribuidora (DS18)
# ─────────────────────────────────────────────────────────────────────────────
def enriquecer_volume_ds18(lake: ANPDataLake, mapa: pd.DataFrame) -> pd.DataFrame:
    """Se o DS18 (movimentação por distribuidora) estiver disponível, anexa o
    share de VOLUME real da Vibra por UF. Sem reader dedicado: tentamos ler o
    CSV diretamente e, na ausência, seguimos com o share por postos (proxy)."""
    base = lake.vendas._data_dir / "02_producao_logistica" / "18_movimentacao_derivados_biocombustiveis"
    csvs = list(base.rglob("*.csv")) if base.exists() else []
    if not csvs:
        print("\n[D] DS18 ausente — usando share por POSTOS como proxy (ok p/ Tranche I).")
        return mapa
    try:
        from anp_lake.utils.io import read_anp_csv
        df = pd.concat([read_anp_csv(p) for p in csvs[:24]], ignore_index=True)
        cols = {c.lower(): c for c in df.columns}
        cdist = next((cols[c] for c in cols if "distribuid" in c), None)
        cuf   = next((cols[c] for c in cols if c in ("uf", "estado")), None)
        cvol  = next((cols[c] for c in cols if "m3" in c or "volume" in c or "quantidade" in c), None)
        if not (cdist and cuf and cvol):
            print("\n[D] DS18 sem colunas esperadas — mantendo proxy por postos.")
            return mapa
        df["_vibra"] = _bandeira_match(df[cdist], VIBRA_BANDEIRAS)
        df[cvol] = pd.to_numeric(df[cvol], errors="coerce")
        tot = df.groupby(_norm(df[cuf]))[cvol].sum()
        vib = df[df["_vibra"]].groupby(_norm(df.loc[df["_vibra"], cuf]))[cvol].sum()
        share_uf = (vib / tot).rename("share_volume_vibra_uf").reset_index()
        share_uf.columns = ["uf", "share_volume_vibra_uf"]
        print(f"\n[D] DS18 incorporado — share de volume Vibra por UF ({len(share_uf)} UFs).")
        return mapa.merge(share_uf, on="uf", how="left")
    except Exception as e:  # noqa: BLE001 — enriquecimento é best-effort
        print(f"\n[D] Falha ao ler DS18 ({e}) — mantendo proxy por postos.")
        return mapa


# ─────────────────────────────────────────────────────────────────────────────
# E) OUTPUTS — ranking, quadrante e sumário executivo
# ─────────────────────────────────────────────────────────────────────────────
def exportar(mapa: pd.DataFrame) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cols = ["uf", "municipio", "demanda_m3", "cagr_demanda", "postos_total",
            "postos_vibra", "share_postos_vibra", "share_postos_branca",
            "whitespace_score"]
    cols = [c for c in cols if c in mapa.columns] + \
           (["share_volume_vibra_uf"] if "share_volume_vibra_uf" in mapa.columns else [])
    full = mapa[cols].copy()
    full.to_csv(OUT_DIR / "vibra_share_gap_municipios.csv", index=False)
    top = full.head(TOP_N)
    top.to_csv(OUT_DIR / "vibra_share_gap_top50.csv", index=False)

    print("\n" + "=" * 78)
    print(f"TOP {min(TOP_N,15)} ALVOS DE WHITE-SPACE (demanda alta · cresce · Vibra sub-indexada)")
    print("=" * 78)
    view = top.head(15).assign(
        demanda_km3=lambda d: (d["demanda_m3"] / 1000).round(1),
        cagr=lambda d: (d["cagr_demanda"] * 100).round(1),
        share_vibra=lambda d: (d["share_postos_vibra"] * 100).round(1),
    )
    print(view[["uf", "municipio", "demanda_km3", "cagr", "share_vibra",
                "postos_total", "whitespace_score"]].to_string(index=False))
    print(f"\nCSV completo: {OUT_DIR/'vibra_share_gap_municipios.csv'}")

    # Quadrante demanda × share (opcional)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        d = mapa[mapa["demanda_m3"] >= MIN_VOL_M3]
        fig, ax = plt.subplots(figsize=(10, 7))
        ax.scatter(d["share_postos_vibra"] * 100, d["cagr_demanda"] * 100,
                   s=np.clip(d["demanda_m3"] / d["demanda_m3"].max() * 600, 4, 600),
                   alpha=0.35, edgecolor="none")
        alvo = d.head(TOP_N)
        ax.scatter(alvo["share_postos_vibra"] * 100, alvo["cagr_demanda"] * 100,
                   s=40, color="crimson", label=f"Top {TOP_N} alvos")
        ax.axhline(d["cagr_demanda"].median() * 100, ls="--", lw=.8, color="grey")
        ax.axvline(d["share_postos_vibra"].median() * 100, ls="--", lw=.8, color="grey")
        ax.set_xlabel("Share de postos Vibra (%) — →  já dominado")
        ax.set_ylabel("CAGR da demanda de diesel (%) — ↑  mercado crescendo")
        ax.set_title("Vibra — White-Space Map: comprar onde cresce e Vibra está fora\n"
                     "(quadrante superior-esquerdo = maior prioridade de M&A)")
        ax.legend(loc="upper right")
        fig.tight_layout()
        fig.savefig(OUT_DIR / "vibra_share_gap_quadrant.png", dpi=130)
        print(f"Quadrante:    {OUT_DIR/'vibra_share_gap_quadrant.png'}")
    except ImportError:
        print("(matplotlib indisponível — pulei o quadrante; instale com pip install -e '.[viz]')")


def main() -> None:
    print("=" * 78)
    print("TESE VIBRA · TRANCHE I — SHARE-GAP WHITE-SPACE MAP")
    print("=" * 78)
    lake = ANPDataLake()
    demanda  = camada_demanda(lake)
    presenca = camada_presenca(lake)
    mapa     = construir_mapa(demanda, presenca)
    mapa     = enriquecer_volume_ds18(lake, mapa)
    exportar(mapa)
    print("\nPronto. Cada linha do CSV é um alvo de M&A com tese quantificada.\n")


if __name__ == "__main__":
    main()
