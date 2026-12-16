import os
from dotenv import load_dotenv

load_dotenv()

from askcodebase.ingestion.fetcher import GitHubFetcher
from askcodebase.ingestion.pipeline import IngestionPipeline
from askcodebase.store.vector_store import VectorStore
from askcodebase.generation.generator import Generator

vector_store = VectorStore()

fetcher = GitHubFetcher(token=os.getenv("GITHUB_TOKEN"))
pipeline = IngestionPipeline(fetcher=fetcher, store=vector_store)

generator = Generator()