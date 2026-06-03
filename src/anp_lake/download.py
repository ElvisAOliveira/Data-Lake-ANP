"""Gerenciador de download dos datasets da ANP.

Usa a API CKAN do dados.gov.br para descobrir URLs e baixar os arquivos
automaticamente para os diretórios corretos do data lake.

Variáveis de ambiente
---------------------
DADOS_GOV_API_KEY : str, opcional
    Chave de API do dados.gov.br (header ``chave-api-dados-abertos``).
    Necessária quando a API retorna 401 Unauthorized.
    Obtenha em https://dados.gov.br/user/register
"""

from __future__ import annotations

import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable

# mapeamento: nome no CKAN → subdiretório no data lake
_DATASET_DIR_MAP: dict[str, str] = {
    "serie-historica-de-precos-de-combustiveis-e-de-glp":
        "01_precos_abastecimento/01_serie_historica_precos_combustiveis",
    "acoes-de-fiscalizacao-do-abastecimento":
        "01_precos_abastecimento/02_acoes_fiscalizacao_abastecimento",
    "dados-cadastrais-dos-revendedores-varejistas-de-combustiveis-automotivos":
        "01_precos_abastecimento/03_cadastro_revendedores_varejistas",
    "dados-cadastrais-das-revendas-de-gas-liquefeito-de-petroleo":
        "01_precos_abastecimento/04_cadastro_revendas_glp",
    "pontos-de-abastecimento-autorizados":
        "01_precos_abastecimento/05_pontos_abastecimento_autorizados",
    "tancagem-do-abastecimento-nacional-de-combustiveis":
        "01_precos_abastecimento/06_tancagem_abastecimento_nacional",
    "capacidade-de-armazenagem-de-terminais":
        "01_precos_abastecimento/07_capacidade_armazenagem_terminais",
    "multas-aplicadas":
        "01_precos_abastecimento/08_multas_aplicadas",
    "pmqc-programa-de-monitoramento-da-qualidade-dos-combustiveis":
        "01_precos_abastecimento/09_pmqc_qualidade_combustiveis",
    "o-programa-de-monitoramento-dos-lubrificantes-pml":
        "01_precos_abastecimento/10_pml_monitoramento_lubrificantes",
    "registro-de-oleos-e-graxas-lubrificantes":
        "01_precos_abastecimento/11_registro_oleos_graxas_lubrificantes",
    "dados-abertos-distribuidores-de-combustiveis-liquidos":
        "01_precos_abastecimento/12_distribuidores_combustiveis_liquidos",
    "producao-de-petroleo-e-gas-natural-por-estado-e-localizacao":
        "02_producao_logistica/13_producao_petroleo_gas_por_estado",
    "producao-de-petroleo-e-gas-natural-por-poco":
        "02_producao_logistica/14_producao_petroleo_gas_por_poco",
    "processamento-de-petroleo-e-producao-de-derivados":
        "02_producao_logistica/15_processamento_petroleo_derivados",
    "producao-de-biocombustiveis":
        "02_producao_logistica/16_producao_biocombustiveis",
    "vendas-de-derivados-de-petroleo-e-biocombustiveis":
        "02_producao_logistica/17_vendas_derivados_biocombustiveis",
    "movimentacao-de-derivados-de-petroleo-e-biocombustiveis":
        "02_producao_logistica/18_movimentacao_derivados_biocombustiveis",
    "movimentacao-dos-terminais-aquaviarios":
        "02_producao_logistica/19_movimentacao_terminais_aquaviarios",
    "movimentacao-de-gas-natural-em-gasodutos-de-transporte":
        "02_producao_logistica/20_movimentacao_gas_gasodutos",
    "importacoes-e-exportacoes":
        "02_producao_logistica/21_importacoes_exportacoes",
    "comercializacao-de-gas-natural":
        "02_producao_logistica/22_comercializacao_gas_natural",
    "gestao-contratos-exploracao-producao-dados-e-p":
        "03_exploracao_producao/23_dados_ep_contratos",
    "fase-exploracao":
        "03_exploracao_producao/24_fase_exploracao",
    "fase-de-desenvolvimento-e-producao":
        "03_exploracao_producao/25_fase_desenvolvimento_producao",
    "previsao-de-atividades-e-investimentos-exploratorios":
        "03_exploracao_producao/26_previsao_atividades_exploratorias",
    "blocos-com-fase-exploratoria-encerrada":
        "03_exploracao_producao/27_blocos_fase_exploratoria_encerrada",
    "relacao-de-concessionarios":
        "03_exploracao_producao/28_relacao_concessionarios",
    "rodadas-de-licitacoes-de-petroleo-e-gas-natural":
        "03_exploracao_producao/29_rodadas_licitacoes",
    "aditamento-de-conteudo-local":
        "03_exploracao_producao/30_aditamento_conteudo_local",
    "fiscalizacao-de-conteudo-local":
        "03_exploracao_producao/31_fiscalizacao_conteudo_local",
    "participacoes-governamentais":
        "03_exploracao_producao/32_participacoes_governamentais",
    "incidentes-de-seguranca-operacional-em-e-p":
        "03_exploracao_producao/33_incidentes_seguranca_operacional",
    "autorizacoes-de-gas-natural":
        "04_gas_natural/34_autorizacoes_gas_natural",
    "acervo-de-dados-tecnicos-bdep":
        "05_dados_tecnicos/35_acervo_dados_tecnicos_bdep",
    "dados-georreferenciados-das-bacias-sedimentares-brasileiras":
        "05_dados_tecnicos/36_dados_georreferenciados_bacias",
    "amostras-de-rochas-e-fluidos":
        "05_dados_tecnicos/37_amostras_rochas_fluidos",
    "aquisicao-processamento-e-estudo-de-dados":
        "05_dados_tecnicos/38_aquisicao_processamento_dados",
    "resultado-de-poco":
        "05_dados_tecnicos/39_resultado_poco",
    "pesquisa-desenvolvimento-e-inovacao":
        "06_pesquisa_desenvolvimento/40_pesquisa_desenvolvimento_inovacao",
    "prestadores-de-servicos-de-apoio-administrativo":
        "06_pesquisa_desenvolvimento/41_prestadores_servicos_apoio",
    "anuario-estatistico-brasileiro-do-petroleo-gas-natural-e-biocombustiveis":
        "06_pesquisa_desenvolvimento/42_anuario_estatistico",
}

