#!/usr/bin/env python3
"""
build_thesis_improved.py
Creates Career_KG_Thesis_Improved.docx with marking-criteria optimisations.

Does NOT modify Career_KG_Thesis.docx or build_thesis.py.

Improvements over build_thesis.py:
  - Chapter 2 tables extracted correctly (inclusion/exclusion and capability-gap)
  - Chapter 2 headings mapped to Word Heading styles (enables TOC)
  - Figure 4.1 inserted as a real matplotlib flowchart
  - Section 4.5 Research Contributions added
  - Section 7.6 Ethics and Responsible Use added
  - Embedding smoother framed as coverage contribution first
  - TES heuristic caveat added
  - LP negative result discussion strengthened
  - Abstract tightened; deployment detail removed
  - Appendix reference in 2.2.3 updated to GitHub path
  - Em dashes removed from new content
  - Ethics form copied from existing Career_KG_Thesis.docx
"""

import os
import sys
import re
import copy
import tempfile

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches

from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph as DocxParagraph
from docx.table import Table as DocxTable

# ── allow importing from the same folder ──────────────────────────────────────
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_thesis as _bt

# ── paths ─────────────────────────────────────────────────────────────────────
BASE_DIR      = os.path.dirname(os.path.abspath(__file__))
SOURCE_DOCX   = os.path.join(BASE_DIR, 'Career_KG_Submission.docx')
ORIGINAL_DOCX = os.path.join(BASE_DIR, 'Career_KG_Thesis.docx')
OUTPUT_DOCX   = os.path.join(BASE_DIR, 'Career_KG_Thesis_Improved.docx')


# ═══════════════════════════════════════════════════════════════════
# Helpers (re-used from build_thesis where unchanged)
# ═══════════════════════════════════════════════════════════════════

set_defaults = _bt.set_defaults
h            = _bt.h
caption      = _bt.caption
add_table    = _bt.add_table
pb           = _bt.pb
add_toc      = _bt.add_toc
clone_para   = _bt.clone_para


def p(doc, text):
    """Add a body paragraph, stripping any inadvertent em dashes."""
    text = _clean(text)
    para = doc.add_paragraph(text, style='Normal')
    para.paragraph_format.space_after = Pt(8)
    return para


def _clean(text):
    """Replace em/en dashes with commas or colons where safe."""
    text = text.replace('—', ', ')   # em dash → comma-space
    text = text.replace('–', ', ')   # en dash used as em dash
    return text


# ── iter_block_items ─────────────────────────────────────────────────────────

def iter_block_items(doc):
    """Yield Paragraph and Table objects in document body order.
    Uses the Document object (not just body XML) as parent so that
    paragraph .style access works correctly.
    """
    body = doc.element.body
    for child in body.iterchildren():
        tag = child.tag
        if tag == qn('w:p'):
            yield DocxParagraph(child, doc)
        elif tag == qn('w:tbl'):
            yield DocxTable(child, doc)


# ── heading level detection ───────────────────────────────────────────────────

def _heading_level(text):
    """Return 1, 2, or 3 if text looks like a section heading, else None."""
    t = text.strip()
    if not t or len(t) > 110:
        return None
    if t.startswith('Chapter ') and ':' in t:
        return 1
    if re.match(r'^\d+\.\d+\.\d+\s', t):
        return 3
    if re.match(r'^\d+\.\d+\s', t):
        return 2
    if re.match(r'^\d+\.\s[A-Z]', t) and t.count('.') == 1:
        return 2
    return None


# ── improved lit-review extraction (paragraphs + tables) ─────────────────────

def extract_lit_review_with_tables(source_path):
    """
    Returns (lit_items, bib_items) where items are Paragraph or Table objects
    from the source document, in body order.  Correctly includes tables that
    doc.paragraphs omits.
    """
    src = Document(source_path)
    items = list(iter_block_items(src))

    lit_start = appendix_idx = bib_idx = None
    for i, item in enumerate(items):
        if not isinstance(item, DocxParagraph):
            continue
        raw = item.text
        txt = raw.strip()
        is_toc = '\t' in raw
        if lit_start is None and 'Chapter 2' in txt and 'Literature' in txt and not is_toc:
            lit_start = i
        elif lit_start is not None and not is_toc:
            if appendix_idx is None and txt in ('Appendix', 'Appendices', '8. Appendix'):
                appendix_idx = i
            if bib_idx is None and txt == 'Bibliography':
                bib_idx = i

    if lit_start is None:
        raise ValueError('Chapter 2 heading not found in source document.')

    lit_end   = appendix_idx if appendix_idx is not None else \
                (bib_idx if bib_idx is not None else len(items))
    bib_start = (bib_idx + 1) if bib_idx is not None else None
    return items[lit_start:lit_end], (items[bib_start:] if bib_start else [])


# ── table cloning (cell-by-cell for portability) ─────────────────────────────

def clone_table_portable(doc, src_table):
    """Clone src_table into doc, copying cell text and basic run formatting."""
    nrows = len(src_table.rows)
    ncols = max(len(row.cells) for row in src_table.rows) if nrows else 0
    if nrows == 0 or ncols == 0:
        return
    new_tbl = doc.add_table(rows=nrows, cols=ncols)
    new_tbl.style = 'Table Grid'
    for ri, row in enumerate(src_table.rows):
        for ci, cell in enumerate(row.cells):
            if ci >= ncols:
                break
            dest_cell = new_tbl.rows[ri].cells[ci]
            # Clear default empty paragraph
            for dp in dest_cell.paragraphs[1:]:
                dp._element.getparent().remove(dp._element)
            dest_para = dest_cell.paragraphs[0]
            dest_para.clear()
            for src_para in cell.paragraphs:
                if src_para is not cell.paragraphs[0]:
                    dest_para = dest_cell.add_paragraph()
                for run in src_para.runs:
                    nr = dest_para.add_run(_clean(run.text))
                    nr.bold = run.bold
                    nr.italic = run.italic
                    if run.font.size:
                        nr.font.size = run.font.size
    doc.add_paragraph()


