# Requirements: Claude Memory

**Defined:** 2025-01-22
**Core Value:** Claude never loses the thread - maintains context across compaction and sessions

## v1 Requirements

Requirements for initial release. Each maps to roadmap phases.

### Storage

- [x] **STOR-01**: User can store a memory with content, content_type, tier, tags, and importance
- [x] **STOR-02**: System generates embeddings via Gemini text-embedding-004 (768 dimensions)
- [x] **STOR-03**: User can recall memories by semantic similarity search
- [x] **STOR-04**: User can update existing memories (content, importance, tags, pin status)

### Context Tracking

- [ ] **CTXT-01**: System tracks current task context that survives compaction
- [ ] **CTXT-02**: System tracks what's done vs remaining in current work
- [ ] **CTXT-03**: User can start and end sessions for a project
- [ ] **CTXT-04**: User can get project context (high-relevance memories for current project)

### Scoring

- [ ] **SCOR-01**: System calculates relevance score (importance 30%, recency 30%, frequency 20%, utility 20%)
- [ ] **SCOR-02**: System applies tier-based decay (global=permanent, project=90d, session=14d)
- [ ] **SCOR-03**: User can pin memories to exempt from decay
- [ ] **SCOR-04**: User can mark memories as useful (feedback loop for utility scoring)

### MCP Server

- [x] **MCP-01**: Implement store_memory tool
- [x] **MCP-02**: Implement recall_memories tool
- [x] **MCP-03**: Implement update_memory tool
- [ ] **MCP-04**: Implement get_project_context tool
- [ ] **MCP-05**: Implement mark_useful tool
- [x] **MCP-06**: Implement archive_memory tool
- [ ] **MCP-07**: Implement start_session tool
- [ ] **MCP-08**: Implement end_session tool
- [ ] **MCP-09**: Implement get_session_summary tool
- [ ] **MCP-10**: Expose memory://global/style resource
- [ ] **MCP-11**: Expose memory://project/{path}/context resource

### Sync

- [ ] **SYNC-01**: Sync high-relevance project memories to .claude/MEMORY.md

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Maintenance

- **MAINT-01**: Auto-archive memories scoring below 0.1 relevance
- **MAINT-02**: Merge similar memories (>95% similarity)
- **MAINT-03**: Link related memories (supersedes, relates_to, contradicts)

### Operations

- **OPS-01**: Daily decay score recalculation job
- **OPS-02**: Weekly archive job
- **OPS-03**: Monthly consolidation job
- **OPS-04**: Backup functionality

## Out of Scope

| Feature | Reason |
|---------|--------|
| Multi-user/team memory sharing | Single-user, local-first design |
| Network-exposed MCP server | Security risk, local only |
| Cross-machine sync | Single machine for v1, complexity |
| AI session summarization | Manual for v1, can add later |
| Memory visualization dashboard | CLI sufficient for v1 |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| STOR-01 | Phase 1 | Complete |
| STOR-02 | Phase 1 | Complete |
| STOR-03 | Phase 2 | Complete |
| STOR-04 | Phase 2 | Complete |
| CTXT-01 | Phase 4 | Pending |
| CTXT-02 | Phase 4 | Pending |
| CTXT-03 | Phase 4 | Pending |
| CTXT-04 | Phase 4 | Pending |
| SCOR-01 | Phase 3 | Pending |
| SCOR-02 | Phase 3 | Pending |
| SCOR-03 | Phase 3 | Pending |
| SCOR-04 | Phase 3 | Pending |
| MCP-01 | Phase 2 | Complete |
| MCP-02 | Phase 2 | Complete |
| MCP-03 | Phase 2 | Complete |
| MCP-04 | Phase 4 | Pending |
| MCP-05 | Phase 3 | Pending |
| MCP-06 | Phase 2 | Complete |
| MCP-07 | Phase 4 | Pending |
| MCP-08 | Phase 4 | Pending |
| MCP-09 | Phase 4 | Pending |
| MCP-10 | Phase 5 | Pending |
| MCP-11 | Phase 5 | Pending |
| SYNC-01 | Phase 5 | Pending |

**Coverage:**
- v1 requirements: 24 total
- Mapped to phases: 24
- Unmapped: 0

---
*Requirements defined: 2025-01-22*
*Last updated: 2026-01-22 after Phase 2 completion*
