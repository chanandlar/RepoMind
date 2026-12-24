import re
import logging
from askcodebase.store.models import FetchedFile, Chunk

logger = logging.getLogger(__name__)

CHUNK_SIZE = 1500       # max characters per chunk
CHUNK_OVERLAP = 200     # overlap between consecutive chunks to preserve context

DOC_SEPARATORS    = ["\n## ", "\n### ", "\n#### ", "\n\n", "\n", ". "]
SOURCE_SEPARATORS = ["\n\ndef ", "\n\nclass ", "\n\n", "\n", ". "]


def _recursive_split(text: str, separators: list[str]) -> list[str]:
    if len(text) <= CHUNK_SIZE:
        return [text]

    if len(separators) == 0:
        slices = []
        i = 0
        while i < len(text):
            slices.append(text[i:i + CHUNK_SIZE])
            i += CHUNK_SIZE
        return slices

    sep = separators[0]

    parts = text.split(sep)
    chunks = []
    current = ""

    for part in parts:
        if current == "":
            candidate = part
        else:
            candidate = current + sep + part

        if len(candidate) <= CHUNK_SIZE:
            current = candidate
        else:
            if current != "":
                chunks.append(current)
            if len(part) <= CHUNK_SIZE:
                current = part
            else:
                sub_chunks = _recursive_split(part, separators[1:])
                chunks.extend(sub_chunks)
                current = ""

    if current != "":
        chunks.append(current)

    return chunks


def _apply_overlap(chunks: list[str]) -> list[str]:
    if len(chunks) <= 1:
        return chunks

    overlapped = [chunks[0]]

    for i in range(1, len(chunks)):
        tail = chunks[i - 1][-CHUNK_OVERLAP:]
        overlapped.append(tail + chunks[i])

    return overlapped


def chunk_file(file, repo_key: str) -> list:
    if file.type == "doc":
        separators = DOC_SEPARATORS
    elif file.type == "source":
        separators = SOURCE_SEPARATORS
    else:
        separators = DOC_SEPARATORS

    raw_chunks = _recursive_split(file.content, separators)
    overlapped_chunks = _apply_overlap(raw_chunks)

    result = []
    for i, text in enumerate(overlapped_chunks):
        chunk = Chunk(text=text, source_path=file.path, 
                      repo_key=repo_key, type=file.type)
        result.append(chunk)

    logger.debug(f"chunk_file: {file.path} → {len(result)} chunks")
    return result