# ── add lit-review item to doc ────────────────────────────────────────────────

def _add_lit_item(doc, item):
    """Add a Paragraph or Table from the lit review, with heading-style mapping."""
    if isinstance(item, DocxTable):
        clone_table_portable(doc, item)
        return
    # Paragraph
    text = item.text
    # Fix appendix reference
    text = text.replace(
        'is available in the appendix',
        'is available in the project GitHub repository (Writing/literature_database.csv)'
    )
    text = _clean(text)
    txt = text.strip()
    level = _heading_level(txt)
    if level is not None:
        doc.add_heading(txt, level=level)
    else:
        new_para = doc.add_paragraph()
        try:
            new_para.style = item.style
        except KeyError:
            pass
        new_para.paragraph_format.left_indent = item.paragraph_format.left_indent
        new_para.paragraph_format.space_after  = item.paragraph_format.space_after
        for run in item.runs:
            nr = new_para.add_run(_clean(run.text))
            nr.bold      = run.bold
            nr.italic    = run.italic
            nr.underline = run.underline
            if run.font.size:
                nr.font.size = run.font.size
            if run.font.name:
                nr.font.name = run.font.name


# ── Figure 4.1 pipeline diagram ───────────────────────────────────────────────

def generate_pipeline_figure(output_path):
    """Create a professional inference-pipeline flowchart and save to output_path."""
    fig, ax = plt.subplots(figsize=(9, 7.5))
    ax.set_xlim(0, 11)
    ax.set_ylim(-0.5, 11)
    ax.axis('off')
    fig.patch.set_facecolor('white')
    ax.set_facecolor('white')

    # Box styles
    main_kw = dict(boxstyle='round,pad=0.45', fc='white', ec='#2c3e50', lw=1.4)
    part_kw = dict(boxstyle='round,pad=0.45', fc='#f0f4f7', ec='#7f8c8d', lw=1.1)
    branch_arrow = dict(arrowstyle='->', color='#e67e22', lw=1.3,
                        connectionstyle='arc3,rad=-0.25')
    main_arrow  = dict(arrowstyle='->', color='#2c3e50', lw=1.4)
    part_arrow  = dict(arrowstyle='->', color='#7f8c8d', lw=1.1)

    # Full-context path (left, x=2.8)
    full = [
        (2.8, 9.8, '1.  Intent Routing'),
        (2.8, 8.3, '2.  Hybrid Retrieval'),
        (2.8, 6.9, '3.  Reranking + Skill-Gap\n     Ordering'),
        (2.8, 5.5, '4.  Graph Traversal'),
        (2.8, 4.1, '5.  Generation'),
        (2.8, 2.7, '6.  Course Retrieval'),
        (2.8, 1.3, '7.  Path Construction\n     (API Response)'),
    ]
    for x, y, txt in full:
        ax.text(x, y, txt, ha='center', va='center', fontsize=8.2,
                bbox=main_kw, fontfamily='sans-serif', zorder=3)

    # Arrows between full-path boxes
    gap = 0.52
    for i in range(len(full) - 1):
        ax.annotate('', xy=(full[i+1][0], full[i+1][1] + gap),
                    xytext=(full[i][0], full[i][1] - gap),
                    arrowprops=main_arrow, zorder=2)

    # Partial-context path (right, x=8.0)
    part = [
        (8.0, 8.3, '2.  Hybrid Retrieval\n     (partial context)'),
        (8.0, 6.9, '4.  Graph Traversal'),
        (8.0, 5.5, 'Explore Panels +\nFollow-up Questions'),
    ]
    for x, y, txt in part:
        ax.text(x, y, txt, ha='center', va='center', fontsize=8.2,
                bbox=part_kw, fontfamily='sans-serif', zorder=3)

    # Arrows between partial-path boxes
    for i in range(len(part) - 1):
        ax.annotate('', xy=(part[i+1][0], part[i+1][1] + gap),
                    xytext=(part[i][0], part[i][1] - gap),
                    arrowprops=part_arrow, zorder=2)

    # Branch arrow: Intent Routing → partial path
    ax.annotate('', xy=(part[0][0] - 0.9, part[0][1] + 0.1),
                xytext=(full[0][0] + 0.85, full[0][1] - 0.5),
                arrowprops=branch_arrow, zorder=2)
    ax.text(5.4, 9.35, 'has_context = false', ha='center', va='center',
            fontsize=7.5, color='#e67e22', style='italic', zorder=4)

    # Vertical separator
    ax.axvline(x=5.4, ymin=0.06, ymax=0.94, color='#cccccc',
               lw=0.9, ls='--', zorder=1)

    # Column headers
    ax.text(2.8, 10.7, 'Full-context path', ha='center', va='center',
            fontsize=9.5, fontweight='bold', color='#2c3e50')
    ax.text(8.0, 10.7, 'Partial-context path', ha='center', va='center',
            fontsize=9.5, fontweight='bold', color='#7f8c8d')

    plt.tight_layout(pad=0.2)
    plt.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()


# ═══════════════════════════════════════════════════════════════════
# Metadata (unchanged)
# ═══════════════════════════════════════════════════════════════════

TITLE, SUBTITLE         = _bt.TITLE, _bt.SUBTITLE
STUDENT_NAME            = _bt.STUDENT_NAME
STUDENT_NUMBER          = _bt.STUDENT_NUMBER
PROGRAMME, SUPERVISOR   = _bt.PROGRAMME, _bt.SUPERVISOR
INSTITUTION, SUBMIT_DATE, MODULE = _bt.INSTITUTION, _bt.SUBMIT_DATE, _bt.MODULE
ACKNOWLEDGEMENTS        = _bt.ACKNOWLEDGEMENTS


