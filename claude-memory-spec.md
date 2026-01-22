# Claude Memory System - Project Specification

## Overview

**Project Name:** claude-memory

**Vision:** A personal memory system for Claude Code that remembers project context, coding decisions, and personal preferences across sessions. The system should intelligently retain valuable information while letting irrelevant details fade, growing smarter over time.

**Primary Goals:**
1. Persistent memory across Claude Code sessions
2. Multi-tier architecture (global, project, session)
3. Intelligent forgetting via relevance scoring
4. Foundation for future expansion to other Claude interfaces

**Guiding Principle:** Memory quality over quantity. Better to surface 3 relevant memories than 30 tangentially related ones.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        Claude Code                               │
│                    (MCP Client Interface)                        │
└───────────────────────────┬─────────────────────────────────────┘
                            │ MCP Protocol
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                     MCP Memory Server                            │
│                                                                  │
│   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐            │
│   │   Store     │  │   Recall    │  │   Forget    │            │
│   │   Memory    │  │   Memory    │  │   Memory    │            │
│   └──────┬──────┘  └──────┬──────┘  └──────┬──────┘            │
│          │                │                │                    │
│          └────────────────┼────────────────┘                    │
│                           ▼                                      │
│              ┌─────────────────────────┐                        │
│              │     Memory Manager      │                        │
│              │  (Scoring, Decay, Tiers)│                        │
│              └────────────┬────────────┘                        │
└───────────────────────────┼─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Storage Layer                               │
│                                                                  │
│   ┌─────────────────────────────────────────────────────────┐   │
│   │              PostgreSQL + pgvector                       │   │
│   │                                                          │   │
│   │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐   │   │
│   │  │ memories │ │ projects │ │ sessions │ │  scores  │   │   │
│   │  └──────────┘ └──────────┘ └──────────┘ └──────────┘   │   │
│   └─────────────────────────────────────────────────────────┘   │
│                                                                  │
│   ┌─────────────────────────────────────────────────────────┐   │
│   │              Embedding Service                           │   │
│   │              (Gemini text-embedding-004)                 │   │
│   └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘

         ┌─────────────────────────────────────────────┐
         │           Project-Local Files               │
         │                                             │
         │   .claude/                                  │
         │   ├── MEMORY.md      (always-visible)      │
         │   ├── STYLE.md       (coding preferences)  │
         │   └── decisions.json (key decisions log)   │
         └─────────────────────────────────────────────┘
```

---

## Memory Tier Architecture

### Tier 1: Global Memory (Personal)
**Scope:** Applies across all projects and sessions
**Persistence:** Permanent until explicitly removed
**Examples:**
- Personal coding style preferences
- Common patterns you use
- Tool preferences (testing frameworks, linters, etc.)
- Communication style with Claude

**Storage:** PostgreSQL (tier = 'global')
**Decay Rate:** None (manual management only)

### Tier 2: Project Memory
**Scope:** Specific to a single project/codebase
**Persistence:** Long-term, with slow decay
**Examples:**
- Architecture decisions and rationale
- Approaches tried and abandoned (and why)
- Key abstractions and their purposes
- Dependencies and integration patterns
- Bugs encountered and solutions

**Storage:** PostgreSQL (tier = 'project', project_id = X)
**Local Mirror:** `.claude/MEMORY.md` for always-visible context
**Decay Rate:** Slow (half-life ~90 days without access)

### Tier 3: Session Memory
**Scope:** Distilled insights from conversations
**Persistence:** Medium-term, faster decay
**Examples:**
- What was discussed in a session
- Decisions made during the session
- Problems solved
- Open questions/TODOs

**Storage:** PostgreSQL (tier = 'session', session_id = X)
**Decay Rate:** Medium (half-life ~14 days without access)

### Tier 4: Ephemeral Memory (Future)
**Scope:** Within a single conversation
**Persistence:** Session only, not stored
**Examples:**
- Current task context
- Files being edited right now

**Storage:** Not persisted (context window only)

---

## Data Model

### Core Tables

```sql
-- Extension for vector similarity search
CREATE EXTENSION IF NOT EXISTS vector;

-- Projects table
CREATE TABLE projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    path TEXT,  -- Local filesystem path
    description TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_accessed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'
);

CREATE UNIQUE INDEX idx_projects_path ON projects(path) WHERE path IS NOT NULL;

-- Sessions table (conversations/coding sessions)
CREATE TABLE sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    started_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    ended_at TIMESTAMP WITH TIME ZONE,
    summary TEXT,  -- AI-generated summary of the session
    metadata JSONB DEFAULT '{}'
);

