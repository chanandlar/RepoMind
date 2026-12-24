import os
import logging
import configparser
from pathlib import Path

logging.getLogger("chromadb.telemetry").setLevel(logging.CRITICAL)

CONFIG_DIR = Path.home() / ".askcodebase"
CONFIG_FILE = CONFIG_DIR / "config"

OPENROUTER_MODEL = "meta-llama/llama-3.1-8b-instruct"

SYSTEM_PROMPT = """You are an expert assistant helping developers understand a GitHub codebase.
Use the provided context as your primary source to answer the question.
If the context partially answers the question, answer what you can and mention what's missing.
When referencing information, mention which file it came from.
Only say you don't have information if the question is completely unrelated to the codebase."""

KEYS = {
    "GITHUB_TOKEN": "GitHub personal access token (needs repo read scope)",
    "OPENROUTER_API_KEY": "OpenRouter API key",
}


def ensure_keys():
    config = configparser.ConfigParser()
    if CONFIG_FILE.exists():
        config.read(CONFIG_FILE)

    stored = {}
    if config.has_section("keys"):
        stored = dict(config["keys"])

    updated = False

    for key, description in KEYS.items():
        if os.environ.get(key):
            continue

        if stored.get(key.lower()):
            os.environ[key] = stored[key.lower()]
            continue

        value = input(f"{description}\nEnter {key}: ").strip()
        if not value:
            raise SystemExit(f"Error: {key} is required.")
        stored[key.lower()] = value
        os.environ[key] = value
        updated = True

    if updated:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        config["keys"] = stored
        with open(CONFIG_FILE, "w") as f:
            config.write(f)
        print(f"Keys saved to {CONFIG_FILE}\n")
