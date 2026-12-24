import threading
import typer
from askcodebase.config import ensure_keys
from askcodebase.main import setup
from askcodebase.ingestion.fetcher import parse_repo_url
from askcodebase.store.status import get_state, IngestionStatus
from askcodebase.chat.chat_session import ChatSession

app = typer.Typer()


@app.command()
def ingest(repo_url: str, branch: str = None):
    try:
        parse_repo_url(repo_url)
    except ValueError:
        typer.echo(f"Error: '{repo_url}' is not a valid GitHub URL. Expected format: https://github.com/owner/repo")
        raise typer.Exit(code=1)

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
    typer.echo("Type 'exit' to quit.\n")

    session = ChatSession(ctx=ctx, repo_key=repo_key)

    while True:
        question = input("You: ").strip()
        if question == "":
            continue
        if question.lower() in ("exit", "quit"):
            break
        answer = session.ask(question)
        state = get_state(repo_key)
        if state is not None and state.status == IngestionStatus.PARTIAL:
            answer = answer + "\n\n⚠️ Note: this repo is still being indexed. Answers may be incomplete."
        typer.echo(f"\nAssistant: {answer}\n")


@app.command()
def chat(repo_url: str, question: str):
    try:
        owner, repo = parse_repo_url(repo_url)
    except ValueError:
        typer.echo(f"Error: '{repo_url}' is not a valid GitHub URL. Expected format: https://github.com/owner/repo")
        raise typer.Exit(code=1)

    ensure_keys()
    ctx = setup()
    repo_key = owner + "__" + repo

    state = get_state(repo_key)
    if state is None:
        typer.echo(f"Repo '{repo_key}' has not been ingested yet. Run 'askcodebase ingest {repo_url}' first.")
        raise typer.Exit(code=1)

    session = ChatSession(ctx=ctx, repo_key=repo_key)
    answer = session.ask(question)
    typer.echo(answer)
