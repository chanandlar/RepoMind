import time
import logging
from enum import Enum
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


class IngestionStatus(Enum):
    NOT_STARTED = "not_started"
    PARTIAL = "partial"
    COMPLETE = "complete"


@dataclass
class RepoState:
    status: IngestionStatus = IngestionStatus.NOT_STARTED
    commit_sha: str = ""
    last_sha_check: float = 0.0
    last_queried_at: float = field(default_factory=time.time)
    ingested_at: float = field(default_factory=time.time)
    stale: bool = False


_store: dict[str, RepoState] = {}


def get_state(repo_key: str) -> RepoState:
    return _store.get(repo_key)


def set_state(repo_key: str, state: RepoState):
    _store[repo_key] = state
