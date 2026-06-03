"""Gerenciador de atualizações do Data Lake ANP.

Detecta quais datasets estão desatualizados, compara versões locais
com o portal dados.gov.br e executa downloads incrementais.

Exemplos
--------
>>> from anp_lake import ANPDataLake
>>> lake = ANPDataLake()
>>>
>>> # verificar o que está desatualizado
>>> report = lake.updates.check()
>>> print(report)
>>>
>>> # atualizar apenas datasets com dados novos disponíveis
>>> lake.updates.update_stale()
>>>
>>> # forçar atualização de um dataset específico
>>> lake.updates.update("serie-historica-de-precos-de-combustiveis-e-de-glp")
>>>
>>> # relatório completo de status
>>> lake.updates.status_report()
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from ..download import ANPDownloader, _CKAN_API, _USER_AGENT
from .schedules import SCHEDULES, DatasetSchedule, ALL_DATASET_IDS
from .tracker import UpdateTracker


@dataclass
class UpdateResult:
    dataset_id: str
    status: str            # "updated" | "skipped" | "up_to_date" | "error"
    files_downloaded: int
    message: str = ""

    def __str__(self) -> str:
        icon = {"updated": "↑", "up_to_date": "✓", "skipped": "–", "error": "✗"}.get(
            self.status, "?"
        )
        return f"[{icon}] {self.dataset_id}: {self.message or self.status}"


@dataclass
class UpdateReport:
    checked_at: str
    results: list[UpdateResult]

    @property
    def updated(self) -> list[UpdateResult]:
        return [r for r in self.results if r.status == "updated"]

    @property
    def errors(self) -> list[UpdateResult]:
        return [r for r in self.results if r.status == "error"]

    @property
    def up_to_date(self) -> list[UpdateResult]:
        return [r for r in self.results if r.status == "up_to_date"]

    def __str__(self) -> str:
        lines = [
            f"Relatório de atualização — {self.checked_at}",
            f"  Atualizados   : {len(self.updated)}",
            f"  Já atualizados: {len(self.up_to_date)}",
            f"  Erros         : {len(self.errors)}",
            "",
        ]
        for r in self.results:
            lines.append(f"  {r}")
        return "\n".join(lines)


class UpdateManager:
    """Gerencia o ciclo de vida de atualização dos datasets da ANP.

    Responsabilidades:
    - Detectar quais datasets estão desatualizados (``check()``)
    - Comparar metadados remotos com estado local
    - Executar downloads incrementais (só arquivos novos ou modificados)
    - Manter histórico de atualizações em ``data/.anp_state.json``

    Parameters
    ----------
    data_dir:
        Diretório raiz do data lake.
    progress_callback:
        Função chamada a cada arquivo baixado. Signature: (nome, bytes, total).
    """

    def __init__(
        self,
        data_dir: Path,
        progress_callback: Callable[[str, int, int], None] | None = None,
    ) -> None:
        self._data_dir = Path(data_dir)
        self._tracker = UpdateTracker(self._data_dir)
        self._downloader = ANPDownloader(self._data_dir, progress_callback)

    # ── API principal ──────────────────────────────────────────────────────

    def check(
        self,
        datasets: list[str] | None = None,
        force: bool = False,
    ) -> list[dict]:
        """Verifica quais datasets têm atualizações disponíveis.

        Consulta a API CKAN do dados.gov.br e compara metadados remotos
        (``last_modified``) com o estado local persistido.

        Parameters
        ----------
        datasets:
            Lista de IDs de datasets para verificar. Default: todos os 42.
        force:
            Se True, consulta o servidor mesmo que o intervalo de verificação
            ainda não tenha expirado.

        Returns
        -------
        list[dict]
            Cada item: {dataset_id, status, remote_resources, local_files, stale}
        """
        targets = datasets or ALL_DATASET_IDS
        report = []

        for ds_id in targets:
            schedule = SCHEDULES.get(ds_id)
            if not schedule:
                continue

            if not force and not self._tracker.is_stale(ds_id, schedule.check_every_days):
                entry = self._tracker.get_dataset(ds_id)
                report.append({
                    "dataset_id": ds_id,
                    "status": entry.get("status", "unknown"),
                    "stale": False,
                    "last_checked": entry.get("last_checked"),
                    "message": "Dentro do intervalo de verificação, sem consulta remota.",
                })
                continue

            try:
                remote = self._fetch_remote_metadata(ds_id)
                self._tracker.set_remote_metadata(ds_id, remote)

                local = self._tracker.get_local_files(ds_id)
                needs_update = self._needs_update(remote, local)

                status = "stale" if needs_update else "up_to_date"
                self._tracker.mark_checked(ds_id, status)

                report.append({
                    "dataset_id": ds_id,
                    "status": status,
                    "stale": needs_update,
                    "remote_resources": len(remote),
                    "local_files": len(local),
                    "last_checked": self._tracker.get_dataset(ds_id).get("last_checked"),
                })
            except Exception as exc:
                self._tracker.mark_error(ds_id, str(exc))
                report.append({
                    "dataset_id": ds_id,
                    "status": "error",
                    "stale": True,
                    "message": str(exc),
                })

        return report

    def update(
        self,
        dataset_id: str,
        skip_existing: bool = True,
        force: bool = False,
    ) -> UpdateResult:
        """Baixa arquivos novos ou modificados para um dataset específico.

        Parameters
        ----------
        dataset_id:
            ID do dataset no dados.gov.br.
        skip_existing:
            Se True, pula arquivos já presentes que não mudaram remotamente.
        force:
            Se True, baixa todos os arquivos mesmo que já existam localmente.

        Returns
        -------
        UpdateResult
        """
        try:
            files = self._downloader.download_dataset(
                dataset_id,
                skip_existing=(skip_existing and not force),
            )
            self._tracker.mark_downloaded(dataset_id, files)
            return UpdateResult(
                dataset_id=dataset_id,
                status="updated" if files else "up_to_date",
                files_downloaded=len(files),
                message=f"{len(files)} arquivo(s) baixado(s)",
            )
        except Exception as exc:
            self._tracker.mark_error(dataset_id, str(exc))
            return UpdateResult(
                dataset_id=dataset_id,
                status="error",
                files_downloaded=0,
                message=str(exc),
            )

    def update_stale(
        self,
        datasets: list[str] | None = None,
        dry_run: bool = False,
    ) -> UpdateReport:
        """Atualiza todos os datasets marcados como desatualizados.

        Executa ``check()`` primeiro e baixa apenas os que precisam de update.

        Parameters
        ----------
        datasets:
            Subconjunto de datasets. Default: todos os 42.
        dry_run:
            Se True, apenas reporta o que seria atualizado sem baixar nada.

        Returns
        -------
        UpdateReport
        """
        check_results = self.check(datasets=datasets)
        stale = [r["dataset_id"] for r in check_results if r.get("stale")]

        results = []
        for ds_id in stale:
            if dry_run:
                results.append(UpdateResult(
                    dataset_id=ds_id,
                    status="skipped",
                    files_downloaded=0,
                    message="[dry-run] marcado para atualização",
                ))
            else:
                results.append(self.update(ds_id))

        for r in check_results:
            if not r.get("stale"):
                results.append(UpdateResult(
                    dataset_id=r["dataset_id"],
                    status="up_to_date",
                    files_downloaded=0,
                    message=r.get("message", ""),
                ))

        return UpdateReport(
            checked_at=datetime.now(timezone.utc).isoformat(),
            results=results,
        )

    def update_all(
        self,
        datasets: list[str] | None = None,
        skip_existing: bool = True,
    ) -> UpdateReport:
        """Baixa (ou atualiza) todos os datasets, independente de estarem stale.

        Parameters
        ----------
        datasets:
            Subconjunto de datasets. Default: todos os 42.
        skip_existing:
            Se True, pula arquivos já presentes.
        """
        targets = datasets or ALL_DATASET_IDS
        results = [self.update(ds_id, skip_existing=skip_existing) for ds_id in targets]
        return UpdateReport(
            checked_at=datetime.now(timezone.utc).isoformat(),
            results=results,
        )

    def status_report(self, verbose: bool = False) -> str:
        """Retorna uma string com o status atual de todos os datasets.

        Parameters
        ----------
        verbose:
            Se True, inclui detalhes de arquivos e datas por dataset.
        """
        lines = ["╔══ Data Lake ANP — Status ══╗", ""]
        summary = self._tracker.summary()
        total = sum(summary.values())
        tracked = total

        lines.append(f"Datasets rastreados : {tracked}")
        lines.append(f"Total catalogados   : {len(ALL_DATASET_IDS)}")
        lines.append("")
        lines.append("Por status:")
        for status, count in sorted(summary.items()):
            icon = {"up_to_date": "✓", "stale": "!", "error": "✗", "unknown": "?"}.get(status, " ")
            lines.append(f"  [{icon}] {status:<15} {count}")

        if verbose:
            lines.append("\nDetalhes por dataset:")
            for ds_id, entry in self._tracker.all_datasets().items():
                schedule = SCHEDULES.get(ds_id)
                freq = schedule.freq if schedule else "?"
                n_files = len(entry.get("resources", {}))
                last = entry.get("last_downloaded") or "nunca"
                status = entry.get("status", "unknown")
                icon = {"up_to_date": "✓", "stale": "!", "error": "✗"}.get(status, "?")
                lines.append(
                    f"  [{icon}] {ds_id[:55]:<55} "
                    f"freq={freq:<12} arquivos={n_files:<4} último={last[:10]}"
                )

        return "\n".join(lines)

    def next_update_schedule(self) -> list[dict]:
        """Retorna quando cada dataset deve ser verificado próxima vez.

        Returns
        -------
        list[dict]
            Ordenado por próxima verificação (mais urgente primeiro).
            Campos: dataset_id, freq, last_checked, next_check, overdue
        """
        from datetime import timedelta

        result = []
        now = datetime.now(timezone.utc)

        for ds_id, schedule in SCHEDULES.items():
            entry = self._tracker.get_dataset(ds_id)
            last_checked = entry.get("last_checked")

            if last_checked:
                last_dt = datetime.fromisoformat(last_checked)
                next_dt = last_dt + timedelta(days=schedule.check_every_days)
                overdue = next_dt < now
                next_str = next_dt.strftime("%Y-%m-%d")
            else:
                next_str = "imediato"
                overdue = True

            result.append({
                "dataset_id": ds_id,
                "freq": schedule.freq,
                "lag_days": schedule.lag_days,
                "check_every_days": schedule.check_every_days,
                "last_checked": last_checked,
                "next_check": next_str,
                "overdue": overdue,
                "groups": schedule.groups,
            })

        result.sort(key=lambda x: (not x["overdue"], x["next_check"]))
        return result

    def export_state(self, path: Path | None = None) -> str:
        """Exporta o estado completo como JSON."""
        state_path = path or self._data_dir / ".anp_state.json"
        return state_path.read_text(encoding="utf-8") if state_path.exists() else "{}"

    # ── Internos ───────────────────────────────────────────────────────────

    def _fetch_remote_metadata(self, dataset_id: str) -> list[dict]:
        url = f"{_CKAN_API}/package_show?id={dataset_id}"
        req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read())
        return data.get("result", {}).get("resources", [])

    @staticmethod
    def _needs_update(remote: list[dict], local: dict) -> bool:
        """Compara recursos remotos com estado local para detectar novidades."""
        if not local:
            return bool(remote)

        for res in remote:
            name = res.get("name") or Path(res.get("url", "")).name
            if not name:
                continue

            if name not in local:
                return True  # arquivo novo remotamente

            remote_modified = res.get("last_modified") or res.get("created")
            local_mtime = local.get(name, {}).get("mtime")

            if remote_modified and local_mtime:
                try:
                    r_dt = datetime.fromisoformat(remote_modified.replace("Z", "+00:00"))
                    l_dt = datetime.fromisoformat(local_mtime)
                    if r_dt > l_dt:
                        return True  # arquivo remoto mais recente
                except ValueError:
                    pass

        return False
