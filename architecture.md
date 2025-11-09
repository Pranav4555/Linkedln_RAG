# 🏗️ Persona Engine - Architecture Documentation

## Table of Contents
1. [System Overview](#system-overview)
2. [Why RAG?](#why-rag)
3. [Multi-Tenancy Design](#multi-tenancy-design)
4. [Service Model](#service-model)
5. [Data Flow](#data-flow)
6. [Component Details](#component-details)
7. [Design Decisions](#design-decisions)

---

## System Overview

**Persona Engine** is a production-ready RAG (Retrieval-Augmented Generation) system designed to replicate LinkedIn writing styles with high fidelity while maintaining ethical standards and brand safety.

### Core Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                     CLIENT LAYER                              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐          │
│  │ Streamlit   │  │ CLI Tool    │  │ API         │          │
│  │ UI          │  │             │  │ (Optional)  │          │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘          │
└─────────┼─────────────────┼─────────────────┼─────────────────┘
          │                 │                 │
          └─────────────────┼─────────────────┘
                            ▼
┌──────────────────────────────────────────────────────────────┐
│                   ORCHESTRATION LAYER                         │
│                    (pipeline.py)                              │
│  - Multi-tenant routing                                       │
│  - Request validation                                         │
│  - Error handling                                             │
└────────────────────┬──────────────────────────────────────────┘
                     │
        ┌────────────┼────────────┐
        │            │            │
        ▼            ▼            ▼
┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│  RETRIEVAL  │ │  GENERATION │ │   CHECKS    │
│   LAYER     │ │    LAYER    │ │    LAYER    │
│             │ │             │ │             │
│ • Query     │ │ • Prompt    │ │ • Plagiarism│
│   Builder   │ │   Assembly  │ │ • Brand     │
│ • Vector    │ │ • LLM Call  │ │   Safety    │
│   Search    │ │ • Memory    │ │ • Rubric    │
│ • MMR       │ │   Injection │ │             │
└─────────────┘ └─────────────┘ └─────────────┘
        │            │            │
        └────────────┼────────────┘
                     ▼
┌──────────────────────────────────────────────────────────────┐
│                     DATA LAYER                                │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │ FAISS Index  │  │ Corpus       │  │ Memory       │       │
│  │ (Vectors)    │  │ (JSONL)      │  │ (JSON)       │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
│                                                               │
│  Multi-tenant structure:                                      │
│  data/clients/{client_id}/{persona_id}/                      │
└──────────────────────────────────────────────────────────────┘
```

---

## Why RAG?

### The Problem with Static Prompts

Traditional approaches to style mimicry fail because:

```
❌ "Write like Steve Jobs" → Generic motivational text
❌ No grounding in actual phrasing, cadence, or rhetorical patterns
❌ Inconsistent across generations
❌ Hallucinates style elements ("Steve Jobs would say X" - untrue)
```

### How RAG Solves This

RAG provides **grounding** through retrieval:

1. **Style Grounding**
   - Retrieves actual phrases, sentence structures, transitions
   - LLM learns rhythm and patterns from real examples
   - No guessing about "what they would say"

2. **Fact Grounding**
   - Pulls verified examples, anecdotes from corpus
   - Reduces hallucinated details
   - Maintains factual accuracy

3. **Consistency**
   - Same retrieval mechanism = repeatable voice
   - Style patterns reinforced across generations
   - Measurably more consistent than no-RAG baseline

4. **Separation of Concerns**
   - Retrieval handles "what sounds like them"
   - LLM handles "what to say about the topic"
   - Clear division of responsibilities

### Empirical Evidence

Our ablation study shows:
- **+50% style similarity** (0.78 vs 0.52)
- **+283% persona pattern matches** (4.6 vs 1.2)
- **100% rubric compliance** vs 80% without RAG

---

## Multi-Tenancy Design

### Why Multi-Tenancy?

**Business Context**: IKF sells personas as a service to multiple clients. Each client may have multiple personas (CEO, CMO, etc.). We need:

- **Data isolation** - Client A can't access Client B's data
- **Scalability** - Support hundreds of personas
- **Privacy** - Sensitive corporate voice data protected
- **Flexibility** - Easy onboarding/offboarding

### Directory Structure

```
data/clients/
├── client_001/                  # Client: TechCorp Inc.
│   ├── persona_ceo_sarah/
│   │   ├── raw/
│   │   ├── corpus.jsonl
│   │   ├── corpus_metadata.json
│   │   ├── index.faiss
│   │   ├── index_meta.pkl
│   │   └── memory.json
│   └── persona_cmo_james/
│       └── ...
├── client_002/                  # Client: StartupXYZ
│   └── persona_founder_alice/
│       └── ...
└── client_003/
    └── ...
```

### Path Resolution

All operations use environment-driven paths:

```python
# .env
CLIENT_ID=client_001
PERSONA_ID=persona_ceo_sarah

# Code automatically resolves to:
base_path = f"data/clients/{CLIENT_ID}/{PERSONA_ID}"
corpus_path = f"{base_path}/corpus.jsonl"
index_path = f"{base_path}/index.faiss"
memory_path = f"{base_path}/memory.json"
```

### Benefits

1. **Horizontal Scaling** - Add new clients without code changes
2. **Access Control** - Easy to implement per-client permissions
3. **Data Privacy** - Physical isolation of client data
4. **Audit Trail** - Clear provenance per client/persona
5. **White-Label Ready** - Deploy separate instances per enterprise client

---

## Service Model

### Positioning: "Personas as a Service"

**IKF's Value Proposition**: We don't sell code, we sell **editorial consistency at scale**.

### Target Clients

1. **Enterprise Communications Teams**
   - Need: Consistent executive voice across dozens of ghostwriters
   - Pain: Inconsistent tone/style damages brand
   - Solution: Persona Engine ensures CEO's LinkedIn voice stays authentic

2. **PR/Marketing Agencies**
   - Need: Manage multiple client personas
   - Pain: Manual style guides don't scale
   - Solution: RAG-powered style enforcement

3. **Content Teams**
   - Need: Scale content production without losing voice
   - Pain: Hiring more writers = more style drift
   - Solution: Any writer can produce on-brand content

### Service Tiers

| Tier | Personas | Support | Custom Features |
|------|----------|---------|-----------------|
| **Starter** | 1-3 | Email | Standard templates |
| **Professional** | 4-10 | Priority email | Custom brand safety |
| **Enterprise** | Unlimited | Dedicated account manager | API access, custom integrations |

### Client Onboarding Flow

```
Week 1: Discovery
├─ Identify target personas
├─ Collect writing samples (5 posts)
├─ Obtain consent documentation
└─ Define brand guidelines

Week 2: Configuration
├─ Process corpus
├─ Build vector index
├─ Initialize memory patterns
└─ Configure brand safety

Week 2-3: Testing & Validation
├─ Generate test posts (5 topics)
├─ Run ablation study
├─ Client review & feedback
└─ Deliver style report

Week 3: Handoff
├─ Client training session
├─ Documentation delivery
├─ UI access provisioned
└─ Ongoing support begins
```

### Deliverables per Client

1. **Style Report** - 10-page analysis of persona's writing patterns
2. **Provenance Documentation** - Full audit trail of data sources
3. **Generated Samples** - 5 example posts across topics
4. **Ablation Study** - RAG vs. baseline comparison
5. **Brand Safety Guide** - Custom guardrails document
6. **Training Materials** - Video walkthrough + user guide

---

## Data Flow

### End-to-End Request Flow

```
1. USER INPUT
   ├─ Persona context: "Adam Grant, Organizational Psychologist"
   ├─ Company context: "B2B SaaS, 50 employees"
   └─ Topic bullets: ["Remote work", "Team trust", "Async comm"]

2. QUERY CONSTRUCTION
   └─ Build retrieval query: "remote work team trust async research-backed"

3. RETRIEVAL (FAISS)
   ├─ Embed query (all-MiniLM-L6-v2)
   ├─ Search index → top-20 candidates
   ├─ Apply MMR re-ranking (λ=0.6)
   └─ Return top-5 diverse chunks

4. MEMORY INJECTION
   ├─ Load persona memory.json
   ├─ Extract: opening_hooks, transitions, closings
   ├─ Add: preferred_hashtags, banned_phrases
   └─ Inject brand_safety rules

5. PROMPT ASSEMBLY
   ├─ System prompt (fixed guardrails)
   ├─ Retrieved chunks (style examples)
   ├─ Memory context (patterns, hashtags)
   ├─ User request (topic bullets)
   └─ Final prompt (~2000 tokens)

6. LLM GENERATION
   ├─ API call (GPT-4, temp=0.4)
   ├─ Max tokens: 350
   └─ Frequency penalty: 0.3

7. POST-GENERATION CHECKS
   ├─ Anti-plagiarism (25-word sliding window)
   ├─ Brand safety (banned phrases, prohibited topics)
   ├─ Rubric validation (emoji, hashtags, word count)
   └─ If violations → regenerate with stronger guardrails

8. OUTPUT PACKAGE
   ├─ Generated post text
   ├─ Retrieved snippets (with scores)
   ├─ Quality check results
   └─ Metadata (generation_time, model, temp)
```

---

## Component Details

### 1. Ingestion Pipeline (`src/ingest/`)

**Purpose**: Transform raw LinkedIn posts into structured, searchable chunks.

**Process**:
```python
Raw Post (.txt)
  → Clean (remove LinkedIn artifacts)
  → Chunk (paragraph-level with overlap)
  → Add Metadata (post_url, date, position)
  → Deduplicate (semantic similarity)
  → Output (corpus.jsonl)
```

**Key Design Decision**: Paragraph-level chunking preserves rhetorical flow better than sentence-level. LinkedIn posts already short (100-300 words), so paragraphs = natural semantic units.

### 2. Indexing System (`src/index/`)

**Purpose**: Convert text chunks into searchable vector representations.

**Stack**:
- **Embedding Model**: `sentence-transformers/all-MiniLM-L6-v2`
  - 384 dimensions (lightweight)
  - 22M parameters (fast on CPU)
  - Good semantic understanding for short text

- **Vector Store**: FAISS `IndexFlatL2`
  - Exact search (no approximation needed for ~20 chunks)
  - Simple, no tuning required
  - Fast enough for real-time retrieval

**Scaling Path**: For 1000+ personas, migrate to `IndexIVFFlat` or cloud vector DB (Pinecone, Weaviate).

### 3. Retrieval Engine (`src/retrieve/`)

**Purpose**: Find most stylistically relevant chunks for a given topic.

**Algorithm**:
```
1. Semantic Search
   - Embed query
   - FAISS cosine similarity
   - Retrieve top-20 candidates

2. MMR Re-ranking (Maximal Marginal Relevance)
   - Balance relevance vs. diversity
   - λ = 0.6 (favor relevance slightly)
   - Select 5 diverse chunks
   
3. Output
   - Sorted by MMR score
   - Include similarity scores
   - Attach metadata (post_url, date)
```

**Why MMR?**: Prevents retrieving 5 nearly-identical chunks. Ensures variety in style examples shown to LLM.

### 4. Memory System (`src/memory/`)

**Purpose**: Store learned style patterns and brand guidelines.

**Structure**:
```json
{
  "style_patterns": {
    "opening_hooks": ["Most people think...", ...],
    "transitions": ["But here's the thing:", ...],
    "closing_patterns": ["What's worked for you?", ...]
  },
  "preferred_hashtags": ["#Leadership", ...],
  "banned_phrases": ["synergy", "circle back", ...],
  "brand_safety": {
    "prohibited_topics": [...],
    "sensitive_topics_require_review": [...]
  }
}
```

**Evolution**: Manual seed → Semi-automatic extraction → Fully automatic pattern mining (future).

### 5. Generation Engine (`src/generate/`)

**Purpose**: Produce LinkedIn post using LLM + retrieved context.

**Configuration**:
- **Model**: GPT-4 (or Claude-3.5-Sonnet)
- **Temperature**: 0.4 (balance creativity vs. consistency)
- **Max Tokens**: 350 (~220 words + buffer)
- **Frequency Penalty**: 0.3 (reduce repetition)

**Prompt Structure**:
```
SYSTEM: You are a LinkedIn post generator...
        [Fixed guardrails: no emojis, max 4 hashtags, 120-220 words]

RETRIEVED EXAMPLES:
        [5 chunks showing actual persona style]

MEMORY:
        [Opening hooks, transitions, hashtags]

USER REQUEST:
        Write about: [bullets]
```

### 6. Checks Layer (`src/checks/`)

**Purpose**: Ensure generated content meets quality and safety standards.

**Checks**:

1. **Anti-Plagiarism** (`plagiarism.py`)
   - 25-word sliding window
   - Compare against retrieved chunks
   - Fail if exact match found

2. **Brand Safety** (`rubric.py`)
   - Banned phrase detection
   - Prohibited topic flagging
   - Sensitive topic review queue

3. **Rubric Validation** (`rubric.py`)
   - Emoji count (must be 0)
   - Hashtag count (max 4)
   - Word count (120-220)
   - First-person perspective

**Auto-Correction**: If checks fail, regenerate with stronger instructions.

---

## Design Decisions

### Why FAISS over Pinecone/Weaviate?

**Decision**: Use local FAISS for MVP.

**Rationale**:
- ✅ Small corpus (~20 chunks per persona)
- ✅ No latency from network calls
- ✅ No vendor lock-in
- ✅ Zero ongoing costs
- ✅ Easy local development

**Future**: Migrate to cloud vector DB when scaling to 100+ personas.

### Why Paragraph-Level Chunking?

**Decision**: Chunk by paragraphs (not sentences or fixed tokens).

**Rationale**:
- ✅ LinkedIn posts already short (paragraphs = natural units)
- ✅ Preserves rhetorical flow and argument structure
- ✅ Better style grounding than fragmented sentences

**Trade-off**: Larger chunks mean fewer total chunks, but higher quality per chunk.

### Why MMR over Simple Top-K?

**Decision**: Re-rank with MMR (Maximal Marginal Relevance).

**Rationale**:
- ✅ Prevents retrieving 5 near-duplicate chunks
- ✅ Ensures diversity in style examples
- ✅ LLM sees broader range of patterns

**Alternative Considered**: Cross-encoder re-ranking (better quality, but overkill for ~20 chunks).

### Why Skip BM25 for MVP?

**Decision**: Semantic search only (no hybrid BM25+embedding).

**Rationale**:
- ✅ Corpus too small for BM25 to add value
- ✅ LinkedIn posts use varied vocabulary (lexical matching weak)
- ✅ Embedding search alone sufficient for style retrieval

**Future**: Add BM25 if retrieval precision drops with larger corpus.

### Why Temperature 0.4?

**Decision**: Set generation temperature to 0.4.

**Rationale**:
- ✅ Low enough for consistent style
- ✅ High enough to avoid robotic repetition
- ✅ Tested empirically (0.3 too rigid, 0.5 too creative)

**Tuning**: Adjust per persona if needed (creative personas → 0.5, formal → 0.3).

### Why 5 Retrieved Chunks?

**Decision**: Retrieve exactly 5 chunks per generation.

**Rationale**:
- ✅ Enough diversity to show style range
- ✅ Fits in context window without overwhelming
- ✅ Empirically optimal (3 too few, 7 diminishing returns)

**Trade-off**: More chunks = more style grounding, but slower generation and higher token costs.

---

## Scalability Considerations

### Current Limits
- **Personas**: ~100 (limited by local storage)
- **Corpus per persona**: 3-6 posts (~20 chunks)
- **Concurrent requests**: 1 (Streamlit single-threaded)

### Scaling Path

**Phase 1: 100-500 Personas**
- ✅ Current architecture sufficient
- ✅ Add Redis caching for embeddings
- ✅ Batch index builds

**Phase 2: 500-5000 Personas**
- Migrate FAISS to cloud vector DB (Pinecone)
- Add FastAPI backend for concurrent requests
- Implement request queuing (Celery)

**Phase 3: Enterprise Scale**
- Kubernetes deployment
- Load balancing
- Multi-region replication
- A/B testing infrastructure

---

## Security & Privacy

### Data Protection
- Multi-tenant isolation (physical separation)
- No shared data across clients
- Encryption at rest (future)
- Audit logging (future)

### API Security (if implemented)
- API key authentication
- Rate limiting per client
- Request validation
- HTTPS only

### Consent Management
- Written consent required
- Consent date tracked in metadata
- Right to deletion honored
- Data retention policies enforced

---

## Monitoring & Observability

### Key Metrics (Future)
- Generation latency (p50, p95, p99)
- Retrieval quality (precision@5)
- Style similarity score (per generation)
- Plagiarism check pass rate
- Brand safety violation rate
- Client satisfaction scores

### Logging
- All generations logged with metadata
- Retrieval results stored
- Failed checks recorded
- Client feedback tracked

---

## Future Enhancements

### Planned
1. **Cross-encoder re-ranking** (improve retrieval quality)
2. **Automatic pattern extraction** (reduce manual seeding)
3. **Multi-language support** (Spanish, French, etc.)
4. **Tone adjustment** (dial formality up/down)
5. **A/B testing framework** (optimize prompts)

### Under Consideration
1. **Image generation** (persona-styled visuals)
2. **Video script generation** (extend to multimedia)
3. **Email/blog adaptation** (beyond LinkedIn)
4. **Real-time feedback loop** (learn from user edits)

---

## Conclusion

Persona Engine's architecture balances:
- **Quality**: RAG-grounded generation > generic prompts
- **Scalability**: Multi-tenant design ready for growth
- **Ethics**: Consent, provenance, and brand safety baked in
- **Service**: Designed for client onboarding, not just tech demo

This positions IKF to sell personas as a **reliable, scalable, ethical service**—not just a cool demo.