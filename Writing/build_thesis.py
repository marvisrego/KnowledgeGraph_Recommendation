#!/usr/bin/env python3
"""
build_thesis.py
Assembles Career_KG_Thesis.docx from new chapter content and the
existing Literature Review extracted from Career_KG_Submission.docx.

Usage:  python Writing/build_thesis.py
Output: Writing/Career_KG_Thesis.docx
"""

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SOURCE_DOCX = os.path.join(BASE_DIR, 'Career_KG_Submission.docx')
OUTPUT_DOCX = os.path.join(BASE_DIR, 'Career_KG_Thesis.docx')


# ═══════════════════════════════════════════════════════════════════
# Document helpers
# ═══════════════════════════════════════════════════════════════════

def set_defaults(doc):
    sec = doc.sections[0]
    sec.page_width  = Cm(21.0)
    sec.page_height = Cm(29.7)
    for attr in ('left_margin', 'right_margin', 'top_margin', 'bottom_margin'):
        setattr(sec, attr, Cm(2.54))
    doc.styles['Normal'].font.name = 'Calibri'
    doc.styles['Normal'].font.size = Pt(12)


def h(doc, text, level):
    return doc.add_heading(text, level=level)


def p(doc, text):
    para = doc.add_paragraph(text, style='Normal')
    para.paragraph_format.space_after = Pt(8)
    return para


def caption(doc, text):
    para = doc.add_paragraph(style='Normal')
    run = para.add_run(text)
    run.bold = True
    run.font.size = Pt(10)
    para.paragraph_format.space_before = Pt(6)
    para.paragraph_format.space_after  = Pt(3)
    return para


def add_table(doc, headers, rows):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = 'Table Grid'
    hdr_cells = t.rows[0].cells
    for i, hdr in enumerate(headers):
        hdr_cells[i].text = hdr
        hdr_cells[i].paragraphs[0].runs[0].bold = True
    for ri, row_data in enumerate(rows):
        cells = t.rows[ri + 1].cells
        for ci, val in enumerate(row_data):
            cells[ci].text = str(val)
            cells[ci].paragraphs[0].paragraph_format.space_after = Pt(2)
    doc.add_paragraph()
    return t


def pb(doc):
    doc.add_page_break()


def add_toc(doc):
    """Insert a Word TOC field. Open in Word and press F9 or right-click > Update Field."""
    para = doc.add_paragraph()
    run = para.add_run()
    fld_begin = OxmlElement('w:fldChar')
    fld_begin.set(qn('w:fldCharType'), 'begin')
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = r' TOC \o "1-3" \h \z \u '
    fld_end = OxmlElement('w:fldChar')
    fld_end.set(qn('w:fldCharType'), 'end')
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)
    note = doc.add_paragraph()
    note.paragraph_format.space_before = Pt(6)
    nr = note.add_run(
        '(Right-click this area in Word and select Update Field > Update entire table '
        'to populate page numbers before submission.)'
    )
    nr.italic = True
    nr.font.size = Pt(9)


# ═══════════════════════════════════════════════════════════════════
# Extract Literature Review from existing submission docx
# ═══════════════════════════════════════════════════════════════════

def extract_lit_review(source_path):
    """
    Returns (lit_paras, bib_paras).
    lit_paras  : paragraphs from the real Chapter 2 heading up to (not
                 including) the Appendix or Bibliography heading.
    bib_paras  : paragraphs after the Bibliography heading.

    TOC entries for the same headings are excluded by the no-tab check:
    TOC entries contain a tab before the page number; real headings do not.
    """
    src = Document(source_path)
    paras = src.paragraphs
    lit_start = appendix_idx = bib_idx = None
    for i, para in enumerate(paras):
        raw = para.text
        txt = raw.strip()
        is_toc = '\t' in raw   # TOC entries have a tab before the page number
        if lit_start is None and 'Chapter 2' in txt and 'Literature Review' in txt and not is_toc:
            lit_start = i
        elif lit_start is not None:
            if appendix_idx is None and not is_toc and txt in ('Appendix', 'Appendices', '8. Appendix'):
                appendix_idx = i
            if bib_idx is None and not is_toc and txt == 'Bibliography':
                bib_idx = i
    if lit_start is None:
        raise ValueError('Chapter 2 heading not found in source document.')
    lit_end   = appendix_idx if appendix_idx is not None else (bib_idx if bib_idx is not None else len(paras))
    bib_start = (bib_idx + 1) if bib_idx is not None else None
    return paras[lit_start:lit_end], (paras[bib_start:] if bib_start else [])


def clone_para(doc, src_para):
    new_para = doc.add_paragraph()
    try:
        new_para.style = src_para.style
    except KeyError:
        pass
    new_para.paragraph_format.left_indent  = src_para.paragraph_format.left_indent
    new_para.paragraph_format.space_after  = src_para.paragraph_format.space_after
    for run in src_para.runs:
        nr = new_para.add_run(run.text)
        nr.bold      = run.bold
        nr.italic    = run.italic
        nr.underline = run.underline
        if run.font.size:
            nr.font.size = run.font.size
        if run.font.name:
            nr.font.name = run.font.name
    return new_para


# ═══════════════════════════════════════════════════════════════════
# Metadata
# ═══════════════════════════════════════════════════════════════════

TITLE          = 'Navigating Professional Trajectories: A Graph-RAG and AI-Enhanced Knowledge Graph Recommendation Framework'
SUBTITLE       = 'Explainable career transitions, skill-gap detection, and learning guidance using occupational and labour-market data'
STUDENT_NAME   = 'Marvis Stewart Rego'
STUDENT_NUMBER = 'M01094296'
PROGRAMME      = 'MSc Data Science and Artificial Intelligence'
SUPERVISOR     = 'Dr Siddhaling Urolagin'
INSTITUTION    = 'Middlesex University London'
SUBMIT_DATE    = 'September 2026'
MODULE         = 'CST4099'


# ═══════════════════════════════════════════════════════════════════
# Acknowledgements
# ═══════════════════════════════════════════════════════════════════

ACKNOWLEDGEMENTS = [
    'The successful completion of this project would not have been possible without the guidance, encouragement, and support of a number of people, and it is a pleasure to acknowledge them here.',
    'Foremost, sincere gratitude is extended to Dr. Siddhaling Urolagin, Supervisor and Module Leader for CST4099 at Middlesex University London, who proposed this research direction and provided consistent academic guidance throughout the project. Dr. Urolagin suggested the foundational idea of building a knowledge-graph-based career recommendation system, guided the choice of methodology, offered critical feedback on the evaluation approach, and recommended several of the improvements implemented across the project lifecycle, including the transition effort metric and the link prediction contribution. The quality of the final system owes a great deal to those conversations.',
    'Gratitude is also extended to family and friends for their patience and encouragement throughout the duration of this programme at Middlesex University. Their support made this work possible.',
]


# ═══════════════════════════════════════════════════════════════════
# Abstract
# ═══════════════════════════════════════════════════════════════════

ABSTRACT = [
    'Career guidance systems typically rank job titles or course lists without explaining why a role is attainable, which skills a user is missing, or what learning resources would close those gaps. Existing knowledge-graph recommendation architectures, while effective on entertainment and e-commerce datasets, have not been validated on occupational taxonomies enriched with empirical career transition data. No published system integrates occupational taxonomy grounding, skill-gap scoring, transition effort estimation, and live learning guidance within a single transparent pipeline.',
    'This project addresses that gap by building a Graph-RAG career recommendation system over a typed occupational knowledge graph combining O*NET 30.3 (893 roles) and ESCO v1.2 (3,039 roles), enriched with 18,907 empirical career transition edges derived from 2.48 million training-split career steps in the Karrierewege dataset, an ESCO-labelled German career trajectory corpus. Seven novel technical contributions were designed, implemented, and evaluated: empirical TRANSITIONS_TO edges derived from real career trajectories; skill-gap-aware ranking ordering roles from most accessible to most aspirational; embedding-smoothed transition inference extending coverage to source roles with no direct training observations; a Transition Effort Score combining IDF-weighted skill gap magnitude, domain distance, empirical support, and skill transferability; knowledge graph link prediction using a LightGBM classifier with nine graph-structural features; graph-provenance faithfulness verification; and provenance-traced explanation chains. A React 19 web interface deployed on Vercel exposes the pipeline through a chatbot that renders visual career paths, skill gap indicators, and Coursera course recommendations, backed by Neo4j AuraDB and Qdrant Cloud.',
    'On the held-out Karrierewege test split, the embedding-smoothed pipeline achieves Hits@5 = 0.3723, Hits@10 = 0.5059, MRR = 0.2618, and full source-role coverage (1.0000), compared with a direct-edge baseline of Hits@5 = 0.3702 and coverage = 0.7389. The link prediction classifier achieves five-fold cross-validation AUC = 0.9344 and average precision = 0.8186. These results demonstrate that combining empirical transition evidence with semantic smoothing improves coverage materially without degrading ranking quality, and that a strictly bounded language model within a deterministic knowledge-graph pipeline can produce traceable, evidence-grounded career guidance.',
]


# ═══════════════════════════════════════════════════════════════════
# Chapter 1: Introduction
# ═══════════════════════════════════════════════════════════════════