# ═══════════════════════════════════════════════════════════════════
# Abstract — improved (coverage as main smoothing contribution;
#            deployment detail removed; "No published" → "No system
#            identified in the reviewed literature")
# ═══════════════════════════════════════════════════════════════════

ABSTRACT = [
    'Career guidance systems typically rank job titles or course lists without '
    'explaining why a role is attainable, which skills a user is missing, or what '
    'learning resources would close those gaps. Existing knowledge-graph '
    'recommendation architectures, while effective on entertainment and e-commerce '
    'datasets, have not been validated on occupational taxonomies enriched with '
    'empirical career transition data. No system identified in the reviewed '
    'literature integrates occupational taxonomy grounding, skill-gap scoring, '
    'transition effort estimation, and live learning guidance within a single '
    'transparent pipeline.',

    'This thesis addresses that gap by building a Graph-RAG career recommendation '
    'system over a typed occupational knowledge graph combining O*NET 30.3 '
    '(893 roles) and ESCO v1.2 (3,039 roles), enriched with 18,907 empirical '
    'career transition edges derived from 2.48 million training-split career steps '
    'in the Karrierewege dataset, an ESCO-labelled German career trajectory corpus. '
    'Seven novel contributions were designed, implemented, and evaluated: '
    'empirical TRANSITIONS_TO edges; skill-gap-aware ranking; '
    'embedding-smoothed transition inference; a Transition Effort Score; '
    'knowledge graph link prediction; graph-provenance faithfulness verification; '
    'and provenance-traced explanation chains.',

    'On the held-out Karrierewege test split the embedding-smoothed pipeline '
    'achieves Hits@5 = 0.3723, Hits@10 = 0.5059, and MRR = 0.2618, compared with '
    'a direct-edge baseline of Hits@5 = 0.3702. More importantly, source-role '
    'coverage rises from 0.7389 to 1.0000, demonstrating that semantic smoothing '
    'extends transition evidence to previously unsupported source roles while '
    'maintaining ranking quality. The link prediction classifier achieves AUC = '
    '0.9344 on five-fold cross-validation; standalone held-out ranking (Hits@5 = '
    '0.0274) confirms that classification accuracy does not translate directly to '
    'ranking quality, and that link prediction is best used as labeled missing-edge '
    'backfill. These results demonstrate that grounding career recommendations in '
    'empirical trajectory data and deterministic knowledge-graph evidence produces '
    'traceable, auditable guidance.',
]


# ═══════════════════════════════════════════════════════════════════
# Chapter 1 (unchanged except S14 trimmed)
# ═══════════════════════════════════════════════════════════════════

S11, S12, S13 = _bt.S11, _bt.S12, _bt.S13

S14 = [
    'Chapter 2 reviews the literature on knowledge-graph-based recommendation, '
    'career-oriented recommendation and explainability, occupational data sources, '
    'and learning-path recommendation, identifying the research gap this project '
    'addresses. Chapter 3 specifies functional and non-functional requirements and '
    'use cases. Chapter 4 presents the analysis and design. Chapter 5 describes the '
    'implementation. Chapter 6 reports testing and quantitative results. Chapter 7 '
    'evaluates the system against objectives and research questions. Chapter 8 '
    'draws conclusions and identifies future work.',
]


# ═══════════════════════════════════════════════════════════════════
# Chapter 3 (unchanged)
# ═══════════════════════════════════════════════════════════════════

S31_INTRO = _bt.S31_INTRO
FR_HEADERS, FR_ROWS     = _bt.FR_HEADERS, _bt.FR_ROWS
S32_INTRO               = _bt.S32_INTRO
NFR_HEADERS, NFR_ROWS   = _bt.NFR_HEADERS, _bt.NFR_ROWS
UC_PARAS, S34           = _bt.UC_PARAS, _bt.S34


# ═══════════════════════════════════════════════════════════════════
# Chapter 4: Analysis and Design
# ═══════════════════════════════════════════════════════════════════

S41 = _bt.S41
NODE_HEADERS, NODE_ROWS = _bt.NODE_HEADERS, _bt.NODE_ROWS
EDGE_HEADERS, EDGE_ROWS = _bt.EDGE_HEADERS, _bt.EDGE_ROWS
S42_POST = _bt.S42_POST

# S43: remove raw Figure 4.1 placeholder; the build function inserts the real figure
S43 = [s for s in _bt.S43 if not s.startswith('[FIGURE')]

S44A = _bt.S44A
S44B = _bt.S44B

# S44C: reframe to lead with coverage, then secondary ranking gains
S44C = [
    _bt.S44C[0],  # formula unchanged
    'The embedding smoother\'s principal contribution is coverage: the '
    '26.1 percentage-point gain in source-role coverage (0.7389 to 1.0000) means '
    'the system can produce transition evidence for all ESCO source roles, not only '
    'those with direct training observations. A 63-configuration validation-only '
    'fine search (four neighbour-count values, four direct-weight values, three '
    'softmax temperatures, then a finer sweep around the best region) selected '
    '25 neighbours, direct weight 0.91, and temperature 0.06. This configuration '
    'was frozen before the test split was scored. Secondary ranking improvements '
    'over the direct baseline were Hits@5 +0.002 (0.3702 to 0.3723), Hits@10 '
    '+0.005 (0.5014 to 0.5059), and MRR +0.003 (0.2591 to 0.2618); these gains '
    'are modest and should not be interpreted as statistically significant without '
    'further testing.',
]

