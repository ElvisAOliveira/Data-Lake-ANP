#!/usr/bin/env bash
# Script de download de todos os datasets públicos da ANP
# Uso: ./download_all.sh [--grupo <1-6>] [--dataset <numero>] [--dry-run]
# Requer: curl ou wget

set -euo pipefail

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
DATA_DIR="$BASE_DIR/data"
LOG_FILE="$BASE_DIR/scripts/download/download.log"
DRY_RUN=false
TARGET_GRUPO=""
TARGET_DATASET=""

usage() {
    echo "Uso: $0 [--grupo <1-6>] [--dataset <01-42>] [--dry-run]"
    echo "  --grupo     Baixar apenas um grupo temático (1-6)"
    echo "  --dataset   Baixar apenas um dataset específico (01-42)"
    echo "  --dry-run   Listar URLs sem baixar"
    exit 0
}

while [[ $# -gt 0 ]]; do
    case $1 in
        --grupo) TARGET_GRUPO="$2"; shift 2 ;;
        --dataset) TARGET_DATASET="$2"; shift 2 ;;
        --dry-run) DRY_RUN=true; shift ;;
        --help|-h) usage ;;
        *) echo "Argumento desconhecido: $1"; usage ;;
    esac
done

log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" | tee -a "$LOG_FILE"; }

download_file() {
    local url="$1"
    local dest_dir="$2"
    local filename="${3:-$(basename "$url")}"

    if $DRY_RUN; then
        log "[DRY-RUN] $url → $dest_dir/$filename"
        return
    fi

    mkdir -p "$dest_dir"
    if [ -f "$dest_dir/$filename" ]; then
        log "[SKIP] $filename já existe"
        return
    fi

    log "[DOWN] $filename ← $url"
    if command -v curl &>/dev/null; then
        curl -fsSL --retry 3 --retry-delay 5 -o "$dest_dir/$filename" "$url" || log "[ERRO] falha ao baixar $url"
    elif command -v wget &>/dev/null; then
        wget -q --tries=3 --waitretry=5 -O "$dest_dir/$filename" "$url" || log "[ERRO] falha ao baixar $url"
    else
        log "[ERRO] curl ou wget não encontrado"
        exit 1
    fi
}

# ──────────────────────────────────────────────────────────────────────────────
# GRUPO 1 — PREÇOS E ABASTECIMENTO
# ──────────────────────────────────────────────────────────────────────────────

