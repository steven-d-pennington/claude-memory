# Roadmap: Claude Memory

**Created:** 2025-01-22
**Core Value:** Claude never loses the thread - maintains context across compaction and sessions

## Overview

This roadmap delivers a persistent memory system for Claude Code in 5 phases. The phases progress from foundational storage through intelligent scoring to full context management. Each phase delivers a complete, verifiable capability that builds toward the core value of context continuity.

## Phases

### Phase 1: Foundation

**Goal:** Database and embedding infrastructure operational, can store content with semantic representation

**Dependencies:** None (first phase)

**Requirements:**
- STOR-01: User can store a memory with content, content_type, tier, tags, and importance
- STOR-02: System generates embeddings via Gemini text-embedding-004 (768 dimensions)

**Success Criteria:**
1. User can store a memory with content, content_type, tier, tags, and importance via direct API call
2. Each stored memory automatically generates a 768-dimension embedding
3. Stored memories persist across server restarts (PostgreSQL durability)
4. Database schema includes all tables: memories, projects, sessions, memory_links, memory_access_log

**Plans:** 3 plans

Plans:
- [x] 01-01-PLAN.md - Project scaffolding, Docker, and configuration
- [x] 01-02-PLAN.md - Pydantic models, PostgreSQL client, and database schema
- [x] 01-03-PLAN.md - Gemini embeddings and memory manager store operation

---

### Phase 2: Core Memory Operations

**Goal:** Complete storage operations and basic MCP interface for storing and retrieving memories

**Dependencies:** Phase 1 (storage infrastructure must exist)

**Requirements:**
- STOR-03: User can recall memories by semantic similarity search
- STOR-04: User can update existing memories (content, importance, tags, pin status)
- MCP-01: Implement store_memory tool
- MCP-02: Implement recall_memories tool
- MCP-03: Implement update_memory tool
- MCP-06: Implement archive_memory tool

**Success Criteria:**
1. User can store a memory via MCP tool and see it returned in semantic search
2. User can search for memories with natural language queries and get semantically relevant results
3. User can update a memory's content, importance, tags, or pin status
4. User can archive memories they no longer need active
5. Claude Code can connect to and use the memory server

**Plans:** 2 plans

Plans:
- [x] 02-01-PLAN.md - Semantic search infrastructure (PostgresClient + MemoryManager recall/archive)
- [x] 02-02-PLAN.md - FastMCP server with store/recall/update/archive tools

---

### Phase 3: Relevance System

**Goal:** Memories have intelligent relevance scoring with tier-based decay and user feedback

**Dependencies:** Phase 2 (memories must exist to score)

**Requirements:**
- SCOR-01: System calculates relevance score (importance 30%, recency 30%, frequency 20%, utility 20%)
- SCOR-02: System applies tier-based decay (global=permanent, project=90d, session=14d)
- SCOR-03: User can pin memories to exempt from decay
- SCOR-04: User can mark memories as useful (feedback loop for utility scoring)
- MCP-05: Implement mark_useful tool

**Success Criteria:**
1. Each memory has a computed relevance score based on importance, recency, frequency, and utility
2. Session tier memories decay faster than project tier memories (14d vs 90d half-life)
3. Global tier memories never decay (permanent until removed)
4. Pinned memories always return relevance score of 1.0 regardless of age
5. Marking a memory as useful increases its utility score and affects future relevance

---

### Phase 4: Session and Context Management

**Goal:** Full session lifecycle tracking with context that survives compaction

**Dependencies:** Phase 3 (relevance scoring needed for "high-relevance" context)

**Requirements:**
- CTXT-01: System tracks current task context that survives compaction
- CTXT-02: System tracks what's done vs remaining in current work
- CTXT-03: User can start and end sessions for a project
- CTXT-04: User can get project context (high-relevance memories for current project)
- MCP-04: Implement get_project_context tool
- MCP-07: Implement start_session tool
- MCP-08: Implement end_session tool
- MCP-09: Implement get_session_summary tool

**Success Criteria:**
1. User can start a session, work on tasks, and end the session with the session recorded
2. After compaction, Claude can recall current task context without re-explanation
3. User can see what's done vs remaining in current work via stored context
4. User can get a summary of high-relevance memories for the current project
5. Previous session summaries are accessible for continuity across sessions

---

### Phase 5: Resources and Sync

**Goal:** MCP resources for direct context access and automatic file sync for always-visible context

**Dependencies:** Phase 4 (context management complete)

**Requirements:**
- MCP-10: Expose memory://global/style resource
- MCP-11: Expose memory://project/{path}/context resource
- SYNC-01: Sync high-relevance project memories to .claude/MEMORY.md

**Success Criteria:**
1. Claude can access global style preferences via memory://global/style resource
2. Claude can access project context via memory://project/{path}/context resource
3. High-relevance project memories are automatically written to .claude/MEMORY.md
4. The .claude/MEMORY.md file is human-readable and reflects current project state

---

## Progress

| Phase | Goal | Requirements | Status |
|-------|------|--------------|--------|
| 1 - Foundation | Database + embeddings operational | STOR-01, STOR-02 | Complete |
| 2 - Core Operations | Store, recall, update memories via MCP | STOR-03, STOR-04, MCP-01, MCP-02, MCP-03, MCP-06 | Complete |
| 3 - Relevance | Intelligent scoring with decay | SCOR-01, SCOR-02, SCOR-03, SCOR-04, MCP-05 | Pending |
| 4 - Sessions | Context tracking that survives compaction | CTXT-01, CTXT-02, CTXT-03, CTXT-04, MCP-04, MCP-07, MCP-08, MCP-09 | Pending |
| 5 - Resources/Sync | MCP resources and file sync | MCP-10, MCP-11, SYNC-01 | Pending |

## Coverage Summary

**Total v1 Requirements:** 24
**Mapped:** 24
**Unmapped:** 0

All requirements assigned to exactly one phase.

---
*Roadmap created: 2025-01-22*
*Phase 1 planned: 2025-01-22*
*Phase 1 complete: 2026-01-22*
*Phase 2 planned: 2026-01-22*
*Phase 2 complete: 2026-01-22*
