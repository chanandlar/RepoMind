import threading
import typer
from askcodebase.config import ensure_keys
from askcodebase.main import setup
from askcodebase.ingestion.fetcher import parse_repo_url
from askcodebase.store.status import get_state
from askcodebase.retrieval.bm25_retriever import BM25Retriever
from askcodebase.retrieval.semantic_retriever import SemanticRetriever
from askcodebase.retrieval.retriever import HybridRetriever

app = typer.Typer()


@app.command()
def ingest(repo_url: str, branch: str = None):
    ensure_keys()
    ctx = setup()
    typer.echo(f"Ingesting {repo_url} ...")

    ctx.pipeline.ingest_phase1(repo_url, branch=branch)

    owner, repo = parse_repo_url(repo_url)
    repo_key = owner + "__" + repo
    state = get_state(repo_key)

    thread = threading.Thread(target=ctx.pipeline.ingest_phase2, args=(repo_key, owner, repo, state.branch))
    thread.daemon = True
    thread.start()

    typer.echo("Phase 1 complete. You can start chatting now.")
    typer.echo("Source files and issues are being indexed in the background.")


@app.command()
def chat(repo_url: str, question: str):
    ensure_keys()
    ctx = setup()
    owner, repo = parse_repo_url(repo_url)
    repo_key = owner + "__" + repo

    state = get_state(repo_key)
    if state is None:
        typer.echo(f"Repo '{repo_key}' has not been ingested yet. Run 'askcodebase ingest {repo_url}' first.")
        raise typer.Exit(code=1)

    bm25 = BM25Retriever(store=ctx.vector_store, repo_key=repo_key)
    semantic = SemanticRetriever(store=ctx.vector_store, repo_key=repo_key)
    retriever = HybridRetriever(bm25=bm25, semantic=semantic)

    chunks = retriever.search(question)
    answer = ctx.generator.generate(query=question, chunks=chunks, repo_key=repo_key)

    typer.echo(answer)
