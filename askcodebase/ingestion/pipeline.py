import logging
import threading
from askcodebase.ingestion.fetcher import GitHubFetcher, parse_repo_url
from askcodebase.ingestion.chunker import chunk_file
from askcodebase.store.vector_store import VectorStore
from askcodebase.store.status import get_state, set_state, RepoState, IngestionStatus

logger = logging.getLogger(__name__)


class IngestionPipeline:

    def __init__(self, fetcher: GitHubFetcher, store: VectorStore):
        self.fetcher = fetcher
        self.store = store

    def _process_file(self, file, repo_key: str):
        chunks = chunk_file(file, repo_key)
        self.store.upsert_chunks(chunks)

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

        def run_secondary():
            for file in self.fetcher.fetch_secondary_files(owner, repo, branch):
                self._process_file(file, repo_key)

        def run_source():
            for file in self.fetcher.fetch_source_files(owner, repo, branch):
                self._process_file(file, repo_key)

        def run_issues():
            for file in self.fetcher.fetch_issues(owner, repo):
                self._process_file(file, repo_key)

        threads = [
            threading.Thread(target=run_secondary),
            threading.Thread(target=run_source),
            threading.Thread(target=run_issues),
        ]

        for t in threads:
            t.start()
        for t in threads:
            t.join()

        set_state(repo_key, RepoState(status=IngestionStatus.COMPLETE))
        logger.info(f"Phase 2 complete for {repo_key}")