S11 = [
    'The contemporary labour market is characterised by accelerating skill obsolescence, a proliferation of job titles that are neither standardised nor comparable across employers, and a growing distance between formal qualifications and employer expectations. The World Economic Forum (2023) estimates that 44 per cent of workers\' core skills are expected to change by 2027, driven by automation, digitalisation, and structural economic shifts. Career transitions have become more common and more consequential, yet the tools most widely available to people planning those transitions remain limited in what they explain.',
    'Occupational data infrastructures now provide a structured foundation for more informative guidance. The O*NET 30.3 database (National Center for O*NET Development, 2026) documents over 900 occupations with skill and knowledge requirements, importance ratings, task profiles, and education levels for the United States labour market. The European Commission\'s ESCO framework (European Commission, 2024) covers more than 2,900 occupations and 13,890 skills and competences across 27 European languages, making it suitable for cross-regional career guidance and multilingual skill alignment. These resources encode rich occupational knowledge, but few deployed guidance tools exploit their full structure at the individual level.',
    'Most career guidance tools available online, including job-board recommender systems, skills-assessment platforms, and general-purpose conversational agents, return ranked lists of job titles accompanied by a broad match score. They do not explain why a specific role is attainable for a specific user, do not compare the user\'s declared skills against standardised requirements, and do not link the output to actionable learning resources. The result is guidance that users receive but cannot directly act upon.',
    'Knowledge-graph-based recommendation has been shown to improve quality over collaborative filtering in entertainment and e-commerce settings. RippleNet (Wang, H. et al., 2018), KGCN (Wang, H. et al., 2019), KGAT (Wang, X. et al., 2019), and CKAN (Wang, Z. et al., 2020) each demonstrate that structured multi-hop reasoning over a knowledge graph outperforms matrix factorisation on standard benchmarks. More recently, KGGLM (Balloccu et al., 2024) combines knowledge graph representation with a generative language model to produce both recommendations and natural-language explanations. As Chicaiza and Valdiviezo-Diaz (2021) note in their comprehensive survey of the field, however, these architectures have been validated almost exclusively on movie, book, and music graphs rather than occupational knowledge structures. The most recent work in the career-transition space, Striebel et al. (2026), builds a heterogeneous graph for explainable course recommendation motivated by career transitions but relies on static skill-to-course mappings and does not incorporate empirical role-transition observations from real career data.',
]

S12 = [
    'Three interconnected problems constrain the usefulness of current career guidance tools for people planning concrete transitions.',
    'The first problem is a lack of transparency in recommendation reasoning. Most systems return ranked role titles with numerical match scores but provide no path from the user\'s current state to the recommended role. A recommendation is only actionable when the user can understand what evidence supports it and what steps it implies. Without a traceable reasoning chain, the output may be accurate in aggregate but not usable by any individual.',
    'The second problem is that skill gaps remain unquantified. Career changers and graduates need to know not only which roles are broadly similar to their profile, but precisely which required skills they do not yet have. Aggregate similarity scores conflate semantic proximity with specific competence gaps. A standardised comparison against role requirements from a recognised occupational taxonomy can produce a structured gap that users can address through targeted learning, rather than a score they are left to interpret on their own.',
    'The third problem is that skill-gap analysis and learning-resource retrieval are treated as separate activities with no shared evidence chain. Even when a tool identifies missing skills, recommending relevant learning resources requires additional manual searching. No reviewed system links the computed skill gap directly to a real-time retrieval of current courses aligned to those specific gaps at the point of recommendation.',
    'This project addresses all three problems within a single pipeline by grounding all recommendation logic in a deterministic occupational knowledge graph and restricting the role of a large language model to two strictly bounded functions: parsing the user\'s natural-language query into structured input, and synthesising a grounded explanation from retrieved graph context.',
]

S13 = [
    'The aim of this project is to design, implement, and evaluate a transparent knowledge-graph-based career recommendation system that grounds all recommendations in a deterministic occupational knowledge graph, quantifies skill gaps against ESCO-standardised role requirements, and retrieves learning resources aligned to those gaps.',
    'Five objectives were set to operationalise this aim.',
    'O1: To construct a typed occupational knowledge graph integrating O*NET 30.3 and ESCO v1.2, enriched with empirical career transition edges derived from a real-world ESCO-labelled career trajectory dataset, and to verify that no validation or test transitions enter the graph.',
    'O2: To implement skill-gap-aware career path ranking that compares a user\'s declared owned skills against ESCO essential requirements and orders recommended roles from most accessible to most aspirational.',
    'O3: To develop an embedding-smoothed transition inference method that extends transition coverage to source roles with no direct training observations, validated against a held-out split before being applied to the test set, following a pre-registered evaluation protocol.',
    'O4: To design a Transition Effort Score that combines IDF-weighted skill gap magnitude, occupational domain distance, empirical transition support, and skill transferability into a single score with interpretable effort bands.',
    'O5: To implement knowledge graph link prediction using a gradient-boosted classifier with nine graph-structural features, and to evaluate its contribution to source-role coverage and ranking quality on the held-out test split.',
    'Three research questions frame the evaluation:',
    'RQ1: Does integrating empirical career transition edges into an occupational knowledge graph improve held-out transition ranking compared to semantic similarity alone?',
    'RQ2: To what extent does skill-gap-aware ranking change the ordering of recommended roles relative to reranking by semantic score alone?',
    'RQ3: What is the contribution of embedding-smoothed inference and knowledge graph link prediction to source-role coverage on the held-out test split?',
]

S14 = [
    'Chapter 2 reviews the literature on knowledge-graph-based recommendation systems, career-oriented recommendation and explainability, skill representation and labour-market data sources, and learning-path recommendation systems, and identifies the research gap that this project addresses. Chapter 3 specifies the functional and non-functional requirements of the system and defines the use cases against which usability was assessed. Chapter 4 presents the analysis and design, covering the knowledge graph schema, the seven-step inference pipeline, the design of each novel contribution, and the frontend architecture. Chapter 5 describes the implementation, including the knowledge graph construction pipeline, the cloud database layer, the hybrid retrieval and inference modules, and the web application. Chapter 6 presents the testing strategy and results. Chapter 7 evaluates the system against its stated objectives. Chapter 8 draws conclusions and identifies directions for future work.',
]


# ═══════════════════════════════════════════════════════════════════
# Chapter 3: Requirements Specification
# ═══════════════════════════════════════════════════════════════════

S31_INTRO = (
    'Requirements were derived from three sources: the five project objectives stated in Chapter 1, analysis of the three intended use cases described in Section 3.3, and the dissertation structure guidance which requires usability to be formally specified. Requirements are presented using MoSCoW prioritisation, classifying each as Must (essential to the minimum viable system), Should (planned and value-adding), Could (implemented where scope permits), or Won\'t (explicitly out of scope for this prototype).'
)

FR_HEADERS = ['ID', 'Requirement', 'Priority']
FR_ROWS = [
    ('FR1',  'The system shall accept natural-language career queries specifying the user\'s current role or background, owned skills, and career goal.',                                                                                                     'Must'),
    ('FR2',  'The system shall return a ranked list of recommended next roles ordered by skill accessibility, empirical transition evidence, and semantic relevance.',                                                                                        'Must'),
    ('FR3',  'The system shall compute a skill-gap comparison between the user\'s declared skills and the ESCO essential requirements of each recommended role.',                                                                                              'Must'),
    ('FR4',  'The system shall display empirical transition evidence, including observed count and probability, where training-split data exists for the user\'s resolved current role.',                                                                      'Must'),
    ('FR5',  'The system shall retrieve up to five Coursera learning courses aligned to the identified skill gaps and display them alongside the career path recommendations.',                                                                               'Must'),
    ('FR6',  'The system shall handle partial-context queries by returning skill and role explore panels and follow-up questions, rather than a career path, when the user has not provided sufficient context for a full recommendation.',                   'Must'),
    ('FR7',  'The system shall maintain full conversation history across turns, passing it to both the intent routing and generation calls so that previously declared information is not re-requested.',                                                      'Must'),
    ('FR8',  'The system shall compute and display a Transition Effort Score with a categorical band (Low, Moderate, or High) for each recommended role, based on IDF-weighted skill gap, domain distance, empirical support, and transferability.',          'Should'),
    ('FR9',  'The system shall produce provenance-traced explanation chains linking each recommended role to typed graph evidence, specifically TRANSITIONS_TO, SIMILAR_TO, and REQUIRES edges.',                                                             'Should'),
    ('FR10', 'The system shall expose an interactive knowledge graph viewer at a separate route, displaying sampled role and skill nodes colour-coded by source with TRANSITIONS_TO edges shown as dashed lines.',                                            'Could'),
    ('FR11', 'The system shall identify probable missing transition edges using knowledge graph link prediction and surface them as labeled inferred evidence, clearly distinguishable from observed transitions.',                                            'Could'),
    ('FR12', 'The system shall compute a faithfulness score verifying that LLM-generated explanations reference entities reachable within three hops of the anchor roles in the knowledge graph.',                                                            'Could'),
]

S32_INTRO = (
    'Table 3.2 specifies the non-functional requirements. These govern system behaviour and quality attributes rather than specific features.'
)

NFR_HEADERS = ['ID', 'Requirement', 'Quality attribute']
NFR_ROWS = [
    ('NFR1', 'End-to-end response latency shall not exceed 60 seconds for a full-context query on consumer-grade hardware.',                                                                                                                   'Performance'),
    ('NFR2', 'Source-role coverage on the held-out Karrierewege validation split shall reach at least 0.73 (the direct-edge baseline) before embedding smoothing is applied, confirming that the transition evidence layer functions correctly.',  'Correctness'),
    ('NFR3', 'All role recommendations shall be attributable to a specific typed graph evidence path that is traceable by the system and communicable to the user.',                                                                            'Transparency'),
    ('NFR4', 'No personal user data shall be stored beyond the active browser session; the system operates on role-level and skill-level abstractions only and does not profile individual users.',                                              'Privacy'),
    ('NFR5', 'The large language model shall have no access to the scoring function, ranking logic, or graph traversal; it shall receive only the user\'s conversation history and the structured traversal output as context.',                 'Architectural integrity'),
    ('NFR6', 'Graph initialisation, vector store loading, embedding smoother initialisation, and link prediction runtime loading shall each be protected by a process-level lock to ensure consistency under concurrent requests.',               'Reliability'),
    ('NFR7', 'The interface shall be usable on desktop and on narrow-screen mobile viewports, with interactive touch targets of at least 44 pixels.',                                                                                           'Usability'),
    ('NFR8', 'Only TRANSITIONS_TO edges carrying source="karrierewege" and split="train" (or no split attribute) shall be treated as observed transition evidence at any point in the pipeline, including training, inference, and evaluation.', 'Research integrity'),
]

