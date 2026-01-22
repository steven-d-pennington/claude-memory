# Claude Memory

## What This Is

A personal memory system for Claude Code that maintains context continuity — both within sessions (surviving compaction) and between sessions (resuming where you left off). An MCP server backed by PostgreSQL with pgvector for semantic search, featuring multi-tier memory architecture with intelligent forgetting.

## Core Value

Claude never loses the thread. After compaction or a new session, Claude knows what task was in progress, what's done vs. remaining, and can continue without re-explanation.

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] Store memories with content, type, tier, and tags
- [ ] Generate embeddings for semantic search
- [ ] Recall memories by semantic similarity
- [ ] Track current task context that survives compaction
- [ ] Track what's done vs. remaining in current work
- [ ] Resume project context between sessions
- [ ] Relevance scoring (importance, recency, frequency, utility)
- [ ] Tier-based decay (global=permanent, project=90d, session=14d)
- [ ] Archive low-relevance memories automatically
- [ ] Sync high-relevance memories to .claude/MEMORY.md
- [ ] Session start/end tracking
- [ ] Mark memories as useful (feedback loop)
- [ ] Pin important memories (no decay)

### Out of Scope

- Multi-user/team memory sharing — single-user, local-first only
- Network-exposed MCP server — local only for security
- Real-time sync across machines — single machine for v1
- Memory visualization/dashboard — CLI sufficient for v1
- Automatic session summarization via AI — manual for v1

## Context

The primary pain points driving this project:
1. **Compaction amnesia:** Claude loses track of current task when auto-compaction happens, declares victory prematurely
2. **Session restart friction:** Having to re-explain project context and decisions each session
3. **Style inconsistency:** Coding preferences not maintained across sessions

The spec (`claude-memory-spec.md`) contains detailed architecture, data models, and implementation guidance. Key design decisions already made:
- Three-tier architecture maps to usage patterns (global preferences, project decisions, session context)
- Relevance scoring prevents memory bloat while keeping valuable information
- Project-local .claude/MEMORY.md provides always-visible context

## Constraints

- **Tech stack:** Python, FastMCP, PostgreSQL + pgvector, Gemini text-embedding-004 (768 dimensions), Pydantic
- **Infrastructure:** Docker Compose for database, local-only operation
- **Embedding cost:** Gemini free tier available, but be mindful of rate limits
- **Single user:** No auth, no multi-tenancy, trusted local environment

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| PostgreSQL + pgvector over dedicated vector DB | Simpler infrastructure, familiar tooling, good enough for personal scale | — Pending |
| Gemini text-embedding-004 | Free tier, 768 dimensions, good quality | — Pending |
| FastMCP for MCP server | Python ecosystem, simple API | — Pending |
| Tier-based decay rates | Matches natural importance: preferences persist, session details fade | — Pending |
| .claude/MEMORY.md sync | Always-visible context without search, human-editable | — Pending |

---
*Last updated: 2025-01-22 after initialization*
