"""Cliente principal do Data Lake ANP.

Ponto de entrada único para acesso a todos os datasets e funcionalidades.

Exemplos
--------
Criação básica:

    >>> from anp_lake import ANPDataLake
    >>> lake = ANPDataLake()                        # data/ relativo ao CWD
    >>> lake = ANPDataLake("/caminho/para/data")    # caminho explícito

Acesso a readers:

    >>> df = lake.precos.get(produto="GASOLINA C", uf="SP", start="2023-01")
    >>> df = lake.producao.nacional(produto="petroleo")
    >>> df = lake.vendas.market_share(start="2024-01", end="2024-12")
    >>> df = lake.biocombustiveis.serie_nacional()
    >>> df = lake.participacoes.ranking_campos(top_n=10, ano=2023)
    >>> df = lake.ep.incidentes(start="2020-01")
    >>> df = lake.pmqc.taxa_conformidade_por_estado("GASOLINA C")
    >>> df = lake.processamento.ranking_refinarias(ano=2024)
    >>> df = lake.comercio_exterior.balanca_comercial("petroleo")
    >>> df = lake.gas.comercializacao(segmento="distribuidoras")
    >>> df = lake.gas.spread_segmentos()
    >>> df = lake.logistica.days_of_cover(produto="ÓLEO DIESEL")
    >>> df = lake.logistica.aquaviario(start="2023-01")
    >>> df = lake.ep.resultado_poco(bacia="Campos")
    >>> df = lake.ep.taxa_sucesso_por_bacia()
    >>> df = lake.ep.conteudo_local(operador="PETROBRAS")

Gestão de atualizações:

    >>> report = lake.updates.check()               # verifica novidades
    >>> lake.updates.update_stale()                 # baixa o que mudou
    >>> print(lake.updates.status_report())         # status completo
    >>> agenda = lake.updates.next_update_schedule()

Download:

    >>> lake.download("producao-de-petroleo-e-gas-natural-por-estado-e-localizacao")
    >>> lake.download_all()
"""

from __future__ import annotations

from pathlib import Path

from .download import ANPDownloader
from .readers import (
    BiocombustiveisReader,
    CadastrosReader,
    DadosTecnicosReader,
    EPReader,
    FiscalizacaoReader,
    GasReader,
    LogisticaReader,
    LubrificantesReader,
    ParticipacoesReader,
    PesquisaReader,
    PMQCReader,
    PrecosReader,
    ProducaoReader,
    VendasReader,
)
from .readers.processamento import ProcessamentoReader
from .readers.comercio_exterior import ComercioExteriorReader
from .updates import UpdateManager