# S44D: add heuristic-prototype caveat
S44D = list(_bt.S44D) + [
    'The component weights (0.35, 0.15, 0.25, 0.25) represent an interpretable '
    'initial formulation rather than empirically calibrated values. Future work '
    'should validate weight contributions against user assessments of actual '
    'transition difficulty or career-outcome data. The TES is best understood as a '
    'heuristic diagnostic that makes transition effort visible and comparable rather '
    'than as a quantified causal measure of real-world career-transition difficulty.',
]

# S44E: add sentence explaining the AUC/ranking gap as a finding
_lp0, _lp1 = _bt.S44E
_lp1_extended = (
    _lp1 + ' The gap between AUC = 0.9344 on balanced pairs and Hits@5 = 0.0274 '
    'in full candidate ranking is itself a finding: it confirms that binary '
    'classification accuracy on sampled negatives does not reliably predict '
    'recommendation quality in a large retrieval problem, and motivates using '
    'link prediction only as coverage backfill.'
)
S44E = [_lp0, _lp1_extended]

S44F = _bt.S44F

# ── NEW 4.5 Research Contributions ───────────────────────────────────────────

S45_CONTRIBUTIONS = [
    'Seven research contributions address the limitations identified in Chapter 2. '
    'Each contribution is listed below with the gap it targets and the evidence '
    'supporting it.',

    'C1. Empirical TRANSITIONS_TO edges. Static occupational taxonomies encode '
    'structural relationships but not observed career mobility. This contribution '
    'derives 18,907 support-filtered directed edges from 2.48 million '
    'Karrierewege training-split career steps using exact ESCO label matching, '
    'providing a population-level empirical signal that no reviewed system '
    'incorporates. Evaluated on 247,247 held-out career steps.',

    'C2. Skill-gap-aware ranking. Semantic similarity cannot determine whether a '
    'specific user can access a role given their current skills. This contribution '
    'computes an accessibility score from declared owned skills against ESCO '
    'essential requirements, orders the shortlist from most-accessible to '
    'most-aspirational, and excludes negated or desired-but-not-yet-owned skills. '
    'The ranking ablation confirms that this changes role ordering relative to '
    'semantic-only ranking.',

    'C3. Embedding-smoothed transition inference. Approximately 26% of ESCO source '
    'roles have no direct training-split transitions. Semantic-neighbour pooling '
    'of transition distributions raises source-role coverage from 0.7389 to '
    '1.0000 while maintaining ranking quality (Hits@5 0.3702 to 0.3723). '
    'Configuration was validated on the validation split and frozen before the '
    'test split was scored.',

    'C4. Transition Effort Score (TES). No reviewed system provides an '
    'interpretable estimate of transition difficulty. The TES combines IDF-weighted '
    'skill gap magnitude, occupational domain distance, empirical transition '
    'support, and skill transferability into a single score with three effort '
    'bands. The formulation is a heuristic prototype; weight calibration against '
    'outcome data is identified as future work.',

    'C5. KG link prediction. Observed transitions are absent for infrequently '
    'occurring role pairs. A LightGBM classifier trained on nine graph-structural '
    'features achieves AUC = 0.9344 and average precision = 0.8186 on five-fold '
    'cross-validation. Standalone held-out ranking (Hits@5 = 0.0274) confirms the '
    'classifier is used appropriately as labeled missing-edge backfill rather than '
    'a primary ranking signal.',

    'C6. Graph-provenance faithfulness and explanation chains. LLM outputs in '
    'recommendation systems can reference unsupported entities. Post-generation '
    'BFS reachability verification produces a faithfulness score, and typed '
    'explanation chains (TRANSITIONS_TO, SIMILAR_TO, REQUIRES) make every '
    'recommendation inspectable. Both are implemented and tested.',

    'C7. Deterministic Graph-RAG architecture. A strict separation between '
    'deterministic graph ranking and LLM synthesis ensures that all scoring, '
    'traversal, and ordering decisions are reproducible and auditable. The system '
    'is deployed on Vercel with Neo4j AuraDB and Qdrant Cloud as authoritative '
    'data stores and is verified by 150 automated tests.',
]

# S46 = Frontend Design (was S45 in build_thesis.py)
S46_FRONTEND = _bt.S45


# ═══════════════════════════════════════════════════════════════════
# Chapter 5: Implementation (trimmed for word count)
# ═══════════════════════════════════════════════════════════════════

S51 = _bt.S51

# S52: drop the final rebuild_databases paragraph (already covered in S51)
S52 = _bt.S52[:-1]  # remove last element (the rebuild_databases paragraph)

S53 = _bt.S53
S54 = _bt.S54
S55 = _bt.S55

# S56: compress to one shorter paragraph pair
S56 = [
    'An optional 12-node LangGraph orchestration layer (LangChain Inc., 2024), '
    'activated by USE_LANGGRAPH=true, replaces the classic seven-step loop with a '
    'typed state graph whose nodes include qualification scoring, per-role skill '
    'gap analysis, and phased learning-plan generation. The execution sequence for '
    'full-context requests is: retrieval, ranking, qualification, traversal, effort, '
    'skill_gap, courses, learning_plan, generation, faithfulness, explanation, END.',
    'Partial-context requests follow a shorter route (retrieval_partial, ranking, '
    'traversal, explore, END), skipping effort, generation, and explanation. Both '
    'paths share the same hybrid retriever, ensuring retrieval logic is not '
    'duplicated.',
]

# S57: trim
S57 = [
    'The complete source code is available at '
    'https://github.com/marvisrego/KnowledgeGraph_Recommendation.git. The '
    'repository contains all Python source modules, the Flask application, '
    '150 unit tests in tests/, and the committed public_react/ React bundle. '
    'Raw datasets, graph binaries, and the Chroma index are excluded; the '
    'authoritative copies reside in Neo4j AuraDB and Qdrant Cloud. '
    'The link prediction model is committed as a portable JSON artifact.',
]


