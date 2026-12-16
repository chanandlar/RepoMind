import logging
from askcodebase.retrieval.bm25_retriever import BM25Retriever
from askcodebase.retrieval.semantic_retriever import SemanticRetriever

logger = logging.getLogger(__name__)

RRF_K = 60


class HybridRetriever:

    def __init__(self, bm25: BM25Retriever, semantic: SemanticRetriever):
        self.bm25 = bm25
        self.semantic = semantic

    def search(self, query: str, top_k: int = 10) -> list:
        bm25_results = self.bm25.search(query, top_k=20)
        semantic_results = self.semantic.search(query, top_k=20)

        rrf_scores = {}
        chunk_lookup = {}

        for rank, result in enumerate(bm25_results):
            chunk_id = result["id"]
            if chunk_id not in rrf_scores:
                rrf_scores[chunk_id] = 0.0
                chunk_lookup[chunk_id] = result
            rrf_scores[chunk_id] = rrf_scores[chunk_id] + 1 / (RRF_K + rank)

        for rank, result in enumerate(semantic_results):
            chunk_id = result["id"]
            if chunk_id not in rrf_scores:
                rrf_scores[chunk_id] = 0.0
                chunk_lookup[chunk_id] = result
            rrf_scores[chunk_id] = rrf_scores[chunk_id] + 1 / (RRF_K + rank)

        sorted_ids = sorted(rrf_scores, key=lambda x: rrf_scores[x], reverse=True)

        results = []
        for chunk_id in sorted_ids[:top_k]:
            result = chunk_lookup[chunk_id]
            result["score"] = rrf_scores[chunk_id]
            results.append(result)

        return results
