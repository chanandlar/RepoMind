import os
from dataclasses import dataclass
from askcodebase.ingestion.fetcher import GitHubFetcher
from askcodebase.ingestion.pipeline import IngestionPipeline
from askcodebase.store.vector_store import VectorStore
from askcodebase.generation.generator import Generator


@dataclass
class AppContext:
    vector_store: VectorStore
    pipeline: IngestionPipeline
    generator: Generator


def setup():
    vector_store = VectorStore()
    fetcher = GitHubFetcher(token=os.getenv("GITHUB_TOKEN"))
    pipeline = IngestionPipeline(fetcher=fetcher, store=vector_store)
    generator = Generator()
    return AppContext(vector_store=vector_store, pipeline=pipeline, generator=generator)