import os
from dataclasses import dataclass
from askcodebase.ingestion.fetcher import GitHubFetcher
from askcodebase.ingestion.pipeline import IngestionPipeline
from askcodebase.store.vector_store import VectorStore


@dataclass
class AppContext:
    vector_store: VectorStore
    pipeline: IngestionPipeline


def setup():
    vector_store = VectorStore()
    fetcher = GitHubFetcher(token=os.getenv("GITHUB_TOKEN"))
    pipeline = IngestionPipeline(fetcher=fetcher, store=vector_store)
    return AppContext(vector_store=vector_store, pipeline=pipeline)