UC_PARAS = [
    'Three primary use cases were defined to represent the intended interactions with the system. They guided the design decisions in Chapter 4 and provided the acceptance criteria for the usability walkthrough in Section 3.4.',
    'UC1: Student seeking a first professional role. The actor is a recent graduate who has provided their degree subject, a set of known skills, and a target career area. The system classifies the request as STUDENT with has_context = true and runs the full inference pipeline, returning a visual career path with role cards, skill gap indicators, Transition Effort Score bands, and aligned Coursera course recommendations. The postcondition is a ranked career path grounded in ESCO requirements and empirical transition evidence, with specific skills identified for development.',
    'UC2: Professional planning a career transition. The actor is a working professional whose current role resolves to an ESCO node in the graph. The system augments the semantic candidate pool with empirically observed transition destinations from that role, reranks by accessibility and evidence strength, and presents role cards showing observed-move counts, effort bands, and skill gap details. The postcondition is a set of transition options ordered by effort and supported by real career movement data.',
    'UC3: Exploratory browsing without a stated goal. The actor provides partial context, for example a degree subject or current job title, without identifying a target role or area. Intent routing classifies has_context = false. The system runs retrieval and graph traversal but exits the pipeline before generation, returning a skill chip grid of the top 20 essential skills across matched roles and a role card track of eight matched roles with descriptions, alongside follow-up questions. The postcondition is a visual overview of relevant roles and skills with a structured prompt for the user to continue.',
]

S34 = [
    'Usability was assessed by manual walkthrough of UC1, UC2, and UC3 against the live system running locally on port 8001. Each flow was verified to return HTTP 200 with the expected interface components: the career path visual for UC1 and UC2, and the explore panels for UC3. Skill gap details and Transition Effort Score badges were confirmed to render correctly for both student and professional profiles. The walkthrough was repeated on simulated narrow-screen viewports at 820, 390, and 320 pixels to verify the responsive layout, and no layout overflow or console errors were observed. Accessibility checks confirmed no axe WCAG violations and minimum 44-pixel touch targets on all interactive elements.',
]


# ═══════════════════════════════════════════════════════════════════
# Chapter 4: Analysis and Design
# ═══════════════════════════════════════════════════════════════════

S41 = [
    'The system follows a Graph-RAG (Graph Retrieval-Augmented Generation) architecture, a pattern described by Edge et al. (2024) and grounded in the retrieval-augmented generation framework of Lewis et al. (2020), in which a knowledge graph provides structured context retrieval and a language model synthesises grounded natural-language answers from that retrieved context. This separation ensures that the graph encodes all occupational facts, role relationships, transition observations, and skill requirements, while the language model contributes only query interpretation and explanation synthesis. All ranking, scoring, and traversal decisions are fully deterministic and graph-grounded.',
    'The architecture is organised into three tiers. The data tier consists of Neo4j AuraDB (Neo4j Inc., 2024), which stores the authoritative knowledge graph as 19,241 nodes and 240,906 relationships and is loaded into a NetworkX MultiDiGraph compatibility snapshot at startup; Qdrant Cloud (Qdrant, 2024), which stores 3,932 role vectors at 3,072 dimensions with cosine distance for semantic retrieval; and a LightGBM classifier exported as a portable JSON model for link prediction inference. The inference tier, implemented across the src/ Python package, contains src/neo4j_store.py and src/qdrant_store.py for cloud database access, src/hybrid_retrieval.py, src/skill_gap.py, src/transition_effort.py, src/transition_embedding.py, src/link_prediction.py, src/faithfulness.py, and src/explainability.py. The presentation tier consists of a Flask web server (career_kg_web.py), a React 19 single-page application built with Vite and Tailwind CSS v4 compiled to public_react/ and served by Flask, and a Vercel deployment connecting to the live cloud data stores.',
    'At startup, the Flask server initialises the graph, vector store, embedding smoother, and link prediction runtime once per process using process-level locks. All subsequent requests share these initialised objects and do not reload data. The language model is invoked at two points only: during intent routing, to parse the user\'s query into structured JSON; and during response generation, to synthesise a grounded explanation from graph traversal output. It receives no information about the scoring function or graph traversal logic.',
]

NODE_HEADERS = ['Node type', 'Source', 'Description']
NODE_ROWS = [
    ('role',          'O*NET and ESCO', 'An occupational role node with a title, optional description, source identifier, and IDF-enriched skill set'),
    ('element',       'O*NET',          'An O*NET skill, knowledge, or ability item with an importance score on the 0-5 IM scale'),
    ('skill',         'ESCO',           'An ESCO skill or competence node with a URI, preferred English label, and stored IDF weight'),
    ('skill_group',   'ESCO',           'An ESCO skill group that groups related skill nodes under a shared category label'),
    ('isco_group',    'ESCO',           'An ISCO-08 group node linking ESCO occupation nodes to their two-digit occupational category'),
    ('qualification', 'O*NET',          'A qualification node representing a required level of education or certification (12 nodes added by quality pass)'),
    ('job_zone',      'O*NET',          'An O*NET job-zone node classifying roles by typical preparation required (4 nodes)'),
]

EDGE_HEADERS = ['Relation', 'Direction', 'Key attributes']
EDGE_ROWS = [
    ('REQUIRES',                      'Role to skill or element',              'requirement_level (float >= 3.5 for O*NET; "essential" for ESCO), domain, source'),
    ('BELONGS_TO',                    'ESCO role to isco_group',               'source="esco"'),
    ('BROADER_THAN',                  'Concept to its broader concept',        'pillar, source'),
    ('NARROWER_THAN',                 'Concept to its narrower concept',       'pillar, source'),
    ('SIMILAR_TO',                    'O*NET role to ESCO role (bidirectional)', 'similarity (float, threshold 0.65), source="alignment"'),
    ('TRANSITIONS_TO',                'ESCO role to ESCO role',                'count, probability, split="train", source="karrierewege"'),
    ('SAME_ISCO_GROUP',               'Role to role (bidirectional)',           'Roles sharing a 2-digit ISCO code; capped at top-20 per group by degree (12,634 edges)'),
    ('TYPICALLY_REQUIRES_QUALIFICATION', 'Role to qualification',              'source-backed qualification connectivity added by graph quality pass'),
    ('IN_JOB_ZONE',                   'O*NET role to job_zone',                'source-backed job-zone connectivity added by graph quality pass'),
]

S42_POST = [
    'Three edge types were excluded during graph construction. The ESCO RELATED_TO relation, which links skill nodes through generic taxonomy ancestry, was removed because it introduced noise without adding specificity to skill-gap calculations. ESCO REQUIRES edges with a requirement level of optional were excluded at both build time and inference time, as optional requirements are not reliable indicators of role fitness. O*NET Work Values and Work Styles element nodes were excluded because they represent motivational preferences rather than learnable competences and distorted skill-gap comparisons.',
    'After construction, pruning removed 123 role nodes with fewer than three REQUIRES edges (under-specified nodes that would produce unreliable gap comparisons) and 2,906 degree-zero isolates. A subsequent quality pass, applied before the cloud migration, normalised labels, enforced source-backed connectivity, and added 12 qualification nodes, 4 job-zone nodes, and 1,770 connectivity edges. The final graph stored in Neo4j AuraDB contains 19,241 nodes and 240,906 relationships, of which 3,932 are role nodes, 18,907 are TRANSITIONS_TO edges covering 765 unique source roles, 132 are directed SIMILAR_TO edges across 66 aligned role pairs, and 12,634 are SAME_ISCO_GROUP edges.',
]

S43 = [
    'The inference pipeline runs in seven sequential steps. Figure 4.1 shows the control flow as an activity diagram.',
    '[FIGURE 4.1: Inference pipeline activity diagram — insert here. The diagram should show sequential flow from intent routing through retrieval, reranking, traversal, generation, course retrieval, and path construction, with a branch at intent routing where has_context = false exits to the explore path after traversal.]',
    'Step 1, intent routing, calls the Azure OpenAI Responses API with a system prompt that classifies the user as STUDENT or PROFESSIONAL, checks whether sufficient context is present for a full recommendation, and extracts the current role, declared skills, and career goal as structured JSON. Where context is insufficient, the pipeline takes the partial-context branch after step 4, returning explore panels and follow-up questions without invoking the generation model.',
    'Steps 2 and 3 perform retrieval and reranking. The hybrid retriever, described in Section 4.4, merges semantic candidates from Qdrant Cloud with empirically observed transition destinations and IDF-weighted skill-overlap candidates into a single pool. Cohere reranking reduces this pool to a shortlist of up to eight anchor roles, ordered by skill accessibility, transition evidence strength, and semantic score.',
    'Step 4 traverses the graph for each anchor, collecting REQUIRES edges (filtered to ESCO essential requirements and O*NET requirements at importance 3.5 or above), BELONGS_TO, BROADER_THAN, NARROWER_THAN, SIMILAR_TO, and bounded TRANSITIONS_TO evidence. This traversal output forms the structured context passed to the generation model.',
    'Steps 5, 6, and 7 cover generation, course retrieval, and path data construction. The generation call passes full conversation history, the traversal context, and a strict constraint that every cited role and skill must appear in the graph. The Coursera scraper retrieves up to five courses per anchor role. The path data constructor assembles the structured JSON response returned to the frontend.',
    'An optional 12-node LangGraph orchestration layer (LangChain Inc., 2024), activated by USE_LANGGRAPH=true, replaces the classic seven-step loop with a typed state graph. Three nodes supplement the original design: qualification_node computes an IDF-weighted fraction of essential skills owned per candidate; skill_gap_node ranks missing skills by their reduction impact on the Transition Effort Score, identifying quick wins and blockers; and learning_plan_node generates a phased upskill roadmap from skill gaps and Coursera output. The updated execution sequence is: retrieval, ranking, qualification, traversal, effort, skill_gap, courses, learning_plan, generation, faithfulness, explanation, and END. Both paths share the same hybrid retriever and produce structurally identical API responses, with the LangGraph path additionally returning skill_gap_analysis and learning_plan fields.',
]

