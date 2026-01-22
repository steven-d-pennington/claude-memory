"""FastMCP server exposing memory operations as MCP tools."""

from contextlib import asynccontextmanager
from uuid import UUID

from fastmcp import FastMCP

from src.memory.manager import MemoryManager


# Global manager reference for tools
manager: MemoryManager | None = None


@asynccontextmanager
async def lifespan(app):
    """Manage MemoryManager lifecycle."""
    global manager
    manager = MemoryManager()
    await manager.connect()
    try:
        yield {"manager": manager}
    finally:
        if manager:
            await manager.close()
            manager = None


# Create the FastMCP server with lifespan
mcp = FastMCP("claude-memory", lifespan=lifespan)


@mcp.tool()
async def store_memory(
    content: str,
    content_type: str,
    tier: str,
    project_path: str | None = None,
    importance: float | None = None,
    tags: list[str] | None = None,
    source: str | None = None,
) -> dict:
    """Store a new memory with automatic embedding generation.

    Args:
        content: The memory content to store
        content_type: Type of content (decision, insight, preference, fact, problem, solution)
        tier: Memory tier (global, project, session)
        project_path: Optional project path for project/session tier memories
        importance: Optional importance score 0.0-1.0 (defaults based on content_type)
        tags: Optional list of tags for categorization
        source: Optional source identifier

    Returns:
        dict with memory id, content, and created_at
    """
    memory = await manager.store(
        content=content,
        content_type=content_type,
        tier=tier,
        project_path=project_path,
        importance=importance,
        tags=tags,
        source=source,
    )
    return {
        "id": str(memory.id),
        "content": memory.content,
        "content_type": memory.content_type.value,
        "tier": memory.tier.value,
        "importance": memory.importance,
        "created_at": memory.created_at.isoformat(),
    }


@mcp.tool()
async def recall_memories(
    query: str,
    limit: int = 10,
    min_similarity: float = 0.5,
    project_path: str | None = None,
    tier: str | None = None,
    content_type: str | None = None,
) -> list[dict]:
    """Search for memories semantically similar to the query.

    Args:
        query: Natural language search query
        limit: Maximum number of results (default 10)
        min_similarity: Minimum similarity threshold 0.0-1.0 (default 0.5)
        project_path: Optional filter by project
        tier: Optional filter by tier (global, project, session)
        content_type: Optional filter by content type

    Returns:
        List of matching memories with similarity scores
    """
    results = await manager.recall(
        query=query,
        limit=limit,
        min_similarity=min_similarity,
        project_path=project_path,
        tier=tier,
        content_type=content_type,
    )
    return [
        {
            "id": str(r.memory.id),
            "content": r.memory.content,
            "content_type": r.memory.content_type.value,
            "tier": r.memory.tier.value,
            "importance": r.memory.importance,
            "tags": r.memory.tags,
            "similarity": r.similarity,
            "created_at": r.memory.created_at.isoformat(),
        }
        for r in results
    ]


@mcp.tool()
async def update_memory(
    memory_id: str,
    content: str | None = None,
    importance: float | None = None,
    tags: list[str] | None = None,
    is_pinned: bool | None = None,
) -> dict | None:
    """Update an existing memory.

    Args:
        memory_id: UUID of the memory to update
        content: New content (triggers embedding regeneration)
        importance: New importance score 0.0-1.0
        tags: New list of tags
        is_pinned: Pin status (pinned memories exempt from decay)

    Returns:
        Updated memory dict, or None if not found
    """
    memory = await manager.update(
        memory_id=UUID(memory_id),
        content=content,
        importance=importance,
        tags=tags,
        is_pinned=is_pinned,
    )
    if not memory:
        return None
    return {
        "id": str(memory.id),
        "content": memory.content,
        "importance": memory.importance,
        "tags": memory.tags,
        "is_pinned": memory.is_pinned,
        "updated_at": memory.updated_at.isoformat(),
    }


@mcp.tool()
async def archive_memory(memory_id: str) -> dict | None:
    """Archive a memory (soft delete).

    Archived memories are excluded from recall by default but can still be
    accessed directly by ID.

    Args:
        memory_id: UUID of the memory to archive

    Returns:
        Archived memory dict, or None if not found
    """
    memory = await manager.archive(UUID(memory_id))
    if not memory:
        return None
    return {
        "id": str(memory.id),
        "content": memory.content,
        "is_archived": memory.is_archived,
        "archived_at": memory.updated_at.isoformat(),
    }


if __name__ == "__main__":
    mcp.run()
