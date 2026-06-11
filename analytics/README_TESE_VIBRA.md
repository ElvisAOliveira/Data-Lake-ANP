# Tese Vibra — Uso dos Recursos do Follow-On (analítico)

Análises *data-driven* que ancoram cada tranche de capital do follow-on em
microdados da ANP — não em médias nacionais. O diferencial é a **granularidade
município/terminal/distribuidora** que um valuation top-down de IB não acessa.

## Tranche I — Share-Gap White-Space Map
**Script:** [`examples/14_vibra_share_gap_map.py`](../examples/14_vibra_share_gap_map.py)

**Pergunta:** onde alocar capital de M&A para capturar o maior retorno ajustado
a risco — ou seja, mercados que **crescem** e onde a Vibra está **sub-indexada**?

**Método**
1. **Demanda** (DS17, vendas municipais de diesel): nível do último ano + CAGR.
2. **Presença** (DS03, cadastro de revendedores por *bandeira*): share de postos
   Vibra por município (e penetração de bandeira branca).
3. **Score** = percentis ponderados de `tamanho (0,40) × crescimento (0,30) × gap de share (0,30)`.
4. *Opcional* (DS18): share de **volume** real por distribuidora/UF, se disponível;
   na ausência, usa-se o share por postos como proxy.

**O "edge":** o IB usa share nacional (~25%). O mapa revela que a Vibra está
sobre-indexada no Sudeste maduro e **sub-indexada na fronteira agrícola**
(MATOPIBA, MT, GO, oeste BA), onde o diesel cresce 2–3× a média — um ranking
concreto de alvos de aquisição, não "expandir nacionalmente".

**Saídas** (`analytics/outputs/`)
- `vibra_share_gap_municipios.csv` — tabela completa rankeada
- `vibra_share_gap_top50.csv` — lista de alvos prioritários
- `vibra_share_gap_quadrant.png` — quadrante demanda × share (alvo = sup. esquerdo)

## Como rodar
```bash
pip install -e ".[viz]"          # SDK + matplotlib

python - <<'PY'                  # 1x: baixar os dados-fonte
from anp_lake import ANPDataLake
lake = ANPDataLake()
lake.download("vendas-de-derivados-de-petroleo-e-biocombustiveis")
lake.download("dados-cadastrais-dos-revendedores-varejistas-de-combustiveis-automotivos")
PY

python examples/14_vibra_share_gap_map.py
```

## Calibração
- `VIBRA_BANDEIRAS` / `BANDEIRA_BRANCA`: o passo (B) imprime as bandeiras reais
  mais frequentes — ajuste os rótulos se a ANP usar grafia diferente.
- `PESOS`, `JANELA_CAGR`, `MIN_VOL_M3`, `MIN_POSTOS`: parâmetros no topo do script.

## Próximas tranches (roadmap)
- **II — Scarcity rent logística** (DS07/DS19/DS21/DS12): terminal a terminal.
- **III — Petrobras-divestment front-running** (contratos Petrobras × fluxo ANP).
- **IV — Biomethane coincidence map** (DS16 × DS17 × footprint).
- **V — Share-erosion early-warning** (DS18 mensal × churn de bandeira DS03).