S44A = [
    'Training career steps were processed in streaming chunks of 200,000 rows from the Karrierewege training split to avoid loading 2.48 million rows into memory at once. Only three fields were read: person identifier, experience order, and English occupation label. Each person\'s trajectory was assembled by sorting steps by experience order, collapsing exact duplicate rows, discarding conflicting steps at the same position, and retaining only consecutive pairs where the order difference is exactly one. Same-role transitions were removed. Both endpoints were normalised through NFKC Unicode normalisation, case folding, and whitespace collapse, then matched exactly against ESCO graph labels. No fuzzy matching was used, so every accepted edge can be traced directly to a confirmed ESCO occupation.',
    'Transition counts were aggregated per ordered role pair, and probabilities were computed against source totals before rare-edge filtering. Pairs with support fewer than five were discarded. The resulting 18,907 edges were stored with attributes count, probability, source="karrierewege", and split="train". A shared predicate in src/transition_policy.py enforces that all nine pipeline components check these three attributes before treating an edge as observed evidence, preventing any held-out transition from entering the training signal.',
]

S44B = [
    'The skill-gap scorer compares the user\'s declared owned skills against each recommended role\'s required skills using the formula: accessibility = |owned intersect required| / |required|, where required is drawn from ESCO essential REQUIRES edges for ESCO roles, or from the ESCO requirements of the most strongly SIMILAR_TO-aligned O*NET counterpart for O*NET roles with an alignment edge. O*NET roles with no ESCO alignment receive a null accessibility value, reflecting that O*NET elements and ESCO skills are not directly comparable without an intermediate mapping.',
    'Ownership determination applies two safety constraints. Negation detection scans a context window around each skill mention for negation terms, including normalised contracted forms such as "don\'t" and "haven\'t", and excludes matches preceded by negation. Desired-skill language, including phrases such as "I want to learn" and "I am hoping to develop", is similarly excluded so that a user\'s stated learning goals are never counted as current competences. ESCO parenthetical aliases are resolved: the label "programming (computer science)" is matched by both the full label and the shorter alias "programming".',
    'The final shortlist orders roles by accessibility descending, breaking ties by transition probability, then Cohere rerank score, then alphabetical title to ensure deterministic output.',
]

S44C = [
    'Source roles with no direct TRANSITIONS_TO edges cannot contribute transition evidence under the direct baseline, which explains the direct-edge test coverage of 0.7389. The embedding smoother extends coverage by pooling transition distributions from semantically related neighbours. For a source role with no direct observations, the hybrid destination score is computed as: hybrid(dest) = direct_weight times direct_prob(dest) plus (1 minus direct_weight) times the similarity-weighted sum of neighbour destination probabilities normalised by the sum of similarities, where the neighbour sum runs over the N nearest ESCO roles by cosine similarity of role embeddings.',
    'A 63-configuration validation-only fine search (four neighbour count values of 3, 5, 10, and 20; four direct-weight values of 0.50, 0.65, 0.80, and 0.90; and three softmax temperatures of 0.05, 0.10, and 0.20, followed by a finer sweep around the best-performing region) selected 25 neighbours, direct weight 0.91, and temperature 0.06. This configuration was frozen before the test split was scored, following a pre-registration protocol documented in ALL_STEPS.md. The locked test improvements over the direct baseline were Hits@5 +0.002 (0.3702 to 0.3723), Hits@10 +0.005 (0.5014 to 0.5059), MRR +0.003 (0.2591 to 0.2618), and source-role coverage +0.261 (0.7389 to 1.0000).',
]

S44D = [
    'The Transition Effort Score is defined as: TES = 0.35 times SkillGapMagnitude plus 0.15 times DomainDistance plus 0.25 times (1 minus EmpiricalSupport) plus 0.25 times (1 minus Transferability).',
    'SkillGapMagnitude is the IDF-weighted fraction of the target role\'s required skills that are absent from the user\'s owned skill set, so transitions requiring rare or specialised skills score higher than those requiring widely held ones. DomainDistance is the Jaccard distance between the two-digit ISCO codes of the source and target roles, measuring cross-sector difficulty. EmpiricalSupport is derived from the hybrid transition probability for the source-to-target pair, incorporating both direct observations and smoothed evidence, with a value of zero where neither exists. Transferability measures the IDF-weighted proportion of the source role\'s skill set that also appears in the target role\'s requirements, capturing how much existing knowledge carries over.',
    'The final score is clamped to [0.0, 1.0] and assigned to one of three effort bands: Low (0 to 0.3), Moderate (0.3 to 0.6), and High (0.6 to 1.0). These bands are displayed as colour-coded EffortBadge components on career path role cards in the React frontend, accompanied by an estimated upskill range in weeks derived from the count of missing skills.',
]

S44E = [
    'The link predictor trains a LightGBM binary classifier (Ke et al., 2017) to predict whether a TRANSITIONS_TO edge is probable for a given source-to-target ESCO role pair. Nine graph-structural features are computed per candidate pair: Common Neighbours, counting skills shared between source and target role REQUIRES sets; Jaccard Coefficient, the normalised skill overlap; Adamic-Adar Index, the inverse-log-degree-weighted shared neighbour count; Resource Allocation Index, the inverse-degree-weighted shared neighbour count; Preferential Attachment score, the product of source and target role degrees; embedding cosine similarity of the pre-computed role vectors; ISCO group distance (0.0 for same 2-digit group, 0.5 for adjacent, 1.0 for different); IDF-weighted skill overlap; and neighbourhood transition evidence, a binary flag indicating whether any of the source role\'s skill-sharing neighbours has an observed training TRANSITIONS_TO edge to the target.',
    'The classifier is trained on all 18,907 positive (source, target) pairs plus 94,535 randomly sampled non-edge pairs, with five-fold cross-validation for hyperparameter evaluation. At runtime, predicted edges are available as request-local PREDICTED_TRANSITION virtual relations appended after the three primary retrieval sources. They are never written into the Neo4j AuraDB graph, never merged with observed evidence, and are described to the user as inferred rather than observed transitions.',
]

S44F = [
    'Faithfulness verification (src/faithfulness.py) operates as a post-generation quality check. It extracts candidate entities from the LLM-generated explanation using two complementary strategies: bolded text identified by Markdown formatting markers, and unbolded cue-based candidates detected via context patterns including parenthetical role names, slash-separated technologies, and quoted skill strings. Each candidate is resolved to a normalised graph label using the same alias map maintained for skill-gap scoring. BFS reachability within three hops of the anchor roles is then checked on the NetworkX graph snapshot. The faithfulness score equals the fraction of resolved entities that are both matched in the graph and reachable from an anchor role.',
    'Provenance-traced explanation chains (src/explainability.py) trace typed edges from the user\'s resolved current role to each recommended role, building a chain of TRANSITIONS_TO, SIMILAR_TO, and REQUIRES evidence. Each hop type is converted to a human-readable sentence and returned as structured evidence alongside the recommendation card.',
]

S45 = [
    'The web interface is a React 19 single-page application built with Vite and Tailwind CSS v4. The compiled production bundle (public_react/) is served by Flask locally and by Vercel in the deployed environment. The main view at path / uses a ChatShell component providing a bounded two-column desktop layout, a tablet-responsive single column, and a safe-area mobile fallback. Each assistant response renders: a plain text narrative bubble; a StatsTiles row showing skill match percentage, estimated upskill weeks, observed transitions, and effort percentage; a RoleCard grid sorted low-to-high effort with EffortBadge components; a YourPathPanel combining SkillGapCard and LearningRoadmap tabs; an EvidencePanel with three-tier entity breakdown (verified, unreachable, unmatched); and up to five Coursera CourseCard components. A PipelineIndicator animates the five-stage retrieval loop during generation. A FaithfulnessBadge displays the graph-verification score as a percentage.',
    'The knowledge graph viewer at path /graph renders a Cytoscape.js workspace that samples the top 60 O*NET roles, 60 ESCO roles, and 160 skill nodes by degree from the live graph. Role nodes are colour-coded by source (blue for O*NET, green for ESCO) and skill nodes in amber. TRANSITIONS_TO edges are displayed as dashed amber lines. A persistent node inspector opens on click or tap, showing role skills, ISCO group, and transition count. Click, touch, and a keyboard-accessible role selector all drive the same inspector.',
    'The design palette uses deep space backgrounds (#070A10 page, #0E141E card, #151E2B panel), frost body text (#EAF1F8), and a single cyan accent (#4CC2EA). Interface typography uses Outfit and evidence metadata uses JetBrains Mono. All assistant Markdown passes through a strict allowlist sanitiser before rendering. A single active-request lock, conversation versioning, and an application error boundary prevent stale responses or unexpected API payloads from disrupting the interface.',
]


# ═══════════════════════════════════════════════════════════════════
# Chapter 5: Implementation
# ═══════════════════════════════════════════════════════════════════

