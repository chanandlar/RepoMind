import re
import logging
from rank_bm25 import BM25Okapi
from askcodebase.store.vector_store import VectorStore

logger = logging.getLogger(__name__)


class BM25Retriever:

    def __init__(self, store: VectorStore, repo_key: str):
        collection = store._get_collection(repo_key)
        result = collection.get()

        self.documents = result["documents"]
        self.metadatas = result["metadatas"]
        self.ids = result["ids"]

        tokenized = []
        for doc in self.documents:
            tokenized.append(self._tokenize(doc))

        self.index = BM25Okapi(tokenized)
        logger.info(f"Built BM25 index for '{repo_key}' with {len(self.documents)} chunks")

    def _tokenize(self, text: str) -> list:
        return re.findall(r'\w+', text.lower())

    def search(self, query: str, top_k: int = 20) -> list:
        scores = self.index.get_scores(self._tokenize(query))

        results = []
        for i, score in enumerate(scores):
            results.append({
                "id": self.ids[i],
                "text": self.documents[i],
                "metadata": self.metadatas[i],
                "score": float(score),
            })

        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:top_k]
