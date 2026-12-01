# Thesis Writing Handoff

## Status (as of 2026-09-06)

`Writing/Career_KG_Thesis.docx` is complete. All chapters have been written and the script `Writing/build_thesis.py` regenerates the full docx successfully. The original `Career_KG_Submission.docx` is untouched as a backup.

---

## What Is Written

| Chapter | Status | Approx. words |
|---------|--------|---------------|
| Title page | Done | — |
| Acknowledgements | Done (Dr. Siddhaling Urolagin, family) | ~100 |
| Abstract | Done (updated for cloud deployment) | ~350 |
| Table of Contents | Done (Word TOC field — update in Word) | — |
| Chapter 1: Introduction | Done | ~1,500 |
| Chapter 2: Literature Review | Done (extracted from submission) | ~4,500 |
| Chapter 3: Requirements Specification | Done | ~900 |
| Chapter 4: Analysis and Design | Done (updated: Neo4j/Qdrant/React arch, fine-tuned smoother config, 4.4.6 faithfulness) | ~2,200 |
| Chapter 5: Implementation | Done (updated: cloud rebuild, Qdrant, 12-node LangGraph, cloud LP training) | ~2,100 |
| Chapter 6: Testing and Results | Done | ~1,100 |
| Chapter 7: Evaluation | Done | ~1,400 |
| Chapter 8: Conclusions and Further Work | Done | ~550 |
| User Guide | Done (Vercel URL, local dev, rebuild, troubleshooting) | ~400 |
| **Running total** | | **~15,100** |

Word limit is 15,500 words (no bibliography). The thesis is complete and within budget.

---

## What Needs to Be Written Next

### Chapter 6: Testing and Results (~1,200 words)

Per dissertation structure guidance: "Go into detail regarding testing. Comprehensive/detailed testing is appreciated. Performance should be measured against a test plan."

Content to cover:
- Test strategy: unit testing (124 tests in tests/ folder), syntax checks, API smoke tests
- Test results table: list test files and pass counts (see HANDOFF.md for the breakdown — 11 + 25 + 12 + 15 + 9 + 28 + more = 124 total)
- Live API smoke tests: HTTP 200 for /, /graph, /api/status, /api/graph-data, /api/chat (full-context and partial-context)
- Held-out transition evaluation results: Hits@1, Hits@3, Hits@5, Hits@10, MRR (direct baseline and embedding-smoothed, validation and test splits)
- Link prediction 5-fold CV results: AUC 0.9344, AP 0.8186, top features
- Ranking ablation: the 4-variant diagnostic (semantic-only, transition-expanded, gap-ranked)
- Pipeline ablation: variants A, C, E showing TRANSITIONS_TO is foundational (removing it drops metrics to 0)
- Faithfulness: how the score is computed and example range
- Reference test files: tests/ folder on GitHub

Key metrics for this chapter (from HANDOFF.md):
- Direct baseline test: Hits@5 0.3702, Hits@10 0.5014, MRR 0.2591, coverage 0.7389
- Smoothed test: Hits@5 0.3722, Hits@10 0.5058, MRR 0.2617, coverage 1.0000
- LP 5-fold CV: AUC 0.9344, AP 0.8186
- 124 unit tests passing
- All HTTP endpoints returning 200

### Chapter 7: Evaluation (~1,500 words)

Per dissertation structure guidance: "Evaluate whether you met all the requirements listed in the thesis. Address issues such as program performance. Use graphs, literature, and any other means to explain results."

Content to cover:
- Revisit each of the 5 objectives (O1-O5) and state whether met, partially met, or not met, with evidence
- Revisit the 3 research questions (RQ1-RQ3) with direct answers backed by the metrics
- Address functional requirements: go through FR1-FR12 and state which are satisfied
- Address non-functional requirements: go through NFR1-NFR8 with evidence
- Performance discussion: latency, coverage, ranking quality
- Comparison to literature: how do the Hits@5 0.3722 and MRR 0.2617 compare to the reviewed systems (Striebel et al., Nguyen et al., etc.)?
- Limitations of the evaluation: Karrierewege is observational, single geographic market, no user study