CREATE INDEX idx_sessions_project ON sessions(project_id);
CREATE INDEX idx_sessions_started ON sessions(started_at);

-- Core memories table
CREATE TABLE memories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Content
    content TEXT NOT NULL,
    content_type TEXT NOT NULL,  -- 'decision', 'insight', 'preference', 'fact', 'problem', 'solution'
    
    -- Hierarchy
    tier TEXT NOT NULL,  -- 'global', 'project', 'session'
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    session_id UUID REFERENCES sessions(id) ON DELETE SET NULL,
    
    -- Embedding for semantic search
    embedding vector(768),
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_accessed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Scoring components (0.0 to 1.0)
    importance REAL DEFAULT 0.5,      -- User-assigned or inferred importance
    access_count INTEGER DEFAULT 0,    -- How often retrieved
    utility_score REAL DEFAULT 0.5,   -- Was it useful when retrieved?
    
    -- Lifecycle
    is_archived BOOLEAN DEFAULT FALSE,
    is_pinned BOOLEAN DEFAULT FALSE,   -- Pinned = never auto-decay
    expires_at TIMESTAMP WITH TIME ZONE,  -- Optional explicit expiry
    
    -- Metadata
    tags TEXT[] DEFAULT '{}',
    source TEXT,  -- Where this memory came from
    metadata JSONB DEFAULT '{}'
);

-- Indexes for efficient querying
CREATE INDEX idx_memories_tier ON memories(tier);
CREATE INDEX idx_memories_project ON memories(project_id);
CREATE INDEX idx_memories_session ON memories(session_id);
CREATE INDEX idx_memories_content_type ON memories(content_type);
CREATE INDEX idx_memories_created ON memories(created_at);
CREATE INDEX idx_memories_accessed ON memories(last_accessed_at);
CREATE INDEX idx_memories_tags ON memories USING GIN(tags);
CREATE INDEX idx_memories_archived ON memories(is_archived) WHERE NOT is_archived;

-- Vector similarity index (IVFFlat for speed)
CREATE INDEX idx_memories_embedding ON memories 
    USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);

-- Memory relationships (for linking related memories)
CREATE TABLE memory_links (
    source_id UUID NOT NULL REFERENCES memories(id) ON DELETE CASCADE,
    target_id UUID NOT NULL REFERENCES memories(id) ON DELETE CASCADE,
    link_type TEXT NOT NULL,  -- 'supersedes', 'relates_to', 'contradicts', 'extends'
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    PRIMARY KEY (source_id, target_id, link_type)
);

-- Access log for tracking utility
CREATE TABLE memory_access_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    memory_id UUID NOT NULL REFERENCES memories(id) ON DELETE CASCADE,
    accessed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    context TEXT,  -- What query/context triggered this access
    was_useful BOOLEAN,  -- User feedback (optional)
    
    -- For analytics
    query_embedding vector(768),
    similarity_score REAL
);

CREATE INDEX idx_access_log_memory ON memory_access_log(memory_id);
CREATE INDEX idx_access_log_time ON memory_access_log(accessed_at);
```

### Relevance Scoring System

The system computes a **relevance score** for each memory to determine:
1. What to surface during recall
2. What to archive/prune during maintenance

```sql
-- View for computed relevance scores
CREATE OR REPLACE VIEW memory_scores AS
SELECT 
    m.id,
    m.content,
    m.tier,
    m.importance,
    m.access_count,
    m.utility_score,
    m.is_pinned,
    m.created_at,
    m.last_accessed_at,
    
    -- Recency score (exponential decay)
    -- Half-life varies by tier: global=infinite, project=90d, session=14d
    CASE 
        WHEN m.tier = 'global' THEN 1.0
        WHEN m.tier = 'project' THEN 
            EXP(-0.693 * EXTRACT(EPOCH FROM (NOW() - m.last_accessed_at)) / (90 * 86400))
        WHEN m.tier = 'session' THEN 
            EXP(-0.693 * EXTRACT(EPOCH FROM (NOW() - m.last_accessed_at)) / (14 * 86400))
        ELSE 0.5
    END AS recency_score,
    
    -- Frequency score (log-scaled access count)
    LEAST(1.0, LN(m.access_count + 1) / LN(100)) AS frequency_score,
    
    -- Combined relevance score
    -- Weights: importance=0.3, recency=0.3, frequency=0.2, utility=0.2
    CASE 
        WHEN m.is_pinned THEN 1.0
        ELSE (
            0.3 * m.importance +
            0.3 * CASE 
                WHEN m.tier = 'global' THEN 1.0
                WHEN m.tier = 'project' THEN 
                    EXP(-0.693 * EXTRACT(EPOCH FROM (NOW() - m.last_accessed_at)) / (90 * 86400))
                WHEN m.tier = 'session' THEN 
                    EXP(-0.693 * EXTRACT(EPOCH FROM (NOW() - m.last_accessed_at)) / (14 * 86400))
                ELSE 0.5
            END +
            0.2 * LEAST(1.0, LN(m.access_count + 1) / LN(100)) +
            0.2 * m.utility_score
        )
    END AS relevance_score
    
