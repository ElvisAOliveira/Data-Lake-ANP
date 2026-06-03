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

Download:

    >>> lake.download("producao-de-petroleo-e-gas-natural-por-estado-e-localizacao")
    >>> lake.download_all()
"""

from __future__ import annotations

from pathlib import Path

from .download import ANPDownloader
from .readers import (
    BiocombustiveisReader,
    EPReader,
    ParticipacoesReader,
    PMQCReader,
    PrecosReader,
    ProducaoReader,
    VendasReader,
)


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
        Série histórica de preços de combustíveis e GLP (DS01).
        Dados semanais de ~50.000 postos em todo o Brasil, 2004–atual.

    producao : ProducaoReader
        Produção de petróleo e gás por estado (DS13) e por poço (DS14).
        Séries mensais desde 1997; granularidade de poço desde 2005.

    vendas : VendasReader
        Vendas de derivados de petróleo e biocombustíveis (DS17).
        Série histórica de 79 anos (1947–atual).

    biocombustiveis : BiocombustiveisReader
        Produção de biodiesel e etanol por região (DS16).

    participacoes : ParticipacoesReader
        Royalties e participação especial por campo/UF/município (DS32).

    ep : EPReader
        Contratos, blocos, licitações e incidentes de E&P (DS24/DS28/DS29/DS33).

    pmqc : PMQCReader
        Resultados de conformidade de combustíveis em postos varejistas (DS09).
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

    # ── Catálogo e status ─────────────────────────────────────────────────

    def status(self) -> dict[str, dict]:
        """Retorna o status de cada reader (arquivos disponíveis localmente).

        Returns
        -------
        dict[str, dict]
            Mapeamento reader_name → {arquivos: int, tem_dados: bool}
        """
        readers = {
            "precos":           self.precos,
            "producao":         self.producao,
            "vendas":           self.vendas,
            "biocombustiveis":  self.biocombustiveis,
            "participacoes":    self.participacoes,
            "ep":               self.ep,
            "pmqc":             self.pmqc,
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
            f"readers_com_dados={n_com_dados}/7)"
        )
