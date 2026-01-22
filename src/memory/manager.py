"""Core memory operations."""

from pathlib import Path
from typing import Optional
from uuid import UUID

from src.embeddings.gemini import GeminiEmbeddings
from src.storage.models import (
    Memory,
    MemoryCreate,
    MemoryUpdate,
    Project,
    Session,
    ContentType,
    MemoryTier,
)
from src.storage.postgres import PostgresClient


class MemoryManager:
    """Manages memory operations with storage and embeddings."""

    def __init__(
        self,
        config_path: Optional[Path] = None,
        db_client: Optional[PostgresClient] = None,
        embeddings: Optional[GeminiEmbeddings] = None,
    ):
        """Initialize memory manager.

        Args:
            config_path: Path to config.yaml. Defaults to project root.
            db_client: Optional pre-configured database client.
            embeddings: Optional pre-configured embedding service.
        """
        self.config_path = config_path
        self._db = db_client
        self._embeddings = embeddings
        self._connected = False

    @property
    def db(self) -> PostgresClient:
        """Get database client, initializing if needed."""
        if self._db is None:
            self._db = PostgresClient(self.config_path)
        return self._db

    @property
    def embeddings(self) -> GeminiEmbeddings:
        """Get embeddings service, initializing if needed."""
        if self._embeddings is None:
            self._embeddings = GeminiEmbeddings(self.config_path)
        return self._embeddings

    async def connect(self):
        """Connect to database."""
        if not self._connected:
            await self.db.connect()
            self._connected = True

    async def close(self):
        """Close database connection."""
        if self._connected:
            await self.db.close()
            self._connected = False

    async def __aenter__(self):
        """Async context manager entry."""
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()

    # Core memory operations

    async def store(
        self,
        content: str,
        content_type: str,
        tier: str,
        project_path: Optional[str] = None,
        session_id: Optional[UUID] = None,
        importance: Optional[float] = None,
        tags: Optional[list[str]] = None,
        source: Optional[str] = None,
        metadata: Optional[dict] = None,
    ) -> Memory:
        """Store a new memory with automatic embedding generation.

        Args:
            content: The memory content text.
            content_type: Type of content (decision, insight, preference, fact, problem, solution).
            tier: Memory tier (global, project, session).
            project_path: Optional project path (for project/session tier).
            session_id: Optional session ID (for session tier).
            importance: Optional importance score (0.0-1.0). Defaults based on content_type.
            tags: Optional list of tags for categorization.
            source: Optional source identifier.
            metadata: Optional additional metadata.

        Returns:
            The created Memory object with ID and embedding.
        """
        # Get or create project if path provided
        project_id = None
        if project_path:
            project = await self.db.get_or_create_project(project_path)
            project_id = project.id

        # Generate embedding
        embedding = self.embeddings.embed(content)

        # Create memory record
        memory_create = MemoryCreate(
            content=content,
            content_type=ContentType(content_type),
            tier=MemoryTier(tier),
            project_id=project_id,
            session_id=session_id,
            importance=importance,
            tags=tags or [],
            source=source,
            metadata=metadata or {},
        )

        memory = await self.db.create_memory(memory_create, embedding)
        return memory

    async def get(self, memory_id: UUID) -> Optional[Memory]:
        """Get a memory by ID.

        Args:
            memory_id: The memory's UUID.

        Returns:
            The Memory object if found, None otherwise.
        """
        return await self.db.get_memory(memory_id)

    async def update(
        self,
        memory_id: UUID,
        content: Optional[str] = None,
        importance: Optional[float] = None,
        tags: Optional[list[str]] = None,
        is_pinned: Optional[bool] = None,
        is_archived: Optional[bool] = None,
        metadata: Optional[dict] = None,
    ) -> Optional[Memory]:
        """Update an existing memory.

        If content is changed, regenerates the embedding.

        Args:
            memory_id: The memory's UUID.
            content: New content (triggers embedding regeneration).
            importance: New importance score.
            tags: New tags list.
            is_pinned: Pin status.
            is_archived: Archive status.
            metadata: New metadata.

        Returns:
            The updated Memory object if found, None otherwise.
        """
        # If content changed, need to regenerate embedding
        if content is not None:
            # Get existing memory
            existing = await self.db.get_memory(memory_id)
            if not existing:
                return None

            # Generate new embedding
            new_embedding = self.embeddings.embed(content)

            # Update embedding directly (need raw query for this)
            async with self.db.get_connection() as conn:
                async with conn.cursor() as cur:
                    await cur.execute(
                        "UPDATE memories SET embedding = %s WHERE id = %s",
                        (new_embedding, memory_id),
                    )

        update = MemoryUpdate(
            content=content,
            importance=importance,
            tags=tags,
            is_pinned=is_pinned,
            is_archived=is_archived,
            metadata=metadata,
        )

        return await self.db.update_memory(memory_id, update)

    async def delete(self, memory_id: UUID) -> bool:
        """Delete a memory by ID.

        Args:
            memory_id: The memory's UUID.

        Returns:
            True if deleted, False if not found.
        """
        return await self.db.delete_memory(memory_id)

    # Project operations

    async def get_or_create_project(self, path: str, name: Optional[str] = None) -> Project:
        """Get or create a project by path.

        Args:
            path: The project's filesystem path.
            name: Optional project name (defaults to directory name).

        Returns:
            The Project object.
        """
        return await self.db.get_or_create_project(path, name)

    # Session operations

    async def start_session(self, project_path: str) -> Session:
        """Start a new session for a project.

        Args:
            project_path: The project's filesystem path.

        Returns:
            The new Session object.
        """
        project = await self.db.get_or_create_project(project_path)
        return await self.db.create_session(project.id)

    async def end_session(self, session_id: UUID, summary: Optional[str] = None) -> Optional[Session]:
        """End a session with optional summary.

        Args:
            session_id: The session's UUID.
            summary: Optional summary of the session.

        Returns:
            The updated Session object if found, None otherwise.
        """
        return await self.db.end_session(session_id, summary)
