# Novelty Contributions — GraphRAG Career Advisor Thesis

## How To Use This Document

This document is divided into two parts:

- **Part 1 — Implemented:** contributions that exist in code, have been evaluated, and can be written up now.
- **Part 2 — Proposed (for supervisor):** contributions that are designed but not yet built. Present these as 4–5 candidates and ask your supervisor to confirm 1–2 to implement next.

Each contribution includes a literature gap table drawn from the 2024–2026 academic search.

---

# PART 1 — IMPLEMENTED CONTRIBUTIONS

These three contributions are fully built, evaluated, and verifiable in the codebase.

---

## Contribution A: Empirical Career Transition Edges (Karrierewege)

**Status:** Implemented 2026-08-15 | `src/karrierewege_preprocessing.py`, `build_graph.py --transitions-only`, `evaluation/evaluate_karrierewege.py`

### One-Line Claim
Derive empirical `TRANSITIONS_TO` edges from 2.48M career steps in 568,888 Karrierewege trajectories, enriching a static occupational taxonomy graph with real-world career mobility patterns weighted by transition frequency — evaluated on a held-out split.

### Plain-English Explanation

**The core idea:** The knowledge graph originally contained only static occupational taxonomies (ESCO + ONET — what roles exist, what skills they require). Contribution A adds *movement data* — real evidence of where people actually went in their careers.

The Karrierewege dataset (2.48M career steps from 568,888 person-disjoint trajectories) was processed to extract how often one ESCO role was followed by another. From that, 18,907 `TRANSITIONS_TO` edges were added to the graph, each weighted by how frequently that transition was observed. For example, if 847 people in the dataset moved from *Data Analyst* → *Data Scientist*, that edge is added with `count=847` and a `probability` derived from all transitions out of Data Analyst.

**Why the train/test split matters:** Only the training split was used to build the edges — validation and test splits are held out for evaluation. This mirrors ML benchmark practice and prevents data leakage. The evaluation asks: given someone's current role, does the model's top-5 or top-10 recommended next roles contain their actual next role from the held-out data?

**What makes it the strongest contribution:** The combination no prior paper has — real person-level career trajectory data as frequency-weighted edges, integrated into a unified ESCO+ONET knowledge graph, with a proper held-out evaluation on the same trajectories. Papers like Boškoski 2024 model career paths as graphs but without empirical frequency counts or taxonomy integration. Papers like Dawoud 2026 do descriptive graph analysis of transitions but produce no recommendation system. Nobody else has all three together.

### Measured Results
- **18,907 support-≥5 edges** added (train split only; no leakage)
- **765 source roles / 824 destination roles** covered
- **Test Hits@5:** 0.3702 | **Test MRR:** 0.2591
- **Validation Hits@5:** 0.3716 | **Validation MRR:** 0.2586
- 2,480,369 career-step rows across 568,888 person-disjoint trajectories; 1,295/1,295 ESCO labels matched exactly

### What's Novel (vs. Current Literature)

| Paper | What they do | What they don't do |
|---|---|---|
| Boškoski et al. 2024 (Career Path Bipartite Graphs) | Models career paths as bipartite graphs from resumes | No multi-taxonomy KG; no empirical transition frequencies; no LLM/RAG |
| de Groot et al. 2021 (Job Posting KG) | Builds a KG from job postings for skill matching | No empirical career transition edges; no ESCO/ONET alignment; no RAG |
| Dawoud et al. 2026 (AI Labor Market Transitions) | Descriptive graph analysis of labor transitions | Not a recommendation system; no skill-gap ranking; no taxonomy alignment |
| CE2-GLF, Chu & Li 2026 | Graph learning for education-to-employment transitions | No empirical occupational transition statistics; no RAG pipeline; no skill-gap scores |

**The gap:** No paper integrates person-level occupational trajectory data as weighted `TRANSITIONS_TO` edges into a unified ESCO+ONET knowledge graph and evaluates recommendation quality on a held-out split of those same trajectories.

### Why This Is The Strongest Contribution
- Grounded in 2.48M real career-step rows (not synthetic or theoretical)
- Transforms a static taxonomy into a dynamic mobility graph
- The train/test split enables quantitative evaluation identical to ML benchmark practice
- No other career KG paper has this combination: empirical edges + taxonomy graph + held-out evaluation

---

## Contribution B: Skill-Gap-Aware Career Path Ranking

