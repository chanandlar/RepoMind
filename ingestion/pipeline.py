import logging
from ingestion.fetcher import GitHubFetcher, parse_repo_url
from ingestion.chunker import chunk_file
from store.vector_store import VectorStore
from store.status import get_state, set_state, RepoState, IngestionStatus

logger = logging.getLogger(__name__)


class IngestionPipeline:

    def __init__(self, fetcher: GitHubFetcher, store: VectorStore):
        self.fetcher = fetcher
        self.store = store

    def ingest_phase1(self, repo_url: str):
        owner, repo = parse_repo_url(repo_url)
        repo_key = owner + "__" + repo
        logger.info(f"Starting phase 1 ingestion for {repo_key}")