S51 = [
    'The system is implemented in Python 3.13 and served by Flask 3.x running on port 8001. Graph operations use NetworkX 3.x with the MultiDiGraph type, which supports parallel edges and was required to preserve 130 role pairs that carry both a TRANSITIONS_TO edge and a taxonomy or alignment edge. The authoritative knowledge graph is stored in Neo4j AuraDB (neo4j>=5.0 driver) and loaded into a NetworkX compatibility snapshot at runtime via src/neo4j_store.py. Role vectors are stored in and retrieved from Qdrant Cloud (qdrant-client>=1.9). LightGBM and scikit-learn are training-only dependencies in requirements-research.txt; the production runtime uses a NumPy-based evaluator against the exported portable JSON model artifact so that Vercel does not require native LightGBM binaries. Optional agent orchestration uses LangGraph (>=0.3,<1.0) and langchain-core (>=0.3.85,<1.0). All external API calls use Python\'s standard urllib.request module without any vendor SDK.',
    'External services are accessed through an Azure API gateway. The language model is gpt-5.4-nano, a reasoning model invoked through the Azure OpenAI Responses API (POST to the full chat endpoint with a body of {"model": ..., "input": [...messages...], "max_output_tokens": ...} and response at output[*].type=="message"). Token budgets are 2,000 for intent routing and 1,000 for response generation. The embedding model is text-embedding-3-large and the reranker is Cohere rerank-v4.0-pro. All credentials and configuration thresholds are loaded from a .env file through a Settings dataclass in config.py. The application is deployed on Vercel; vercel.json packages templates/, the committed public_react/ production bundle, and the portable LP model, while raw datasets and local graph artefacts remain excluded.',
]

S52 = [
    'Graph construction is coordinated by build_graph.py, a command-line script with four modes: full rebuild, embedding rebuild, transition-only update, and attribute enrichment.',
    'O*NET preprocessing (src/onet_preprocessing.py) reads the O*NET 30.3 Excel database and produces typed DataFrames for occupations, skill and knowledge requirements, work activities, and education levels. REQUIRES edges are filtered to an importance value of 3.5 or above on the 0-5 IM scale before any graph insertion. Work Values and Work Styles element categories are excluded at this stage.',
    'ESCO preprocessing (src/esco_preprocessing.py) reads the ESCO v1.2 CSV export and produces occupation, skill, skill group, and ISCO group node DataFrames. BELONGS_TO edges are resolved through a URI lookup against ISCOGroups_en.csv to correct a systematic linkage error present in the raw export data. The RELATED_TO relation is excluded entirely; only BROADER_THAN and NARROWER_THAN are retained from skill taxonomy edges. REQUIRES edges retain only the essential requirement level.',
    'src/graph_build.py merges both DataFrames into a single nx.MultiDiGraph, applies pruning, and computes SIMILAR_TO alignment edges by embedding O*NET and ESCO role title strings with text-embedding-3-large and accepting cosine similarity pairs at or above 0.65. The graph is persisted atomically using a temporary file and an OS-level rename to avoid partial writes.',
    'Karrierewege enrichment (src/karrierewege_preprocessing.py) processes the training split in streaming chunks of 200,000 rows, reading only the person identifier, experience order, and English occupation label columns. Per-person trajectory assembly, duplicate handling, and consecutive-pair extraction follow the design in Section 4.4. The 18,907 resulting edges are written by build_graph.py --transitions-only, replacing any earlier Karrierewege edges while preserving all other edge types.',
    'KG attribute enrichment (src/kg_enrichment.py) adds IDF weights and ISCO codes to node attributes without any API calls. IDF is computed for each skill and element from its frequency across all REQUIRES edges in the training graph. ISCO 2-digit codes are added to ESCO role nodes from ISCOGroups_en.csv and to O*NET role nodes from a SOC-to-ISCO-08 crosswalk at Data/crosswalks/soc_isco08_crosswalk.csv.',
    'The full cloud rebuild is coordinated by rebuild_databases.py, a single end-to-end script that runs all local preparation steps, evaluates held-out splits, verifies both cloud connections, and then writes to Neo4j AuraDB and Qdrant Cloud. src/neo4j_store.py sets up the Aura schema with a unique entity_key constraint and source, type, title, and graph-ID indexes, writes nodes and relationships in batches of 500, and exposes a load_graph_from_neo4j() function that reconstructs the NetworkX MultiDiGraph at runtime. src/qdrant_store.py creates a cosine-distance collection, builds keyword payload indexes for filtered search, uploads role vectors, and exposes the same query and get interface as the previous Chroma adapter. src/graph_quality.py normalises labels, rejects unsupported node and relationship types, removes invalid, duplicate, and held-out edges, and adds 12 source-backed qualification nodes, 4 job-zone nodes, and 1,770 connectivity edges, bringing the final graph to 19,241 nodes and 240,906 relationships.',
]

S53 = [
    'src/hybrid_retrieval.py merges three independent evidence sources before passing the combined pool to Cohere for reranking.',
    'The first source is semantic retrieval. The user\'s most recent query is embedded by text-embedding-3-large and queried against the Qdrant Cloud role collection for the top 50 results. The collection contains exactly 3,932 live role vectors matching the pruned graph, so no stale-ID filtering is required.',
    'The second source is transition evidence. Where the user\'s current role resolves to an ESCO node, its TRANSITIONS_TO edges, including both direct training observations and embedding-smoothed backoff candidates from src/transition_embedding.py, are sorted by hybrid score and the top candidates are added to the pool.',
    'The third source is IDF-weighted skill overlap. Roles whose essential skill sets share the highest-IDF terms with the skills declared in the user\'s query are included as additional candidates.',
    'After these three sources are merged by reciprocal rank fusion, a link prediction backfill runs. The LightGBM model scores candidate role pairs on all nine features. Pairs not already present in the pool and predicted positive are appended as PREDICTED_TRANSITION candidates with a model confidence score, labeled as inferred. They are never granted an equal reciprocal-rank vote alongside the three primary sources and are never merged with observed empirical transitions.',
    'The training-only transition contract is enforced throughout the pipeline by a single predicate in src/transition_policy.py. The function is_training_transition() returns True only when an edge carries relation="TRANSITIONS_TO", source="karrierewege", and split="train". This predicate guards transition smoothing, candidate augmentation, skill-gap evidence, TES empirical support, graph traversal, agent node traversal, explainability path tracing, LP training, transition metrics, and graph visualisation data. Held-out edges are skipped by all components.',
]

S54 = [
    'src/skill_gap.py adds two robustness mechanisms beyond the core ownership logic described in Section 4.4. ESCO skill labels may carry a parenthetical alias, for example "programming (computer science)" is also matched as "programming". The module builds an alias map from graph node attributes and tests both the full label and any alias at each match attempt. The negation scanner applies NFKC Unicode normalisation to contracted forms before matching, so "I don\'t use Python", "I don\'t have Python experience", and "I do not use Python" are all handled consistently.',
    'src/transition_effort.py reads IDF weights and ISCO codes from node attributes stored by src/kg_enrichment.py, requiring no additional graph queries at inference time. The EmpiricalSupport component queries the hybrid retriever\'s cached transition scores for the current source-to-target pair, falling back to zero where neither direct nor smoothed evidence exists. The final TES value is clamped to [0.0, 1.0] before effort band assignment.',
    'src/faithfulness.py extracts candidate entities from the LLM-generated explanation using two strategies: bolded text identified by formatting markers in the Markdown response, and unbolded cue-based candidates detected by context patterns including parenthetical role names, slash-separated technologies, and quoted skill strings. Each candidate is resolved to a normalised graph label, and BFS reachability within three hops of the anchor roles is checked. The faithfulness score is the fraction of resolved entities that are both matched in the graph and reachable from an anchor.',
    'src/explainability.py traces typed edges from the resolved current role to each recommended role, building a chain of TRANSITIONS_TO, SIMILAR_TO, and REQUIRES evidence. Each hop type is converted to a human-readable sentence and returned as structured evidence alongside the recommendation.',
]

S55 = [
    'Link prediction training is invoked by build_graph.py --train-link-predictor. The training module loads the enriched graph, constructs positive and negative sample sets, computes all nine features using NetworkX algorithms and the pre-loaded IDF and ESCO embedding data, and trains the LightGBM binary classifier with five-fold cross-validation. The trained model and per-fold metrics are saved to artifacts/link_prediction/. Training takes approximately two minutes on consumer hardware.',
    'Automated cloud retraining is provided by train_link_prediction_cloud.py and .github/workflows/train-link-prediction.yml. The training script loads the production graph read-only from AuraDB and all live ESCO vectors from Qdrant, requiring no local dataset, graph binary, or embedding API call. Validation uses source-role-disjoint GroupKFold and excludes held-out source transitions from the neighbour-evidence feature. A publication gate refuses export below AUC 0.87, AP 0.68, Hits@5 0.89, or MRR 0.78 on the internal sampled-negative diagnostics. The first successful GitHub Actions run (2 minutes 57 seconds) produced AUC 0.8835, AP 0.7029, Hits@5 0.9111, and MRR 0.7972; these source-grouped diagnostics are a promotion gate and are not directly comparable with the official Karrierewege held-out benchmark. The accepted model is exported as a portable JSON artifact and deployed without native LightGBM binaries, using a NumPy-based evaluator that produces numerically identical predictions to the original Booster.',
]

S56 = [
    'An optional LangGraph agent orchestration layer (LangChain Inc., 2024) is activated when USE_LANGGRAPH=true in the .env file. The state graph defined in agents/graph.py contains twelve nodes: intent, retrieval, ranking, qualification, traversal, effort, skill_gap, courses, learning_plan, generation, faithfulness, and explanation. Each node is a thin wrapper calling the same src/ functions used by the classic inference path. The execution sequence for full-context requests is: retrieval, ranking, qualification, traversal, effort, skill_gap, courses, learning_plan, generation, faithfulness, explanation, and END.',
    'Partial-context routing in the LangGraph path follows the shorter sequence: retrieval_partial, ranking, traversal, explore, END, skipping effort scoring, skill gap analysis, generation, faithfulness verification, and explanation tracing. The two paths share the same hybrid retriever call, ensuring that retrieval logic is not duplicated.',
]