# ═══════════════════════════════════════════════════════════════════
# Chapter 6: Testing and Results
# ═══════════════════════════════════════════════════════════════════

# Evaluation methodology paragraph (prepended to Chapter 6)
S6_METHODOLOGY = [
    'The evaluation follows a pre-registered hold-out design: training-split data '
    'inform the knowledge graph edges and the embedding smoother; the validation '
    'split selects hyperparameters only; and the test split is scored exactly once '
    'after all configurations are frozen. Leakage prevention is enforced by the '
    'is_training_transition() predicate, which admits as observed evidence only '
    'edges carrying relation="TRANSITIONS_TO", source="karrierewege", and '
    'split="train". Metrics follow standard KG recommendation conventions '
    '(Chicaiza and Valdiviezo-Diaz, 2021): Hits@K, MRR, and source-role coverage '
    'for transition ranking; AUC and average precision for link prediction.',
]

S61 = _bt.S61

TEST_TABLE_HEADERS = _bt.TEST_TABLE_HEADERS
TEST_TABLE_ROWS    = _bt.TEST_TABLE_ROWS
S62_POST           = _bt.S62_POST
S63                = _bt.S63
HELD_OUT_HEADERS   = _bt.HELD_OUT_HEADERS
HELD_OUT_ROWS      = _bt.HELD_OUT_ROWS
S64                = _bt.S64
S65                = _bt.S65
S66                = _bt.S66
S67                = _bt.S67


# ═══════════════════════════════════════════════════════════════════
# Chapter 7: Evaluation
# ═══════════════════════════════════════════════════════════════════

OBJ_HEADERS = _bt.OBJ_HEADERS
OBJ_ROWS    = _bt.OBJ_ROWS

# S71_POST: trim second paragraph
S71_POST = [
    _bt.S71_POST[0],
    'O5 illustrates an important distinction: the link predictor\'s AUC of '
    '0.9344 on balanced pairs is high, but standalone held-out ranking '
    '(Hits@5 = 0.0274) confirms that binary classification accuracy does not '
    'transfer to full candidate ranking. This gap is treated as a meaningful '
    'finding rather than a failure, and it justifies the architectural decision '
    'to use link prediction only as a labeled coverage backfill.',
]

S72 = _bt.S72

FR_EVAL_HEADERS  = _bt.FR_EVAL_HEADERS
FR_EVAL_ROWS     = _bt.FR_EVAL_ROWS
NFR_EVAL_HEADERS = _bt.NFR_EVAL_HEADERS

# NFR_EVAL_ROWS: tighten the Notes/Evidence column
NFR_EVAL_ROWS = [
    ('NFR1', 'Response latency <= 60s', 'Met', 'Full-context responses under 30s locally'),
    ('NFR2', 'Source-role coverage >= 0.73 before smoothing', 'Met', 'Direct baseline 0.7389'),
    ('NFR3', 'Recommendations attributable to typed evidence', 'Met', 'Explanation chains per recommendation'),
    ('NFR4', 'No personal user data stored', 'Met', 'No session persistence; role-level abstractions only'),
    ('NFR5', 'LLM excluded from scoring and traversal', 'Met', 'LLM called only at intent routing and generation'),
    ('NFR6', 'Process-level locks for concurrent startup', 'Met', 'Graph, Qdrant, smoother, LP each lock-protected'),
    ('NFR7', 'Usable on desktop and mobile', 'Met', 'Playwright checks at 1440, 1280, 820, 390, 320px; no WCAG violations'),
    ('NFR8', 'Only training transitions as observed evidence', 'Met', 'is_training_transition() predicate in 9 components'),
]

S74 = _bt.S74
S75 = _bt.S75

# ── NEW 7.6 Ethics and Responsible Use ───────────────────────────────────────

S76 = [
    'An ethics screening form for this project is included in the Appendix. The '
    'form was completed at project inception and confirmed that no ethical review '
    'was required because the project uses only publicly available, '
    'population-level occupational datasets and does not involve human '
    'participants, personally identifiable information, or sensitive individual '
    'records.',

    'Several responsible-use considerations apply to the deployed system. '
    'First, Karrierewege reflects German labour-market patterns from a specific '
    'historical period; transition frequencies observed in that corpus may not '
    'generalise to other national markets, economic conditions, or demographic '
    'groups. The system is accordingly designed as a decision-support tool: '
    'transition evidence is described to users as population-level observations, '
    'and role cards present the full Low-to-High effort range rather than '
    'suppressing aspirational options.',

    'Second, presenting historically common transitions as evidence carries a '
    'risk of reinforcing patterns that may reflect historical labour-market '
    'constraints rather than optimal career paths. Users and any institutional '
    'deployers should be aware that the system reflects past trajectories, not '
    'prescriptive advice. Third, no persistent user profiling is performed; the '
    'system operates on declared role and skill abstractions within a single '
    'browser session and does not accumulate individual career history.',
]


# ═══════════════════════════════════════════════════════════════════
# Chapter 8: Conclusions (trimmed)
# ═══════════════════════════════════════════════════════════════════

S81 = [
    'This thesis designed, implemented, and evaluated a Graph-RAG career '
    'recommendation system grounded in a typed occupational knowledge graph '
    'combining O*NET 30.3 and ESCO v1.2, enriched with 18,907 empirical career '
    'transition edges derived from 2.48 million Karrierewege training-split career '
    'steps. Seven contributions were implemented and evaluated. On the held-out '
    'test split the embedding-smoothed pipeline achieves Hits@5 = 0.3723, '
    'MRR = 0.2618, and full source-role coverage (1.0000); the link prediction '
    'classifier achieves five-fold CV AUC = 0.9344. The system is deployed on '
    'Vercel with Neo4j AuraDB and Qdrant Cloud as authoritative data stores, and '
    'GitHub Actions automates link prediction model retraining.',
]

