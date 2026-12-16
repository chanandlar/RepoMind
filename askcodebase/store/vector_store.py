import os
import logging
import chromadb
from askcodebase.store.models import Chunk

logger = logging.getLogger(__name__)

CHROMA_STORE_PATH = os.getenv("CHROMA_STORE_PATH", "./chroma_store")


class VectorStore:

    def __init__(self):
        self.client = chromadb.PersistentClient(path=CHROMA_STORE_PATH)

    def _get_collection(self, repo_key: str):
        return self.client.get_or_create_collection(name=repo_key)

    def upsert_chunks(self, chunks: list[Chunk]):
        if len(chunks) == 0:
            return

        repo_key = chunks[0].repo_key
        collection = self._get_collection(repo_key)

        documents = []
        metadatas = []
        ids = []

        for i, chunk in enumerate(chunks):
            documents.append(chunk.text)
            metadatas.append({
                "source_path": chunk.source_path,
                "type": chunk.type,
                "repo_key": chunk.repo_key,
            })
            ids.append(f"{repo_key}_{chunk.source_path}_{i}")

        collection.upsert(documents=documents, metadatas=metadatas, ids=ids)
        logger.info(f"Upserted {len(chunks)} chunks into collection '{repo_key}'")