# Project State: Claude Memory

## Project Reference

**Core Value:** Claude never loses the thread - maintains context across compaction and sessions

**Current Focus:** Phase 2 - Recall & Scoring (semantic search + relevance scoring)

## Current Position

**Phase:** 1 of 5 (Foundation) - COMPLETE
**Plan:** 3 of 3 complete
**Status:** Phase 1 Complete - Ready for Phase 2
**Last activity:** 2026-01-22 - Completed 01-03-PLAN.md (Embedding Service)

**Progress:**
```
Phase 1: [██████████] 100%
Phase 2: [----------] 0%
Phase 3: [----------] 0%
Phase 4: [----------] 0%
Phase 5: [----------] 0%
Overall: [███-------] ~20%
```

## Performance Metrics

| Metric | Value |
|--------|-------|
| Plans completed | 3 |
| Plans attempted | 3 |
| Success rate | 100% |
| Total requirements | 24 |
| Requirements done | 9 |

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

### Architecture Notes

- **Three tiers:** Global (permanent), Project (90d decay), Session (14d decay)
- **Scoring formula:** 0.3*importance + 0.3*recency + 0.2*frequency + 0.2*utility
- **Pinned memories:** Always score 1.0, exempt from decay
- **Archive threshold:** Memories below 0.1 relevance get archived
- **Embedding dimension:** 768 (Gemini text-embedding-004)
- **MemoryManager:** Orchestrates PostgresClient and GeminiEmbeddings

### Open TODOs

- Future maintenance: Migrate from google-generativeai to google.genai package (deprecated warning)

### Blockers

(None currently)

## Session Continuity

### Last Session

2026-01-22 - Completed Plan 01-03 (Embedding Service) - Phase 1 Complete

### Resume Prompt

Begin Phase 2 (Recall & Scoring) with Plan 02-01 to add semantic search and relevance scoring.

---
*State initialized: 2025-01-22*
*Last updated: 2026-01-22*