S82 = [
    'Career services teams at universities, transition coaching practices, and '
    'training providers could use this system to offer structured, evidence-grounded '
    'career guidance at scale. The transparency design, in which every recommendation '
    'carries typed graph evidence, makes the system auditable in a way that black-box '
    'match scores are not. Training providers could aggregate skill gap data across '
    'users to identify which missing skills appear most frequently for transitions '
    'into high-demand roles, informing course catalogue decisions based on empirical '
    'demand rather than subjective assessment.',
]

S83 = [
    'Two theoretical contributions stand out. First, combining empirical transition '
    'edges with embedding-smoothed inference establishes a new design pattern for '
    'occupational KG recommendation: real career trajectory data serve as the '
    'primary ranking signal, with embeddings extending that signal to '
    'sparsely-observed roles. This addresses the gap identified by Chicaiza and '
    'Valdiviezo-Diaz (2021) regarding the absence of empirical trajectory evidence '
    'in occupational KG systems. Second, the Transition Effort Score provides the '
    'first multi-factor operationalisation of role-transition difficulty that '
    'integrates skill gap, domain distance, empirical support, and transferability, '
    'though calibration against outcome data remains future work.',
]

S84 = _bt.S84

S85 = [
    'Five directions are identified for future work: (1) a formal user study with '
    'career changers and students rating recommendation relevance and evidence '
    'clarity; (2) TES weight calibration against career-outcome data; '
    '(3) incorporating additional national labour-market trajectory datasets such '
    'as JobHop to broaden geographic coverage; (4) retraining the link predictor '
    'with harder negatives and the extended 11-feature extractor to improve '
    'held-out ranking quality; (5) an administration interface for the database '
    'rebuild pipeline to support non-technical institutional deployers.',
]


# ═══════════════════════════════════════════════════════════════════
# User Guide (unchanged)
# ═══════════════════════════════════════════════════════════════════

UG_PREREQ           = _bt.UG_PREREQ
UG_CHAT             = _bt.UG_CHAT
UG_LOCAL            = _bt.UG_LOCAL
UG_REBUILD          = _bt.UG_REBUILD
TROUBLESHOOT_HEADERS = _bt.TROUBLESHOOT_HEADERS
TROUBLESHOOT_ROWS   = _bt.TROUBLESHOOT_ROWS


# ═══════════════════════════════════════════════════════════════════
# Bibliography (unchanged)
# ═══════════════════════════════════════════════════════════════════

NEW_BIB = _bt.NEW_BIB


# ═══════════════════════════════════════════════════════════════════
# Build
# ═══════════════════════════════════════════════════════════════════

