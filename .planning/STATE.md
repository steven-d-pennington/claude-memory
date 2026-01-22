# Project State: Claude Memory

## Project Reference

**Core Value:** Claude never loses the thread - maintains context across compaction and sessions

**Current Focus:** Beginning Phase 1 - Foundation (database + embeddings infrastructure)

## Current Position

**Phase:** 1 - Foundation
**Plan:** Not yet created
**Status:** Pending planning

**Progress:**
```
Phase 1: [----------] 0%
Phase 2: [----------] 0%
Phase 3: [----------] 0%
Phase 4: [----------] 0%
Phase 5: [----------] 0%
Overall: [----------] 0%
```

## Performance Metrics

| Metric | Value |
|--------|-------|
| Plans completed | 0 |
| Plans attempted | 0 |
| Success rate | -- |
| Total requirements | 24 |
| Requirements done | 0 |

## Accumulated Context

### Key Decisions

| Decision | Rationale | Phase |
|----------|-----------|-------|
| PostgreSQL + pgvector | Simpler infrastructure, familiar tooling | -- |
| Gemini text-embedding-004 | Free tier, 768 dimensions, good quality | -- |
| FastMCP for MCP server | Python ecosystem, simple API | -- |
| Tier-based decay rates | Matches natural importance patterns | -- |
| .claude/MEMORY.md sync | Always-visible context, human-editable | -- |

### Architecture Notes

- **Three tiers:** Global (permanent), Project (90d decay), Session (14d decay)
- **Scoring formula:** 0.3*importance + 0.3*recency + 0.2*frequency + 0.2*utility
- **Pinned memories:** Always score 1.0, exempt from decay
- **Archive threshold:** Memories below 0.1 relevance get archived

### Open TODOs

(None yet - project starting)

### Blockers

(None currently)

## Session Continuity

### Last Session

(No previous sessions)

### Resume Prompt

Starting new project. Begin with `/gsd:plan-phase 1` to create the plan for Phase 1 (Foundation).

---
*State initialized: 2025-01-22*
*Last updated: 2025-01-22*