download_grupo1() {
    log "=== GRUPO 1: Preços e Abastecimento ==="

    # DS01 — Série Histórica de Preços de Combustíveis e GLP
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "01" ]]; then
        log "--- DS01: Série Histórica de Preços ---"
        D="$DATA_DIR/01_precos_abastecimento/01_serie_historica_precos_combustiveis"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/serie-historica-de-precos-de-combustiveis"
        # Arquivos semestrais 2004-2022 (gasolina/diesel/etanol/GNV)
        for ano in $(seq 2004 2022); do
            for sem in 01 02; do
                download_file "${BASE}/precos-gasolina-etanol-${ano}-${sem}.csv" "$D"
                download_file "${BASE}/precos-diesel-${ano}-${sem}.csv" "$D"
            done
        done
        # GLP histórico
        download_file "${BASE}/glp-2004-2021.csv" "$D"
        # Metadados
        download_file "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/serie-historica-de-precos-de-combustiveis/metadados-serie-historica-precos.pdf" "$D"
    fi

    # DS02 — Ações de Fiscalização do Abastecimento
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "02" ]]; then
        log "--- DS02: Ações de Fiscalização ---"
        D="$DATA_DIR/01_precos_abastecimento/02_acoes_fiscalizacao_abastecimento"
        download_file "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/acoes-de-fiscalizacao/acoes-de-fiscalizacao-1998-2018.xlsx" "$D"
        download_file "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/acoes-de-fiscalizacao/acoes-de-fiscalizacao-2019-2025.xlsx" "$D"
    fi

    # DS03 — Dados Cadastrais dos Revendedores Varejistas
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "03" ]]; then
        log "--- DS03: Cadastro Revendedores Varejistas ---"
        D="$DATA_DIR/01_precos_abastecimento/03_cadastro_revendedores_varejistas"
        download_file "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-cadastrais-dos-revendedores-varejistas-de-combustiveis-automotivos/cadastro-revendedores-varejistas.csv" "$D"
    fi

    # DS04 — Dados Cadastrais das Revendas de GLP
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "04" ]]; then
        log "--- DS04: Cadastro Revendas GLP ---"
        D="$DATA_DIR/01_precos_abastecimento/04_cadastro_revendas_glp"
        download_file "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-cadastrais-das-revendas-de-gas-liquefeito-de-petroleo/cadastro-revendas-glp.csv" "$D"
    fi

    # DS06 — Tancagem do Abastecimento Nacional
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "06" ]]; then
        log "--- DS06: Tancagem Abastecimento Nacional ---"
        D="$DATA_DIR/01_precos_abastecimento/06_tancagem_abastecimento_nacional"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/tancagem-do-abastecimento-nacional-de-combustiveis"
        for ano in 2022 2023 2024 2025 2026; do
            for mes in 01 02 03 04 05 06 07 08 09 10 11 12; do
                download_file "${BASE}/tancagem-${ano}-${mes}.csv" "$D" || true
            done
        done
    fi

    # DS07 — Capacidade de Armazenagem de Terminais
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "07" ]]; then
        log "--- DS07: Capacidade de Armazenagem Terminais ---"
        D="$DATA_DIR/01_precos_abastecimento/07_capacidade_armazenagem_terminais"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/capacidade-de-armazenagem-de-terminais"
        download_file "${BASE}/capacidade-armazenagem-terminais.csv" "$D"
        download_file "${BASE}/capacidade-armazenagem-terminais.xlsx" "$D"
    fi

    # DS08 — Multas Aplicadas
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "08" ]]; then
        log "--- DS08: Multas Aplicadas ---"
        D="$DATA_DIR/01_precos_abastecimento/08_multas_aplicadas"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/multas-aplicadas-com-vencimento-a-partir-de-2016"
        for ano in 2016 2017 2018 2019 2020 2022 2023; do
            download_file "${BASE}/multas-${ano}.csv" "$D"
        done
        for ano in 2021 2024 2025; do
            download_file "${BASE}/multas-${ano}.xlsx" "$D"
        done
    fi

    # DS09 — PMQC
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "09" ]]; then
        log "--- DS09: PMQC - Qualidade dos Combustíveis ---"
        D="$DATA_DIR/01_precos_abastecimento/09_pmqc_qualidade_combustiveis"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/pmqc-programa-de-monitoramento-da-qualidade-dos-combustiveis"
        for ano in $(seq 2016 2026); do
            for mes in 01 02 03 04 05 06 07 08 09 10 11 12; do
                download_file "${BASE}/pmqc-gasolina-${ano}-${mes}.csv" "$D" || true
                download_file "${BASE}/pmqc-etanol-${ano}-${mes}.csv" "$D" || true
                download_file "${BASE}/pmqc-diesel-${ano}-${mes}.csv" "$D" || true
            done
        done
    fi

    # DS10 — PML
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "10" ]]; then
        log "--- DS10: PML - Monitoramento Lubrificantes ---"
        D="$DATA_DIR/01_precos_abastecimento/10_pml_monitoramento_lubrificantes"
        download_file "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/o-programa-de-monitoramento-dos-lubrificantes-pml/dados-abertos-pml.csv" "$D"
    fi

    # DS12 — Distribuidores de Combustíveis Líquidos
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "12" ]]; then
        log "--- DS12: Distribuidores de Combustíveis Líquidos ---"
        D="$DATA_DIR/01_precos_abastecimento/12_distribuidores_combustiveis_liquidos"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-distribuidores-de-combustiveis-liquidos"
        download_file "${BASE}/planilha-aea-filiais.csv" "$D"
        download_file "${BASE}/ce-cr.csv" "$D"
        download_file "${BASE}/inutilizadores.csv" "$D"
    fi
}

# ──────────────────────────────────────────────────────────────────────────────
# GRUPO 2 — PRODUÇÃO E LOGÍSTICA
# ──────────────────────────────────────────────────────────────────────────────