**Status:** Implemented 2026-08-15 | `src/skill_gap.py`, integrated in `src/inference_pipeline.py` steps 3–7

### One-Line Claim
Score and rank recommended career roles by structural skill overlap in the knowledge graph — ordering the career path from most-accessible (smallest gap) to most-aspirational (largest gap) based on skills the user explicitly owns.

### Plain-English Explanation

**The core idea:** Once the system retrieves a set of candidate roles, it needs to decide what order to present them. Contribution B replaces arbitrary ordering with a principled ranking based on how many of the user's stated skills already match what each role requires — ordering the career path from easiest to reach (smallest skill gap) to most ambitious (largest gap).

When a user says "I know Python, SQL, and Tableau", the system looks up each candidate role's `REQUIRES` edges in the graph and counts how many required skills the user already owns. This is deterministic and graph-structural — not a fuzzy LLM guess. A cross-taxonomy fallback handles the case where the user's skill maps to ONET but the role is ESCO (or vice versa), using the `SIMILAR_TO` alignment edges to bridge the gap.

The result is a career path that reads like a natural progression: roles where you already have most required skills appear first (accessible), roles with the most missing skills appear last (aspirational). Each role card in the UI shows skill chips colour-coded green (owned) or amber (gap), so the user can see exactly what they're missing at each step.

**Why this matters:** Without this, ranking would be purely semantic similarity ("this role sounds like what you asked for") or transition frequency ("lots of people go here"). Neither tells you whether *you specifically* are ready for a role. Contribution B personalises the ordering to the individual's current skill profile.

**What makes it novel:** The combination no prior paper has — graph-structural skill matching via typed `REQUIRES` edges (not resume text similarity), personalised gap scoring per user query, used to order a career path within a GraphRAG pipeline. Papers like Scopira 2025 do skill-gap analysis from resumes but don't use an ESCO/ONET KG. CaPaR (Patel 2017) ranks career paths from historical data but has no knowledge graph and no quantified skill gap.

### Measured Results
- Deterministic skill possession check with ESCO/ONET fallback; negation-aware and goal-aware extraction
- `evaluation/ranking_ablation.py` compares semantic-only vs. transition-informed vs. gap-ranked ordering on 6 fixed queries
- Frontend shows green (owned) vs. amber (gap) skill chips per role card

### What's Novel (vs. Current Literature)

| Paper | What they do | What they don't do |
|---|---|---|
| Scopira, Sribharathi & Balamurugan 2025 | Skill gap analysis and job matching from resumes | No ESCO/ONET KG; no empirical transition frequencies; no GraphRAG |
| CaPaR, Patel et al. 2017 | Career path recommendation from historical profiles | No knowledge graph; no taxonomy alignment; no quantified skill gap ranking |
| Dave et al. 2018 (Combined Representation Learning) | Joint embeddings for job/skill matching | No cross-taxonomy alignment; no empirical transitions; no KG-RAG pipeline |
| Babu & Jafari 2025 (AI Career Guidance) | Personalized AI career guidance | No ESCO/ONET KG; no skill-gap scoring against graph REQUIRES edges; no RAG |

**The gap:** No paper combines (a) graph-structural skill matching via REQUIRES edges with (b) personalized gap scoring to (c) order a career path within a GraphRAG pipeline — producing an accessible-to-aspirational ranking grounded in KG topology.

---

## Contribution C: Embedding-Smoothed Transition Inference

**Status:** Implemented 2026-08-15 | `src/transition_embedding.py`, `evaluation/evaluate_embedding_transitions.py`

### One-Line Claim
For source roles with zero direct empirical transitions in the training data (the "cold-start" tail), propagate transition probability distributions from their semantically nearest neighbours using pre-computed ESCO role embeddings — validated on held-out splits with hyperparameter selection on validation before a single locked test run.

### Plain-English Explanation

**The core idea:** Contribution A added 18,907 empirical transition edges, but only 765 out of 3,039 ESCO roles had enough observed transitions to get edges (support threshold ≥5). That leaves ~2,274 roles with no transition evidence at all. Contribution C solves that cold-start problem by asking: are there semantically similar roles that *do* have transition data? If yes, borrow their distributions.

