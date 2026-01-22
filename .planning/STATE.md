# Project State: Claude Memory

## Project Reference

**Core Value:** Claude never loses the thread - maintains context across compaction and sessions

**Current Focus:** Phase 1 - Foundation (database + embeddings infrastructure)

## Current Position

**Phase:** 1 of 5 (Foundation)
**Plan:** 1 of 3 complete
**Status:** In progress
**Last activity:** 2026-01-22 - Completed 01-01-PLAN.md (Project Infrastructure)

**Progress:**
```
Phase 1: [███-------] 33%
Phase 2: [----------] 0%
Phase 3: [----------] 0%
Phase 4: [----------] 0%
Phase 5: [----------] 0%
Overall: [█---------] ~7%
```

## Performance Metrics

| Metric | Value |
|--------|-------|
| Plans completed | 1 |
| Plans attempted | 1 |
| Success rate | 100% |
| Total requirements | 24 |
| Requirements done | 4 |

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

### Architecture Notes

- **Three tiers:** Global (permanent), Project (90d decay), Session (14d decay)
- **Scoring formula:** 0.3*importance + 0.3*recency + 0.2*frequency + 0.2*utility
- **Pinned memories:** Always score 1.0, exempt from decay
- **Archive threshold:** Memories below 0.1 relevance get archived

### Open TODOs

(None currently)

### Blockers

(None currently)

## Session Continuity

### Last Session

2026-01-22 - Completed Plan 01-01 (Project Infrastructure)

### Resume Prompt

Continue with Plan 01-02 (Database Schema) or execute remaining Phase 1 plans.

---
*State initialized: 2025-01-22*
*Last updated: 2026-01-22*