download_grupo2() {
    log "=== GRUPO 2: Produção e Logística ==="

    # DS13 — Produção de Petróleo e Gás por Estado
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "13" ]]; then
        log "--- DS13: Produção Petróleo e Gás por Estado ---"
        D="$DATA_DIR/02_producao_logistica/13_producao_petroleo_gas_por_estado"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/producao-de-petroleo-e-gas-natural-por-estado-e-localizacao"
        for f in producao-petroleo-m3 producao-lgn-m3 producao-gas-natural-1000m3 \
                  reinjecao-gn-1000m3 queima-e-perda-gn-1000m3 \
                  consumo-proprio-gn1000m3 gn-disponivel-1000m3; do
            download_file "${BASE}/${f}.csv" "$D"
        done
    fi

    # DS14 — Produção de Petróleo e Gás por Poço
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "14" ]]; then
        log "--- DS14: Produção Petróleo e Gás por Poço ---"
        D="$DATA_DIR/02_producao_logistica/14_producao_petroleo_gas_por_poco"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/producao-de-petroleo-e-gas-natural-por-poco"
        # Histórico anual 2005-2020
        for ano in $(seq 2005 2020); do
            download_file "${BASE}/producao-poco-${ano}.zip" "$D" || true
        done
        # Arquivos mensais 2021-2026
        for ano in $(seq 2021 2026); do
            for mes in 01 02 03 04 05 06 07 08 09 10 11 12; do
                download_file "${BASE}/producao-poco-terra-${ano}-${mes}.zip" "$D" || true
                download_file "${BASE}/producao-poco-mar-${ano}-${mes}.zip" "$D" || true
                download_file "${BASE}/producao-poco-presal-${ano}-${mes}.zip" "$D" || true
            done
        done
    fi

    # DS15 — Processamento de Petróleo e Derivados
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "15" ]]; then
        log "--- DS15: Processamento Petróleo e Derivados ---"
        D="$DATA_DIR/02_producao_logistica/15_processamento_petroleo_derivados"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/processamento-de-petroleo-e-producao-de-derivados"
        for f in processamento-petroleo derivados-por-refinaria gas-combustivel-por-refinaria \
                  derivados-central-petroquimica derivados-xisto derivados-outros-produtores; do
            download_file "${BASE}/${f}.csv" "$D"
        done
    fi

    # DS16 — Produção de Biocombustíveis
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "16" ]]; then
        log "--- DS16: Produção de Biocombustíveis ---"
        D="$DATA_DIR/02_producao_logistica/16_producao_biocombustiveis"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/producao-de-biocombustiveis"
        download_file "${BASE}/biodiesel-2005-2023.csv" "$D"
        download_file "${BASE}/biodiesel-2024-atual.csv" "$D"
        download_file "${BASE}/etanol-anidro-2012-atual.csv" "$D"
        download_file "${BASE}/etanol-hidratado-2012-atual.csv" "$D"
    fi

    # DS17 — Vendas de Derivados e Biocombustíveis
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "17" ]]; then
        log "--- DS17: Vendas de Derivados e Biocombustíveis ---"
        D="$DATA_DIR/02_producao_logistica/17_vendas_derivados_biocombustiveis"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/vendas-de-derivados-de-petroleo-e-biocombustiveis"
        download_file "${BASE}/vendas-derivados-etanol.csv" "$D"
        download_file "${BASE}/vendas-por-segmento.csv" "$D"
        download_file "${BASE}/vendas-glp-por-vasilhame.csv" "$D"
        download_file "${BASE}/vendas-diesel-por-tipo.csv" "$D"
        download_file "${BASE}/vendas-biodiesel.csv" "$D"
        download_file "${BASE}/vendas-por-municipio.csv" "$D"
        download_file "${BASE}/vendas-historico-por-estado-1947-1989.csv" "$D"
    fi

    # DS18 — Movimentação de Derivados e Biocombustíveis
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "18" ]]; then
        log "--- DS18: Movimentação Derivados e Biocombustíveis ---"
        D="$DATA_DIR/02_producao_logistica/18_movimentacao_derivados_biocombustiveis"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-movimentacao-de-derivados-de-petroleo"
        for sub in asfaltos combustiveis-aviacao combustiveis-liquidos glp lubrificantes \
                   solventes trr fornecedores-etanol logistica-abastecimento; do
            download_file "${BASE}/${sub}.zip" "$D" || true
        done
    fi

    # DS19 — Movimentação Terminais Aquaviários
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "19" ]]; then
        log "--- DS19: Movimentação Terminais Aquaviários ---"
        D="$DATA_DIR/02_producao_logistica/19_movimentacao_terminais_aquaviarios"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/movimentacao-dos-terminais-aquaviarios"
        for ano in 2022 2023 2024 2025 2026; do
            for mes in 01 02 03 04 05 06 07 08 09 10 11 12; do
                download_file "${BASE}/movimentacao-terminais-aquaviarios-${ano}-${mes}.csv" "$D" || true
            done
        done
    fi

    # DS20 — Movimentação Gás Natural em Gasodutos
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "20" ]]; then
        log "--- DS20: Movimentação Gás Natural em Gasodutos ---"
        D="$DATA_DIR/02_producao_logistica/20_movimentacao_gas_gasodutos"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-consolidados-movimentacao-de-gas-natural-em-gasodutos-de-transporte"
        for ano in 2021 2022 2023 2024 2025; do
            for mes in 01 02 03 04 05 06 07 08 09 10 11 12; do
                download_file "${BASE}/movimentacao-gasodutos-${ano}-${mes}.csv" "$D" || true
            done
        done
    fi

    # DS21 — Importações e Exportações
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "21" ]]; then
        log "--- DS21: Importações e Exportações ---"
        D="$DATA_DIR/02_producao_logistica/21_importacoes_exportacoes"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/importacoes-e-exportacoes"
        for f in petroleo-importacoes petroleo-exportacoes gas-natural-importacoes \
                  derivados-importacoes derivados-exportacoes \
                  etanol-importacoes etanol-exportacoes; do
            download_file "${BASE}/${f}.csv" "$D"
        done
    fi

    # DS22 — Comercialização de Gás Natural
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "22" ]]; then
        log "--- DS22: Comercialização de Gás Natural ---"
        D="$DATA_DIR/02_producao_logistica/22_comercializacao_gas_natural"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/comercializacao-de-gas-natural"
        download_file "${BASE}/distribuidoras-consumidores-livres.csv" "$D"
        download_file "${BASE}/vendas-entre-produtores.csv" "$D"
        download_file "${BASE}/vendas-aos-comercializadores.csv" "$D"
    fi
}

