"""Shared test setup: dummy env vars + src import path.

Settings reads os.getenv at class-definition time, so env must exist
before any src module is imported. Values are placeholders — the unit
tests never touch the network.
"""

import os
import sys
from pathlib import Path

for key, value in {
    "OPENAI_API_KEY": "test-key",
    "OLLAMA_BASE_URL": "http://localhost:11434",
    "EMBEDDINGS_MODEL": "bge-m3",
    "LLM_MODEL": "test-model",
    "MEDIUM_LLM_MODEL": "test-model",
    "CHUNK_SIZE": "512",
    "CHUNK_OVERLAP": "20",
    "TEMPERATURE": "0.2",
    "REDIS_URL": "redis://localhost:6379/0",
    "RECEPTIONIST_TOKEN": "test-token",
    "COHERE_API_KEY": "test-key",
    "CHROMA_PERSIST_DIR": "chroma_db",
}.items():
    os.environ.setdefault(key, value)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
