"""
Exemplo 5 — E&P: Participações Governamentais, Valuation e Concentração de Mercado
====================================================================================
Análises voltadas para investment banking em O&G:
  A) Taxa efetiva de royalties por estado (proxy fiscal — DS32 por ente)
  B) Yield de Participação Especial por campo (DS32 PE — granularidade real)
  C) Concentração de mercado E&P (Herfindahl-Hirschman Index)
  D) Curva de declínio exponencial (DS13 nacional — passo mensal válido)
  E) Autossuficiência energética nacional (balanço produção/comex)
  F) Rodadas de licitação — bônus por bacia

NOTAS DE DADOS:
  - DS32 royalties() é por ENTE FEDERATIVO (União/estados/municípios), NÃO por campo.
    Para análise campo-a-campo use participacao_especial(fonte="campos").
  - DS14 2021+: snapshots trimestrais. Ajuste de Arps exige resample para "Q" antes.
    Este exemplo usa DS13 (produção nacional, mensal real) para a curva de declínio.
"""

import numpy as np
import pandas as pd

from anp_lake import ANPDataLake

lake = ANPDataLake()


# ─── A. Taxa efetiva de royalties por estado ──────────────────────────────────
print("=" * 65)
print("A) Taxa efetiva de royalties por estado (DS32 por ente)")
print("   royalties() = por ente federativo, NÃO por campo individual")
print("=" * 65)

try:
    # royalties() agrega por ente: útil para taxa efetiva estadual / benchmark de alíquota
    roy = lake.participacoes.royalties(uf="RJ", start="2018-01")
    prod = lake.producao.get(produto="petroleo", uf="RJ", start="2018-01")

    roy_anual = (
        roy.groupby(roy["data"].dt.year)["valor_rs"]
        .sum().rename("royalties_rs")
    )
    prod_anual = (
        prod.groupby(prod["data"].dt.year)["volume"]
        .sum().rename("vol_m3")
    )

    df_yield = pd.concat([prod_anual, roy_anual], axis=1).dropna()
    df_yield["royalty_por_m3"] = df_yield["royalties_rs"] / df_yield["vol_m3"]
    df_yield["royalty_por_bbl"] = df_yield["royalty_por_m3"] * 6.2898
    df_yield["royalty_por_bbl_usd"] = df_yield["royalty_por_bbl"] / 5.20  # BRL/USD aprox.

    print("Taxa efetiva de royalties — Estado do RJ (agregado estadual, não por campo)")
    print(f"{'Ano':>4} | {'Produção (m³)':>13} | {'Royalties (R$ bi)':>17} | {'R$/bbl':>6} | {'USD/bbl':>7}")
    print("-" * 60)
    for ano, row in df_yield.iterrows():
        print(
            f"{int(ano):>4} | {row['vol_m3']:>13,.0f} | "
            f"{row['royalties_rs']/1e9:>17.2f} | "
            f"{row['royalty_por_bbl']:>6.2f} | "
            f"{row['royalty_por_bbl_usd']:>7.2f}"
        )
    tend = np.polyfit(range(len(df_yield)), df_yield["royalty_por_bbl"], 1)
    print(f"\nTendência: {tend[0]:+.2f} R$/bbl/ano | "
          f"Resultado: {'crescente' if tend[0] > 0 else 'decrescente'}")
    print("Nota: é a taxa média estadual — use participacao_especial() para campo específico.")
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── B. Participação Especial por campo (PE — granularidade real) ─────────────
print("\n" + "=" * 65)
print("B) Participação Especial por campo — DS32 (granularidade real)")
print("   Use PE para royalty yield campo-a-campo e valuation de blocos")
print("=" * 65)

try:
    pe = lake.participacoes.participacao_especial(fonte="campos", start="2018-01")
    if pe.empty:
        print("PE por campos não disponível localmente — execute lake.download('participacoes-governamentais')")
    elif "campo" in pe.columns and "valor_rs" in pe.columns:
        pe_campo = (
            pe.groupby("campo")["valor_rs"].sum()
            .sort_values(ascending=False)
            .head(10)
            .reset_index()
        )
        pe_campo["valor_bi"] = pe_campo["valor_rs"] / 1e9
        pe_campo["share_pct"] = pe_campo["valor_rs"] / pe_campo["valor_rs"].sum() * 100
        print(f"{'Campo':<30} | {'PE acum (R$ bi)':>14} | {'Share %':>7}")
        print("-" * 58)
        for _, row in pe_campo.iterrows():
            print(f"{str(row['campo']):<30} | {row['valor_bi']:>14.2f} | {row['share_pct']:>7.1f}%")
    else:
        print(f"Colunas disponíveis: {list(pe.columns)}")
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── C. Herfindahl-Hirschman Index — concentração E&P ────────────────────────
print("\n" + "=" * 65)
print("C) Concentração de mercado E&P por operador (HHI)")
print("   DS14 2021+: média anual usada (evita viés de snapshot trimestral)")
print("=" * 65)

