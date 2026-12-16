import logging
from sentence_transformers import SentenceTransformer
from askcodebase.store.vector_store import VectorStore

logger = logging.getLogger(__name__)

MODEL_NAME = "all-MiniLM-L6-v2"


class SemanticRetriever:

    def __init__(self, store: VectorStore, repo_key: str):
        self.collection = store._get_collection(repo_key)
        self.model = SentenceTransformer(MODEL_NAME)
        logger.info(f"SemanticRetriever ready for '{repo_key}'")

    def search(self, query: str, top_k: int = 20) -> list:
        query_vector = self.model.encode(query).tolist()

        result = self.collection.query(
            query_embeddings=[query_vector],
            n_results=top_k,
        )

        documents = result["documents"][0]
        metadatas = result["metadatas"][0]
        ids = result["ids"][0]
        distances = result["distances"][0]

        results = []
        for i in range(len(documents)):
            results.append({
                "id": ids[i],
                "text": documents[i],
                "metadata": metadatas[i],
                "score": float(1 - distances[i]),
            })

        return results