def build_improved():
    doc = Document()
    set_defaults(doc)

    # ── Title page ─────────────────────────────────────────────────
    tp = doc.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp.paragraph_format.space_before = Pt(60)
    r = tp.add_run(TITLE)
    r.bold = True
    r.font.size = Pt(15)

    tp2 = doc.add_paragraph()
    tp2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp2.add_run(SUBTITLE).italic = True

    for _ in range(4):
        doc.add_paragraph()

    for label, value in [
        ('Name:',            STUDENT_NAME),
        ('Student Number:',  STUDENT_NUMBER),
        ('Programme:',       PROGRAMME),
        ('Supervisor:',      SUPERVISOR),
        ('Institution:',     INSTITUTION),
        ('Module:',          MODULE),
        ('Submission Date:', SUBMIT_DATE),
    ]:
        lp = doc.add_paragraph()
        lp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r1 = lp.add_run(label + '  ')
        r1.bold = True
        lp.add_run(value)

    pb(doc)

    # ── Abstract ───────────────────────────────────────────────────
    h(doc, 'Abstract', 1)
    for para in ABSTRACT:
        p(doc, para)
    pb(doc)

    # ── Table of Contents ──────────────────────────────────────────
    h(doc, 'Table of Contents', 1)
    add_toc(doc)
    pb(doc)

    # ── Acknowledgements ───────────────────────────────────────────
    h(doc, 'Acknowledgements', 1)
    for para in ACKNOWLEDGEMENTS:
        p(doc, para)
    pb(doc)

    # ── Chapter 1 ──────────────────────────────────────────────────
    h(doc, 'Chapter 1: Introduction', 1)
    h(doc, '1.1 Background', 2)
    for para in S11:
        p(doc, para)
    h(doc, '1.2 Problem Statement', 2)
    for para in S12:
        p(doc, para)
    h(doc, '1.3 Aims and Objectives', 2)
    for para in S13:
        p(doc, para)
    h(doc, '1.4 Dissertation Organisation', 2)
    for para in S14:
        p(doc, para)
    pb(doc)

    # ── Chapter 2: Literature Review (improved extraction) ─────────
    lit_items, bib_items = extract_lit_review_with_tables(SOURCE_DOCX)
    for item in lit_items:
        _add_lit_item(doc, item)
    pb(doc)

    # ── Chapter 3 ──────────────────────────────────────────────────
    h(doc, 'Chapter 3: Requirements Specification', 1)
    h(doc, '3.1 Functional Requirements', 2)
    p(doc, S31_INTRO)
    doc.add_paragraph()
    caption(doc, 'Table 3.1: Functional requirements.')
    add_table(doc, FR_HEADERS, FR_ROWS)
    h(doc, '3.2 Non-Functional Requirements', 2)
    p(doc, S32_INTRO)
    doc.add_paragraph()
    caption(doc, 'Table 3.2: Non-functional requirements.')
    add_table(doc, NFR_HEADERS, NFR_ROWS)
    h(doc, '3.3 Use Cases', 2)
    for para in UC_PARAS:
        p(doc, para)
    h(doc, '3.4 Usability Assessment', 2)
    for para in S34:
        p(doc, para)
    pb(doc)

    # ── Chapter 4 ──────────────────────────────────────────────────
    h(doc, 'Chapter 4: Analysis and Design', 1)

    h(doc, '4.1 System Architecture', 2)
    for para in S41:
        p(doc, para)

    h(doc, '4.2 Knowledge Graph Design', 2)
    p(doc, 'The knowledge graph uses seven node types (Table 4.1) and nine typed '
           'edge relations (Table 4.2).')
    doc.add_paragraph()
    caption(doc, 'Table 4.1: Node types in the occupational knowledge graph.')
    add_table(doc, NODE_HEADERS, NODE_ROWS)
    caption(doc, 'Table 4.2: Edge types and their key attributes.')
    add_table(doc, EDGE_HEADERS, EDGE_ROWS)
    for para in S42_POST:
        p(doc, para)

    h(doc, '4.3 Inference Pipeline Design', 2)
    p(doc, S43[0])  # "The inference pipeline runs in seven sequential steps..."
    # Insert Figure 4.1
    try:
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            fig_path = f.name
        generate_pipeline_figure(fig_path)
        doc.add_picture(fig_path, width=Cm(14))
        cap_para = doc.add_paragraph()
        cap_run = cap_para.add_run(
            'Figure 4.1: Inference pipeline activity diagram. The left path '
            'handles full-context requests; the right path handles partial-context '
            '(has_context = false) requests and exits after graph traversal.'
        )
        cap_run.italic = True
        cap_run.font.size = Pt(9)
        cap_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap_para.paragraph_format.space_after = Pt(10)
        os.unlink(fig_path)
    except Exception as exc:
        p(doc, f'[Figure 4.1 could not be generated: {exc}]')
    for para in S43[1:]:
        p(doc, para)

    h(doc, '4.4 Novel Contribution Design', 2)
    h(doc, '4.4.1 Empirical Transition Edges', 3)
    for para in S44A:
        p(doc, para)
    h(doc, '4.4.2 Skill-Gap-Aware Ranking', 3)
    for para in S44B:
        p(doc, para)
    h(doc, '4.4.3 Embedding-Smoothed Transition Inference', 3)
    for para in S44C:
        p(doc, para)
    h(doc, '4.4.4 Transition Effort Score', 3)
    for para in S44D:
        p(doc, para)
    h(doc, '4.4.5 Knowledge Graph Link Prediction', 3)
    for para in S44E:
        p(doc, para)
    h(doc, '4.4.6 Faithfulness Verification and Explanation Chains', 3)
    for para in S44F:
        p(doc, para)

    h(doc, '4.5 Research Contributions', 2)
    for para in S45_CONTRIBUTIONS:
        p(doc, para)

    h(doc, '4.6 Frontend Design', 2)
    for para in S46_FRONTEND:
        p(doc, para)

    pb(doc)

    # ── Chapter 5 ──────────────────────────────────────────────────
    h(doc, 'Chapter 5: Implementation', 1)
    h(doc, '5.1 Development Environment', 2)
    for para in S51:
        p(doc, para)
    h(doc, '5.2 Knowledge Graph Construction Pipeline', 2)
    for para in S52:
        p(doc, para)
    h(doc, '5.3 Hybrid Retrieval and Training-Only Contract', 2)
    for para in S53:
        p(doc, para)
    h(doc, '5.4 Skill-Gap, Effort, Faithfulness, and Explainability', 2)
    for para in S54:
        p(doc, para)
    h(doc, '5.5 Link Prediction Training and Runtime', 2)
    for para in S55:
        p(doc, para)
    h(doc, '5.6 Agent Orchestration', 2)
    for para in S56:
        p(doc, para)
    h(doc, '5.7 Source Code', 2)
    for para in S57:
        p(doc, para)
    pb(doc)

    # ── Chapter 6 ──────────────────────────────────────────────────
    h(doc, 'Chapter 6: Testing and Results', 1)
    for para in S6_METHODOLOGY:
        p(doc, para)
    h(doc, '6.1 Test Strategy', 2)
    for para in S61:
        p(doc, para)
    h(doc, '6.2 Unit Test Suite', 2)
    caption(doc, 'Table 6.1: Unit test files and case counts.')
    add_table(doc, TEST_TABLE_HEADERS, TEST_TABLE_ROWS)
    for para in S62_POST:
        p(doc, para)
    h(doc, '6.3 Live API Smoke Tests', 2)
    for para in S63:
        p(doc, para)
    h(doc, '6.4 Held-out Transition Evaluation', 2)
    caption(doc, 'Table 6.2: Held-out Karrierewege transition evaluation, '
                 'test split (247,247 career steps, 56,850 person-disjoint trajectories).')
    add_table(doc, HELD_OUT_HEADERS, HELD_OUT_ROWS)
    for para in S64:
        p(doc, para)
    h(doc, '6.5 Link Prediction Evaluation', 2)
    for para in S65:
        p(doc, para)
    h(doc, '6.6 Ranking and Pipeline Ablation', 2)
    for para in S66:
        p(doc, para)
    h(doc, '6.7 Faithfulness Verification', 2)
    for para in S67:
        p(doc, para)
    pb(doc)

    # ── Chapter 7 ──────────────────────────────────────────────────
    h(doc, 'Chapter 7: Evaluation', 1)
    h(doc, '7.1 Objectives Evaluation', 2)
    caption(doc, 'Table 7.1: Project objectives and outcomes.')
    add_table(doc, OBJ_HEADERS, OBJ_ROWS)
    for para in S71_POST:
        p(doc, para)
    h(doc, '7.2 Research Questions', 2)
    for para in S72:
        p(doc, para)
    h(doc, '7.3 Requirements Evaluation', 2)
    caption(doc, 'Table 7.2: Functional requirements evaluation.')
    add_table(doc, FR_EVAL_HEADERS, FR_EVAL_ROWS)
    caption(doc, 'Table 7.3: Non-functional requirements evaluation.')
    add_table(doc, NFR_EVAL_HEADERS, NFR_EVAL_ROWS)
    h(doc, '7.4 Comparison to Prior Work', 2)
    for para in S74:
        p(doc, para)
    h(doc, '7.5 Limitations of the Evaluation', 2)
    for para in S75:
        p(doc, para)
    h(doc, '7.6 Ethics and Responsible Use', 2)
    for para in S76:
        p(doc, para)
    pb(doc)

    # ── Chapter 8 ──────────────────────────────────────────────────
    h(doc, 'Chapter 8: Conclusions and Further Work', 1)
    h(doc, '8.1 Summary', 2)
    for para in S81:
        p(doc, para)
    h(doc, '8.2 Managerial Implications', 2)
    for para in S82:
        p(doc, para)
    h(doc, '8.3 Theoretical Implications', 2)
    for para in S83:
        p(doc, para)
    h(doc, '8.4 Limitations', 2)
    for para in S84:
        p(doc, para)
    h(doc, '8.5 Future Work', 2)
    for para in S85:
        p(doc, para)
    pb(doc)

    # ── User Guide ─────────────────────────────────────────────────
    h(doc, 'User Guide', 1)
    h(doc, 'Accessing the System', 2)
    for para in UG_PREREQ:
        p(doc, para)
    h(doc, 'Using the Chat Interface and Knowledge Graph Viewer', 2)
    for para in UG_CHAT:
        p(doc, para)
    h(doc, 'Running Locally', 2)
    for para in UG_LOCAL:
        p(doc, para)
    h(doc, 'Rebuilding Databases and Retraining the Model', 2)
    for para in UG_REBUILD:
        p(doc, para)
    h(doc, 'Troubleshooting', 2)
    caption(doc, 'Table UG.1: Common issues and resolutions.')
    add_table(doc, TROUBLESHOOT_HEADERS, TROUBLESHOOT_ROWS)
    pb(doc)

    # ── Bibliography ───────────────────────────────────────────────
    h(doc, 'Bibliography', 1)
    for item in bib_items:
        _add_lit_item(doc, item)
    for entry in NEW_BIB:
        p(doc, entry)

    # ── Appendix: Ethics Form ──────────────────────────────────────
    h(doc, 'Appendix: Ethics Form', 1)
    p(doc,
      'The Middlesex University Research Ethics Screening Form for this project '
      'is reproduced below as submitted. The project uses publicly available '
      'occupational datasets (O*NET, ESCO, Karrierewege) and does not involve '
      'human participants, personally identifiable information, or sensitive data '
      'beyond aggregate occupational records. All screening questions were '
      'answered No, indicating that full ethical review was not required.')
    # Copy ethics form paragraphs from the existing generated thesis
    _copy_ethics_form(doc)

    doc.save(OUTPUT_DOCX)
    print(f'Saved: {OUTPUT_DOCX}')


