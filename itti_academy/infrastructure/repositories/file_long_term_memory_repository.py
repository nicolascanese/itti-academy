"""File-based repository for long-term conversation summaries."""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from itti_academy.domain.repositories.long_term_memory_repository import (
    LongTermMemoryRepository,
)
from itti_academy.infrastructure.config.settings import MEMORY_PATH


class FileLongTermMemoryRepository(LongTermMemoryRepository):
    """Stores long-term summaries as JSON files."""

    def __init__(self, base_dir: Path | None = None) -> None:
        base_path = Path(MEMORY_PATH).resolve()
        self.base_dir = base_dir.resolve() if base_dir else base_path
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _user_files(self, user_id: str) -> List[Path]:
        pattern = f"{user_id}_*.json"
        return sorted(self.base_dir.glob(pattern))

    def save_summary(self, record: Dict) -> str:
        user_id = str(record.get("id_user", "unknown"))
        session_id = str(record.get("id_conversacion", ""))
        fecha_inicio = str(record.get("fecha_inicio", ""))
        timestamp = datetime.now().strftime("%Y%m%d")
        filename = f"{user_id}_{timestamp}{session_id}.json"
        path = self.base_dir / filename
        with path.open("w", encoding="utf-8-sig") as handle:
            json.dump(record, handle, ensure_ascii=False, indent=2)
        return str(path)

    def list_user_summaries(self, user_id: str) -> List[Dict]:
        result: List[Dict] = []
        for file_path in self._user_files(user_id):
            try:
                with file_path.open("r", encoding="utf-8-sig") as handle:
                    result.append(json.load(handle))
            except Exception:
                continue
        return result

    def read_user_summaries_text(self, user_id: str) -> str:
        blocks: List[str] = []
        for record in self.list_user_summaries(user_id):
            resumen = record.get("resumen") or record.get("summary") or ""
            if resumen:
                blocks.append(resumen)
        return "\n\n---\n\n".join(blocks)