_CKAN_API = "https://dados.gov.br/api/3/action"
_ANP_ORG = "agencia-nacional-do-petroleo-gas-natural-e-biocombustiveis-anp"

# Browser UA previne bloqueio por WAF do dados.gov.br / ANP
_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
)

# Mapeamento: slug CKAN → URL da página de dados abertos da ANP (fallback direto)
_ANP_DIRECT_URLS: dict[str, str] = {
    "serie-historica-de-precos-de-combustiveis-e-de-glp":
        "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/serie-historica-de-precos-de-combustiveis-e-de-glp",
    "producao-de-petroleo-e-gas-natural-por-estado-e-localizacao":
        "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/producao-de-petroleo-e-gas-natural-por-estado-e-localizacao",
    "producao-de-petroleo-e-gas-natural-por-poco":
        "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/producao-de-petroleo-e-gas-natural-por-poco",
    "vendas-de-derivados-de-petroleo-e-biocombustiveis":
        "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/vendas-de-derivados-de-petroleo-e-biocombustiveis",
    "participacoes-governamentais":
        "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/participacoes-governamentais",
    "processamento-de-petroleo-e-producao-de-derivados":
        "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/processamento-de-petroleo-e-producao-de-derivados",
    "producao-de-biocombustiveis":
        "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/producao-de-biocombustiveis",
    "importacoes-e-exportacoes":
        "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/importacoes-e-exportacoes",
    "movimentacao-de-gas-natural-em-gasodutos-de-transporte":
        "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/movimentacao-de-gas-natural-em-gasodutos-de-transporte",
    "pmqc-programa-de-monitoramento-da-qualidade-dos-combustiveis":
        "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/pmqc-programa-de-monitoramento-da-qualidade-dos-combustiveis",
}