For example, if *"Marine Environmental Surveyor"* has no outgoing edges in the training data, the system finds the 25 most semantically similar ESCO roles that do have transition data (using the existing ChromaDB role vectors), then blends their transition distributions using a softmax-weighted average. The closest semantic neighbour contributes the most to the blend (temperature 0.06 makes the weighting sharp). If a role has some direct edges already, those are preserved with a 0.91 weight — smoothing only fills the gaps, not overrides real observations.

Inferred destinations are marked `semantic_transition_backoff` and never displayed as directly observed moves in the UI. If ChromaDB is unavailable or vectors are missing, the system falls back silently to direct-only transitions.

**Why the experimental setup is credible:** A follow-up fine search around the accepted configuration selected K=25, temperature 0.06, and direct weight 0.91 on validation. That configuration was frozen before its locked test evaluation. The test split is disclosed as a historical benchmark because earlier project work had already inspected it.

**The real gain is coverage:** Accuracy improvements are modest (+0.0020 Hits@5, +0.0027 MRR over direct transitions), while source-role coverage rises from 73.9% to 100% and destination coverage from 87.1% to 95.8%. This means substantially more roles receive transition-informed recommendations instead of falling back to pure semantic retrieval.

**What makes it novel:** No prior paper uses pre-trained occupational role embeddings to soft-propagate empirical transition distributions to cold-start source roles in a career recommendation system — a cold-start solution grounded in the taxonomy's own semantic geometry.

### How It Works
```
Source role has no TRANSITIONS_TO edges (train data gap)
    │
    ▼
Retrieve top-K nearest ESCO role vectors from ChromaDB (K=25 selected on validation)
    │
    ▼
Compute softmax-weighted blend of their transition distributions
  - Temperature 0.06 (sharp weighting toward closest neighbours)
  - Direct-transition weight 0.91 (direct edges dominate when present)
    │
    ▼
Mark inferred destinations as "semantic_transition_backoff"
  - Never displayed as directly observed moves
  - Falls back silently if vectors missing or Chroma unavailable
```

### Measured Results (Locked Test, Selected on Validation)

| Metric | Direct only | + Smoothing | Δ |
|---|---|---|---|
| Hits@5 | 0.370239 | 0.372273 | +0.002034 |
| Hits@10 | 0.501359 | 0.505849 | +0.004491 |
| MRR | 0.259056 | 0.261805 | +0.002749 |
| Source-role coverage | 0.738878 | 1.000000 | +0.261122 |
| Destination coverage | 0.871500 | 0.958322 | +0.086822 |

### What's Novel (vs. Current Literature)

| Paper | What they do | What they don't do |
|---|---|---|
| Wang et al. 2025 (KG-RAG for Recommendation, ACL) | General KG-RAG framework for recommendation | No empirical transition data; no cold-start smoothing; not career-specific |
| Cui et al. 2026 (LLM Career KG Mobility) | LLM-enhanced KG for job mobility prediction | No empirical frequency counts; no embedding-smoothed cold-start inference |
| AdaptJobRec, Wang et al. 2026 (AAAI) | Conversational career rec agent | No cross-taxonomy KG; no empirical transitions; no cold-start coverage |

**The gap:** Using pre-trained occupational role embeddings to soft-propagate empirical transition distributions to uncovered source roles — a cold-start solution grounded in the taxonomy's own semantic geometry — has not been reported for occupational career recommendation.

**Note for supervisor:** This can be framed as a sub-contribution of Contribution A ("Empirical Transitions + Smoothed Inference") or as a standalone methodological contribution. The held-out evaluation setup (validate → lock test) provides a clean experimental story.

---

---

# PART 2 — PROPOSED CONTRIBUTIONS 

These are fully designed but not yet implemented. Present all four  and ask which 1–2 to build.

---

## Proposal P1: Empirically-Optimised Cross-Taxonomy Alignment (ISCO Ground Truth) (implement)

**Effort estimate:** ~1 week | Not started: `evaluation/alignment_analysis.py` does not exist; ONET nodes have no ISCO codes

### One-Line Claim
Validate and optimise the ONET↔ESCO embedding alignment threshold using ISCO-08 codes as silver-standard ground truth, producing a precision-recall curve that justifies the chosen threshold (currently 0.65).

### Plain-English Explanation

**The core idea:** The system currently links ONET and ESCO roles using embedding cosine similarity — if two roles are similar enough (threshold 0.65), a `SIMILAR_TO` edge is added. But the threshold of 0.65 was chosen by engineering judgement. Proposal P1 would validate it empirically using a third standard: ISCO-08 occupation codes.

