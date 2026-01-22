# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Claude-memory is an MCP server providing persistent memory for Claude Code across sessions. It features a multi-tier architecture (global, project, session) with intelligent forgetting via relevance scoring.

## Tech Stack

- **Language:** Python
- **Framework:** FastMCP for MCP server
- **Database:** PostgreSQL with pgvector extension
- **Embeddings:** Gemini text-embedding-004 (768 dimensions)
- **Data Models:** Pydantic

## Commands

```bash
# Start database
docker-compose up -d

# Initialize database schema
python scripts/setup_db.py

# Run MCP server
python -m src.server.mcp_server

# Run maintenance (decay/consolidation)
python scripts/maintenance.py

# Run tests
pytest tests/
```

## Architecture

### Memory Tiers
- **Global:** Personal preferences across all projects (no decay)
- **Project:** Architecture decisions, bugs/solutions (90-day half-life)
- **Session:** Conversation insights, TODOs (14-day half-life)

### Core Components
- `src/server/mcp_server.py` - FastMCP server with tools and resources
- `src/memory/manager.py` - Core store/recall/update operations
- `src/memory/scoring.py` - Relevance scoring (importance, recency, frequency, utility)
- `src/storage/postgres.py` - Database client with pgvector queries
- `src/embeddings/gemini.py` - Embedding generation
- `src/sync/project_files.py` - Syncs memories to `.claude/MEMORY.md`

### MCP Tools
- `store_memory` - Store with content_type, tier, tags, importance
- `recall_memories` - Semantic search with relevance filtering
- `get_project_context` - High-relevance memories for current project
- `mark_useful` - Feedback loop for utility scoring
- `start_session` / `end_session` - Session tracking

### Relevance Scoring
Memories scored by: importance (30%), recency (30%), frequency (20%), utility (20%). Pinned memories always score 1.0. Memories below 0.1 relevance get archived.

## Code Style

- Use pathlib over os.path
- Pydantic for structured data
- Format with black, lint with ruff
- Type hints throughout
- Follow FastMCP patterns
