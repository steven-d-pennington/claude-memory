"""Gemini embedding generation service."""

import os
from pathlib import Path
from typing import Optional

import google.generativeai as genai
import yaml


class GeminiEmbeddings:
    """Generate embeddings using Gemini text-embedding-004."""

    EMBEDDING_DIMENSION = 768

    def __init__(self, config_path: Optional[Path] = None):
        """Initialize with config from yaml or environment."""
        self.config = self._load_config(config_path)
        self._configure_client()

    def _load_config(self, config_path: Optional[Path] = None) -> dict:
        """Load embeddings config from yaml file."""
        if config_path is None:
            config_path = Path("config.yaml")

        with open(config_path) as f:
            config = yaml.safe_load(f)

        embed_config = config["embeddings"]

        # Replace env var placeholders
        for key, value in embed_config.items():
            if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
                env_var = value[2:-1]
                embed_config[key] = os.environ.get(env_var, "")

        return embed_config

    def _configure_client(self):
        """Configure the Gemini client with API key."""
        api_key = self.config.get("api_key", "")
        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY not set. Please set it in .env or environment."
            )
        genai.configure(api_key=api_key)
        self.model_name = self.config.get("model", "text-embedding-004")

    def embed(self, text: str) -> list[float]:
        """Generate embedding for a single text.

        Args:
            text: The text to embed.

        Returns:
            768-dimensional embedding vector as list of floats.
        """
        result = genai.embed_content(
            model=f"models/{self.model_name}",
            content=text,
            task_type="retrieval_document",
        )
        embedding = result["embedding"]

        # Verify dimension
        if len(embedding) != self.EMBEDDING_DIMENSION:
            raise ValueError(
                f"Expected {self.EMBEDDING_DIMENSION} dimensions, "
                f"got {len(embedding)}"
            )

        return embedding

    def embed_query(self, query: str) -> list[float]:
        """Generate embedding for a search query.

        Uses retrieval_query task type for better search results.

        Args:
            query: The search query to embed.

        Returns:
            768-dimensional embedding vector as list of floats.
        """
        result = genai.embed_content(
            model=f"models/{self.model_name}",
            content=query,
            task_type="retrieval_query",
        )
        return result["embedding"]

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts.

        Args:
            texts: List of texts to embed.

        Returns:
            List of 768-dimensional embedding vectors.
        """
        # Gemini supports batch embedding
        result = genai.embed_content(
            model=f"models/{self.model_name}",
            content=texts,
            task_type="retrieval_document",
        )
        return result["embedding"]
