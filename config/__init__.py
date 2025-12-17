"""Configuration management.

This repo intentionally keeps AI dependencies optional. Some optional modules (like
`src/new_LLM_Server/createVector.py`) expect a `Modal_Config` object that provides
 embeddings configuration. We provide a lightweight implementation here that is only
 used if vector-store creation is enabled.
"""

from __future__ import annotations

import os


class Modal_Config:
    """Minimal config wrapper expected by `createVector.py`."""

    @property
    def ollama_embeddings(self):
        """
        Lazily create Ollama embeddings. Requires optional dependencies:
        - langchain-community
        """
        try:
            from langchain_community.embeddings import OllamaEmbeddings
        except Exception as e:  # pragma: no cover
            raise RuntimeError(
                "Vector store creation requires optional dependencies. "
                "Install langchain-community (and related vector-store deps) to enable."
            ) from e

        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        model = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
        return OllamaEmbeddings(base_url=base_url, model=model)

