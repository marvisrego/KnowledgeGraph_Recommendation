# Agentic GraphRAG Career Intelligence Platform

An evidence-led career-advising system for the thesis project. It combines an integrated O*NET/ESCO knowledge graph, train-only empirical career transitions, Qdrant semantic retrieval, LangGraph agent orchestration, and graph-grounded LLM generation.

The existing deployment is served from [Vercel](https://knowledge-graph-recommendation.vercel.app/); the FastAPI version in this checkout is prepared for Render but has not yet been deployed there. Its authoritative data stores are Neo4j AuraDB (knowledge graph) and Qdrant Cloud (role vectors); raw source data and generated local stores are not deployed.

## Capabilities

- Recommends career roles from semantic, structural, and empirical-transition evidence.
- Extracts a current role, owned skills, and goal from conversational context.
- Scores qualification, skill gaps, transition effort, transferable skills, and estimated upskilling time.
- Produces phased learning plans and real Coursera search results.
- Checks generated role/skill references against graph entities and returns typed evidence paths.
- Exposes LightGBM-predicted links as explicitly virtual evidence; it never writes them back as observed graph relationships.

## Historical data-layer snapshot

These counts describe the previous databases, not the replacement databases. Verify the new stores after the rebuild before relying on these numbers.

| Resource | Validated state |
| --- | --- |
| Neo4j AuraDB | 19,241 nodes and 240,906 relationships |
| Qdrant Cloud | 3,932 role vectors, 3,072 dimensions, cosine distance |
| Empirical transitions | 18,907 support-filtered, train-only `TRANSITIONS_TO` edges |
| Runtime | AuraDB, Qdrant, transition smoothing, and link prediction loaded successfully on 2026-09-12 |

AuraDB may be paused by its provider. If `/api/status` reports `graph_loaded: false`, resume the instance, wait for it to become available, then retry the endpoint.

## System architecture

```text
Browser (React 19 / Vite)
  | GET /api/status, POST /api/chat, GET /api/graph-data
  v
FastAPI application (app.py -> career_kg_web.py)
  | lazy, lock-protected resource loading
  +-------------------------+-------------------------+
  |                         |                         |
  v                         v                         v
Neo4j AuraDB          Qdrant Cloud              Portable LP model
typed MultiDiGraph    role-vector retrieval     JSON + NumPy inference
NetworkX snapshot     Azure embedding queries   virtual edges only
  |                         |                         |
  +-------------------------+-------------------------+
                            |
                            v
             LangGraph workflow or compatibility pipeline
                            |
                            v
            Structured career recommendation response
```

`career_kg_web.py` reads the graph from AuraDB, exposes Qdrant through the retrieval adapter, and caches those read-only resources per process. The committed React production bundle lives in `public_react/` and is served by FastAPI. HTML entry points have `Cache-Control: no-store` to prevent cached HTML from referencing obsolete hashed assets; JavaScript and CSS retain conditional caching.

### Data lifecycle

```text
O*NET + ESCO + Karrierewege training split
  -> typed graph build and quality controls
  -> enrichment and train-only transitions
  -> role embeddings and Qdrant collection
  -> held-out validation/test evaluation
  -> Neo4j AuraDB upload and round-trip validation
  -> FastAPI runtime: Aura snapshot + Qdrant retrieval + agents
```

The rebuild validates allowed node/edge types, normalized labels, finite weights, no self/duplicate/held-out transition evidence, cloud counts, representative Cypher queries, deterministic vector retrieval, and similarity search. `Data/` is ignored but retained locally because it is required for a reproducible full rebuild. Local `graph/` and `index/` runtime stores are not authoritative and are excluded from Vercel.

## AI agent workflow

When `USE_LANGGRAPH=true` (the default in `config.py`), `/api/chat` runs `agents/graph.py`:

```text
Full context
intent -> retrieval -> ranking -> qualification -> traversal -> effort
       -> skill gap -> courses -> learning plan -> generation
       -> faithfulness -> explanation -> response

Partial context
intent -> retrieval -> ranking -> qualification -> traversal -> explore -> response
```

The partial route deliberately stops before effort, learning-plan generation, LLM generation, faithfulness, and explanations, so it does not present a complete path without enough user context. `USE_LANGGRAPH=false` selects the maintained compatibility pipeline in `src/inference_pipeline.py`.

| Agent / stage | Responsibility |
| --- | --- |
| Intent | Extracts user type, current role, owned skills, goal, and context sufficiency. |
| Retrieval | Combines Qdrant vectors, observed/smoothed transitions, skill overlap, and LP coverage backfill. |
| Ranking | Applies Cohere reranking and role-aware evidence. |
| Qualification | Calculates the IDF-weighted share of essential skills already owned. |
| Traversal | Builds bounded role, requirement, and transition triples. |
| Effort | Calculates Transition Effort Score (TES) and upskill-time range. |
| Skill gap | Identifies priority skills, quick wins, and blockers. |
| Courses / learning plan | Retrieves course results and groups them into phased plans. |
| Generation | Produces concise guidance grounded in retrieved graph labels. |
| Faithfulness | Checks extracted entities for graph match and bounded reachability. |
| Explanation | Returns typed provenance paths for recommendations. |

## Retrieval, ranking, and provenance

The hybrid retriever uses distinct sources rather than a single score:

1. Qdrant returns semantically related roles for the embedded query.
2. Direct `TRANSITIONS_TO` evidence and embedding-smoothed distributions add plausible destinations for a resolved current role.
3. IDF-weighted role-requirement overlap adds graph-structural candidates.
4. Reciprocal-rank fusion combines the primary sources.
5. LightGBM is appended only as missing-edge coverage backfill. Its `predicted_transition` evidence remains request-local and is never persisted to AuraDB.
6. Cohere reranking, qualification, graph traversal, TES, and skill-gap analysis form the response payload.

`src/transition_policy.py` is the shared leakage guard. Only Karrierewege `TRANSITIONS_TO` edges with `split=train` (or legacy edges with no split marker) may influence smoothing, traversal, TES, explanations, LP indexing/training, or evaluation. Explicit validation/test edges are excluded.

### Transition Effort Score

Higher TES means a more demanding transition:

```text
TES = 0.35 * skill-gap magnitude
    + 0.15 * ISCO domain distance
    + 0.25 * (1 - empirical support)
    + 0.25 * (1 - skill transferability)
```

TES returns low, moderate, or high bands and an estimated week range. Role-relevant requirements are used so optional generic skills do not distort technical-role effort scores.

### Graph-provenance faithfulness

After generation, `src/faithfulness.py` extracts cited role/skill candidates, matches normalized labels to graph entities, and runs bounded reachability from the retrieved anchor roles. The response includes `score`, matched entities, unmatched entities, unreachable entities, and typed explanation chains. It is a post-generation grounding signal, not complete factual verification of prose.

## Evaluation evidence

The transition ranker was selected on validation data and evaluated once on the held-out test split. Validation and test transitions are not runtime evidence.

| Held-out test method | Hits@1 | Hits@3 | Hits@5 | Hits@10 | MRR | Source coverage |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct train-edge baseline | 0.1478 | 0.2850 | 0.3702 | 0.5014 | 0.2591 | 0.7389 |
| Accepted embedding-smoothed ranker | **0.1483** | **0.2857** | **0.3723** | **0.5059** | **0.2618** | **1.0000** |

The accepted production ranker is the semantic smoother: its top-K gains are modest, but source-role coverage rises from 73.9% to 100%.

### Sequential-ranking research status (2026-09-15)

The primary offline task is leakage-safe, person-disjoint next-occupation
ranking over all 3,039 live ESCO occupations, with the current role excluded.
Only Karrierewege training trajectories supply transition evidence. The
strongest completed neural result is a causal Transformer with a learned
occupation-ID residual, pretrained on JobHop v2 training records and
fine-tuned only on Karrierewege training data.

| Evaluation split / method | MRR | Hits@1 | Hits@3 | Hits@5 | Hits@10 | Coverage |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Validation: selected ID-residual causal Transformer, seed 41 | 0.3103 | 0.1899 | 0.3460 | 0.4342 | 0.5641 | 1.0000 |
| Validation: checksum-frozen fusion, seed 41 | 0.3125 | 0.1920 | 0.3512 | 0.4360 | 0.5658 | 1.0000 |
| Held-out test: checksum-frozen fusion, seed 41 | **0.3134** | **0.1942** | **0.3512** | **0.4356** | **0.5648** | **1.0000** |
| Held-out test: accepted semantic smoother | 0.2618 | 0.1483 | 0.2857 | 0.3723 | 0.5059 | 1.0000 |

Four completed validation seeds (`17, 29, 41, 53`) were selected by MRR, then
Hits@5, then Hits@10. Seed 41 won (MRR 0.310251); the MRR standard deviation
was 0.000113. The planned fifth seed was stopped before completion at the
user's direction, so this is explicitly a four-seed stability record. Fusion
weights were selected and checksum-bound on validation before seed 41's test
was read. The paired person-bootstrap 95% interval for the test Hits@10 gain
over the smoother is `[0.05702, 0.06077]`; the MRR-gain interval is
`[0.05025, 0.05292]`.

This is a substantial held-out improvement, but not a production promotion:
the final 56.48% Hits@10 remains below the requested 60-65% target. Seed 17's
earlier standalone test remains a diagnostic only because it was observed
before the multi-seed selection. `SEQUENTIAL_RANKING_ENABLED` remains `false`;
the semantic smoother continues to be deployed.

JobHop's person-level source fields are intentionally not copied into the
Karrierewege benchmark or runtime. A separate JobHop feature-aware benchmark
reached Hits@10 0.3189 and MRR 0.1614, so it is not a credible route to the
primary target and is not fused with Karrierewege results.

| Link-prediction evidence | Result | Interpretation |
| --- | --- | --- |
| Five-fold classification CV | AUC 0.9344; AP 0.8186 | Useful classification signal. |
| Standalone held-out transition ranking | Hits@5 0.0274; Hits@10 0.0447; MRR 0.0182 | Not promoted as an equal-weight top-K ranker. |
| Successful cloud-training run | AUC 0.883507; AP 0.702902; Hits@5 0.911111; MRR 0.797201 | Source-grouped sampled-negative gates; not comparable with the official held-out test. |

```powershell
# Deterministic offline tests
.\.venv\Scripts\python.exe -m unittest discover -s tests -q

# Held-out and diagnostic evaluation
.\.venv\Scripts\python.exe evaluation/evaluate_karrierewege.py
.\.venv\Scripts\python.exe evaluation/evaluate_retrieval_strategies.py
.\.venv\Scripts\python.exe evaluation/evaluate_transition_ranker.py
.\.venv\Scripts\python.exe evaluation/pipeline_ablation.py
```

## API

| Endpoint | Method | Purpose |
| --- | --- | --- |
| `/` | GET | React career-advisor application. |
| `/graph` | GET | Interactive graph viewer. |
| `/api/status` | GET | Lazy-loads dependencies and reports graph/vector/model readiness. |
| `/api/chat` | POST | Accepts `{"messages": [{"role": "user", "content": "..."}]}` and returns structured guidance. |
| `/api/graph-data` | GET | Returns a bounded graph-viewer sample and aggregate graph statistics. |

Chat responses can contain narrative text, path/explore data, evidence, faithfulness, explanations, skill-gap analysis, learning plan, courses, and metadata. The frontend normalizes supported legacy/current response shapes at its API boundary.

## Local setup

Prerequisites: Python 3.13, Node.js/npm, and credentials for the model, AuraDB, and Qdrant services. In PowerShell, use `npm.cmd` when `npm` is blocked.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

Set-Location frontend
npm.cmd install
npm.cmd run build
Set-Location ..

.\.venv\Scripts\python.exe career_kg_web.py
```

Open `http://127.0.0.1:8001`. For frontend hot reload, run `npm.cmd run dev` from `frontend/` while FastAPI runs on port 8001.

Create an uncommitted `.env` file; never commit or print credentials.

| Required group | Variables |
| --- | --- |
| Chat | `CHAT_MODEL_API_KEY`, `CHAT_MODEL_ENDPOINT`, `CHAT_MODEL` |
| Embeddings | `EMBED_MODEL_API_KEY`, `EMBED_MODEL_ENDPOINT`, `EMBED_MODEL` |
| Reranking | `COHERE_RERANK_API_KEY`, `COHERE_RERANK_ENDPOINT`, `COHERE_RERANK_MODEL` |
| Neo4j AuraDB | `NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD`, `AURA_INSTANCEID`, optional `NEO4J_DATABASE` and `AURA_INSTANCENAME` |
| Qdrant Cloud | `VECTOR_ENDPOINT`, `VECTOR_PASS`, optional `collection_name` (default: `career_roles`) |

`AURA_INSTANCEID` supplies the graph ID for both stores. Set `KG_ID` if existing data uses a different graph ID. `AURA_INSTANCENAME` is descriptive metadata. Existing environments can still use `KG_URI`, `KG_USER`, `KG_PASS`, and `QDRANT_COLLECTION` as fallbacks.

Feature flags include `USE_LANGGRAPH`, `TRANSITION_SMOOTHING_ENABLED`, `LINK_PREDICTION_ENABLED`, and `SEQUENTIAL_RANKING_ENABLED`. The sequential flag is currently `false` pending the documented promotion gate. See `config.py` for all defaults, limits, and TES weights.

## Verification

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
.\.venv\Scripts\python.exe -m compileall -q src agents evaluation career_kg_web.py app.py
.\.venv\Scripts\python.exe -m pip check

Set-Location frontend
npm.cmd run build
npm.cmd run lint
Set-Location ..

git diff --check
curl.exe --silent --show-error http://127.0.0.1:8001/health
```

The known `react(set-state-in-effect)` warning in `PipelineIndicator.tsx` is pre-existing and non-blocking when lint otherwise succeeds.

## Cloud rebuild

`rebuild_databases.py` is an administration command, not an application-startup step. A full run clears and recreates the dedicated AuraDB graph and Qdrant collection only after preparation, held-out evaluation, and cloud connectivity validation pass.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-research.txt

# Safe: prepares and evaluates without cloud mutation.
.\.venv\Scripts\python.exe rebuild_databases.py --dry-run

# Publish a completed preparation into the dedicated stores with upserts.
.\.venv\Scripts\python.exe rebuild_databases.py --publish-prepared --populate

# Destructive: intentionally replaces both cloud stores.
.\.venv\Scripts\python.exe rebuild_databases.py
```

Redacted preparation and rebuild reports are written under `artifacts/cloud_rebuild/`.
Use the same `--output-dir` for preparation and publication if you override the default. For NVIDIA Nemotron 3.5 Embed 8B, set `EMBED_MODEL=Nemotron-3.5-Embed-8B-BF16`, `EMBED_MODEL_ENDPOINT=https://integrate.api.nvidia.com/v1/embeddings`, and `EMBED_MODEL_API_KEY`. The client caps NVIDIA batches at 32 texts and paces requests at 38 per minute per process.

## GitHub Actions link-prediction training

`.github/workflows/train-link-prediction.yml` is manual-only. GitHub-hosted Ubuntu loads the production AuraDB graph and Qdrant vectors, runs source-role-disjoint validation, exports a portable JSON model, uploads a seven-day artifact, and can create a focused update pull request.

Required repository secrets: `KG_URI`, `KG_USER`, `KG_PASS`, `KG_ID`, `VECTOR_ENDPOINT`, and `VECTOR_PASS`. `NEO4J_DATABASE` is optional, and `QDRANT_COLLECTION` is an optional repository variable. The workflow must exist on the default branch for GitHub to offer **Run workflow**; use `target_branch=dev` for the update PR. It never writes predicted relationships to AuraDB.

## Render deployment

Create a Render Python web service from this repository and select the intended branch. The included `render.yaml` defines `pip install -r requirements.txt`, `uvicorn app:app --host 0.0.0.0 --port $PORT`, and `/health`. Set Python to 3.13 and configure the model and database environment variables listed above in the Render dashboard; do not commit credentials. The checked-in React bundle is served by the same service. `/health` checks that the process responds; `/api/status` loads resources and reports database readiness. Run a real chat and graph-view smoke test after the databases are populated. Do not run database rebuilds during a Render build or request. Choose an instance with sufficient RAM for the in-memory graph; each worker maintains its own copy.

## Repository map

```text
app.py                         ASGI entry point
career_kg_web.py               FastAPI routes and lazy cloud-resource loading
render.yaml                    Render web-service configuration
config.py                      Environment-backed settings
rebuild_databases.py           Controlled cloud rebuild command
train_link_prediction_cloud.py Fully online LightGBM trainer
agents/                        LangGraph state, nodes, and tools
src/                           Graph build, cloud stores, retrieval, scoring, provenance
evaluation/                    Held-out metrics, diagnostics, and ablations
tests/                         Deterministic regression suite
frontend/                      React/Vite source
public_react/                  Committed production bundle
.github/workflows/             Manual cloud-training workflow
HANDOFF.md                     Operational handoff and delivery record
ALL_STEPS.md                   Chronological implementation/experiment record
novelty.md                     Thesis-contribution record
```

## Research boundaries

- Empirical transitions describe population-level observations, not guaranteed or causal outcomes.
- Held-out validation/test evidence is excluded from runtime and training-transition evidence.
- LightGBM is coverage backfill, not a claimed top-K ranking improvement.
- Faithfulness checks entity match/reachability; it is not complete factual verification.
- Coursera and hosted cloud services are external dependencies; `/api/status` is the source of truth for current runtime readiness.
