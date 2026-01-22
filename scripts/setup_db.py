#!/usr/bin/env python
"""Initialize database schema for claude-memory."""

import asyncio
import os
import sys
from pathlib import Path

import psycopg
import yaml
from dotenv import load_dotenv

# Windows compatibility: psycopg requires SelectorEventLoop
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


SCHEMA = """
-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Projects table
CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    path TEXT,
    description TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_accessed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_projects_path ON projects(path) WHERE path IS NOT NULL;

-- Sessions table
CREATE TABLE IF NOT EXISTS sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    started_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    ended_at TIMESTAMP WITH TIME ZONE,
    summary TEXT,
    metadata JSONB DEFAULT '{}'
);

CREATE INDEX IF NOT EXISTS idx_sessions_project ON sessions(project_id);
CREATE INDEX IF NOT EXISTS idx_sessions_started ON sessions(started_at);

-- Core memories table
CREATE TABLE IF NOT EXISTS memories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Content
    content TEXT NOT NULL,
    content_type TEXT NOT NULL,

    -- Hierarchy
    tier TEXT NOT NULL,
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    session_id UUID REFERENCES sessions(id) ON DELETE SET NULL,

    -- Embedding for semantic search (768 dimensions for Gemini)
    embedding vector(768),

    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_accessed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Scoring components
    importance REAL DEFAULT 0.5,
    access_count INTEGER DEFAULT 0,
    utility_score REAL DEFAULT 0.5,

    -- Lifecycle
    is_archived BOOLEAN DEFAULT FALSE,
    is_pinned BOOLEAN DEFAULT FALSE,
    expires_at TIMESTAMP WITH TIME ZONE,

    -- Metadata
    tags TEXT[] DEFAULT '{}',
    source TEXT,
    metadata JSONB DEFAULT '{}'
);

-- Indexes for efficient querying
CREATE INDEX IF NOT EXISTS idx_memories_tier ON memories(tier);
CREATE INDEX IF NOT EXISTS idx_memories_project ON memories(project_id);
CREATE INDEX IF NOT EXISTS idx_memories_session ON memories(session_id);
CREATE INDEX IF NOT EXISTS idx_memories_content_type ON memories(content_type);
CREATE INDEX IF NOT EXISTS idx_memories_created ON memories(created_at);
CREATE INDEX IF NOT EXISTS idx_memories_accessed ON memories(last_accessed_at);
CREATE INDEX IF NOT EXISTS idx_memories_tags ON memories USING GIN(tags);
CREATE INDEX IF NOT EXISTS idx_memories_archived ON memories(is_archived) WHERE NOT is_archived;

-- Vector similarity index (IVFFlat) - created after some data exists for better quality
-- Will be created by maintenance script when sufficient memories exist
-- CREATE INDEX idx_memories_embedding ON memories
--     USING ivfflat (embedding vector_cosine_ops)
--     WITH (lists = 100);

-- Memory relationships
CREATE TABLE IF NOT EXISTS memory_links (
    source_id UUID NOT NULL REFERENCES memories(id) ON DELETE CASCADE,
    target_id UUID NOT NULL REFERENCES memories(id) ON DELETE CASCADE,
    link_type TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    PRIMARY KEY (source_id, target_id, link_type)
);

-- Access log for tracking utility
CREATE TABLE IF NOT EXISTS memory_access_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    memory_id UUID NOT NULL REFERENCES memories(id) ON DELETE CASCADE,
    accessed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    context TEXT,
    was_useful BOOLEAN,
    query_embedding vector(768),
    similarity_score REAL
);

CREATE INDEX IF NOT EXISTS idx_access_log_memory ON memory_access_log(memory_id);
CREATE INDEX IF NOT EXISTS idx_access_log_time ON memory_access_log(accessed_at);
"""


def load_config():
    """Load database config from yaml."""
    load_dotenv()  # Load .env file if present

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


async def setup_database():
    """Create all tables and indexes."""
    config = load_config()

    conninfo = (
        f"host={config['host']} "
        f"port={config['port']} "
        f"dbname={config['name']} "
        f"user={config['user']} "
        f"password={config['password']}"
    )

    print(f"Connecting to database {config['name']} on {config['host']}:{config['port']}...")

    async with await psycopg.AsyncConnection.connect(conninfo) as conn:
        print("Connected. Creating schema...")
        await conn.execute(SCHEMA)
        await conn.commit()
        print("Schema created successfully!")

        # Verify tables exist
        async with conn.cursor() as cur:
            await cur.execute("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                ORDER BY table_name
            """)
            tables = await cur.fetchall()
            print("\nTables created:")
            for (table,) in tables:
                print(f"  - {table}")


if __name__ == "__main__":
    asyncio.run(setup_database())