ISCO-08 is the international occupational classification system. ESCO roles already have ISCO codes. If a SOC→ISCO crosswalk is obtained for ONET roles, then any ONET+ESCO pair sharing the same ISCO code is a ground-truth match. Sweeping the similarity threshold from 0.40 to 0.80 and computing precision/recall against those ground-truth matches produces a P-R curve — the chosen threshold can then be justified with evidence rather than intuition.

**Why it is not yet implemented:** ONET role nodes currently have zero ISCO codes (0/893 verified). Obtaining the SOC→ISCO-08 crosswalk from BLS or ILO is the critical path blocker. Once that data is in hand, the implementation is straightforward (~1 week).

**What the thesis gains:** A publishable figure (the P-R curve) and a principled justification for the alignment threshold — strengthening the methodology section considerably.

### What's Novel
| Paper | What they do | What they don't do |
|---|---|---|
| Retyk et al. 2024 (MELO benchmark) | Multilingual entity linking benchmark across occupational taxonomies | Benchmark only; no threshold optimisation; no KG-RAG integration |
| Fareri et al. 2020 (Industry 4.0, ESCO/ONET text mining) | Text mining over ESCO/ONET to quantify skill-demand shifts | No cross-taxonomy embeddings for alignment; no empirical transitions; no RAG |
| Chiarello et al. 2021 (ESCO 4.0) | Analyses ESCO skill coverage via text mining | Does not align ESCO to O*NET; no transition modelling; no recommendation pipeline |

**The gap:** No paper uses ISCO-08 codes as silver-standard ground truth to empirically validate and optimise a cross-taxonomy embedding alignment threshold between ESCO and O*NET.

### What Needs To Be Built
1. Download SOC→ISCO-08 crosswalk (BLS/ILO, public domain)
2. Add ISCO codes to ONET role nodes in `onet_preprocessing.py`
3. `evaluation/alignment_analysis.py` — sweep thresholds 0.40–0.80, compute precision/recall per threshold vs. ISCO ground truth
4. Generate P-R curve figure (main publishable output)

### Important Constraint
ONET role nodes currently have **no ISCO codes** (verified: 0/893). ESCO roles all have them (3039/3039). Obtaining the SOC→ISCO crosswalk is the critical path step.

---

## Proposal P2: Graph-Provenance Faithfulness Verification (implement)

**Effort estimate:** ~1 week | Not started: `src/faithfulness.py` does not exist

### One-Line Claim
A post-generation verification mechanism that checks every entity the LLM cites against the knowledge graph, computing a faithfulness score and flagging hallucinated roles or skills not reachable from the user's anchor nodes.

### Plain-English Explanation

**The core idea:** The LLM is instructed to only cite roles and skills that appear in the knowledge graph, but there is currently no mechanism to verify it actually does this. Proposal P2 would add a faithfulness score: after the LLM generates its response, extract every role and skill name it mentions, fuzzy-match each to the graph, and check whether it is reachable from the user's anchor nodes within 3 hops. The score is simply: of all entities the LLM named, what fraction were actually in the graph?

**Why this matters for the thesis:** It turns the graph-grounding claim ("our system is grounded in KG evidence") from a design intention into a measurable property. Running 20–30 test queries with and without the "only cite graph entities" system prompt and comparing faithfulness scores shows how much that constraint actually helps — a clean ablation with a publishable number.

**What makes it novel:** RAGAS (Es et al. 2024) measures RAG faithfulness against flat retrieved text chunks. No paper measures LLM generation faithfulness against a typed knowledge graph (node existence + edge connectivity) in a career recommendation setting. The score is specific to graph topology, not generic text overlap.

**Why it is not yet implemented:** `src/faithfulness.py` does not exist. Needs entity extraction from LLM output, fuzzy matching to graph nodes, and a graph reachability check — approximately one week of work.

### What's Novel
| Paper | What they do | What they don't do |
|---|---|---|
| RAGAS (Es et al. 2024) | RAG faithfulness against retrieved text chunks | Verifies against flat text, not typed KG edges; no career domain |
| KGGLM (Balloccu 2024) | Generates recommendations with KG grounding | No post-hoc faithfulness score; no hallucination detection |
| Upadhyay et al. 2021 (Explainable Job KG) | NER to link entities to job KG | No faithfulness scoring of generation output; not GraphRAG |