FROM memories m
WHERE NOT m.is_archived;
```

### Scoring Factors Explained

| Factor | Weight | Description |
|--------|--------|-------------|
| **Importance** | 30% | User-assigned (1.0 for critical decisions) or inferred from content type |
| **Recency** | 30% | Exponential decay based on last access, varies by tier |
| **Frequency** | 20% | Log-scaled access count (diminishing returns) |
| **Utility** | 20% | Running average of "was this helpful?" feedback |

**Default Importance by Content Type:**
- `decision`: 0.8 (architectural choices matter)
- `problem` + `solution`: 0.7 (debugging knowledge is valuable)
- `insight`: 0.6
- `preference`: 0.5
- `fact`: 0.4

---

## MCP Server Specification

### Tools

| Tool | Description | Parameters |
|------|-------------|------------|
| `store_memory` | Store a new memory | `content`, `content_type`, `tier`, `project_path?`, `importance?`, `tags?` |
| `recall_memories` | Semantic search for relevant memories | `query`, `tier?`, `project_path?`, `limit?`, `min_relevance?` |
| `get_project_context` | Get all high-relevance memories for current project | `project_path`, `limit?` |
| `update_memory` | Update an existing memory | `memory_id`, `content?`, `importance?`, `tags?`, `is_pinned?` |
| `link_memories` | Create relationship between memories | `source_id`, `target_id`, `link_type` |
| `mark_useful` | Feedback that a recalled memory was useful | `memory_id`, `was_useful` |
| `archive_memory` | Manually archive a memory | `memory_id` |
| `get_session_summary` | Get summary of a previous session | `session_id` or `project_path` + `date` |
| `start_session` | Begin a new session (for session memory tracking) | `project_path` |
| `end_session` | End session and generate summary | `session_id`, `notes?` |

### Resources

| Resource | Description |
|----------|-------------|
| `memory://global/style` | Personal coding style guide |
| `memory://project/{path}/context` | Project-specific context document |
| `memory://project/{path}/decisions` | Key decisions for a project |

### Example Tool Interactions

**Storing a decision:**
```json
{
    "tool": "store_memory",
    "params": {
        "content": "Decided to use PostgreSQL with pgvector instead of a dedicated vector DB. Rationale: simpler infrastructure, good enough performance for personal use, already familiar with Postgres.",
        "content_type": "decision",
        "tier": "project",
        "project_path": "/home/user/projects/claude-memory",
        "importance": 0.9,
        "tags": ["architecture", "database", "infrastructure"]
    }
}
```

**Recalling relevant memories:**
```json
{
    "tool": "recall_memories",
    "params": {
        "query": "Why did we choose pgvector?",
        "tier": "project",
        "project_path": "/home/user/projects/claude-memory",
        "limit": 5,
        "min_relevance": 0.3
    }
}
```

**Response:**
```json
{
    "memories": [
        {
            "id": "uuid-here",
            "content": "Decided to use PostgreSQL with pgvector instead of...",
            "content_type": "decision",
            "relevance_score": 0.87,
            "similarity_score": 0.92,
            "created_at": "2025-01-15T10:30:00Z",
            "tags": ["architecture", "database", "infrastructure"]
        }
    ]
}
```

---

## Project-Local Files

Each project can have a `.claude/` directory with always-visible context:

### `.claude/MEMORY.md`
Auto-generated from high-relevance project memories. Synced periodically.

