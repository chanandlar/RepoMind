from dataclasses import dataclass


@dataclass
class FetchedFile:
    path: str
    content: str
    type: str   # "doc", "source", "issue"


@dataclass
class Chunk:
    text: str
    source_path: str
    repo_key: str
    type: str   # "doc", "source", "issue"


@dataclass
class RepoMetadata:
    owner: str
    repo: str
    full_name: str
    description: str
    default_branch: str
    language: str