**The gap:** No paper measures LLM generation faithfulness against a typed knowledge graph (node existence + edge connectivity) in a career recommendation setting — a score of the form: *of all roles and skills the LLM named, what fraction are reachable from the user's anchor in ≤3 hops?*

### What Needs To Be Built
- `src/faithfulness.py`: entity extraction from LLM output → fuzzy match to graph → connectivity check → faithfulness score
- Ablation: with vs. without "only cite graph entities" system prompt → measures how much the constraint helps
- 20–30 test queries → report mean faithfulness, hallucination rate

### Why This Pairs Well With Contribution A
The empirical transition edges create new graph paths; verifying that the LLM actually uses graph-reachable entities (vs. inventing roles) is a natural quality check on the entire pipeline.

---

## Proposal P3: Full Multi-Stage Pipeline Ablation

**Effort estimate:** 3–5 days (after P2 provides a faithfulness metric) | `evaluation/ranking_ablation.py` exists but only covers ranking, not the full pipeline

### One-Line Claim
Systematic ablation removing each pipeline stage independently — reranker, graph traversal, SIMILAR_TO edges, transition edges, skill-gap ranking, and graph-only prompt constraint — to quantify each stage's marginal contribution to recommendation quality.

### Plain-English Explanation

**The core idea:** The inference pipeline has 7 stages (route → retrieve → rerank → traverse → generate → courses → build path). Currently the only ablation covers ranking order. Proposal P3 would systematically disable each stage one at a time and measure the effect on recommendation quality, answering the question: how much does each piece actually contribute?

For example, disabling `TRANSITIONS_TO` edges (variant E) shows exactly how much Contribution A improves results over a system with no career mobility data. Disabling skill-gap ranking (variant F) isolates Contribution B's effect. This turns each contribution's claimed benefit into a measured number.

**Important framing:** P3 is validation methodology, not a standalone research contribution. It belongs in the evaluation section of the thesis, not the contributions chapter. It is best built after P2, because disabling the graph-grounding constraint (variant G) is only meaningful once there is a faithfulness metric to measure it against.

**Why it is not yet implemented:** `evaluation/ranking_ablation.py` exists but only covers ranking order on 6 fixed queries, not the full pipeline. Extending it to the full 7-variant ablation requires 3–5 days of work and ideally waits for P2 to be available as an additional metric.

### Variants

| Variant | What's disabled |
|---|---|
| A — Full pipeline | baseline |
| B — No reranker | top-8 ChromaDB results directly to graph |
| C — No graph traversal | retrieval → LLM directly (vector-only RAG) |
| D — No SIMILAR_TO edges | removes cross-taxonomy traversal |
| E — No TRANSITIONS_TO edges | removes Karrierewege contribution |
| F — No skill-gap ranking | removes Contribution B; use semantic order |
| G — No graph constraint | removes "only cite graph entities" system prompt |

### Note
This is validation methodology, not a standalone novel contribution. It strengthens Contributions A, B, and C by showing each stage's quantitative effect. Best submitted as an evaluation section rather than a contributions headline.

---

## Proposal P4: Provenance-Traced Explanation Chains(IMPLEment)

**Effort estimate:** 1.5–2 weeks | Not started: `src/explainability.py` does not exist

### One-Line Claim
A post-generation explainability layer that traces each recommended entity back through the knowledge graph topology, producing human-readable evidence chains showing the typed edges that justify each recommendation.

### Plain-English Explanation

**The core idea:** Currently the system tells a user "you should consider becoming a Data Scientist" but does not explain *why the graph supports that conclusion*. Proposal P4 would add an explainability layer that traces each recommendation back through the actual edges used, producing a human-readable chain of evidence like:

```
"Recommended because:
  Your role: Data Analyst
  → TRANSITIONS_TO (probability 0.12, n=847) → Data Scientist
  → REQUIRES → Machine Learning Frameworks
  → SIMILAR_TO (similarity 0.71) → Data Scientist (ESCO)
  → REQUIRES → Python (you already have this)"
```

This makes the reasoning auditable — a user or supervisor can see exactly which edges in the graph drove each recommendation, not just the final answer.

