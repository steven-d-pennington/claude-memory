"""Async PostgreSQL client with pgvector support."""

import json
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional
from uuid import UUID

import psycopg
from pgvector.psycopg import register_vector_async
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool
import yaml

from src.storage.models import (
    Memory, MemoryCreate, MemoryUpdate, MemorySearchResult,
    Project, ProjectCreate,
    Session, SessionCreate,
)


class PostgresClient:
    """Async PostgreSQL client for memory storage."""

    def __init__(self, config_path: Optional[Path] = None):
        """Initialize client with config from yaml or environment."""
        self.config = self._load_config(config_path)
        self.pool: Optional[AsyncConnectionPool] = None

    def _load_config(self, config_path: Optional[Path] = None) -> dict:
        """Load database config from yaml file."""
        if config_path is None:
            config_path = Path("config.yaml")

        with open(config_path) as f:
            config = yaml.safe_load(f)

        db_config = config["database"]

        # Replace env var placeholders
        for key, value in db_config.items():
            if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
                env_var = value[2:-1]
                db_config[key] = os.environ.get(env_var, "")

        return db_config

    def _get_conninfo(self) -> str:
        """Build connection string from config."""
        return (
            f"host={self.config['host']} "
            f"port={self.config['port']} "
            f"dbname={self.config['name']} "
            f"user={self.config['user']} "
            f"password={self.config['password']}"
        )

    async def connect(self):
        """Initialize connection pool."""
        self.pool = AsyncConnectionPool(
            conninfo=self._get_conninfo(),
            min_size=2,
            max_size=10,
            open=False,
        )
        await self.pool.open()

        # Register pgvector type with a connection to ensure it works
        async with self.pool.connection() as conn:
            await register_vector_async(conn)

    async def close(self):
        """Close connection pool."""
        if self.pool:
            await self.pool.close()
            self.pool = None

    @asynccontextmanager
    async def get_connection(self):
        """Get a connection from the pool with vector support."""
        if not self.pool:
            raise RuntimeError("Client not connected. Call connect() first.")
        async with self.pool.connection() as conn:
            await register_vector_async(conn)
            yield conn

    # Memory CRUD operations

    async def create_memory(self, memory: MemoryCreate, embedding: list[float]) -> Memory:
        """Insert a new memory with its embedding."""
        async with self.get_connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(
                    """
                    INSERT INTO memories (
                        content, content_type, tier, project_id, session_id,
                        embedding, importance, tags, source, metadata
                    ) VALUES (
                        %(content)s, %(content_type)s, %(tier)s, %(project_id)s, %(session_id)s,
                        %(embedding)s, %(importance)s, %(tags)s, %(source)s, %(metadata)s::jsonb
                    )
                    RETURNING *
                    """,
                    {
                        "content": memory.content,
                        "content_type": memory.content_type.value,
                        "tier": memory.tier.value,
                        "project_id": memory.project_id,
                        "session_id": memory.session_id,
                        "embedding": embedding,
                        "importance": memory.get_importance(),
                        "tags": memory.tags,
                        "source": memory.source,
                        "metadata": json.dumps(memory.metadata),
                    },
                )
                row = await cur.fetchone()
                return Memory(**row)

    async def get_memory(self, memory_id: UUID) -> Optional[Memory]:
        """Get a memory by ID."""
        async with self.get_connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(
                    "SELECT * FROM memories WHERE id = %s",
                    (memory_id,),
                )
                row = await cur.fetchone()
                return Memory(**row) if row else None

    async def update_memory(self, memory_id: UUID, update: MemoryUpdate) -> Optional[Memory]:
        """Update an existing memory."""
        # Build dynamic update query based on provided fields
        updates = []
        params: dict = {"id": memory_id}

        if update.content is not None:
            updates.append("content = %(content)s")
            params["content"] = update.content
        if update.importance is not None:
            updates.append("importance = %(importance)s")
            params["importance"] = update.importance
        if update.tags is not None:
            updates.append("tags = %(tags)s")
            params["tags"] = update.tags
        if update.is_pinned is not None:
            updates.append("is_pinned = %(is_pinned)s")
            params["is_pinned"] = update.is_pinned
        if update.is_archived is not None:
            updates.append("is_archived = %(is_archived)s")
            params["is_archived"] = update.is_archived
        if update.metadata is not None:
            updates.append("metadata = %(metadata)s::jsonb")
            params["metadata"] = json.dumps(update.metadata)

        if not updates:
            return await self.get_memory(memory_id)

        updates.append("updated_at = NOW()")

        async with self.get_connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(
                    f"""
                    UPDATE memories
                    SET {", ".join(updates)}
                    WHERE id = %(id)s
                    RETURNING *
                    """,
                    params,
                )
                row = await cur.fetchone()
                return Memory(**row) if row else None

    async def delete_memory(self, memory_id: UUID) -> bool:
        """Delete a memory by ID."""
        async with self.get_connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "DELETE FROM memories WHERE id = %s RETURNING id",
                    (memory_id,),
                )
                return cur.rowcount > 0

    async def record_access(
        self,
        memory_id: UUID,
        context: Optional[str] = None,
        was_useful: Optional[bool] = None,
        similarity_score: Optional[float] = None,
    ) -> None:
        """Record a memory access and update access stats."""
        async with self.get_connection() as conn:
            async with conn.cursor() as cur:
                # Update memory access stats
                await cur.execute(
                    """
                    UPDATE memories
                    SET last_accessed_at = NOW(),
                        access_count = access_count + 1
                    WHERE id = %s
                    """,
                    (memory_id,),
                )

                # Log the access
                await cur.execute(
                    """
                    INSERT INTO memory_access_log (memory_id, context, was_useful, similarity_score)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (memory_id, context, was_useful, similarity_score),
                )

    async def search_similar(
        self,
        embedding: list[float],
        limit: int = 10,
        min_similarity: float = 0.0,
        project_id: Optional[UUID] = None,
        tier: Optional[str] = None,
        content_type: Optional[str] = None,
        include_archived: bool = False,
    ) -> list[MemorySearchResult]:
        """Search for memories similar to the given embedding using cosine similarity.

        Args:
            embedding: Query embedding vector (768 dimensions).
            limit: Maximum number of results to return.
            min_similarity: Minimum similarity threshold (0.0-1.0).
            project_id: Optional filter by project.
            tier: Optional filter by tier (global, project, session).
            content_type: Optional filter by content type.
            include_archived: Whether to include archived memories.

        Returns:
            List of MemorySearchResult ordered by similarity (highest first).
        """
        async with self.get_connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                # Build WHERE clause conditions
                conditions = []
                params: dict = {
                    "query_embedding": embedding,
                    "limit": limit,
                }

                if not include_archived:
                    conditions.append("NOT is_archived")

                if project_id is not None:
                    conditions.append("project_id = %(project_id)s")
                    params["project_id"] = project_id

                if tier is not None:
                    conditions.append("tier = %(tier)s")
                    params["tier"] = tier

                if content_type is not None:
                    conditions.append("content_type = %(content_type)s")
                    params["content_type"] = content_type

                where_clause = " AND ".join(conditions) if conditions else "TRUE"

                # Use pgvector's <=> operator for cosine distance
                # Convert to similarity: 1 - distance
                await cur.execute(
                    f"""
                    SELECT *, 1 - (embedding <=> %(query_embedding)s) as similarity
                    FROM memories
                    WHERE {where_clause}
                    ORDER BY similarity DESC
                    LIMIT %(limit)s
                    """,
                    params,
                )

                rows = await cur.fetchall()

                # Filter by min_similarity in Python and build results
                results = []
                for row in rows:
                    similarity = row.pop("similarity")
                    if similarity >= min_similarity:
                        memory = Memory(**row)
                        results.append(MemorySearchResult(memory=memory, similarity=similarity))

                return results

    # Project operations

    async def get_or_create_project(self, path: str, name: Optional[str] = None) -> Project:
        """Get project by path, creating if it doesn't exist."""
        async with self.get_connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                # Try to get existing
                await cur.execute(
                    "SELECT * FROM projects WHERE path = %s",
                    (path,),
                )
                row = await cur.fetchone()
                if row:
                    # Update last_accessed_at
                    await cur.execute(
                        "UPDATE projects SET last_accessed_at = NOW() WHERE id = %s",
                        (row["id"],),
                    )
                    return Project(**row)

                # Create new
                project_name = name or Path(path).name
                await cur.execute(
                    """
                    INSERT INTO projects (name, path)
                    VALUES (%s, %s)
                    RETURNING *
                    """,
                    (project_name, path),
                )
                row = await cur.fetchone()
                return Project(**row)

    async def get_project(self, project_id: UUID) -> Optional[Project]:
        """Get a project by ID."""
        async with self.get_connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(
                    "SELECT * FROM projects WHERE id = %s",
                    (project_id,),
                )
                row = await cur.fetchone()
                return Project(**row) if row else None

    # Session operations

    async def create_session(self, project_id: UUID) -> Session:
        """Create a new session for a project."""
        async with self.get_connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(
                    """
                    INSERT INTO sessions (project_id)
                    VALUES (%s)
                    RETURNING *
                    """,
                    (project_id,),
                )
                row = await cur.fetchone()
                return Session(**row)

    async def end_session(self, session_id: UUID, summary: Optional[str] = None) -> Optional[Session]:
        """End a session with optional summary."""
        async with self.get_connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(
                    """
                    UPDATE sessions
                    SET ended_at = NOW(), summary = %s
                    WHERE id = %s
                    RETURNING *
                    """,
                    (summary, session_id),
                )
                row = await cur.fetchone()
                return Session(**row) if row else None

    async def get_session(self, session_id: UUID) -> Optional[Session]:
        """Get a session by ID."""
        async with self.get_connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(
                    "SELECT * FROM sessions WHERE id = %s",
                    (session_id,),
                )
                row = await cur.fetchone()
                return Session(**row) if row else None
