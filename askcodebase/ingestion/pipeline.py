import logging
from askcodebase.ingestion.fetcher import GitHubFetcher, parse_repo_url
from askcodebase.ingestion.chunker import chunk_file
from askcodebase.ingestion.contextualizer import contextualize_chunk
from askcodebase.store.vector_store import VectorStore
from askcodebase.store.status import get_state, set_state, RepoState, IngestionStatus

logger = logging.getLogger(__name__)


class IngestionPipeline:

    def __init__(self, fetcher: GitHubFetcher, store: VectorStore):
        self.fetcher = fetcher
        self.store = store

    def _process_file(self, file, repo_key: str):
        chunks = chunk_file(file, repo_key)
        contextualized = []
        for chunk in chunks:
            contextualized.append(contextualize_chunk(chunk, file.content))
        self.store.upsert_chunks(contextualized)

    def ingest_phase1(self, repo_url: str, branch: str = None):
        owner, repo = parse_repo_url(repo_url)
        repo_key = owner + "__" + repo
        logger.info(f"Starting phase 1 ingestion for {repo_key}")
        metadata = self.fetcher.get_repo_metadata(owner, repo)
        if branch is None:
            branch = metadata.default_branch

        set_state(repo_key, RepoState(status=IngestionStatus.PARTIAL, branch=branch))

        for file in self.fetcher.fetch_priority_files(owner, repo, branch):
            self._process_file(file, repo_key)

        logger.info(f"Phase 1 complete for {repo_key}")

    def ingest_phase2(self, repo_key: str, owner: str, repo: str, branch: str):
        logger.info(f"Starting phase 2 ingestion for {repo_key}")

        for file in self.fetcher.fetch_source_files(owner, repo, branch):
            self._process_file(file, repo_key)

        for file in self.fetcher.fetch_issues(owner, repo):
            self._process_file(file, repo_key)

        set_state(repo_key, RepoState(status=IngestionStatus.COMPLETE))
        logger.info(f"Phase 2 complete for {repo_key}")
