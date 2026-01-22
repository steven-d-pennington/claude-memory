# Project State: Claude Memory

## Project Reference

**Core Value:** Claude never loses the thread - maintains context across compaction and sessions

**Current Focus:** Phase 2 - Recall & Scoring (semantic search + relevance scoring)

## Current Position

**Phase:** 2 of 5 (Core Memory Operations) - COMPLETE
**Plan:** 2 of 2 complete
**Status:** Phase complete
**Last activity:** 2026-01-22 - Completed 02-02-PLAN.md (FastMCP Server)

**Progress:**
```
Phase 1: [##########] 100%
Phase 2: [##########] 100%
Phase 3: [----------] 0%
Phase 4: [----------] 0%
Phase 5: [----------] 0%
Overall: [#####-----] ~50%
```

## Performance Metrics

| Metric | Value |
|--------|-------|
| Plans completed | 5 |
| Plans attempted | 5 |
| Success rate | 100% |
| Total requirements | 24 |
| Requirements done | 18 |

## Accumulated Context

### Key Decisions

| Decision | Rationale | Phase |
|----------|-----------|-------|
| PostgreSQL + pgvector | Simpler infrastructure, familiar tooling | -- |
| Gemini text-embedding-004 | Free tier, 768 dimensions, good quality | -- |
| FastMCP for MCP server | Python ecosystem, simple API | -- |
| Tier-based decay rates | Matches natural importance patterns | -- |
| .claude/MEMORY.md sync | Always-visible context, human-editable | -- |
| pgvector/pgvector:pg16 | Official image with vector extension pre-installed | 01-01 |
| psycopg[binary]>=3.1.0 | Modern async-capable PostgreSQL adapter (not psycopg2) | 01-01 |
| ${VAR} syntax in config | Keeps secrets out of version control | 01-01 |
| DEFAULT_IMPORTANCE by ContentType | Automatic importance assignment (decision: 0.8, problem: 0.7, etc.) | 01-02 |
| register_vector_async | Async pgvector registration for connection pool compatibility | 01-02 |
| WindowsSelectorEventLoopPolicy | psycopg3 requires selector event loop on Windows | 01-02 |
| retrieval_document task type | Optimizes embeddings for stored memory content | 01-03 |
| retrieval_query task type | Optimizes embeddings for search queries (Phase 2) | 01-03 |
| Lazy initialization in MemoryManager | Allows flexible dependency injection for testing | 01-03 |
| Embedding regeneration on update | Maintains semantic accuracy when content changes | 01-03 |
| Cosine distance to similarity conversion | pgvector <=> returns distance, convert to 1-distance for 0-1 scores | 02-01 |
| min_similarity filtering in Python | Simpler than SQL HAVING clause, consistent threshold behavior | 02-01 |
| Record access on every recall | Builds frequency and context data for relevance scoring | 02-01 |
| Lifespan context manager for FastMCP | FastMCP 2.x uses lifespan parameter, not on_startup/on_shutdown decorators | 02-02 |
| Convert enum values to strings in tool returns | MCP tools return JSON-serializable dicts | 02-02 |

### Architecture Notes

- **Three tiers:** Global (permanent), Project (90d decay), Session (14d decay)
- **Scoring formula:** 0.3*importance + 0.3*recency + 0.2*frequency + 0.2*utility
- **Pinned memories:** Always score 1.0, exempt from decay
- **Archive threshold:** Memories below 0.1 relevance get archived
- **Embedding dimension:** 768 (Gemini text-embedding-004)
- **MemoryManager:** Orchestrates PostgresClient and GeminiEmbeddings
- **Semantic search:** Cosine similarity via pgvector <=> operator
- **MCP Server:** FastMCP with 4 tools (store_memory, recall_memories, update_memory, archive_memory)

### Open TODOs

- Future maintenance: Migrate from google-generativeai to google.genai package (deprecated warning)

### Blockers

(None currently)

## Session Continuity

### Last Session

2026-01-22 - Completed Plan 02-02 (FastMCP Server)

### Resume Prompt

Phase 2 complete. Continue to Phase 3 (Memory Lifecycle) for session management, relevance scoring, and decay/archival.

---
*State initialized: 2025-01-22*
*Last updated: 2026-01-22*