**What makes it novel:** No prior paper produces graph-topology-traced explanation chains for career LLM recommendations. Existing explainable career systems (JobRecoGPT, KGGLM) generate explanations from prompts or LLM output — not by tracing actual typed edges in the graph. The path from current role to recommended role through REQUIRES/TRANSITIONS_TO/SIMILAR_TO edges is unique to this system's architecture.

**Why it is not yet implemented:** `src/explainability.py` does not exist. It shares entity extraction logic with P2 (faithfulness), so implementing P2 first reduces the work significantly. Together P2+P4 can be treated as one sprint of ~2 weeks.

**Why it is proposed last:** It is the most user-facing contribution and the most effort. It is most valuable if the supervisor prioritises explainability as a thesis theme; if the priority is methodological rigour, P1+P2 are the stronger choices.

### Example Output
```
"Recommended because:
  Your role: Data Analyst
  → TRANSITIONS_TO (0.12, n=847) → Data Scientist
  → REQUIRES → Machine Learning Frameworks
  → SIMILAR_TO (0.71) → Data Scientist (ESCO)
  → REQUIRES → Python (you already have this)"
```

### What's Novel
| Paper | What they do | What they don't do |
|---|---|---|
| Upadhyay 2021 | Explainable job rec with KG + NER | Does not trace graph paths for explanations |
| JobRecoGPT (Ghosh 2023) | Explainable LLM job recs | Prompt-based explanations only — no graph provenance |
| KGGLM (Balloccu 2024) | KG-based LLM recommendation | No separate path-based explanation output |

**The gap:** No paper produces graph-topology-traced explanation chains for career LLM recommendations — showing the actual REQUIRES/TRANSITIONS_TO/SIMILAR_TO edge sequence that connects a user's current role to each suggested next role.

### Integration Note
P4 shares entity extraction logic with P2 (faithfulness). If P2 is confirmed, P4 can reuse `src/faithfulness.py` and adds only the path formatting layer on top. Consider implementing P2+P4 together in the same sprint.

---

---

# PART 3 — RECOMMENDED COMBINATIONS FOR SUPERVISOR

Present these as options. Lead with what's already done.

| Option | Contributions | Total remaining effort | Best for |
|---|---|---|---|
| **A — Already done** | A + B + C (implemented) | 0 weeks | Minimum viable thesis |
| **B — Strongest** | A + B + C + P2 (faithfulness) | ~1 week | Data + method + reliability story |
| **C — Maximum** | A + B + C + P1 + P2 | ~2 weeks | Technical depth + validation infrastructure |
| **D — Explainability** | A + B + C + P4 | ~2 weeks | If supervisor values user-facing explanations |

---

# PART 4 — WHAT IS ALREADY DONE (DO NOT CLAIM AS NEW CONTRIBUTIONS)

These are implemented features that belong in the *system design* section of the thesis, not the contributions chapter:

- **Adaptive Progressive Disclosure** — partial/full context routing with explore panels and follow-up questions
- **Cross-taxonomy alignment via embedding similarity** — the SIMILAR_TO edge mechanism itself (66 pairs at threshold 0.65); what's novel is validating it (P1), not the basic approach
- **Graph-only prompt constraint** — already in place; what's novel is measuring its faithfulness effect (P2), not the instruction itself
- **KG quality improvements** — pruning isolates/stubs, raising ONET importance threshold, excluding optional ESCO edges; these are engineering improvements, not research novelty
- **Coursera course recommendation** — convenience feature; no research claim

---

# Summary Table (All Contributions)

| # | Contribution | Status | Evidence |
|---|:---|:---:|---|
| A | Empirical Career Transition Edges (Karrierewege) | **Implemented** | 18,907 edges; test Hits@5 0.3702/MRR 0.2591 |
| B | Skill-Gap-Aware Career Path Ranking | **Implemented** | `src/skill_gap.py`; ranking ablation output |
| C | Embedding-Smoothed Transition Inference | **Implemented** | Coverage 0.872→0.953; MRR +0.003 on locked test |
| P1 | ISCO Ground-Truth Alignment Validation | Proposed | ~1 week; needs SOC→ISCO crosswalk |
| P2 | Graph-Provenance Faithfulness Verification | Proposed | ~1 week; `src/faithfulness.py` to build |
| P3 | Full Multi-Stage Pipeline Ablation | Proposed | 3–5 days; extends `evaluation/ranking_ablation.py` |
| P4 | Provenance-Traced Explanation Chains | Proposed | ~2 weeks; reuses P2 entity extraction |