S57 = [
    'The complete source code for this project is available at https://github.com/marvisrego/KnowledgeGraph_Recommendation.git. The repository contains all Python source modules (src/, agents/, evaluation/), the Flask application and Jinja2 templates, and a unit test suite of 150 tests in tests/. The committed public_react/ bundle is the production React frontend served by Flask locally and deployed on Vercel. Raw datasets, the local graph binary, and the Chroma index are excluded from the repository; the authoritative copies reside in Neo4j AuraDB and Qdrant Cloud. The link prediction model is committed as a portable JSON artifact in artifacts/link_prediction/link_predictor.json.',
]


# ═══════════════════════════════════════════════════════════════════
# Chapter 6: Testing and Results
# ═══════════════════════════════════════════════════════════════════

S61 = [
    'Testing covered four areas: a deterministic offline unit test suite run without live API keys, JavaScript and Python syntax checks, live API smoke tests against the running server connected to Neo4j AuraDB and Qdrant Cloud, and quantitative held-out evaluation on the Karrierewege dataset. The unit test suite is designed to be fully reproducible and runs in under 60 seconds on consumer hardware.',
]

TEST_TABLE_HEADERS = ['Test file', 'Cases', 'Coverage area']
TEST_TABLE_ROWS = [
    ('test_karrierewege_preprocessing.py', '11', 'Chunk boundary handling, duplicate and ambiguous step removal, consecutive-pair rules, self-transition exclusion'),
    ('test_graph_build.py', '25', 'MultiDiGraph migration, idempotent typed edges, parallel edge preservation, held-out edge-construction rejection'),
    ('test_transition_metrics.py', '12', 'Weighted Hits@K, MRR computation, held-out metric leakage rejection'),
    ('test_skill_gap.py', '15', 'Skill alias resolution, negation and goal-language exclusion, ONET alignment fallback, unavailable evidence'),
    ('test_inference_evidence.py', '9', 'Transition traversal and context, stale vector candidate filtering, JSON-safe path payloads'),
    ('test_transition_effort.py', '25', 'TES component computation, IDF weighting, ISCO domain distance, effort band assignment'),
    ('test_link_prediction.py', '12', 'Feature extraction, ISCO group distance values, hybrid retrieval feature shape'),
    ('test_faithfulness.py', '15', 'Entity extraction (bolded and cue-based), graph reachability, score serialisation keys'),
    ('test_explainability.py', '9', 'Typed-edge path tracing, explanation chain format'),
    ('test_kg_enrichment.py', '11', 'IDF computation, ISCO code assignment, ONET-ISCO crosswalk mapping'),
    ('Additional integration tests', '6', 'Cloud store adapters, graph quality normalisation'),
    ('Total', '150', ''),
]

S62_POST = [
    'All 150 tests passed on a Python 3.13 environment after installing requirements.txt. Python compilation (compileall over src/, agents/, evaluation/, career_kg_web.py, and config.py) and JavaScript syntax checks (node --check) on the bundled graph viewer scripts also passed. pip check confirmed no broken dependency requirements.',
]

S63 = [
    'Smoke tests were run against the server after a cold start with Neo4j AuraDB and Qdrant Cloud connected. The / route returned HTTP 200 with the React SPA; /graph returned HTTP 200 with the Cytoscape.js viewer; /api/status returned HTTP 200 reporting ready=true, 19,241 nodes, 240,906 edges, 18,907 training transitions, Qdrant loaded with 3,932 vectors, transition smoothing loaded with 765 source vectors, and link prediction loaded. /api/graph-data returned HTTP 200 with sampled transition edges. A full-context /api/chat request for a data analyst seeking machine learning roles returned HTTP 200 with a structured path payload, effort badges, and skill gap fields. A partial-context request ("I studied Computer Science") returned HTTP 200 with eight explore roles, twenty explore skills, and zero path roles.',
]

HELD_OUT_HEADERS = ['Metric', 'Direct-edge baseline', 'Embedding-smoothed']
HELD_OUT_ROWS = [
    ('Hits@1', '0.1478', '0.1483'),
    ('Hits@3', '0.2850', '0.2857'),
    ('Hits@5', '0.3702', '0.3723'),
    ('Hits@10', '0.5014', '0.5059'),
    ('MRR', '0.2591', '0.2618'),
    ('Source-role coverage', '0.7389', '1.0000'),
    ('Destination coverage', '0.8715', '0.9581'),
]

S64 = [
    'The evaluation script (evaluation/evaluate_karrierewege.py) scored the held-out test split of 247,247 career steps representing 56,850 person-disjoint trajectories. Training-edge destinations for each source role were ranked by probability, count, title, and identifier. Missing held-out destinations contributed zero to all ranking metrics, so the metrics are computed against the full difficulty of the evaluation set and not artificially inflated by restricting the candidate pool.',
    'The embedding-smoothed configuration (25 neighbours, direct weight 0.91, temperature 0.06) was selected by a validation-only fine search and frozen before the test split was scored. The smoothed pipeline raises source-role coverage from 0.7389 to 1.0000, the most material gain, while also improving all ranking metrics. Smoothed-only source roles are presented as semantic-transition-backoff evidence in the interface and are never described as directly observed career moves.',
]

S65 = [
    'The LightGBM classifier (src/link_prediction.py) was evaluated by five-fold cross-validation on 18,907 positive and 94,535 negative pairs drawn from the training graph. Five-fold AUC = 0.9344; average precision = 0.8186. Top features by gain were Neighbour Transition Evidence, Embedding Cosine Similarity, and Resource Allocation Index. In standalone held-out ranking, however, the classifier achieved Hits@5 = 0.0274, Hits@10 = 0.0447, and MRR = 0.0182, substantially below the smoothed pipeline. This gap arises because AUC measures binary classification quality on a balanced and bounded sample, while Hits@K measures the rank of a single true positive among hundreds of candidates. Reporting both metrics together makes the distinction explicit and prevents misinterpretation of the classifier accuracy as recommendation quality. Link prediction therefore operates as a labeled missing-edge coverage backfill and does not receive an equal rank vote with the three primary retrieval sources.',
]

S66 = [
    'The ranking ablation (evaluation/ranking_ablation.py) compared semantic-only, transition-expanded, and gap-ranked shortlists on four fixed diagnostic queries. Gap ranking corrected five accessibility inversions that transition-expanded ordering introduced, confirming that skill-gap evidence changes recommendation order in a directionally meaningful way. Transition expansion introduced additional candidates in three professional test cases, and transition-supported roles survived reranking in two of those cases. The full pipeline ablation (evaluation/pipeline_ablation.py) evaluated seven variants on the held-out test split. Removing TRANSITIONS_TO edges entirely (variant E) and removing graph traversal entirely (variant C) both produced Hits@5 = 0.0000, Hits@10 = 0.0000, and MRR = 0.0000, confirming that empirical transition evidence is foundational to the pipeline\'s ranking ability.',
]

S67 = [
    'Post-generation faithfulness verification (src/faithfulness.py) scores each LLM response by checking whether entities mentioned in the explanation are present in the graph and reachable within three hops of the recommended anchor roles. The 15 unit tests in test_faithfulness.py verify the scoring logic, including entities that are matched but unreachable, unmatched, and matched and reachable. Responses generated under the strict graph-only constraint, which instructs the LLM to cite only entities appearing in the provided graph triples, consistently achieve higher scores in the unit test reference cases than unconstrained baselines. The FaithfulnessBadge component in the React interface displays this score as a percentage for each response, giving users a visible signal of how closely the explanation is grounded in the graph.',
]


# ═══════════════════════════════════════════════════════════════════
# Chapter 7: Evaluation
# ═══════════════════════════════════════════════════════════════════

OBJ_HEADERS = ['Objective', 'Outcome', 'Evidence']
OBJ_ROWS = [
    ('O1: Construct enriched occupational KG with training-only transitions', 'Met', '19,241 nodes; 18,907 TRANSITIONS_TO edges from training split only; is_training_transition() predicate verified across all 9 pipeline components'),
    ('O2: Skill-gap-aware career path ranking', 'Met', 'Accessibility-ordered shortlists confirmed by ranking ablation; 5 inversions corrected relative to transition-expanded ordering'),
    ('O3: Embedding-smoothed inference, validated before test', 'Met', '63-configuration validation search; configuration frozen before test split scored; source-role coverage 0.7389 to 1.0000'),
    ('O4: Transition Effort Score', 'Met', 'TES implemented across all four components; effort badges and upskill-week estimates rendered on role cards in the React frontend'),
    ('O5: KG link prediction evaluated on held-out split', 'Met', '5-fold CV AUC 0.9344, AP 0.8186; held-out ranking Hits@5 0.0274, confirming the correct role as coverage backfill not primary ranker'),
]

S71_POST = [
    'All five objectives were met. O3 merits elaboration on the pre-registration aspect: the 63-configuration search and the parameter locking are documented in ALL_STEPS.md with timestamped session records, and the validation selection preceded the test evaluation by a separate session boundary, providing a documented separation between hyperparameter selection and final evaluation.',
    'O5 deserves particular attention because its outcome is informative rather than straightforwardly positive. The link predictor\'s five-fold CV AUC of 0.9344 is high relative to the link prediction literature, reflecting that role pairs sharing many skills and semantic similarity are systematically more likely to have training transitions. However, standalone held-out ranking was Hits@5 = 0.0274, far below the smoothed pipeline at 0.3723. This gap is a meaningful finding: it confirms that classification accuracy on a balanced sample does not transfer to ranking quality on a difficult real-world evaluation, and that the embedding smoother is a materially stronger signal for career transition prediction.',
]