try:
    anos_hhi = {}
    for ano in range(2015, 2026):
        df_poco = lake.producao.por_poco(start=f"{ano}-01", end=f"{ano}-12")
        if df_poco.empty or "operador" not in df_poco.columns:
            continue
        # Média por operador (correto para 2021+ snapshots trimestrais e para 2015-2020)
        s = df_poco.groupby("operador")["oleo_bbl_d"].mean()
        if s.sum() == 0:
            continue
        shares = s / s.sum() * 100
        hhi = float((shares ** 2).sum())
        anos_hhi[ano] = {"HHI": hhi, "lider": shares.idxmax(), "share_lider_pct": shares.max()}

    print(f"{'Ano':>4} | {'HHI':>6} | {'Interpretação':<22} | Líder (share%)")
    print("-" * 68)
    for ano, dados in sorted(anos_hhi.items()):
        hhi = dados["HHI"]
        interp = ("Altamente concentrado" if hhi > 2500
                  else "Moderadamente concentrado" if hhi > 1500
                  else "Competitivo")
        print(f"{ano:>4} | {hhi:>6.0f} | {interp:<22} | {dados['lider']} ({dados['share_lider_pct']:.1f}%)")

    if len(anos_hhi) >= 2:
        anos_list = sorted(anos_hhi.keys())
        variacao = anos_hhi[anos_list[-1]]["HHI"] - anos_hhi[anos_list[0]]["HHI"]
        print(f"\nVariação {anos_list[0]}→{anos_list[-1]}: HHI {variacao:+.0f} "
              f"({'concentração' if variacao > 0 else 'abertura'})")
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── D. Curva de declínio — DS13 nacional (mensal real, sem viés de snapshot) ─
print("\n" + "=" * 65)
print("D) Curva de declínio exponencial (DS13 nacional — passo mensal)")
print("   Nota: DS14 por poço/campo 2021+ tem snapshots trimestrais.")
print("   Para análise campo-a-campo pós-2020, resamplar para freq='Q' antes.")
print("=" * 65)

try:
    from scipy.optimize import curve_fit

    def declinio_exp(t, q0, D):
        return q0 * np.exp(-D * t)

    # DS13 é genuinamente mensal — sem viés de snapshot
    prod_nacional = lake.producao.nacional("petroleo", freq="ME", start="2010-01")
    if not prod_nacional.empty and "volume" in prod_nacional.columns:
        serie = prod_nacional["volume"].values
        t_vals = np.arange(len(serie), dtype=float)

        # Segmento de crescimento ramp-up pré-sal (2010–2014) vs. plateau
        mask = slice(60, 108)  # aprox. 2015–2018
        t_sub = np.arange(len(serie[mask]), dtype=float)
        q_sub = serie[mask]

        try:
            popt, _ = curve_fit(declinio_exp, t_sub, q_sub,
                                p0=[float(q_sub.max()), 0.005], maxfev=5000)
            q0, D = popt
            taxa_anual = 1 - np.exp(-D * 12)  # DS13 é mensal real
            print(f"Produção ajustada q0: {q0:,.0f} m³/mês")
            print(f"Coef. declínio mensal D: {D:.5f}")
            print(f"Taxa de declínio anual:  {taxa_anual:.1%}")
            print(f"Meia-vida de produção:   {np.log(2)/D/12:.1f} anos")
        except Exception:
            print("Fit não convergiu — use mais dados ou campo individual (DS14 com resample Q)")
    else:
        print("DS13 não disponível — execute lake.download()")
except ImportError:
    print('scipy não instalado. Execute: pip install "anp-lake[ml]"')
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── E. Autossuficiência energética do Brasil ─────────────────────────────────
print("\n" + "=" * 65)
print("E) Autossuficiência energética nacional (petróleo)")
print("=" * 65)

try:
    prod_nac = lake.producao.nacional("petroleo", freq="YE", start="2010-01")
    imp = lake.comercio_exterior.serie_temporal("petroleo", "importacoes", freq="YE")
    exp = lake.comercio_exterior.serie_temporal("petroleo", "exportacoes", freq="YE")

    if not prod_nac.empty and not imp.empty:
        df_bal = (
            prod_nac.rename(columns={"volume": "producao"})
            .merge(imp.rename(columns={"volume": "importacao"}), on="periodo", how="left")
            .merge(exp.rename(columns={"volume": "exportacao"}), on="periodo", how="left")
            .fillna(0)
        )
        df_bal["consumo_aparente"] = (
            df_bal["producao"] + df_bal["importacao"] - df_bal["exportacao"]
        )
        df_bal["autossuficiencia_pct"] = (
            df_bal["producao"] / df_bal["consumo_aparente"] * 100
        ).round(1)

        print(f"{'Período':<10} | {'Produção (Mm³)':>14} | {'Cons. Apar. (Mm³)':>17} | {'Autossuf. (%)':>13}")
        print("-" * 60)
        for _, row in df_bal.tail(10).iterrows():
            print(
                f"{str(row['periodo']):<10} | "
                f"{row['producao']/1e6:>14.2f} | "
                f"{row['consumo_aparente']/1e6:>17.2f} | "
                f"{row['autossuficiencia_pct']:>13.1f}"
            )
except Exception as e:
    print(f"Dados insuficientes: {e}")


# ─── F. Rodadas de licitação — bônus por bacia ───────────────────────────────
print("\n" + "=" * 65)
print("F) Rodadas: bônus de assinatura por bacia")
print("=" * 65)

try:
    rodadas = lake.ep.rodadas(apenas_vencedoras=True)

    if not rodadas.empty and "bonus_rs" in rodadas.columns and "bacia" in rodadas.columns:
        bonus_bacia = (
            rodadas.groupby("bacia")["bonus_rs"]
            .sum()
            .sort_values(ascending=False)
            .reset_index()
        )
        bonus_bacia["bonus_bi"] = bonus_bacia["bonus_rs"] / 1e9
        print(f"{'Bacia':<25} | {'Bônus acum. (R$ bi)':>19}")
        print("-" * 48)
        for _, row in bonus_bacia.head(8).iterrows():
            print(f"{str(row['bacia']):<25} | {row['bonus_bi']:>19.2f}")
    else:
        print("Dados de bônus não disponíveis — verifique colunas de rodadas.csv")
except Exception as e:
    print(f"Dados insuficientes: {e}")

print("\n✓ Exemplo 5 concluído — análises E&P para investment banking")
