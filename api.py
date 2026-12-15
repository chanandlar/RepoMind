from fastapi import FastAPI, BackgroundTasks, HTTPException
from main import pipeline, vector_store, generator
from ingestion.fetcher import parse_repo_url
from store.status import get_state
from retrieval.bm25_retriever import BM25Retriever
from retrieval.semantic_retriever import SemanticRetriever
from retrieval.retriever import HybridRetriever

app = FastAPI()


@app.post("/ingest")
def ingest(repo_url: str, background_tasks: BackgroundTasks, branch: str = None):
    pipeline.ingest_phase1(repo_url, branch=branch)

    owner, repo = parse_repo_url(repo_url)
    repo_key = owner + "__" + repo
    state = get_state(repo_key)
    if state is None:
        raise HTTPException(status_code=500, detail="Phase 1 completed but state was not set. Something went wrong.")

    background_tasks.add_task(pipeline.ingest_phase2, repo_key, owner, repo, state.branch)

    return {"status": "partial", "repo_key": repo_key, "message": "Phase 1 complete. Indexing source files in background."}


@app.post("/chat")
def chat(repo_url: str, question: str):
    owner, repo = parse_repo_url(repo_url)
    repo_key = owner + "__" + repo

    state = get_state(repo_key)
    if state is None:
        raise HTTPException(status_code=400, detail=f"Repo '{repo_key}' has not been ingested yet. Call /ingest first.")

    bm25 = BM25Retriever(store=vector_store, repo_key=repo_key)
    semantic = SemanticRetriever(store=vector_store, repo_key=repo_key)
    retriever = HybridRetriever(bm25=bm25, semantic=semantic)

    chunks = retriever.search(question)
    answer = generator.generate(query=question, chunks=chunks, repo_key=repo_key)

    return {"answer": answer}
