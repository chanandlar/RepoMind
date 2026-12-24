import os
from openai import OpenAI
from askcodebase.config import SYSTEM_PROMPT, OPENROUTER_MODEL
from askcodebase.retrieval.bm25_retriever import BM25Retriever
from askcodebase.retrieval.semantic_retriever import SemanticRetriever
from askcodebase.retrieval.retriever import HybridRetriever

INITIAL_EXCHANGES = 2
RECENT_EXCHANGES = 3


class ChatSession:

    def __init__(self, ctx, repo_key: str):
        self.ctx = ctx
        self.repo_key = repo_key
        self.initial_history = []
        self.recent_history = []
        self.total_exchanges = 0
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=os.getenv("OPENROUTER_API_KEY"),
        )

    def ask(self, question: str) -> str:
        chunks = self._retrieve_chunks(question)
        context = self._build_context(chunks)
        user_message = f"Context:\n{context}\n\nQuestion: {question}"
        messages = self._build_messages()
        messages.append({"role": "user", "content": user_message})
        response = self.client.chat.completions.create(
            model=OPENROUTER_MODEL,
            messages=messages,
            temperature=0,
        )
        answer = response.choices[0].message.content.strip()
        self._update_history(question, answer)
        return answer

    def _retrieve_chunks(self, question: str) -> list:
        bm25 = BM25Retriever(store=self.ctx.vector_store, repo_key=self.repo_key)
        semantic = SemanticRetriever(store=self.ctx.vector_store, repo_key=self.repo_key)
        retriever = HybridRetriever(bm25=bm25, semantic=semantic)
        return retriever.search(question)

    def _build_context(self, chunks: list) -> str:
        parts = []
        for chunk in chunks:
            source = chunk["metadata"]["source_path"]
            text = chunk["text"]
            parts.append(f"[{source}]\n{text}")
        return "\n\n---\n\n".join(parts)

    def _build_messages(self) -> list:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.extend(self.initial_history)
        messages.extend(self.recent_history)
        return messages

    def _update_history(self, question: str, answer: str):
        self.total_exchanges += 1
        if self.total_exchanges <= INITIAL_EXCHANGES:
            self.initial_history.append({"role": "user", "content": question})
            self.initial_history.append({"role": "assistant", "content": answer})
        else:
            self.recent_history.append({"role": "user", "content": question})
            self.recent_history.append({"role": "assistant", "content": answer})
            if len(self.recent_history) > RECENT_EXCHANGES * 2:
                self.recent_history = self.recent_history[2:]