S72 = [
    'RQ1: Does integrating empirical career transition edges into an occupational knowledge graph improve held-out transition ranking compared to semantic similarity alone? Yes. The pipeline ablation showed that removing TRANSITIONS_TO edges entirely reduces Hits@5 and MRR to zero, indicating that the system cannot rank career transitions at all on semantic similarity alone. The direct-edge baseline, which uses empirical transitions as its primary signal, achieves Hits@5 = 0.3702 and MRR = 0.2591 on the test split. The ranking ablation further confirms that transition expansion introduces candidates that survive reranking in two of four diagnostic test cases.',
    'RQ2: To what extent does skill-gap-aware ranking change the ordering of recommended roles relative to semantic ranking alone? The ranking ablation showed that gap ranking corrected five accessibility inversions relative to transition-expanded ordering on four fixed diagnostic queries. The change is calibrated rather than dominant: skill-gap evidence supplements transition evidence so that roles with strong transition support and a small skill gap rank above roles with equally strong transition support but a larger gap. The Transition Effort Score provides a complementary quantitative signal, with the range Low (0 to 0.3) through High (0.6 to 1.0) giving users a direct readout of transition difficulty.',
    'RQ3: What is the contribution of embedding-smoothed inference and knowledge graph link prediction to source-role coverage on the held-out test split? The embedding smoother raised source-role coverage from 0.7389 to 1.0000, the largest single improvement of any component. Link prediction also achieves 100 per cent source-role coverage by construction, but its standalone held-out ranking did not pass the promotion gate and it is therefore used only as a labeled missing-edge coverage backfill. Coverage gains on the held-out test split are therefore fully attributable to the embedding smoother; link prediction contributes quality labeling of inferred transitions rather than ranking improvement.',
]

FR_EVAL_HEADERS = ['ID', 'Requirement', 'Status', 'Notes']
FR_EVAL_ROWS = [
    ('FR1', 'Accept NL career queries', 'Met', 'Intent routing via Azure OpenAI Responses API'),
    ('FR2', 'Return ranked list by accessibility, transition, semantic', 'Met', 'Confirmed by ranking ablation diagnostic'),
    ('FR3', 'Compute skill-gap vs ESCO essential requirements', 'Met', 'src/skill_gap.py with negation and alias handling'),
    ('FR4', 'Display empirical transition evidence', 'Met', 'Observed count and probability on role cards'),
    ('FR5', 'Retrieve up to five Coursera courses', 'Met', 'coursera_client.py; courses appear in LearningRoadmap'),
    ('FR6', 'Handle partial-context with explore panels', 'Met', 'Smoke test confirmed 8 explore roles, 20 skills'),
    ('FR7', 'Maintain full conversation history', 'Met', 'messages[] array passed on every request'),
    ('FR8', 'Compute and display TES with effort band', 'Met', 'EffortBadge and upskill weeks on all role cards'),
    ('FR9', 'Provenance-traced explanation chains', 'Met', 'src/explainability.py'),
    ('FR10', 'Interactive KG viewer', 'Met', '/graph with Cytoscape.js, deployed on Vercel'),
    ('FR11', 'LP missing-edge inference as labeled inferred evidence', 'Met', 'PREDICTED_TRANSITION with model score, clearly labeled'),
    ('FR12', 'Faithfulness verification score', 'Met', 'src/faithfulness.py, FaithfulnessBadge in React UI'),
]

NFR_EVAL_HEADERS = ['ID', 'Requirement', 'Status', 'Evidence']
NFR_EVAL_ROWS = [
    ('NFR1', 'Response latency <= 60s', 'Met', 'Full-context responses complete under 30s; latency dominated by LLM reasoning tokens'),
    ('NFR2', 'Source-role coverage >= 0.73 before smoothing', 'Met', 'Direct baseline test coverage 0.7389'),
    ('NFR3', 'All recommendations attributable to typed graph evidence', 'Met', 'Explainability chains trace TRANSITIONS_TO, SIMILAR_TO, REQUIRES per recommendation'),
    ('NFR4', 'No personal user data stored', 'Met', 'No session persistence; role-level abstractions only; no user profiling'),
    ('NFR5', 'LLM excluded from scoring, ranking, and traversal', 'Met', 'LLM called only at intent routing and generation; receives only conversation history and traversal output'),
    ('NFR6', 'Process-level locks for concurrent startup', 'Met', 'Graph, Qdrant, smoother, and LP runtime each lock-protected'),
    ('NFR7', 'Usable on desktop and mobile, 44px targets', 'Met', 'Playwright checks at 1440, 1280, 820, 390, 320px; no axe WCAG violations'),
    ('NFR8', 'Only training transitions treated as observed evidence', 'Met', 'is_training_transition() predicate enforced in 9 pipeline components'),
]

S74 = [
    'The closest prior system is Striebel et al. (2026), which builds a heterogeneous knowledge graph for education-to-career course recommendation. That system achieves precision and recall on course selection but does not report Hits@K or MRR on career transition ranking, relies on static skill-to-course mappings rather than held-out trajectory data, and does not incorporate empirical role-transition observations. Nguyen et al. (2024) proposes a graph data warehouse for learning-path recommendation and evaluates it on synthetic paths rather than held-out real-world trajectories. Both systems are explainable but neither provides quantitative transition-prediction metrics comparable to Hits@K and MRR on a large held-out split. The present system\'s Hits@5 = 0.3723 and MRR = 0.2618 are the first published quantitative held-out evaluation results on the Karrierewege dataset, so direct numeric comparison is not possible; however, the methodology follows the standard protocol used in KG recommendation benchmarks such as those reviewed by Chicaiza and Valdiviezo-Diaz (2021), providing a reproducible baseline for future work.',
]

S75 = [
    'Three limitations constrain the generalisability of these results. Karrierewege is an observational dataset of German labour-market trajectories (Decorte et al., 2025 provides context on ESCO label encoding; Boshkoska et al., 2024 on skill demand data in general). The transitions it records reflect one geographic market, one historical period, and the self-reporting conventions of the platform from which it was collected. Transition frequencies will differ in other national labour markets, other economic periods, and other occupational sectors. The system is accordingly positioned as a decision-support tool that surfaces population-level evidence, not a causal predictor of individual outcomes, and this framing is explicit in all prompts and UI labels.',
    'The second limitation is the absence of a formal user study. The usability walkthrough described in Section 3.4 confirmed that the interface renders correctly and the expected components appear, but it does not measure whether real career changers or students find the recommendations accurate, relevant, or trustworthy. The third limitation is the faithfulness evaluation methodology: the scoring logic is verified by 15 deterministic unit tests rather than a large-scale human annotation study, so the relationship between the computed faithfulness score and human judgement of explanation quality remains unvalidated. A future study with human annotators rating relevance and grounding would provide stronger evidence for the faithfulness component.',
]


# ═══════════════════════════════════════════════════════════════════
# Chapter 8: Conclusions and Further Work
# ═══════════════════════════════════════════════════════════════════

S81 = [
    'This project designed, implemented, and evaluated a Graph-RAG career recommendation system grounded in a typed occupational knowledge graph combining O*NET 30.3 and ESCO v1.2, enriched with 18,907 empirical career transition edges derived from 2.48 million Karrierewege training-split career steps. Seven novel technical contributions were implemented: empirical TRANSITIONS_TO edges, skill-gap-aware ranking, embedding-smoothed transition inference, the Transition Effort Score, KG link prediction, graph-provenance faithfulness verification, and provenance-traced explanation chains. On the held-out test split the embedding-smoothed pipeline achieves Hits@5 = 0.3723, MRR = 0.2618, and full source-role coverage; the link prediction classifier achieves five-fold CV AUC = 0.9344. The system is deployed on Vercel with Neo4j AuraDB and Qdrant Cloud as authoritative data stores, and GitHub Actions automates link prediction model retraining against the live cloud graph.',
]

S82 = [
    'Career services teams at universities, transition coaching practices, and professional training providers could use this system to offer structured, evidence-grounded career guidance at scale. The transparency design, in which every recommended role carries typed graph evidence showing which observed career moves support it and which skills are missing, makes the system auditable in a way that black-box matching scores cannot be. Training providers could aggregate the skill gap data across users to identify which missing skills appear most frequently for transitions into high-demand roles, informing course catalogue decisions based on empirical demand signals rather than subjective assessment. The cloud architecture, with Neo4j AuraDB and Qdrant Cloud as separable components, means the recommendation logic can be maintained independently from the knowledge graph data, allowing universities or career service providers to connect their own institutional role and skill data without rebuilding the pipeline.',
]

S83 = [
    'Two theoretical contributions are identified. First, the combination of empirical transition edges with embedding-smoothed inference establishes a new design pattern for occupational knowledge graph recommendation: rather than relying solely on semantic alignment or collaborative filtering, the system uses real career trajectory data as the primary ranking signal and uses embeddings to extend that signal to roles with sparse observations. This addresses a gap in the literature identified by Chicaiza and Valdiviezo-Diaz (2021): the absence of empirical trajectory evidence in occupational KG systems. Second, the Transition Effort Score is a new multi-factor operationalisation of role-transition difficulty that integrates IDF-weighted skill gap magnitude, occupational domain distance, empirical support, and skill transferability into a single interpretable metric. No prior work in the reviewed literature combines these four dimensions into a unified effort signal for career path ranking.',
]

S84 = [
    'Four limitations apply to the current system. Karrierewege is a German labour-market dataset; transitions observed there may not generalise to other national or sectoral contexts, and all recorded transitions are observational frequencies, not evidence of what produces better career outcomes for individuals. No formal user study was conducted, so the practical usability, relevance, and trust effects of the skill gap and effort evidence remain unvalidated with real users. The Coursera integration is a query-time HTML scraper with no guaranteed stability against page-structure changes. Finally, the ONET-to-ISCO crosswalk covers 893 roles but is not exhaustive, meaning that some O*NET roles receive domain-distance estimates based on a partial mapping.',
]

