import logging
from enum import Enum
from dataclasses import dataclass

logger = logging.getLogger(__name__)


class IngestionStatus(Enum):
    NOT_STARTED = "not_started"
    PARTIAL = "partial"
    COMPLETE = "complete"


@dataclass
class RepoState:
    status: IngestionStatus = IngestionStatus.NOT_STARTED
    branch: str = ""


_store: dict[str, RepoState] = {}


def get_state(repo_key: str) -> RepoState:
    return _store.get(repo_key)


def set_state(repo_key: str, state: RepoState):
    _store[repo_key] = state