class ANPDataLake:
    """Cliente principal para o Data Lake ANP.

    Organiza o acesso a 42 datasets abertos da Agência Nacional do Petróleo,
    Gás Natural e Biocombustíveis, disponibilizados em dados.gov.br.

    Parameters
    ----------
    data_dir:
        Diretório raiz onde os arquivos dos datasets são armazenados.
        Default: ``./data`` relativo ao diretório de trabalho atual.

    Attributes
    ----------
    precos : PrecosReader
        DS01 — Série histórica de preços de combustíveis e GLP.
        Dados semanais de ~50.000 postos em todo o Brasil, 2004–atual.

    producao : ProducaoReader
        DS13/DS14 — Produção de petróleo e gás por estado e por poço.
        Séries mensais desde 1997; granularidade de poço desde 2005.

    vendas : VendasReader
        DS17 — Vendas de derivados de petróleo e biocombustíveis.
        Série histórica de 79 anos (1947–atual).

    biocombustiveis : BiocombustiveisReader
        DS16 — Produção de biodiesel e etanol por região.

    participacoes : ParticipacoesReader
        DS32 — Royalties e participação especial por campo/UF/município.

    ep : EPReader
        DS23–DS31/DS33/DS39 — Contratos, blocos, poços, licitações, conteúdo
        local, incidentes e resultado de poço.

    pmqc : PMQCReader
        DS09 — Resultados de conformidade de combustíveis em postos varejistas.

    processamento : ProcessamentoReader
        DS15 — Processamento de petróleo e produção de derivados por refinaria.

    comercio_exterior : ComercioExteriorReader
        DS21 — Importações e exportações de petróleo, derivados e etanol.

    gas : GasReader
        DS20/DS22 — Movimentação em gasodutos e comercialização de gás natural.

    logistica : LogisticaReader
        DS06/DS07/DS18/DS19 — Tancagem, terminais, movimentação de derivados
        e terminais aquaviários.

    fiscalizacao : FiscalizacaoReader
        DS02/DS08 — Ações de fiscalização e multas aplicadas pela ANP.

    cadastros : CadastrosReader
        DS03/DS04/DS05/DS12 — Cadastro de revendedores varejistas, revendas
        GLP, pontos autorizados e distribuidores de combustíveis.

    lubrificantes : LubrificantesReader
        DS10/DS11 — Monitoramento (PML) e registro de óleos, graxas e
        lubrificantes.

    dados_tecnicos : DadosTecnicosReader
        DS35/DS36/DS37/DS38 — Acervo BDEP, dados georreferenciados (shapefiles),
        amostras de rochas/fluidos e aquisição sísmica.

    pesquisa : PesquisaReader
        DS40/DS41/DS42 — Obrigações P&D, prestadores de serviços e Anuário
        Estatístico ANP (8 edições, 2018–2025).

    updates : UpdateManager
        Gerenciamento de atualizações: detecção de dados novos, download
        incremental e histórico de sincronização.
    """

    def __init__(self, data_dir: str | Path | None = None) -> None:
        self._data_dir = Path(data_dir) if data_dir else Path.cwd() / "data"

        # readers lazy-inicializados
        self._precos: PrecosReader | None = None
        self._producao: ProducaoReader | None = None
        self._vendas: VendasReader | None = None
        self._biocombustiveis: BiocombustiveisReader | None = None
        self._participacoes: ParticipacoesReader | None = None
        self._ep: EPReader | None = None
        self._pmqc: PMQCReader | None = None
        self._processamento: ProcessamentoReader | None = None
        self._comercio_exterior: ComercioExteriorReader | None = None
        self._gas: GasReader | None = None
        self._logistica: LogisticaReader | None = None
        self._fiscalizacao: FiscalizacaoReader | None = None
        self._cadastros: CadastrosReader | None = None
        self._lubrificantes: LubrificantesReader | None = None
        self._dados_tecnicos: DadosTecnicosReader | None = None
        self._pesquisa: PesquisaReader | None = None
        self._updates: UpdateManager | None = None
        self._downloader: ANPDownloader | None = None

    # ── Readers ──────────────────────────────────────────────────────────

    @property
    def precos(self) -> PrecosReader:
        if self._precos is None:
            self._precos = PrecosReader(self._data_dir)
        return self._precos

    @property
    def producao(self) -> ProducaoReader:
        if self._producao is None:
            self._producao = ProducaoReader(self._data_dir)
        return self._producao

    @property
    def vendas(self) -> VendasReader:
        if self._vendas is None:
            self._vendas = VendasReader(self._data_dir)
        return self._vendas

    @property
    def biocombustiveis(self) -> BiocombustiveisReader:
        if self._biocombustiveis is None:
            self._biocombustiveis = BiocombustiveisReader(self._data_dir)
        return self._biocombustiveis

    @property
    def participacoes(self) -> ParticipacoesReader:
        if self._participacoes is None:
            self._participacoes = ParticipacoesReader(self._data_dir)
        return self._participacoes

    @property
    def ep(self) -> EPReader:
        if self._ep is None:
            self._ep = EPReader(self._data_dir)
        return self._ep

    @property
    def pmqc(self) -> PMQCReader:
        if self._pmqc is None:
            self._pmqc = PMQCReader(self._data_dir)
        return self._pmqc

    @property
    def processamento(self) -> ProcessamentoReader:
        if self._processamento is None:
            self._processamento = ProcessamentoReader(self._data_dir)
        return self._processamento

    @property
    def comercio_exterior(self) -> ComercioExteriorReader:
        if self._comercio_exterior is None:
            self._comercio_exterior = ComercioExteriorReader(self._data_dir)
        return self._comercio_exterior

    @property
    def gas(self) -> GasReader:
        if self._gas is None:
            self._gas = GasReader(self._data_dir)
        return self._gas

    @property
    def logistica(self) -> LogisticaReader:
        if self._logistica is None:
            self._logistica = LogisticaReader(self._data_dir)
        return self._logistica

    @property
    def fiscalizacao(self) -> FiscalizacaoReader:
        if self._fiscalizacao is None:
            self._fiscalizacao = FiscalizacaoReader(self._data_dir)
        return self._fiscalizacao

    @property
    def cadastros(self) -> CadastrosReader:
        if self._cadastros is None:
            self._cadastros = CadastrosReader(self._data_dir)
        return self._cadastros

    @property
    def lubrificantes(self) -> LubrificantesReader:
        if self._lubrificantes is None:
            self._lubrificantes = LubrificantesReader(self._data_dir)
        return self._lubrificantes

    @property
    def dados_tecnicos(self) -> DadosTecnicosReader:
        if self._dados_tecnicos is None:
            self._dados_tecnicos = DadosTecnicosReader(self._data_dir)
        return self._dados_tecnicos

    @property
    def pesquisa(self) -> PesquisaReader:
        if self._pesquisa is None:
            self._pesquisa = PesquisaReader(self._data_dir)
        return self._pesquisa

    @property
    def updates(self) -> UpdateManager:
        """Gerenciador de atualizações do data lake."""
        if self._updates is None:
            self._updates = UpdateManager(self._data_dir)
        return self._updates

    # ── Download ──────────────────────────────────────────────────────────

    @property
    def _dl(self) -> ANPDownloader:
        if self._downloader is None:
            self._downloader = ANPDownloader(self._data_dir)
        return self._downloader

    def download(
        self,
        dataset: str,
        skip_existing: bool = True,
    ) -> list[Path]:
        """Baixa todos os recursos de um dataset específico.

        Parameters
        ----------
        dataset:
            Nome do dataset. Use :meth:`datasets_disponiveis` para listar.
            Ex: ``"producao-de-petroleo-e-gas-natural-por-estado-e-localizacao"``
        skip_existing:
            Se True (default), pula arquivos já baixados.

        Returns
        -------
        list[Path]
            Caminhos dos arquivos salvos.

        Examples
        --------
        >>> lake.download("serie-historica-de-precos-de-combustiveis-e-de-glp")
        """
        return self._dl.download_dataset(dataset, skip_existing=skip_existing)

    def download_all(
        self,
        datasets: list[str] | None = None,
        skip_existing: bool = True,
    ) -> dict[str, list[Path]]:
        """Baixa todos os datasets (ou a lista especificada).

        Parameters
        ----------
        datasets:
            Lista de nomes de datasets. Se None, baixa os 42 datasets catalogados.
        skip_existing:
            Se True, pula arquivos já presentes localmente.

        Returns
        -------
        dict[str, list[Path]]
            Mapeamento dataset → arquivos baixados.

        Examples
        --------
        >>> # baixar apenas os datasets de produção e preços
        >>> lake.download_all([
        ...     "serie-historica-de-precos-de-combustiveis-e-de-glp",
        ...     "producao-de-petroleo-e-gas-natural-por-estado-e-localizacao",
        ... ])
        """
        return self._dl.download_all(datasets=datasets, skip_existing=skip_existing)

    def list_remote_resources(self, dataset: str) -> list[dict]:
        """Lista os recursos disponíveis remotamente para um dataset.

        Útil para inspecionar o que está disponível antes de baixar.

        Returns
        -------
        list[dict]
            Cada item contém: name, url, format, size
        """
        return self._dl.list_remote_resources(dataset)

    @property
    def datasets_disponiveis(self) -> list[str]:
        """Lista de nomes de datasets suportados pelo SDK."""
        return self._dl.DATASETS

    # ── Camada de análise para agentes ────────────────────────────────────

    def catalog(self) -> list[dict]:
        """Catálogo machine-readable das séries temporais disponíveis.

        Leitura única para um agente consumidor descobrir, sem inspecionar
        DataFrames, quais séries existem e como montá-las. Cada item traz
        key, label, reader, método, unidade, frequência e semântica de agregação.

        Returns
        -------
        list[dict]
            Ver ``anp_lake.catalog.catalog_dict()``.
        """
        from . import catalog as _catalog
        return _catalog.catalog_dict()

    def build_panel(
        self,
        series: list,
        freq: str = "M",
        start: str | None = None,
        end: str | None = None,
        how: str = "outer",
    ) -> "pd.DataFrame":
        """Monta um painel largo alinhado a partir de várias séries do catálogo.

        Aceita chaves do catálogo (ver ``self.catalog()``) e/ou specs explícitos.
        Linhas = período, colunas = séries — pronto para correlação e ML.
        Ver ``anp_lake.analysis.build_panel`` para detalhes.
        """
        from . import analysis as _analysis
        return _analysis.build_panel(self, series, freq=freq, start=start,
                                     end=end, how=how)

    def correlation_matrix(
        self,
        series: list,
        freq: str = "M",
        start: str | None = None,
        end: str | None = None,
        method: str = "pearson",
        min_overlap: int = 12,
    ) -> "pd.DataFrame":
        """Atalho: monta o painel das séries e devolve a matriz de correlação."""
        from . import analysis as _analysis
        panel = _analysis.build_panel(self, series, freq=freq, start=start, end=end)
        return _analysis.correlation_matrix(panel, method=method,
                                            min_overlap=min_overlap)

    def lead_lag(
        self,
        series: list,
        target: str,
        freq: str = "M",
        start: str | None = None,
        end: str | None = None,
        max_lag: int = 12,
        method: str = "pearson",
        min_overlap: int = 12,
    ) -> "pd.DataFrame":
        """Atalho: monta o painel e devolve a correlação lead/lag vs ``target``.

        ``target`` deve ser o ``label`` de uma das séries (não a chave).
        """
        from . import analysis as _analysis
        panel = _analysis.build_panel(self, series, freq=freq, start=start, end=end)
        return _analysis.lead_lag_corr(panel, target=target, max_lag=max_lag,
                                       method=method, min_overlap=min_overlap)

    # ── Catálogo e status ─────────────────────────────────────────────────

    def status(self) -> dict[str, dict]:
        """Retorna o status de cada reader (arquivos disponíveis localmente).

        Returns
        -------
        dict[str, dict]
            Mapeamento reader_name → {arquivos: int, tem_dados: bool}
        """
        readers = {
            "precos":             self.precos,
            "producao":           self.producao,
            "vendas":             self.vendas,
            "biocombustiveis":    self.biocombustiveis,
            "participacoes":      self.participacoes,
            "ep":                 self.ep,
            "pmqc":               self.pmqc,
            "processamento":      self.processamento,
            "comercio_exterior":  self.comercio_exterior,
            "gas":                self.gas,
            "logistica":          self.logistica,
            "fiscalizacao":       self.fiscalizacao,
            "cadastros":          self.cadastros,
            "lubrificantes":      self.lubrificantes,
            "dados_tecnicos":     self.dados_tecnicos,
            "pesquisa":           self.pesquisa,
        }
        return {
            name: {
                "arquivos": len(reader.list_files()),
                "tem_dados": reader.has_data,
                "diretorio": str(reader._dataset_dir),
            }
            for name, reader in readers.items()
        }

    def __repr__(self) -> str:
        n_com_dados = sum(1 for v in self.status().values() if v["tem_dados"])
        return (
            f"ANPDataLake(data_dir='{self._data_dir}', "
            f"readers_com_dados={n_com_dados}/16)"
        )