# ──────────────────────────────────────────────────────────────────────────────
# GRUPO 3 — EXPLORAÇÃO E PRODUÇÃO
# ──────────────────────────────────────────────────────────────────────────────

download_grupo3() {
    log "=== GRUPO 3: Exploração e Produção ==="

    # DS24 — Fase de Exploração
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "24" ]]; then
        log "--- DS24: Fase de Exploração ---"
        D="$DATA_DIR/03_exploracao_producao/24_fase_exploracao"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/fase-exploracao"
        for ano in 2023 2024 2025 2026; do
            for mes in 01 02 03 04 05 06 07 08 09 10 11 12; do
                download_file "${BASE}/blocos-sob-contrato-${ano}-${mes}.csv" "$D" || true
                download_file "${BASE}/declaracoes-comercialidade-${ano}-${mes}.csv" "$D" || true
            done
        done
        download_file "${BASE}/pads-concluidos.csv" "$D"
    fi

    # DS25 — Fase de Desenvolvimento e Produção
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "25" ]]; then
        log "--- DS25: Fase de Desenvolvimento e Produção ---"
        D="$DATA_DIR/03_exploracao_producao/25_fase_desenvolvimento_producao"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/fase-de-desenvolvimento-e-producao"
        download_file "${BASE}/historico-producao-offshore.csv" "$D"
        download_file "${BASE}/historico-producao-onshore.csv" "$D"
    fi

    # DS26 — Previsão de Atividades Exploratórias
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "26" ]]; then
        log "--- DS26: Previsão de Atividades Exploratórias ---"
        D="$DATA_DIR/03_exploracao_producao/26_previsao_atividades_exploratorias"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/previsao-de-exploracao"
        download_file "${BASE}/previsao-investimentos-exploratorios.csv" "$D"
    fi

    # DS28 — Relação de Concessionários
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "28" ]]; then
        log "--- DS28: Relação de Concessionários ---"
        D="$DATA_DIR/03_exploracao_producao/28_relacao_concessionarios"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/relacao-de-concessionarios"
        download_file "${BASE}/relacao-concessionarios.csv" "$D"
        download_file "${BASE}/relacao-pais-origem-concessionarios.csv" "$D"
    fi

    # DS29 — Rodadas de Licitações
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "29" ]]; then
        log "--- DS29: Rodadas de Licitações ---"
        D="$DATA_DIR/03_exploracao_producao/29_rodadas_licitacoes"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/rodadas-de-licitacoes-de-petroleo-e-gas-natural"
        download_file "${BASE}/blocos-ofertados-rodadas.csv" "$D"
        download_file "${BASE}/ofertas-vencedoras-rodadas.csv" "$D"
        download_file "${BASE}/processos-cessao-contratos.csv" "$D"
    fi

    # DS30 — Aditamento de Conteúdo Local
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "30" ]]; then
        log "--- DS30: Aditamento de Conteúdo Local ---"
        D="$DATA_DIR/03_exploracao_producao/30_aditamento_conteudo_local"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/aditamento-conteudo-local"
        download_file "${BASE}/aditamento-conteudo-local.csv" "$D"
    fi

    # DS31 — Fiscalização de Conteúdo Local
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "31" ]]; then
        log "--- DS31: Fiscalização de Conteúdo Local ---"
        D="$DATA_DIR/03_exploracao_producao/31_fiscalizacao_conteudo_local"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-fiscalizacao-de-conteudo-local"
        download_file "${BASE}/fiscalizacao-cl-exploracao-rodadas-1-6.csv" "$D"
        download_file "${BASE}/fiscalizacao-cl-exploracao-rodadas-7mais.csv" "$D"
        download_file "${BASE}/fiscalizacao-cl-desenvolvimento-onshore.csv" "$D"
        download_file "${BASE}/fiscalizacao-cl-desenvolvimento-offshore.csv" "$D"
    fi

    # DS32 — Participações Governamentais
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "32" ]]; then
        log "--- DS32: Participações Governamentais ---"
        D="$DATA_DIR/03_exploracao_producao/32_participacoes_governamentais"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/participacoes-governamentais"
        for f in royalties-uniao royalties-estados royalties-municipios \
                  participacao-especial-uniao participacao-especial-estados \
                  participacao-especial-municipios participacao-especial-campos \
                  precos-referencia-gas precos-referencia-petroleo precos-minimos-petroleo; do
            download_file "${BASE}/${f}.csv" "$D"
        done
    fi

    # DS33 — Incidentes de Segurança Operacional
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "33" ]]; then
        log "--- DS33: Incidentes de Segurança Operacional ---"
        D="$DATA_DIR/03_exploracao_producao/33_incidentes_seguranca_operacional"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/incidentes-seguranca-operacional"
        for f in Incidentes Incidentes-classificacao Incidentes-feridos Incidentes-substancias Incidentes-tipo; do
            download_file "${BASE}/${f}.csv" "$D"
        done
    fi
}