### Chapter 8: Conclusions and Further Work (~600 words)

Per dissertation structure guidance, must contain 5 sub-sections:
1. Summary/Conclusion
2. Managerial Implications
3. Theoretical Implications
4. Limitations
5. Future Work

Content notes:
- Summary: 2-3 sentences on what was built and the main results
- Managerial: career services, universities, training providers could use this; the transparency design makes it auditable
- Theoretical: the combination of empirical transitions + semantic smoothing is a novel contribution to occupational KG recommendation; TES is a new multi-factor effort metric
- Limitations: Karrierewege geographic bias (Germany), observational transitions not causal, no formal user study, 123 stale ChromaDB records, ONET roles with no ISCO codes need crosswalk
- Future work: rebuild ChromaDB index, deploy to external storage (Vercel), add user study, extend TES with proficiency depth, retrain LP with larger negative set

### User Guide

Per dissertation structure guidance: "A manual/technical communication document to help people use the system."

Content to cover:
- How to set up the .env file (API keys, model names)
- How to rebuild the graph (build_graph.py commands)
- How to start the server (python career_kg_web.py)
- How to use the chat interface (example prompts for student and professional)
- How to view the knowledge graph (/graph route)
- Troubleshooting: stale server process, API key errors

---

## Files to Know About

| File | Purpose |
|------|---------|
| `Writing/Career_KG_Thesis.docx` | The thesis document in progress |
| `Writing/build_thesis.py` | Python script that built the docx — edit content here and re-run to regenerate |
| `Writing/literature_database.csv` | All 43 sources (38 original + 5 new: C09-C13) |
| `Writing/Career_KG_Submission.docx` | Original proposal + lit review — backup, do not modify |
| `HANDOFF.md` | Full technical project state — use for all metrics, file names, and system details |
| `ALL_STEPS.md` | Chronological implementation record with evaluation results |
| `novelty.md` | Research contributions design and literature gap tables |

---

## How to Continue in the Next Session

1. Tell Claude: "Read Writing/WRITING_HANDOFF.md, HANDOFF.md, and ALL_STEPS.md. We are writing a product-approach MSc thesis. Continue from Chapter 6."
2. Claude should open `Writing/build_thesis.py` and add new chapter content there, then re-run the script to regenerate the docx.
3. Alternatively, write chapters 6-8 and the User Guide as additional paragraphs appended to the existing `Career_KG_Thesis.docx` using python-docx.
4. The word budget remaining is approximately 4,300 words for chapters 6, 7, 8, and the User Guide combined.

---

## Style Rules (carry forward)

- Harvard referencing (Author, Year) in-text; full entries in Bibliography
- No em dashes — use commas, colons, or full stops instead
- Third person throughout
- No AI filler: no "delve into", "crucial", "it is important to note", "leverage", "foster"
- Vary paragraph lengths; avoid uniform blocks
- Cite concrete metrics directly from HANDOFF.md
- Every citation must correspond to a verified source in literature_database.csv or a known peer-reviewed venue

---

## Dissertation Structure Reference (Product Approach)

From `Writing/Dissertation Structure.pdf`:

1. Title page
2. Abstract
3. Table of Contents
4. Acknowledgements
5. Introduction
6. Literature Review
7. Requirements Specification
8. Analysis and Design
9. Implementation
10. **Testing and Results** (next)
11. **Evaluation** (next)
12. **Conclusions and Further Work** (next)
13. **User Guide** (next)
14. Bibliography
15. Appendices (Ethics Forms)
16. Code File (separate submission — GitHub link)

The conclusion must contain all five components: Summary/Conclusion, Managerial Implications, Theoretical Implications, Limitations, Future Work.
