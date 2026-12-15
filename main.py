import os
from dotenv import load_dotenv

load_dotenv()

from ingestion.fetcher import GitHubFetcher
from ingestion.pipeline import IngestionPipeline
from store.vector_store import VectorStore
from generation.generator import Generator

vector_store = VectorStore()

fetcher = GitHubFetcher(token=os.getenv("GITHUB_TOKEN"))
pipeline = IngestionPipeline(fetcher=fetcher, store=vector_store)

generator = Generator()