def _copy_ethics_form(dest_doc):
    """Copy the ethics form from Career_KG_Thesis.docx into dest_doc."""
    if not os.path.exists(ORIGINAL_DOCX):
        p(dest_doc, '[Ethics form not found — please append manually.]')
        return
    try:
        src = Document(ORIGINAL_DOCX)
        items = list(iter_block_items(src))
        ethics_start = None
        for i, item in enumerate(items):
            if isinstance(item, DocxParagraph) and \
               'Research Ethics Screening Form' in item.text:
                ethics_start = i
                break
        if ethics_start is None:
            p(dest_doc, '[Ethics form not found in Career_KG_Thesis.docx — '
                        'please append manually.]')
            return
        for item in items[ethics_start:]:
            if isinstance(item, DocxTable):
                clone_table_portable(dest_doc, item)
            else:
                clone_para(dest_doc, item)
    except Exception as exc:
        p(dest_doc, f'[Ethics form copy failed: {exc}]')


# ═══════════════════════════════════════════════════════════════════
# Quality check
# ═══════════════════════════════════════════════════════════════════

def quality_check(docx_path):
    """Scan for common issues and report to stdout."""
    sep = '-' * 50
    print(f'\n{sep}')
    print('Quality Check')
    print(sep)
    doc = Document(docx_path)
    issues = []
    em_dash_count = 0
    for para in doc.paragraphs:
        t = para.text
        if '—' in t or '–' in t:
            em_dash_count += 1
        for flag in ('[FIGURE', '[TABLE', '[INSERT', 'TODO', 'FIXME',
                     'delve into', 'it is important to note', 'crucial'):
            if flag.lower() in t.lower():
                issues.append(f'  FLAG "{flag}" in: {t[:80]}')
    if em_dash_count:
        issues.append(f'  {em_dash_count} paragraph(s) still contain em/en dashes')
    if issues:
        print('ISSUES FOUND:')
        for iss in issues:
            print(iss)
    else:
        print('  No issues found.')

    # Word count (paragraphs only, excludes table cells)
    words = sum(len(para.text.split()) for para in doc.paragraphs)
    print(f'  Paragraph word count (estimate, excl. table cells): {words:,}')
    print(f'  Total paragraphs: {len(doc.paragraphs)}')
    print(f'  Total tables: {len(doc.tables)}')
    print(sep)


# ═══════════════════════════════════════════════════════════════════
# Entry point
# ═══════════════════════════════════════════════════════════════════

if __name__ == '__main__':
    print('Building improved thesis...')
    build_improved()
    quality_check(OUTPUT_DOCX)
    print('Done.')
