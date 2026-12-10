# AI Financial Planner — Agentic RAG System (LangChain + LangGraph)

A personal-finance assistant that combines **multi-agent financial planning** with an
**Agentic Retrieval-Augmented Generation (RAG) advisor**. Users upload bank statements to
create a savings-goal plan, track weekly progress, and chat with an advisor that:

* **routes** every request (knowledge question / personal-data question / hybrid / plan change / chit-chat / out-of-scope),
* **retrieves** from a vector store (curated finance knowledge base + the user's own plan data),
* **grades and self-corrects** (rewrites the query and re-retrieves, regenerates hallucinated answers) with retry limits,
* **pauses for humans** (clarification before retrieval, reviewer approval before delivery, approval before modifying stored data) using LangGraph checkpointing + `interrupt()`,
* **shows all of this live** in a React UI (routing badge, workflow map, step-by-step trace, pause/resume panels).

---

## 1. How the project meets the course requirements

| Requirement | Where it is implemented |
|---|---|
| Custom domain & knowledge base in a vector store | Personal finance. 12 curated documents in `backend/rag/knowledge_base/` → chunked & embedded into **Chroma** (`rag/ingestion.py`). Each user's plan, analyses, goal plan, weekly reports and transactions are indexed into a second collection (`rag/user_data_indexer.py`). |
| Conditional routing on input (intent, complexity, data source) | `router` node (`agentic/nodes.py`) + `route_after_router` conditional edge (`agentic/edges.py`). Six routes; complex / multi-source questions go through a `decompose` node; personal routes require a selected plan. |
| Iterative feedback & self-correction loop with max retries | `grade_documents` → `rewrite_query` → `retrieve` loop (`MAX_RETRIEVAL_RETRIES`) and `evaluate_answer` → `generate` / `rewrite_query` loop (`MAX_GENERATION_RETRIES`, groundedness + relevance thresholds). |
| HITL with checkpointing and interrupts | `clarify`, `human_review`, `approve_action` nodes call `langgraph.types.interrupt()`. State is persisted by a **SQLite checkpointer** (`agentic/graph.py`); runs are resumed with `Command(resume=...)`. |
| UI showing routing, refinement steps, HITL pause/resume | `frontend/src/pages/AdvisorChat.jsx` + `components/advisor/*` (Server-Sent Events stream every node as it finishes). |
| Modular code: ingestion / state / nodes / edges / prompts / UI | `rag/`, `agentic/state.py`, `agentic/nodes.py`, `agentic/edges.py`, `agentic/prompts.py`, `frontend/` |
| README, `.env.example`, sample queries | This file, `backend/.env.example`, section 6 |
| Evaluation (relevance, faithfulness, groundedness, latency per route) | `backend/evaluation/run_eval.py` + `eval_dataset.json` |

---

## 2. Architecture

### 2.1 System overview

```mermaid
flowchart LR
    subgraph UI["React + Vite frontend"]
        P[Create plan / Track progress pages]
        A[AI Advisor page<br/>trace · workflow map · HITL panels]
    end

    subgraph API["FastAPI backend"]
        R1[/plan routes/]
        R2[/advisor routes<br/>JSON + SSE/]
        W1[Plan workflow<br/>LangGraph multi-agent]
        W2[Track workflow<br/>LangGraph multi-agent]
        G[Agentic RAG graph<br/>LangGraph + checkpointer]
    end

    subgraph DATA["Storage"]
        PG[(PostgreSQL<br/>plans · analyses · reports)]
        VS[(Chroma vector store<br/>finance_knowledge<br/>user_financial_data)]
        CK[(SQLite<br/>graph checkpoints)]
        KB[[Markdown knowledge base]]
    end

    LLM{{Groq LLMs<br/>Llama 3.3 70B / 3.1 8B}}
    EMB{{Sentence-Transformers<br/>all-MiniLM-L6-v2}}

    P --> R1 --> W1 & W2
    A <--> R2 --> G
    W1 & W2 --> PG
    W1 & W2 -- index_plan_data --> VS
    KB -- ingestion --> VS
    G --> VS & PG & CK
    W1 & W2 & G --> LLM
    VS --- EMB
```

### 2.2 Agentic RAG workflow (LangGraph)

```mermaid
flowchart TD
    START([START]) --> router{router<br/>intent · complexity · data source}

    router -- ambiguous / plan needed --> clarify[[clarify<br/>⏸ HITL interrupt]]
    clarify --> router
    router -- general_chat --> chat[general_chat]
    router -- out_of_scope --> oos[out_of_scope]
    router -- plan_action --> propose[propose_action]
    router -- complex or hybrid --> decompose[decompose]
    router -- simple RAG --> retrieve[retrieve]

    decompose --> retrieve
    retrieve --> grade{grade_documents}
    grade -- not enough relevant docs<br/>& retries left --> rewrite[rewrite_query]
    rewrite --> retrieve
    grade -- enough docs / budget spent --> generate[generate]

    generate --> evaluate{evaluate_answer<br/>groundedness · relevance}
    evaluate -- hallucination & retries left --> generate
    evaluate -- incomplete & retries left --> rewrite
    evaluate -- review needed --> review[[human_review<br/>⏸ HITL interrupt]]
    evaluate -- passed --> finalize

    review -- reject + feedback --> generate
    review -- approve / edit --> finalize

    propose -- valid change --> approve[[approve_action<br/>⏸ HITL interrupt]]
    propose -- invalid --> finalize
    approve -- approved --> apply[apply_action<br/>DB update + re-index]
    approve -- rejected --> finalize
    apply --> finalize

    chat --> finalize
    oos --> finalize
    finalize([finalize]) --> END([END])

    classDef hitl fill:#fff3cd,stroke:#fd7e14,stroke-width:2px;
    classDef loop fill:#fde8e8,stroke:#dc3545;
    class clarify,review,approve hitl;
    class rewrite,evaluate,grade loop;
```

You can regenerate the exact graph from code with `python -m agentic.graph` (prints Mermaid) or
`GET /advisor/graph`.

### 2.3 Graph state schema (`agentic/state.py`)

| Group | Fields |
|---|---|
| Input | `question`, `plan_id`, `review_mode` (`always`/`auto`/`off`), `chat_history` |
| Routing | `effective_question`, `route`, `data_source`, `complexity`, `route_reason`, `needs_clarification`, `clarification_question`, `clarification_needs_plan`, `clarification_count` |
| Retrieval loop | `sub_queries`, `search_query`, `query_history`, `documents`, `relevant_documents`, `retrieval_attempts`, `retrieval_feedback` |
| Generation loop | `generation`, `generation_attempts`, `evaluation`, `eval_feedback`, `quality_passed` |
| HITL | `review_decision`, `reviewer_feedback`, `review_rounds`, `pending_action`, `action_result` |
| Output | `final_answer`, `status`, `trace` (append-only reducer: one entry per executed node) |

All values are JSON-serialisable so the checkpointer can persist the run while it waits for a human.

### 2.4 Routes

| Route | Example | Data source | Path |
|---|---|---|---|
| `knowledge_query` | "What is the 50/30/20 rule?" | knowledge base | retrieve → grade → generate → evaluate |
| `personal_data_query` | "How much did I spend on food?" | user plan data (filtered by `plan_id`) | same, scoped to the plan |
| `hybrid_query` | "Based on my spending, how can I reach my goal faster?" | both | decompose → multi-query retrieve → … |
| `plan_action` | "Change my monthly savings target to 1500" | user plan data | propose → **approval interrupt** → apply |
| `general_chat` | "Hi, what can you do?" | none | direct reply |
| `out_of_scope` | "Write a Python sort function" | none | polite refusal |

### 2.5 Human-in-the-loop points

| Interrupt | When | Resume payload |
|---|---|---|
| `clarification` (node `clarify`) | Request is ambiguous, or needs personal data but no plan is selected — **before retrieval** | `{"answer": "...", "plan_id": "..."}` |
| `answer_review` (node `human_review`) | `review_mode=always`, or `auto` and the evaluator failed after retries, or a previous draft was rejected — **before final delivery** | `{"action": "approve"}` · `{"action": "edit", "edited_answer": "..."}` · `{"action": "reject", "feedback": "..."}` |
| `action_approval` (node `approve_action`) | Every plan modification — **before a sensitive write** (always on) | `{"approved": true, "new_value": "optional override"}` / `{"approved": false}` |

---

## 3. Repository layout

```
agentic-financial-rag/
├── backend/
│   ├── main.py                    # FastAPI app (lifespan builds the KB on first start)
│   ├── init_db.py                 # creates tables + demo user
│   ├── requirements.txt
│   ├── .env.example
│   ├── core/config.py             # all settings from environment variables
│   ├── api/
│   │   ├── plan_routes.py         # /set-plan, /track-progress, /plans ...
│   │   └── advisor_routes.py      # /advisor/chat, /advisor/resume, SSE streams, /advisor/graph
│   ├── agentic/                   # ── Agentic RAG graph ──
│   │   ├── state.py               # graph state schema
│   │   ├── schemas.py             # structured LLM outputs (Pydantic)
│   │   ├── prompts.py             # every prompt in one place
│   │   ├── nodes.py               # node functions (+ @traced for the UI trace)
│   │   ├── edges.py               # conditional edges (pure, unit-tested)
│   │   ├── graph.py               # graph assembly + checkpointer
│   │   └── service.py             # run / resume / stream helpers
│   ├── rag/                       # ── Ingestion & retrieval ──
│   │   ├── knowledge_base/*.md    # curated finance documents
│   │   ├── ingestion.py           # load → split → embed → Chroma
│   │   ├── user_data_indexer.py   # Postgres plan data → documents → Chroma
│   │   ├── vectorstore.py         # embeddings + Chroma factories
│   │   └── retriever.py
│   ├── graph/                     # original multi-agent plan / tracking workflows
│   ├── agents/                    # financial analysis, goal planner, tracking agents
│   ├── database/                  # SQLAlchemy models + repositories
│   ├── services/                  # LLM service, CSV parsing/validation, file storage
│   ├── models/                    # Pydantic models for the planning agents
│   ├── evaluation/                # eval dataset + run_eval.py
│   └── tests/                     # pytest (edges + full graph with a fake LLM)
├── frontend/
│   └── src/
│       ├── pages/AdvisorChat.jsx  # agentic advisor UI
│       ├── components/advisor/    # WorkflowMap, TraceTimeline, HitlPanel, RunSummary
│       └── services/advisorApi.js # SSE client
└── sample_data/                   # example bank statement / transaction CSVs
```

---

## 4. Setup

### Prerequisites
* Python **3.11+**
* Node.js **20+**
* PostgreSQL **14+**
* A free Groq API key — <https://console.groq.com/keys>

### 4.1 Database
```sql
CREATE DATABASE financial_assistant;
```

### 4.2 Backend
```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate      macOS/Linux: source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env        # then edit GROQ_API_KEY and DB_* values
python init_db.py           # tables + demo user
python -m rag.ingestion     # build the knowledge-base vector store (first run downloads the embedding model)
uvicorn main:app --reload   # http://127.0.0.1:8000  (docs at /docs)
```

> The knowledge base is also built automatically on first start if the collection is empty.
> After creating plans, `python -m rag.ingestion --plans` (or the **Re-index** button in the UI)
> re-indexes all plan data. New plans / weekly reports are indexed automatically.

### 4.3 Frontend
```bash
cd frontend
npm install
cp .env.example .env        # optional: VITE_API_BASE_URL (default http://127.0.0.1:8000)
npm run dev                 # http://localhost:5173
```

### 4.4 Create demo data
1. Open **Create Plan**, upload `sample_data/bank_statement_initial2.csv` and
   `sample_data/transaction_history_initial2.csv` (e.g. goal "Buy a car", target 20000).
2. Open the plan → **Track progress** with the `*_week1_july_partial_2026.csv` files.
3. Open **🤖 AI Advisor**, select the plan, and try the sample queries.

---

## 5. Configuration (`backend/.env`)

| Variable | Default | Purpose |
|---|---|---|
| `GROQ_API_KEY` | – | LLM access |
| `LLM_MODEL` / `FAST_LLM_MODEL` | `llama-3.3-70b-versatile` / `llama-3.1-8b-instant` | generation & evaluation / routing, grading, rewriting |
| `EMBEDDING_PROVIDER`, `EMBEDDING_MODEL` | `huggingface`, `all-MiniLM-L6-v2` | local embeddings (no API key) |
| `RETRIEVAL_K`, `CHUNK_SIZE`, `CHUNK_OVERLAP` | 4, 800, 120 | retrieval & chunking |
| `MAX_RETRIEVAL_RETRIES` | 2 | max query rewrites |
| `MAX_GENERATION_RETRIES` | 2 | max regenerations |
| `GROUNDEDNESS_THRESHOLD`, `RELEVANCE_THRESHOLD` | 0.7, 0.7 | evaluator pass criteria |
| `DEFAULT_REVIEW_MODE` | `auto` | `always` / `auto` / `off` answer review |
| `CHECKPOINTER` | `sqlite` | `sqlite` (survives restarts) or `memory` |

---

## 6. Sample queries (one per branch)

Select a plan in the UI for the personal / hybrid / action examples.

| # | Query | Expected route & behaviour |
|---|---|---|
| 1 | `What is the 50/30/20 budgeting rule?` | **knowledge_query** → retrieve → grade → generate → evaluate → answer with `[S1]` citations |
| 2 | `How many months should my emergency fund cover, and should it be invested?` | **knowledge_query**, *complex* → `decompose` into sub-queries |
| 3 | `How much did I spend on food in my baseline analysis?` | **personal_data_query** → retrieval filtered by `plan_id` |
| 4 | `Based on my spending, how can I reach my goal faster?` | **hybrid_query** → decompose → retrieve from KB **and** plan data |
| 5 | `How much did I spend on food?` *(with no plan selected)* | ⏸ **clarification interrupt** asks which plan → resumes → router → retrieve |
| 6 | `help me with money` | ⏸ **clarification interrupt** (ambiguous) → answer e.g. "I want to start a budget" |
| 7 | `Change my monthly savings target to 1500` | **plan_action** → ⏸ **action_approval interrupt** showing current vs. new value → approve → DB update + re-index |
| 8 | Any RAG question with *Answer review = Always* | ⏸ **answer_review interrupt** → Approve / Edit / Reject-with-feedback (reject loops back to `generate`) |
| 9 | `What is the tax rate on savings interest in Egypt, and how is goal progress calculated?` | The tax part isn't in the KB → grader reports missing info → **rewrite_query → re-retrieve** loop (×n on the map); the answer covers goal progress and says the tax information is not available |
| 10 | `Hi! What can you help me with?` | **general_chat** (no retrieval) |
| 11 | `Write me a Python function that sorts a list` | **out_of_scope** (no retrieval, polite refusal) |

The right-hand panel shows: the chosen route and data source, the workflow map (loops show `×n`),
every step with timing, query refinements, groundedness / relevance scores, and an orange pulsing
node while the graph is paused.

### API example (without the UI)
```bash
# start
curl -s -X POST http://127.0.0.1:8000/advisor/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "Change my monthly savings target to 1500", "plan_id": "<PLAN_UUID>"}'
# -> {"status": "interrupted", "interrupt": {"type": "action_approval", ...}, "thread_id": "..."}

# resume
curl -s -X POST http://127.0.0.1:8000/advisor/resume \
  -H "Content-Type: application/json" \
  -d '{"thread_id": "<THREAD_ID>", "resume": {"approved": true}}'
```

---

## 7. Evaluation

```bash
cd backend
python -m evaluation.run_eval                          # KB, routing, chat, out-of-scope items
python -m evaluation.run_eval --plan-id <PLAN_UUID>    # + personal / hybrid / action items

# Ablation: single-pass RAG (no self-correction) for comparison
MAX_RETRIEVAL_RETRIES=0 MAX_GENERATION_RETRIES=0 python -m evaluation.run_eval --tag single_pass
```

Outputs in `backend/evaluation/results/<tag>/`: `eval_results.csv`, `summary.json`, `summary.md`,
`latency_by_route.png`, `quality_metrics.png`.

| Metric | Meaning |
|---|---|
| routing_accuracy | predicted route = expected route |
| retrieval_hit_rate / MRR | expected KB document appears among retrieved chunks / its reciprocal rank |
| context_precision | share of retrieved chunks the grader judged relevant |
| groundedness, answer_relevance | in-graph evaluator scores of the final answer |
| faithfulness_judge | independent judge: supported claims ÷ all claims |
| retrieval_retry_rate, regeneration_rate, hitl_pause_rate | how often each loop / interrupt fired |
| latency_by_route_ms | mean, p50, p95 per routing path |

HITL pauses are auto-answered during evaluation (plan changes are always **rejected**, so evaluation never modifies data).

### Tests
```bash
cd backend
pytest -q          # edge logic + full graph runs with a fake LLM (routing, both loops, interrupt/resume)
```

---

## 8. Team workflow (GitHub policy)

Every member must commit from their **own GitHub account** — grades are based on commit history and PRs.

Suggested ownership (4 members — merge rows for 3):

| Member | Area | Main files |
|---|---|---|
| A | Ingestion & vector store, knowledge base content | `rag/*`, `rag/knowledge_base/*` |
| B | Graph state, routing, edges, prompts | `agentic/state.py`, `edges.py`, `prompts.py`, `schemas.py`, router/clarify nodes |
| C | Self-correction loops, HITL, checkpointing, API | grade/rewrite/generate/evaluate/review/action nodes, `graph.py`, `service.py`, `api/advisor_routes.py` |
| D | React UI, evaluation & report figures | `frontend/src/pages/AdvisorChat.jsx`, `components/advisor/*`, `evaluation/*` |

Workflow: create a branch per feature (`feat/router`, `feat/hitl-review`, …) → push → open a pull request →
at least one teammate reviews → merge to `main`. Never commit `backend/.env`.

---

## 9. Limitations & future work

* LLM-as-judge metrics share biases with the generator; a small human-labelled set would strengthen the evaluation.
* The knowledge base is small and general (not country-specific tax or banking rules).
* Single demo user (no authentication); the plan selector stands in for user scoping.
* Groq free-tier rate limits can add latency on the loop-heavy paths.
* Future: hybrid BM25 + vector retrieval with re-ranking, per-user auth, streaming tokens, multilingual (Arabic) support, a Postgres checkpointer for multi-instance deployment.

> Educational project — the assistant gives general guidance, not licensed financial advice.
