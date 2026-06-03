#!/usr/bin/env python3
"""
Busca e baixa datasets da ANP via API CKAN do dados.gov.br.
Útil para descobrir URLs exatas e baixar recursos de forma programática.

Uso:
    python fetch_dados_gov.py --list          # lista todos os datasets ANP
    python fetch_dados_gov.py --dataset <id>  # lista recursos de um dataset
    python fetch_dados_gov.py --download-all  # baixa todos os recursos
"""

import argparse
import json
import os
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

CKAN_API = "https://dados.gov.br/api/3/action"
ANP_ORG = "agencia-nacional-do-petroleo-gas-natural-e-biocombustiveis-anp"
BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"


def ckan_get(endpoint: str, params: dict) -> dict:
    query = "&".join(f"{k}={v}" for k, v in params.items())
    url = f"{CKAN_API}/{endpoint}?{query}"
    req = urllib.request.Request(url, headers={"User-Agent": "ANP-DataLake/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def list_datasets() -> list[dict]:
    """Retorna lista de todos os datasets da ANP no dados.gov.br."""
    result = ckan_get("package_search", {
        "fq": f"organization:{ANP_ORG}",
        "rows": "100",
        "start": "0",
    })
    return result.get("result", {}).get("results", [])


def get_dataset_resources(dataset_id: str) -> list[dict]:
    """Retorna todos os recursos de um dataset específico."""
    result = ckan_get("package_show", {"id": dataset_id})
    pkg = result.get("result", {})
    return pkg.get("resources", [])


def download_resource(url: str, dest_path: Path, retries: int = 3) -> bool:
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    if dest_path.exists():
        print(f"  [SKIP] {dest_path.name} já existe")
        return True

    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "ANP-DataLake/1.0"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = resp.read()
            dest_path.write_bytes(data)
            print(f"  [OK]   {dest_path.name} ({len(data) // 1024} KB)")
            return True
        except urllib.error.URLError as e:
            print(f"  [ERRO] tentativa {attempt}/{retries} — {e}")
            if attempt < retries:
                time.sleep(2 ** attempt)
    return False


def slug_to_dir(dataset_title: str) -> str:
    """Mapeia título do dataset para diretório do data lake."""
    title_lower = dataset_title.lower()
    mapping = {
        "preco": "01_precos_abastecimento/01_serie_historica_precos_combustiveis",
        "fiscaliz": "01_precos_abastecimento/02_acoes_fiscalizacao_abastecimento",
        "revendedor varejista": "01_precos_abastecimento/03_cadastro_revendedores_varejistas",
        "revendas de glp": "01_precos_abastecimento/04_cadastro_revendas_glp",
        "ponto de abastecimento": "01_precos_abastecimento/05_pontos_abastecimento_autorizados",
        "tancagem": "01_precos_abastecimento/06_tancagem_abastecimento_nacional",
        "armazenagem de terminal": "01_precos_abastecimento/07_capacidade_armazenagem_terminais",
        "multa": "01_precos_abastecimento/08_multas_aplicadas",
        "pmqc": "01_precos_abastecimento/09_pmqc_qualidade_combustiveis",
        "pml": "01_precos_abastecimento/10_pml_monitoramento_lubrificantes",
        "lubrificante": "01_precos_abastecimento/11_registro_oleos_graxas_lubrificantes",
        "distribuidor": "01_precos_abastecimento/12_distribuidores_combustiveis_liquidos",
        "producao.*estado": "02_producao_logistica/13_producao_petroleo_gas_por_estado",
        "producao.*poco": "02_producao_logistica/14_producao_petroleo_gas_por_poco",
        "processamento de petroleo": "02_producao_logistica/15_processamento_petroleo_derivados",
        "biocombustivel": "02_producao_logistica/16_producao_biocombustiveis",
        "venda.*derivado": "02_producao_logistica/17_vendas_derivados_biocombustiveis",
        "movimentacao.*derivado": "02_producao_logistica/18_movimentacao_derivados_biocombustiveis",
        "terminal aquaviar": "02_producao_logistica/19_movimentacao_terminais_aquaviarios",
        "gasoduto": "02_producao_logistica/20_movimentacao_gas_gasodutos",
        "importac": "02_producao_logistica/21_importacoes_exportacoes",
        "comercializacao.*gas": "02_producao_logistica/22_comercializacao_gas_natural",
        "contrato.*exploracao": "03_exploracao_producao/23_dados_ep_contratos",
        "fase.*exploracao": "03_exploracao_producao/24_fase_exploracao",
        "desenvolvimento.*producao": "03_exploracao_producao/25_fase_desenvolvimento_producao",
        "previsao.*explorat": "03_exploracao_producao/26_previsao_atividades_exploratorias",
        "fase.*encerrada": "03_exploracao_producao/27_blocos_fase_exploratoria_encerrada",
        "concession": "03_exploracao_producao/28_relacao_concessionarios",
        "rodada.*licitacao": "03_exploracao_producao/29_rodadas_licitacoes",
        "aditamento": "03_exploracao_producao/30_aditamento_conteudo_local",
        "conteudo local": "03_exploracao_producao/31_fiscalizacao_conteudo_local",
        "participacao.*governamental": "03_exploracao_producao/32_participacoes_governamentais",
        "royalt": "03_exploracao_producao/32_participacoes_governamentais",
        "incidente": "03_exploracao_producao/33_incidentes_seguranca_operacional",
        "autorizacao.*gas": "04_gas_natural/34_autorizacoes_gas_natural",
        "bdep": "05_dados_tecnicos/35_acervo_dados_tecnicos_bdep",
        "acervo.*tecnico": "05_dados_tecnicos/35_acervo_dados_tecnicos_bdep",
        "georreferenciado": "05_dados_tecnicos/36_dados_georreferenciados_bacias",
        "amostra.*rocha": "05_dados_tecnicos/37_amostras_rochas_fluidos",
        "aquisicao.*dado": "05_dados_tecnicos/38_aquisicao_processamento_dados",
        "resultado.*poco": "05_dados_tecnicos/39_resultado_poco",
        "pesquisa.*desenvolvimento": "06_pesquisa_desenvolvimento/40_pesquisa_desenvolvimento_inovacao",
        "pd.*i": "06_pesquisa_desenvolvimento/40_pesquisa_desenvolvimento_inovacao",
        "apoio.*administrativo": "06_pesquisa_desenvolvimento/41_prestadores_servicos_apoio",
        "anuario": "06_pesquisa_desenvolvimento/42_anuario_estatistico",
    }
    import re
    for pattern, directory in mapping.items():
        if re.search(pattern, title_lower):
            return directory
    return "99_outros"


def main():
    parser = argparse.ArgumentParser(description="ANP DataLake — fetch via dados.gov.br CKAN API")
    parser.add_argument("--list", action="store_true", help="Lista todos os datasets")
    parser.add_argument("--dataset", help="ID do dataset para listar recursos")
    parser.add_argument("--download-all", action="store_true", help="Baixa todos os recursos")
    parser.add_argument("--dry-run", action="store_true", help="Apenas lista URLs sem baixar")
    args = parser.parse_args()

    if args.list or args.download_all:
        print("Buscando datasets da ANP no dados.gov.br...")
        datasets = list_datasets()
        print(f"Encontrados {len(datasets)} datasets\n")

        for ds in datasets:
            print(f"  [{ds['name']}] {ds['title']}")
            if args.download_all:
                resources = get_dataset_resources(ds["name"])
                dest_subdir = slug_to_dir(ds["title"])
                for res in resources:
                    url = res.get("url", "")
                    if not url:
                        continue
                    filename = res.get("name", "") or os.path.basename(url)
                    dest = DATA_DIR / dest_subdir / filename
                    if args.dry_run:
                        print(f"    [DRY] {url} → {dest}")
                    else:
                        download_resource(url, dest)

    elif args.dataset:
        resources = get_dataset_resources(args.dataset)
        print(f"Dataset: {args.dataset}")
        print(f"Recursos encontrados: {len(resources)}\n")
        for res in resources:
            print(f"  Nome:    {res.get('name', 'N/A')}")
            print(f"  URL:     {res.get('url', 'N/A')}")
            print(f"  Formato: {res.get('format', 'N/A')}")
            print(f"  Tamanho: {res.get('size', 'N/A')}")
            print()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
