"""Pydantic models for memory system data structures."""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class MemoryTier(str, Enum):
    """Memory tier levels with different decay rates."""
    GLOBAL = "global"      # No decay
    PROJECT = "project"    # 90-day half-life
    SESSION = "session"    # 14-day half-life


class ContentType(str, Enum):
    """Types of memory content."""
    DECISION = "decision"
    INSIGHT = "insight"
    PREFERENCE = "preference"
    FACT = "fact"
    PROBLEM = "problem"
    SOLUTION = "solution"


class LinkType(str, Enum):
    """Types of relationships between memories."""
    SUPERSEDES = "supersedes"
    RELATES_TO = "relates_to"
    CONTRADICTS = "contradicts"
    EXTENDS = "extends"


# Default importance by content type (from spec)
DEFAULT_IMPORTANCE = {
    ContentType.DECISION: 0.8,
    ContentType.PROBLEM: 0.7,
    ContentType.SOLUTION: 0.7,
    ContentType.INSIGHT: 0.6,
    ContentType.PREFERENCE: 0.5,
    ContentType.FACT: 0.4,
}


class MemoryBase(BaseModel):
    """Base fields for memory creation and updates."""
    content: str
    content_type: ContentType
    tier: MemoryTier
    importance: Optional[float] = None  # Will use default based on content_type if not provided
    tags: list[str] = Field(default_factory=list)
    source: Optional[str] = None
    metadata: dict = Field(default_factory=dict)


class MemoryCreate(MemoryBase):
    """Fields required to create a new memory."""
    project_id: Optional[UUID] = None
    session_id: Optional[UUID] = None

    def get_importance(self) -> float:
        """Get importance, using default if not set."""
        if self.importance is not None:
            return self.importance
        return DEFAULT_IMPORTANCE.get(self.content_type, 0.5)


class MemoryUpdate(BaseModel):
    """Fields that can be updated on an existing memory."""
    content: Optional[str] = None
    importance: Optional[float] = None
    tags: Optional[list[str]] = None
    is_pinned: Optional[bool] = None
    is_archived: Optional[bool] = None
    metadata: Optional[dict] = None


class Memory(MemoryBase):
    """Full memory record from database."""
    id: UUID
    project_id: Optional[UUID] = None
    session_id: Optional[UUID] = None
    embedding: Optional[list[float]] = None  # 768-dim vector
    created_at: datetime
    updated_at: datetime
    last_accessed_at: datetime
    access_count: int = 0
    utility_score: float = 0.5
    is_archived: bool = False
    is_pinned: bool = False
    expires_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ProjectCreate(BaseModel):
    """Fields required to create a project."""
    name: str
    path: Optional[str] = None
    description: Optional[str] = None
    metadata: dict = Field(default_factory=dict)


class Project(ProjectCreate):
    """Full project record from database."""
    id: UUID
    created_at: datetime
    last_accessed_at: datetime

    class Config:
        from_attributes = True


class SessionCreate(BaseModel):
    """Fields required to create a session."""
    project_id: UUID
    metadata: dict = Field(default_factory=dict)


class Session(SessionCreate):
    """Full session record from database."""
    id: UUID
    started_at: datetime
    ended_at: Optional[datetime] = None
    summary: Optional[str] = None

    class Config:
        from_attributes = True


class MemoryLink(BaseModel):
    """Link between two memories."""
    source_id: UUID
    target_id: UUID
    link_type: LinkType
    created_at: datetime

    class Config:
        from_attributes = True


class MemoryAccessLog(BaseModel):
    """Log entry for memory access."""
    id: UUID
    memory_id: UUID
    accessed_at: datetime
    context: Optional[str] = None
    was_useful: Optional[bool] = None
    similarity_score: Optional[float] = None

    class Config:
        from_attributes = True


class MemorySearchResult(BaseModel):
    """Result from semantic memory search."""
    memory: Memory
    similarity: float
