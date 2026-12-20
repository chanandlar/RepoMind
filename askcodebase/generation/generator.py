import os
import logging
from openai import OpenAI
from askcodebase.store.status import get_state, IngestionStatus
from askcodebase.config import OPENROUTER_MODEL

logger = logging.getLogger(__name__)


class Generator:

    def __init__(self):
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=os.getenv("OPENROUTER_API_KEY"),
        )

    def _build_prompt(self, query: str, chunks: list) -> str:
        context_parts = []
        for chunk in chunks:
            source = chunk["metadata"]["source_path"]
            text = chunk["text"]
            context_parts.append(f"[{source}]\n{text}")

        context = "\n\n---\n\n".join(context_parts)

        return f"""You are an expert assistant helping developers understand a GitHub codebase.
Answer the question using ONLY the context below.
If the context does not contain the answer, say "I don't have enough information."
Always mention which file your answer comes from.

Context:
{context}

Question: {query}

Answer:"""

    def generate(self, query: str, chunks: list, repo_key: str) -> str:
        prompt = self._build_prompt(query, chunks)

        response = self.client.chat.completions.create(
            model=OPENROUTER_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
        )

        answer = response.choices[0].message.content.strip()

        state = get_state(repo_key)
        if state is not None and state.status == IngestionStatus.PARTIAL:
            answer = answer + "\n\n⚠️ Note: this repo is still being indexed. Answers may be incomplete."

        return answer