```markdown
# Project Memory: claude-memory

> Auto-generated from memory system. Last updated: 2025-01-18

## Key Decisions

### Database Choice (2025-01-15)
PostgreSQL with pgvector instead of dedicated vector DB.
- Simpler infrastructure
- Good enough performance for personal use
- Already familiar with Postgres

### Embedding Model (2025-01-15)
Gemini text-embedding-004 (768 dimensions)
- Free tier available
- Good quality for semantic search

## Current Context

- Building MCP server for memory persistence
- Phase 1: Core storage and recall
- Using Python with FastMCP

## Open Questions

- How to handle memory conflicts across machines?
- Best strategy for session summarization?
```

### `.claude/STYLE.md`
Symlinked or copied from global style preferences, with project overrides.

```markdown
# Coding Style Preferences

## General
- Prefer explicit over clever
- Add docstrings to public functions
- Use type hints throughout Python code

## Python Specific
- Use pathlib over os.path
- Prefer dataclasses or Pydantic for structured data
- Format with black, lint with ruff

## Project Overrides
- This project uses FastMCP patterns
- Follow existing code structure in src/
```

---

## Maintenance & Decay

### Scheduled Jobs

**Daily: Decay Scoring**
- Recalculate relevance scores for all memories
- No data deleted, just scores updated

**Weekly: Archive Low-Relevance**
- Archive memories where `relevance_score < 0.1` AND `tier != 'global'` AND `NOT is_pinned`
- Archived memories kept but excluded from search

**Monthly: Consolidation**
- Merge similar memories (similarity > 0.95)
- Generate session summaries for unsummarized sessions
- Sync `.claude/MEMORY.md` files

**On-Demand: Prune**
- Manual command to permanently delete archived memories older than X days
- Requires explicit confirmation

### Memory Consolidation Logic

When memories are too similar:
1. Keep the more recent one as primary
2. Link older one with `supersedes` relationship
3. Archive the older one
4. Optionally merge content if both have unique value

When memories contradict:
1. Create `contradicts` link
2. Flag for user review
3. Don't auto-resolve (context matters)

---

## Project Structure

```
claude-memory/
├── docker-compose.yml          # Postgres + pgvector
├── config.yaml                 # Configuration
├── requirements.txt
├── README.md
│
├── src/
│   ├── __init__.py
│   │
│   ├── server/
│   │   ├── __init__.py
│   │   └── mcp_server.py       # FastMCP server implementation
│   │
│   ├── memory/
│   │   ├── __init__.py
│   │   ├── manager.py          # Core memory operations
│   │   ├── scoring.py          # Relevance scoring logic
│   │   ├── decay.py            # Decay and maintenance
│   │   └── consolidation.py    # Memory merging/linking
│   │
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── postgres.py         # Database client
│   │   ├── models.py           # Pydantic models
│   │   └── queries.py          # SQL queries
│   │
│   ├── embeddings/
│   │   ├── __init__.py
│   │   └── gemini.py           # Embedding generation
│   │
│   └── sync/
│       ├── __init__.py
│       └── project_files.py    # .claude/ file sync
│
├── scripts/
│   ├── setup_db.py             # Initialize database
│   ├── maintenance.py          # Run decay/consolidation
│   └── migrate.py              # Schema migrations
│
├── tests/
│   ├── __init__.py
│   ├── test_memory.py
│   ├── test_scoring.py
│   └── test_recall.py
│
└── data/
    └── backups/                # Database backups
```

---

## Configuration

### `config.yaml`

```yaml
database:
  host: localhost
  port: 5432
  name: claude_memory
  user: postgres
  password: ${POSTGRES_PASSWORD}

embeddings:
  provider: gemini
  model: text-embedding-004
  api_key: ${GEMINI_API_KEY}
  dimensions: 768

scoring:
  weights:
    importance: 0.3
    recency: 0.3
    frequency: 0.2
    utility: 0.2
  
  decay:
    global_half_life_days: null  # Never decays
    project_half_life_days: 90
    session_half_life_days: 14
  
  thresholds:
    archive_below: 0.1
    min_recall_relevance: 0.2

maintenance:
  consolidation_similarity: 0.95
  archive_after_days: 180  # For pruning

sync:
  project_file_path: .claude/MEMORY.md
  sync_interval_minutes: 60
  max_memories_in_file: 20

mcp:
  server_name: claude-memory
  version: "0.1.0"
```

---

## Build Phases

### Phase 1: Foundation (Week 1)
**Goal:** Database running, can store and retrieve memories

- [ ] Set up project structure
- [ ] Create `docker-compose.yml` with Postgres + pgvector
- [ ] Implement database schema (`scripts/setup_db.py`)
- [ ] Implement `storage/postgres.py` - connection and basic CRUD
- [ ] Implement `storage/models.py` - Pydantic models
- [ ] Implement `embeddings/gemini.py` - embedding generation
- [ ] Write basic tests

