"""Repository contract for long-term memory summaries."""

from abc import ABC, abstractmethod
from typing import Dict, List


class LongTermMemoryRepository(ABC):
    """Defines persistence operations for long-term summaries."""

    @abstractmethod
    def save_summary(self, record: Dict) -> str:  # pragma: no cover
        ...

    @abstractmethod
    def list_user_summaries(self, user_id: str) -> List[Dict]:  # pragma: no cover
        ...

    @abstractmethod
    def read_user_summaries_text(self, user_id: str) -> str:  # pragma: no cover
        ...