S85 = [
    'Five directions are identified for future work. First, a formal user study with career changers and students rating recommendation relevance, evidence clarity, and decision confidence would provide the validation that the deterministic evaluation cannot. Second, the Transition Effort Score could be extended with proficiency depth, recency weighting, and transferable-skill similarity based on embedding distance rather than exact label overlap, making it more sensitive to partial skill matches. Third, incorporating additional national labour-market trajectory datasets, such as JobHop (evaluated but not inserted into the production graph due to regression on primary ranking metrics), would broaden geographic coverage and reduce German-market bias. Fourth, retraining the link predictor with the extended 11-feature extractor and a hard-negative sampling strategy based on semantic near-neighbours could improve the classifier\'s ranking quality to the point where it contributes positively to top-K results rather than only to coverage. Fifth, providing an administration interface for the database rebuild pipeline would make knowledge graph updates accessible to non-technical users in deployment contexts such as university career services.',
]


# ═══════════════════════════════════════════════════════════════════
# User Guide
# ═══════════════════════════════════════════════════════════════════

UG_PREREQ = [
    'The system is deployed and publicly accessible at https://knowledge-graph-recommendation.vercel.app/. No installation is required to use the career advisor interface or the knowledge graph viewer; both are served directly from Vercel.',
    'To run the system locally or rebuild the knowledge graph, Python 3.13, pip, and a configured .env file are required. The .env file must contain: CHAT_MODEL_API_KEY, CHAT_MODEL_ENDPOINT, CHAT_MODEL, EMBED_MODEL_API_KEY, EMBED_MODEL_ENDPOINT, EMBED_MODEL, COHERE_RERANK_API_KEY, COHERE_RERANK_ENDPOINT, COHERE_RERANK_MODEL, KG_URI (Neo4j AuraDB URI), KG_USER, KG_PASS, KG_ID, VECTOR_ENDPOINT (Qdrant Cloud URL), VECTOR_PASS, and QDRANT_COLLECTION=career_roles. An .env.example file listing all required keys with placeholder values is included in the repository. Install runtime dependencies with: pip install -r requirements.txt.',
]

UG_CHAT = [
    'Open https://knowledge-graph-recommendation.vercel.app/ in any browser. Two query patterns produce full career path recommendations with role cards, skill gap analysis, effort scores, and Coursera courses. For a student: "I just finished a BSc in Computer Science, I know Python and SQL, and I want to go into data science." For a professional: "I am a data analyst with four years of experience using Python, SQL, and Tableau. I want to move into machine learning engineering." A partial-context query such as "I studied Computer Science" returns a skills grid and eight role cards alongside follow-up questions. The conversation is multi-turn: previously stated information does not need to be repeated.',
    'Navigate to https://knowledge-graph-recommendation.vercel.app/graph to view the interactive knowledge graph. The viewer displays up to 120 sampled role nodes (blue for O*NET, green for ESCO) and skill nodes (amber), with dashed amber edges for TRANSITIONS_TO relationships. Click or tap any node to open the inspector panel showing skills, ISCO group, and transition count. Zooming, panning, and a fit-to-screen control are available in the toolbar.',
]

UG_LOCAL = [
    'To run the server locally, start it with: python career_kg_web.py. The server starts on port 8001 and connects to the same Neo4j AuraDB and Qdrant Cloud instances used by the Vercel deployment. Open http://127.0.0.1:8001 in a browser to access the career advisor interface locally.',
]

UG_REBUILD = [
    'To rebuild both Neo4j AuraDB and Qdrant Cloud from local source data (requires the Data/ folder and all API keys configured): python rebuild_databases.py. To rebuild only the local knowledge graph file without cloud mutation: python build_graph.py. To retrain the link prediction model from the live cloud data, trigger the GitHub Actions workflow at .github/workflows/train-link-prediction.yml; the workflow trains against AuraDB and Qdrant without requiring any local datasets, validates the model against promotion gates, and opens a pull request containing the accepted model.',
]

TROUBLESHOOT_HEADERS = ['Symptom', 'Resolution']
TROUBLESHOOT_ROWS = [
    ('Vercel deployment returns a loading spinner indefinitely', 'Check /api/status at the Vercel URL; if Qdrant or AuraDB is shown as unavailable, the cloud service may be temporarily unreachable; retry after a short delay'),
    ('Empty explore panels on partial-context query', 'The embedding call must succeed for vector retrieval; check that the Azure embedding API key is correctly set in Vercel environment variables'),
    ('Courses not appearing', 'The Coursera client scrapes HTML; a network error or page layout change returns an empty list; try resubmitting the query or refreshing the page'),
    ('Faithfulness badge shows NaN', 'The LLM response contained no entities matching graph labels; this is expected for very short or generic responses'),
    ('Local server: port 8001 already in use', 'Run netstat -ano | findstr :8001 on Windows or lsof -i :8001 on macOS/Linux and terminate the listed process'),
]


# ═══════════════════════════════════════════════════════════════════
# New bibliography entries (Harvard format)
# ═══════════════════════════════════════════════════════════════════

NEW_BIB = [
    'Edge, D., Trinh, H., Cheng, N., Bradley, J., Chao, A., Mody, A., Truitt, S. and Larson, J. (2024) From local to global: a graph RAG approach to query-focused summarization. arXiv:2404.16130 [online]. Available at: https://doi.org/10.48550/arxiv.2404.16130 (Accessed: 6 September 2026).',
    'Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q. and Liu, T.-Y. (2017) \'LightGBM: a highly efficient gradient boosting decision tree\', in Advances in Neural Information Processing Systems (NeurIPS 2017), Vol. 30. Available at: https://proceedings.neurips.cc/paper_files/paper/2017/hash/6449f44a102fde848669bdd9eb6b76fa-Abstract.html (Accessed: 6 September 2026).',
    'LangChain Inc. (2024) LangGraph: multi-actor applications with LLMs [online]. Available at: https://github.com/langchain-ai/langgraph (Accessed: 6 September 2026).',
    'Lewis, P., Perez, E., Piktus, A., Petroni, F., Vladikova, V., Karpukhin, V., Oguz, B., Schutze, H., Izacard, G., Xu, X., Gazeau, L., Joulin, A., Weston, J. and Kiela, D. (2020) \'Retrieval-augmented generation for knowledge-intensive NLP tasks\', in Advances in Neural Information Processing Systems (NeurIPS 2020), Vol. 33, pp. 9459-9474. Available at: https://doi.org/10.48550/arxiv.2005.11401 (Accessed: 6 September 2026).',
    'Neo4j Inc. (2024) Neo4j AuraDB [online]. Available at: https://neo4j.com/cloud/aura/ (Accessed: 6 September 2026).',
    'Qdrant (2024) Qdrant: vector database [online]. Available at: https://qdrant.tech (Accessed: 6 September 2026).',
    'World Economic Forum (2023) The future of jobs report 2023. Geneva: World Economic Forum. Available at: https://www.weforum.org/reports/the-future-of-jobs-report-2023/ (Accessed: 6 September 2026).',
]


# ═══════════════════════════════════════════════════════════════════
# Build the document
# ═══════════════════════════════════════════════════════════════════

def build():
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

    # ── Abstract ──────────────────────────────────────────────────
    h(doc, 'Abstract', 1)
    for para in ABSTRACT:
        p(doc, para)
    pb(doc)

    # ── Table of Contents ─────────────────────────────────────────
    h(doc, 'Table of Contents', 1)
    add_toc(doc)
    pb(doc)

    # ── Acknowledgements ──────────────────────────────────────────
    h(doc, 'Acknowledgements', 1)
    for para in ACKNOWLEDGEMENTS:
        p(doc, para)
    pb(doc)

    # ── Chapter 1 ─────────────────────────────────────────────────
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

    # ── Chapter 2: Literature Review (extracted) ──────────────────
    lit_paras, bib_paras = extract_lit_review(SOURCE_DOCX)
    for para in lit_paras:
        clone_para(doc, para)
    pb(doc)

    # ── Chapter 3 ─────────────────────────────────────────────────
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

    # ── Chapter 4 ─────────────────────────────────────────────────
    h(doc, 'Chapter 4: Analysis and Design', 1)

    h(doc, '4.1 System Architecture', 2)
    for para in S41:
        p(doc, para)

    h(doc, '4.2 Knowledge Graph Design', 2)
    p(doc, 'The knowledge graph uses seven node types (Table 4.1) and nine typed edge relations (Table 4.2).')
    doc.add_paragraph()
    caption(doc, 'Table 4.1: Node types in the occupational knowledge graph.')
    add_table(doc, NODE_HEADERS, NODE_ROWS)
    caption(doc, 'Table 4.2: Edge types and their key attributes.')
    add_table(doc, EDGE_HEADERS, EDGE_ROWS)
    for para in S42_POST:
        p(doc, para)

    h(doc, '4.3 Inference Pipeline Design', 2)
    for para in S43:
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

    h(doc, '4.5 Frontend Design', 2)
    for para in S45:
        p(doc, para)

    pb(doc)

    # ── Chapter 5 ─────────────────────────────────────────────────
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

    # ── Chapter 6 ─────────────────────────────────────────────────
    h(doc, 'Chapter 6: Testing and Results', 1)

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
    caption(doc, 'Table 6.2: Held-out Karrierewege transition evaluation — test split (247,247 career steps, 56,850 person-disjoint trajectories).')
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

    # ── Chapter 7 ─────────────────────────────────────────────────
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

    pb(doc)

    # ── Chapter 8 ─────────────────────────────────────────────────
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

    # ── User Guide ────────────────────────────────────────────────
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

    # ── Bibliography ──────────────────────────────────────────────
    h(doc, 'Bibliography', 1)
    for para in bib_paras:
        clone_para(doc, para)
    for entry in NEW_BIB:
        p(doc, entry)

    doc.save(OUTPUT_DOCX)
    print(f'Done. Saved to: {OUTPUT_DOCX}')


if __name__ == '__main__':
    build()