**Acceptance Criteria:**
- Can store a memory with embedding
- Can retrieve memories by ID
- Can perform vector similarity search

### Phase 2: Memory Manager (Week 2)
**Goal:** Core memory operations with scoring

- [ ] Implement `memory/manager.py` - store, recall, update operations
- [ ] Implement `memory/scoring.py` - relevance score calculation
- [ ] Implement access logging and utility feedback
- [ ] Add project and session management
- [ ] Write scoring tests

**Acceptance Criteria:**
- Memories have computed relevance scores
- Recall returns memories sorted by combined relevance + similarity
- Access count and utility score update correctly

### Phase 3: MCP Server (Week 3)
**Goal:** Working MCP server for Claude Code

- [ ] Implement `server/mcp_server.py` with FastMCP
- [ ] Implement all tools (store, recall, update, etc.)
- [ ] Implement resources (style guide, project context)
- [ ] Configure Claude Code to use the server
- [ ] Test end-to-end with real usage

**Acceptance Criteria:**
- Claude Code can connect to memory server
- Can store and recall memories through natural conversation
- Project context loads automatically

### Phase 4: Maintenance & Sync (Week 4)
**Goal:** Automated upkeep and project file sync

- [ ] Implement `memory/decay.py` - scheduled decay recalculation
- [ ] Implement `memory/consolidation.py` - merge similar memories
- [ ] Implement `sync/project_files.py` - generate .claude/MEMORY.md
- [ ] Create maintenance scripts with scheduling
- [ ] Add backup functionality

**Acceptance Criteria:**
- Relevance scores decay over time without access
- Similar memories get consolidated
- `.claude/MEMORY.md` reflects current project state

### Phase 5: Polish & Learn (Week 5+)
**Goal:** Ready for daily use, learning from real patterns

- [ ] Add session summarization (end-of-session AI summary)
- [ ] Implement memory conflict detection
- [ ] Add CLI for manual memory management
- [ ] Create dashboard/viewer (optional, could be simple CLI)
- [ ] Document patterns that work well
- [ ] Iterate based on actual usage

**Acceptance Criteria:**
- System runs reliably in daily use
- Can easily review and manage memories
- Clear patterns for what to store vs. let fade

---

## Future Extensions

**Multi-Client Support:**
- Same memory accessible from Claude Desktop, Web
- Requires MCP server exposed via network (careful with security)

**Digital Twin Integration:**
- Share PostgreSQL instance with digital twin
- Link memories to people and documents
- Cross-reference email/social context with coding memories

**Team/Shared Memory:**
- Project memories shareable with collaborators
- Conflict resolution for team edits

**Smarter Summarization:**
- Use Claude to generate session summaries
- Extract decisions and insights automatically
- Compress old sessions into distilled knowledge

**Memory Visualization:**
- Knowledge graph view of memory relationships
- Timeline of decisions and context
- Search and filter interface

---

## Key Learnings from Research (Applied)

1. **Three-tier architecture** - Global, Project, Session maps directly to the research finding that hierarchical memory outperforms flat storage

2. **Scoring system** - Combines recency, frequency, utility, importance - based on what works in production systems like Mem0 and mcp-memory-service

3. **Project-local files** - `.claude/MEMORY.md` provides always-visible context, avoiding the "search problem" for critical information

4. **Explicit decay rates by tier** - Session memories fade faster than project memories, which fade faster than global preferences

5. **Link relationships** - `supersedes`, `contradicts`, `relates_to` allow handling memory evolution without losing history

6. **Utility feedback loop** - Tracking whether recalled memories were actually useful improves scoring over time

7. **Consolidation over deletion** - Merge similar memories rather than losing information, archive rather than delete

8. **Human-readable sync** - The `.claude/MEMORY.md` file can be manually edited, providing transparency and control

---

## Getting Started

1. Clone/create the project structure
2. Copy `config.yaml.example` to `config.yaml` and fill in credentials
3. Run `docker-compose up -d` to start Postgres
4. Run `python scripts/setup_db.py` to create schema
5. Run the MCP server: `python -m src.server.mcp_server`
6. Configure Claude Code to use the server
7. Start coding and watch memories accumulate!

---

## Notes

- This is designed for single-user, local-first operation
- Security is minimal (trusted local environment)
- Performance optimizations can come later (HNSW index, caching)
- The scoring weights are starting points - tune based on real usage