class ANPDownloader:
    """Gerencia downloads dos datasets da ANP a partir do dados.gov.br.

    Parameters
    ----------
    data_dir:
        Diretório raiz do data lake onde os arquivos serão salvos.
    progress_callback:
        Função chamada a cada arquivo baixado com (nome, bytes, total_bytes).
        Se None, nenhum progresso é reportado.
    """

    def __init__(
        self,
        data_dir: Path,
        progress_callback: Callable[[str, int, int], None] | None = None,
    ) -> None:
        self._data_dir = Path(data_dir)
        self._progress = progress_callback or self._default_progress

    def download_dataset(
        self,
        dataset_name: str,
        skip_existing: bool = True,
    ) -> list[Path]:
        """Baixa todos os recursos de um dataset específico.

        Parameters
        ----------
        dataset_name:
            Nome do dataset no CKAN (chave de _DATASET_DIR_MAP ou slug do portal).
        skip_existing:
            Se True (default), pula arquivos já baixados.

        Returns
        -------
        list[Path]
            Caminhos dos arquivos baixados.
        """
        resources = self._get_resources(dataset_name)
        dest_subdir = _DATASET_DIR_MAP.get(dataset_name, "99_outros")
        dest_dir = self._data_dir / dest_subdir
        dest_dir.mkdir(parents=True, exist_ok=True)

        downloaded = []
        for res in resources:
            url = res.get("url", "").strip()
            if not url or not url.startswith("http"):
                continue

            name = res.get("name") or Path(url).name
            # sanitiza o nome do arquivo
            filename = "".join(c for c in name if c.isalnum() or c in "._- ()").strip()
            if not filename:
                continue

            path = dest_dir / filename
            if skip_existing and path.exists():
                continue

            success = self._fetch_file(url, path)
            if success:
                downloaded.append(path)

        return downloaded

    def download_all(
        self,
        datasets: list[str] | None = None,
        skip_existing: bool = True,
    ) -> dict[str, list[Path]]:
        """Baixa todos os datasets (ou a lista especificada).

        Parameters
        ----------
        datasets:
            Lista de nomes de datasets para baixar.
            Se None, baixa todos os 42 datasets catalogados.
        skip_existing:
            Se True, pula arquivos já presentes localmente.

        Returns
        -------
        dict[str, list[Path]]
            Mapeamento dataset_name → lista de arquivos baixados.
        """
        targets = datasets or list(_DATASET_DIR_MAP.keys())
        result: dict[str, list[Path]] = {}

        for name in targets:
            print(f"[ANP] Baixando dataset: {name}")
            try:
                files = self.download_dataset(name, skip_existing=skip_existing)
                result[name] = files
                print(f"      {len(files)} arquivo(s) baixado(s)")
            except Exception as exc:
                print(f"      ERRO: {exc}")
                result[name] = []

        return result

    def list_remote_resources(self, dataset_name: str) -> list[dict]:
        """Lista os recursos disponíveis remotamente para um dataset.

        Returns
        -------
        list[dict]
            Cada item contém: name, url, format, size
        """
        resources = self._get_resources(dataset_name)
        return [
            {
                "name": r.get("name", ""),
                "url": r.get("url", ""),
                "format": r.get("format", ""),
                "size": r.get("size"),
            }
            for r in resources
        ]

    # ── Internos ───────────────────────────────────────────────────────────

    def _build_headers(self) -> dict[str, str]:
        headers = {"User-Agent": _USER_AGENT}
        api_key = os.environ.get("DADOS_GOV_API_KEY", "").strip()
        if api_key:
            headers["chave-api-dados-abertos"] = api_key
        return headers

    def _get_resources(self, dataset_name: str) -> list[dict]:
        import json

        url = f"{_CKAN_API}/package_show?id={dataset_name}"
        req = urllib.request.Request(url, headers=self._build_headers())
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read())
            return data.get("result", {}).get("resources", [])
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise ValueError(
                    f"Dataset '{dataset_name}' não encontrado no dados.gov.br.\n"
                    f"Verifique o nome em ANPDownloader.DATASETS ou no portal."
                ) from e
            # 401/403: API exige autenticação — tenta catalog.json local
            catalog_resources = self._get_resources_from_catalog(dataset_name)
            if catalog_resources:
                return catalog_resources
            if e.code in (401, 403):
                raise RuntimeError(
                    f"API dados.gov.br retornou HTTP {e.code}. "
                    "Defina a variável de ambiente DADOS_GOV_API_KEY com sua "
                    "chave de API (https://dados.gov.br/user/register)."
                ) from e
            raise
        except Exception:
            catalog_resources = self._get_resources_from_catalog(dataset_name)
            if catalog_resources:
                return catalog_resources
            raise

    def _get_resources_from_catalog(self, dataset_name: str) -> list[dict]:
        """Lê os recursos do catalog.json local quando a API CKAN não está acessível."""
        import json as _json

        subdir = _DATASET_DIR_MAP.get(dataset_name)
        if not subdir:
            return []
        catalog_path = self._data_dir / subdir / "catalog.json"
        if not catalog_path.exists():
            return []
        try:
            d = _json.loads(catalog_path.read_text(encoding="utf-8"))
            return d.get("resources", [])
        except Exception:
            return []

    def _fetch_file(self, url: str, dest: Path, retries: int = 4) -> bool:
        headers = self._build_headers()
        for attempt in range(1, retries + 1):
            try:
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=120) as resp:
                    total = int(resp.headers.get("Content-Length", 0))
                    # respeita Retry-After se presente (nunca deveria chegar aqui
                    # num download de arquivo, mas por robustez)
                    retry_after = resp.headers.get("Retry-After")
                    if retry_after:
                        try:
                            time.sleep(int(retry_after))
                        except ValueError:
                            pass
                    data = resp.read()
                dest.write_bytes(data)
                self._progress(dest.name, len(data), total or len(data))
                return True
            except urllib.error.HTTPError as exc:
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                if attempt < retries:
                    wait = int(retry_after) if retry_after and retry_after.isdigit() else 2 ** attempt
                    time.sleep(wait)
                else:
                    print(f"  [ERRO] {dest.name}: HTTP {exc.code}")
                    return False
            except Exception as exc:
                if attempt < retries:
                    time.sleep(2 ** attempt)
                else:
                    print(f"  [ERRO] {dest.name}: {exc}")
                    return False
        return False

    @staticmethod
    def _default_progress(name: str, received: int, total: int) -> None:
        kb = received // 1024
        print(f"  [OK] {name} ({kb} KB)")

    @property
    def DATASETS(self) -> list[str]:
        """Lista de todos os datasets suportados."""
        return list(_DATASET_DIR_MAP.keys())
