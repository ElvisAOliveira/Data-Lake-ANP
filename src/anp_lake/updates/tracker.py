"""Rastreamento de estado local do data lake.

Mantém um arquivo JSON em ``data/.anp_state.json`` com o histórico
de downloads, datas de verificação e status de atualização de cada dataset.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


_STATE_FILE = ".anp_state.json"
_VERSION = "0.1.0"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class UpdateTracker:
    """Persiste e consulta o estado de atualização do data lake.

    O arquivo de estado é um JSON salvo em ``data_dir/.anp_state.json``.
    É seguro ler/escrever simultaneamente por múltiplos processos desde que
    a granularidade de escrita seja por dataset (operações atômicas).

    Parameters
    ----------
    data_dir:
        Diretório raiz do data lake (onde o arquivo de estado é salvo).
    """

    def __init__(self, data_dir: Path) -> None:
        self._data_dir = Path(data_dir)
        self._state_path = self._data_dir / _STATE_FILE
        self._state: dict[str, Any] = self._load()

    # ── Leitura ────────────────────────────────────────────────────────────

    def get_dataset(self, dataset_id: str) -> dict[str, Any]:
        """Retorna o estado atual de um dataset. Cria entrada vazia se inexistente."""
        return self._state["datasets"].setdefault(dataset_id, {
            "last_checked": None,
            "last_downloaded": None,
            "status": "unknown",
            "resources": {},
            "error": None,
        })

    def is_stale(self, dataset_id: str, check_every_days: int) -> bool:
        """True se o dataset não foi verificado dentro do intervalo esperado."""
        entry = self.get_dataset(dataset_id)
        last_checked = entry.get("last_checked")
        if not last_checked:
            return True
        dt = datetime.fromisoformat(last_checked)
        age_days = (datetime.now(timezone.utc) - dt).days
        return age_days >= check_every_days

    def get_local_files(self, dataset_id: str) -> dict[str, dict]:
        """Retorna mapa filename → {size, mtime} dos recursos baixados."""
        return self.get_dataset(dataset_id).get("resources", {})

    def all_datasets(self) -> dict[str, dict]:
        return self._state.get("datasets", {})

    def summary(self) -> dict[str, int]:
        """Contagem de datasets por status."""
        counts: dict[str, int] = {}
        for entry in self._state.get("datasets", {}).values():
            s = entry.get("status", "unknown")
            counts[s] = counts.get(s, 0) + 1
        return counts

    # ── Escrita ────────────────────────────────────────────────────────────

    def mark_checked(self, dataset_id: str, status: str = "up_to_date") -> None:
        entry = self.get_dataset(dataset_id)
        entry["last_checked"] = _now_iso()
        entry["status"] = status
        entry["error"] = None
        self._save()

    def mark_downloaded(
        self,
        dataset_id: str,
        files: list[Path],
    ) -> None:
        entry = self.get_dataset(dataset_id)
        entry["last_downloaded"] = _now_iso()
        entry["last_checked"] = _now_iso()
        entry["status"] = "up_to_date"
        entry["error"] = None
        for path in files:
            if path.exists():
                stat = path.stat()
                entry["resources"][path.name] = {
                    "local_path": str(path),
                    "size_bytes": stat.st_size,
                    "mtime": datetime.fromtimestamp(
                        stat.st_mtime, tz=timezone.utc
                    ).isoformat(),
                }
        self._save()

    def mark_error(self, dataset_id: str, error: str) -> None:
        entry = self.get_dataset(dataset_id)
        entry["last_checked"] = _now_iso()
        entry["status"] = "error"
        entry["error"] = error
        self._save()

    def mark_stale(self, dataset_id: str) -> None:
        entry = self.get_dataset(dataset_id)
        entry["status"] = "stale"
        self._save()

    def set_remote_metadata(
        self,
        dataset_id: str,
        resources: list[dict],
    ) -> None:
        """Registra metadados remotos dos recursos (vindos da API CKAN)."""
        entry = self.get_dataset(dataset_id)
        remote = {}
        for r in resources:
            name = r.get("name") or Path(r.get("url", "")).name
            remote[name] = {
                "url": r.get("url"),
                "format": r.get("format"),
                "remote_modified": r.get("last_modified") or r.get("created"),
                "size_bytes": r.get("size"),
            }
        entry["remote_resources"] = remote
        self._save()

    # ── Persistência ───────────────────────────────────────────────────────

    def _load(self) -> dict[str, Any]:
        if self._state_path.exists():
            try:
                return json.loads(self._state_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                pass
        return {"version": _VERSION, "datasets": {}}

    def _save(self) -> None:
        self._data_dir.mkdir(parents=True, exist_ok=True)
        self._state["version"] = _VERSION
        tmp = self._state_path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(self._state, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        tmp.replace(self._state_path)  # escrita atômica
