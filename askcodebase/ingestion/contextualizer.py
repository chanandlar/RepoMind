import os
import logging
from openai import OpenAI
from askcodebase.store.models import Chunk

logger = logging.getLogger(__name__)

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
MODEL = "meta-llama/llama-3.1-8b-instruct:free"

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENROUTER_API_KEY,
)


def contextualize_chunk(chunk: Chunk, file_content: str) -> Chunk:
    prompt = f"""Here is a file from a GitHub repository:
<file>
{file_content}
</file>

Here is a chunk from that file:
<chunk>
{chunk.text}
</chunk>

Write 2-3 sentences situating this chunk within the file.
Include: what file it comes from, what topic or section it covers, and any key names or concepts.
This context will be prepended to the chunk for search purposes.
Reply with the context only, no extra commentary."""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=150,
        temperature=0,
    )

    context = response.choices[0].message.content.strip()
    contextualized_text = context + "\n\n" + chunk.text

    return Chunk(
        text=contextualized_text,
        source_path=chunk.source_path,
        repo_key=chunk.repo_key,
        type=chunk.type,
    )