# ──────────────────────────────────────────────────────────────────────────────
# GRUPO 4 — GÁS NATURAL
# ──────────────────────────────────────────────────────────────────────────────

download_grupo4() {
    log "=== GRUPO 4: Gás Natural ==="

    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "34" ]]; then
        log "--- DS34: Autorizações de Gás Natural ---"
        D="$DATA_DIR/04_gas_natural/34_autorizacoes_gas_natural"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-autorizacoes-gas-natural"
        download_file "${BASE}/autorizacoes-construcao-operacao-gas-natural.csv" "$D"
        download_file "${BASE}/autorizacoes-construcao-operacao-gas-natural.xlsx" "$D"
    fi
}

# ──────────────────────────────────────────────────────────────────────────────
# GRUPO 5 — DADOS TÉCNICOS
# ──────────────────────────────────────────────────────────────────────────────

download_grupo5() {
    log "=== GRUPO 5: Dados Técnicos e Exploratórios ==="

    # DS35 — Acervo de Dados Técnicos (BDEP)
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "35" ]]; then
        log "--- DS35: Acervo de Dados Técnicos (BDEP) ---"
        D="$DATA_DIR/05_dados_tecnicos/35_acervo_dados_tecnicos_bdep"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/acervo-de-dados-tecnicos"
        download_file "${BASE}/programas-geofisicos.csv" "$D"
        download_file "${BASE}/dados-geoquimica.csv" "$D"
        download_file "${BASE}/levantamentos-geoquimicos.csv" "$D"
        download_file "${BASE}/estudos.csv" "$D"
        for ano in 2019 2020 2021 2022 2023; do
            download_file "${BASE}/pocos-publicos-${ano}.csv" "$D" || true
            download_file "${BASE}/levantamentos-sismicos-publicos-${ano}.csv" "$D" || true
        done
    fi

    # DS36 — Dados Georreferenciados
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "36" ]]; then
        log "--- DS36: Dados Georreferenciados das Bacias ---"
        D="$DATA_DIR/05_dados_tecnicos/36_dados_georreferenciados_bacias"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-georreferenciados-das-bacias-sedimentares-brasileiras"
        for shp in blocos-em-contrato campos-de-producao blocos-rodadas-encerradas \
                   pocos programas-geofisicos levantamentos-geoquimicos; do
            download_file "${BASE}/${shp}.zip" "$D"
        done
    fi

    # DS37 — Amostras de Rochas e Fluidos
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "37" ]]; then
        log "--- DS37: Amostras de Rochas e Fluidos ---"
        D="$DATA_DIR/05_dados_tecnicos/37_amostras_rochas_fluidos"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/amostras-de-rochas-e-fluidos"
        for tipo in testemunhos-calha testemunhos-celulas testemunhos-plugues \
                    testemunhos-laterais fluidos laminas-biostratigrafica secoes-polidas; do
            for ano in $(seq 2015 2026); do
                download_file "${BASE}/${tipo}-${ano}.csv" "$D" || true
            done
        done
    fi

    # DS38 — Aquisição, Processamento e Estudo de Dados
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "38" ]]; then
        log "--- DS38: Aquisição, Processamento e Estudo de Dados ---"
        D="$DATA_DIR/05_dados_tecnicos/38_aquisicao_processamento_dados"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/aquisicao-procedimento-e-estudo-de-dados"
        download_file "${BASE}/consolidados-2004-2015.zip" "$D"
        for ano in $(seq 2016 2026); do
            for mes in 01 02 03 04 05 06 07 08 09 10 11 12; do
                download_file "${BASE}/aquisicao-dados-${ano}-${mes}.csv" "$D" || true
            done
        done
    fi
}

# ──────────────────────────────────────────────────────────────────────────────
# GRUPO 6 — PESQUISA, DESENVOLVIMENTO E ADMINISTRAÇÃO
# ──────────────────────────────────────────────────────────────────────────────

download_grupo6() {
    log "=== GRUPO 6: Pesquisa, Desenvolvimento e Administração ==="

    # DS40 — PD&I
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "40" ]]; then
        log "--- DS40: Pesquisa, Desenvolvimento e Inovação ---"
        D="$DATA_DIR/06_pesquisa_desenvolvimento/40_pesquisa_desenvolvimento_inovacao"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-abertos-pesquisa-e-desenvolvimento-e-inovacao-pd-i"
        download_file "${BASE}/obrigacoes-investimento-pdi.csv" "$D"
        download_file "${BASE}/investimentos-prh-anp.csv" "$D"
        download_file "${BASE}/projetos-rt-3-2015.csv" "$D"
        download_file "${BASE}/projetos-rt-5-2005.csv" "$D"
        download_file "${BASE}/areas-temas-credenciamento.xlsx" "$D"
    fi

    # DS41 — Prestadores de Serviços de Apoio Administrativo
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "41" ]]; then
        log "--- DS41: Prestadores de Serviços Apoio Administrativo ---"
        D="$DATA_DIR/06_pesquisa_desenvolvimento/41_prestadores_servicos_apoio"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/prestadores-de-servicos-de-apoio-administrativo"
        download_file "${BASE}/dados-abertos-apoio-adm-rj-df.xlsx" "$D"
    fi

    # DS42 — Anuário Estatístico
    if [[ -z "$TARGET_DATASET" || "$TARGET_DATASET" == "42" ]]; then
        log "--- DS42: Anuário Estatístico ---"
        D="$DATA_DIR/06_pesquisa_desenvolvimento/42_anuario_estatistico"
        BASE="https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/anuario-estatistico-brasileiro-do-petroleo-gas-natural-e-biocombustiveis"
        for ano in 2018 2019 2020 2021 2022 2023 2024 2025; do
            download_file "${BASE}/anuario-${ano}.zip" "$D" || true
        done
    fi
}

# ──────────────────────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────────────────────

mkdir -p "$(dirname "$LOG_FILE")"
log "=== Início do download — Data Lake ANP ==="
log "Modo: $( $DRY_RUN && echo 'DRY-RUN' || echo 'REAL')"

if [[ -z "$TARGET_GRUPO" || "$TARGET_GRUPO" == "1" ]]; then download_grupo1; fi
if [[ -z "$TARGET_GRUPO" || "$TARGET_GRUPO" == "2" ]]; then download_grupo2; fi
if [[ -z "$TARGET_GRUPO" || "$TARGET_GRUPO" == "3" ]]; then download_grupo3; fi
if [[ -z "$TARGET_GRUPO" || "$TARGET_GRUPO" == "4" ]]; then download_grupo4; fi
if [[ -z "$TARGET_GRUPO" || "$TARGET_GRUPO" == "5" ]]; then download_grupo5; fi
if [[ -z "$TARGET_GRUPO" || "$TARGET_GRUPO" == "6" ]]; then download_grupo6; fi

log "=== Download concluído ==="
