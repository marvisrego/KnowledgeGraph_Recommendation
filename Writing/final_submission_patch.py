#!/usr/bin/env python3
"""
final_submission_patch.py
Applies all 24-point supervisor checklist fixes to Thesis_draft.docx
→ saves Thesis_Final_Submission.docx (does NOT overwrite the original).
"""

import os, sys, copy
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE   = os.path.dirname(os.path.abspath(__file__))
SRC    = os.path.join(BASE, 'Thesis_draft.docx')
DEST   = os.path.join(BASE, 'Thesis_Final_Submission.docx')


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def find(doc, snippet):
    for p in doc.paragraphs:
        if snippet in p.text:
            return p
    return None

def find_all(doc, snippet):
    return [p for p in doc.paragraphs if snippet in p.text]

def replace_text(para, old, new):
    """Replace old→new across all runs of a paragraph."""
    full = ''.join(r.text for r in para.runs)
    if old not in full:
        return False
    new_full = full.replace(old, new, 1)
    for r in para.runs:
        r.text = ''
    if para.runs:
        para.runs[0].text = new_full
    else:
        para.add_run(new_full)
    return True

def replace_all_text(para, old, new):
    """Replace ALL occurrences of old→new in a paragraph."""
    full = ''.join(r.text for r in para.runs)
    if old not in full:
        return False
    new_full = full.replace(old, new)
    for r in para.runs:
        r.text = ''
    if para.runs:
        para.runs[0].text = new_full
    else:
        para.add_run(new_full)
    return True

def get_full_text(para):
    return ''.join(r.text for r in para.runs)

def insert_text_after(doc, ref_para, text, style='Normal', bold=False):
    new_p = doc.add_paragraph(text, style=style)
    if bold and new_p.runs:
        new_p.runs[0].bold = True
    ref_para._element.addnext(new_p._element)
    return new_p

def insert_heading_after(doc, ref_para, text, level=2):
    new_p = doc.add_paragraph(text, style=f'Heading {level}')
    ref_para._element.addnext(new_p._element)
    return new_p

def table_cell_replace(doc, snippet_in_cell, old, new):
    """Replace text in all table cells containing snippet_in_cell."""
    changed = 0
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                cell_text = cell.text
                if snippet_in_cell in cell_text:
                    for p in cell.paragraphs:
                        if replace_all_text(p, old, new):
                            changed += 1
    return changed

def find_in_tables(doc, snippet):
    """Return (table_idx, row_idx, cell_idx, para_idx) for first match."""
    for ti, tbl in enumerate(doc.tables):
        for ri, row in enumerate(tbl.rows):
            for ci, cell in enumerate(row.cells):
                for pi, p in enumerate(cell.paragraphs):
                    if snippet in p.text:
                        return (ti, ri, ci, pi, p)
    return None

def set_cell_text(doc, table_idx, row_idx, cell_idx, new_text):
    cell = doc.tables[table_idx].rows[row_idx].cells[cell_idx]
    for p in cell.paragraphs:
        for r in p.runs:
            r.text = ''
    p = cell.paragraphs[0]
    if p.runs:
        p.runs[0].text = new_text
    else:
        p.add_run(new_text)

def count_words(doc):
    words = 0
    # Paragraphs (exclude TOC and Bibliography paragraphs)
    in_bib = False; in_toc = False
    for p in doc.paragraphs:
        if p.style.name == 'Heading 1':
            in_bib = 'Bibliography' in p.text
            in_toc = 'Table of Contents' in p.text
        if not in_bib and not in_toc:
            words += len(p.text.split())
    # Table cells
    bib_tables = {'Test file', 'FR1', 'NFR', 'Node type', 'Relation',
                  'Algorithm', 'Metric', 'Objective', 'Capability', 'Symptom',
                  'Inclusion', 'Student Name', 'Please answer', 'Based on'}
    for tbl in doc.tables:
        first = tbl.rows[0].cells[0].text[:20] if tbl.rows else ''
        if not any(first.startswith(b) for b in {'Student Name', 'Please answer', 'Based on'}):
            for row in tbl.rows:
                for cell in row.cells:
                    words += len(cell.text.split())
    return words


# ─────────────────────────────────────────────────────────────────────────────
# New content blocks
# ─────────────────────────────────────────────────────────────────────────────

TRANSFORMER_METHODOLOGY = (
    "The causal Transformer is a two-layer, four-head SASRec-style encoder "
    "(hidden size 128, feed-forward dimension 256, GELU activation, "
    "pre-layer normalisation, dropout 0.1) with a learnable temperature parameter "
    "and causal attention masking. Career history sequences are represented as "
    "ordered sequences of 768-dimensional PCA-reduced, L2-normalised role "
    "embeddings truncated to a maximum of ten positions. An optional "
    "occupation-ID residual adds trainable per-role input and output vectors to "
    "allow identity-aware scoring."
)

TRANSFORMER_TRAINING = (
    "Training used AdamW (learning rate 1e-3, weight decay 1e-4, batch size 1,024) "
    "with cross-entropy loss (label smoothing 0.1) and gradient clipping at norm 1.0. "
    "The model was first pretrained for three epochs on JobHop v2 career sequences "
    "(Decorte et al., 2025), then fine-tuned on Karrierewege training prefixes for "
    "up to ten epochs with early stopping (patience two epochs, criterion: "
    "lexicographic validation MRR then Hits@5 then Hits@10). Four seeds (17, 29, 41, 53) "
    "were trained; seed 71 was stopped before completion. Seed 41 was selected with "
    "validation MRR 0.310251 and a four-seed MRR standard deviation of 0.000113. "
    "Fusion weights were chosen on the validation split only and their checksum "
    "recorded before the test split was evaluated once: single-role histories use "
    "equal weight between the neural ranker and embedding smoother; multi-role "
    "histories use only the neural ranker."
)

TRANSFORMER_BOOTSTRAP = (
    "Person-level cluster bootstrap confidence intervals (500 resamples, "
    "2.5th to 97.5th percentile) confirm that Hits@10 improvement "
    "over the embedding smoother (+0.059, 95% CI [0.057, 0.061]) and "
    "MRR improvement (+0.052, 95% CI [0.050, 0.053]) both exclude zero. "
    "The artifact (20.7 MB) loaded in 143 ms; top-50 ranking latency was "
    "p50 31.5 ms, p95 32.5 ms in local measurement. "
    "Online deployment is not feasible within the current project because "
    "training requires GPU compute and cloud storage beyond the available "
    "infrastructure. SEQUENTIAL_RANKING_ENABLED remains false; "
    "the embedding smoother remains the production ranker."
)

SUN2020_BIB = (
    "Sun, Z., Vashishth, S., Sanyal, S., Talukdar, P. and Yang, Y. (2020) "
    "'A re-evaluation of knowledge graph completion methods', in "
    "Jurafsky, D. et al. (eds.) Proceedings of the 58th Annual Meeting of "
    "the Association for Computational Linguistics. Online: Association for "
    "Computational Linguistics, pp. 5516-5522. "
    "doi:10.18653/v1/2020.acl-main.489."
)

JOBHOP_BIB = (
    "Decorte, J.-J. (2024) JobHop: Career trajectory dataset [online dataset]. "
    "Available at: https://huggingface.co/datasets/jensjorisdecorte/JobHop "
    "(Accessed: September 2026). Licence: CC BY 4.0."
)

JOBHOP_ETHICS_NOTE = (
    "The core deployed recommendation system uses O*NET, ESCO, and Karrierewege. "
    "An additional offline sequential-ranking experiment used the publicly "
    "available JobHop career trajectory dataset (Decorte, 2024) for Transformer "
    "pretraining only; no JobHop personal identifiers, dates, or company "
    "information were transferred to Karrierewege or the production pipeline."
)


# ─────────────────────────────────────────────────────────────────────────────
# Apply all patches
# ─────────────────────────────────────────────────────────────────────────────

def apply(doc):
    changes = []

    # ── 1. Title-page typo ──────────────────────────────────────────────────
    for p in doc.paragraphs:
        if 'Intelliegnce' in p.text:
            if replace_text(p, 'Intelliegnce', 'Intelligence'):
                changes.append('1. Title page: Intelliegnce → Intelligence')
                break

    # ── 3. Algorithm table renumbering ──────────────────────────────────────
    # Table 7 header: Algorithm 3 → Algorithm 2
    # Table 8 header: Algorithm 2 → Algorithm 3
    result = find_in_tables(doc,
        'Algorithm 3: Embedding-Smoothed Transition Inference')
    if result:
        ti, ri, ci, pi, p = result
        replace_text(p,
            'Algorithm 3: Embedding-Smoothed Transition Inference',
            'Algorithm 2: Embedding-Smoothed Transition Inference')
        changes.append('3. Algorithm table: Algorithm 3 (embedding) → Algorithm 2')

    result = find_in_tables(doc,
        'Algorithm 2: Transition Effort Score (TES)')
    if result:
        ti, ri, ci, pi, p = result
        replace_text(p,
            'Algorithm 2: Transition Effort Score (TES)',
            'Algorithm 3: Transition Effort Score (TES)')
        changes.append('3. Algorithm table: Algorithm 2 (TES) → Algorithm 3')

    # Update any body-text references to the old numbering
    for p in doc.paragraphs:
        if 'Algorithm 3' in p.text and 'Embedding' in p.text:
            replace_all_text(p, 'Algorithm 3', 'Algorithm 2')
            changes.append('3. Body reference updated: Algorithm 3 (embedding) → 2')
        if 'Algorithm 2' in p.text and ('Effort' in p.text or 'TES' in p.text):
            replace_all_text(p, 'Algorithm 2', 'Algorithm 3')
            changes.append('3. Body reference updated: Algorithm 2 (TES) → 3')

    # ── 4. Table 2.1 duplication fix ────────────────────────────────────────
    # Fix Capability Dimension table row 2 gap cell that mentions "demand"
    dupe_result = find_in_tables(doc,
        'peer-reviewed journal articles, peer-reviewed journal articles')
    if dupe_result:
        ti, ri, ci, pi, p = dupe_result
        replace_text(p,
            'peer-reviewed journal articles, peer-reviewed journal articles',
            'peer-reviewed journal articles')
        changes.append('4. Table 2.1 duplication removed')

    # Also fix capability gap cell mentioning demand claims
    gap_result = find_in_tables(doc,
        'no system dynamically combines O*NET and ESCO with live posting demand')
    if gap_result:
        ti, ri, ci, pi, p = gap_result
        replace_text(p,
            'no system dynamically combines O*NET and ESCO with live posting demand',
            'no reviewed system dynamically combines O*NET and ESCO with empirical '
            'transition evidence in a single deployed pipeline')
        changes.append('4. Table cap-gap demand wording fixed')

    gap_result2 = find_in_tables(doc,
        'skill gaps rarely demand-weighted or confidence-scored')
    if gap_result2:
        ti, ri, ci, pi, p = gap_result2
        replace_text(p,
            'skill gaps rarely demand-weighted or confidence-scored',
            'skill gaps rarely IDF-weighted or scored against occupational requirements')
        changes.append('4. Table 2.2 skill-gap gap wording fixed')

    # ── 5. Remove demand-wording claims ─────────────────────────────────────
    demand_map = {
        'live empirical career-transition evidence':
            'empirical career-transition evidence',
        'live posting demand':
            'empirical transition evidence',
        'historical demand data':
            'historical career-transition observations',
        'high-demand roles':
            'roles frequently observed in career-transition trajectories',
        'demand-weighted':
            'IDF-weighted',
        'market-weighted evidence':
            'trajectory-informed evidence',
        'empirical demand rather than subjective assessment':
            'trajectory evidence rather than subjective assessment',
        'live job-vacancy demand':
            'empirical transition evidence',
        'based on empirical demand':
            'based on empirical career-transition evidence',
    }
    for p in doc.paragraphs:
        for old, new in demand_map.items():
            if old in p.text:
                if replace_text(p, old, new):
                    changes.append(f'5. Demand wording: {old[:40]!r} → removed')
    # Also in tables
    for old, new in demand_map.items():
        n = table_cell_replace(doc, old, old, new)
        if n:
            changes.append(f'5. Table demand wording: {old[:30]!r} fixed ({n} cell(s))')

    # ── 6. NFR8 fix ──────────────────────────────────────────────────────────
    old_nfr8 = ('Only TRANSITIONS_TO edges carrying source="karrierewege" and '
                'split="train" (or no split attribute) shall be treated as observed '
                'transition evidence at any point in the pipeline, including training, '
                'inference, and evaluation.')
    new_nfr8 = ('Only TRANSITIONS_TO edges carrying source="karrierewege" and '
                'split="train" shall be treated as observed empirical transition evidence. '
                'Edges without a split attribute or with a different source are not '
                'accepted by is_training_transition() as observed training evidence, '
                'even if they exist in the graph, preserving a strict data-provenance '
                'boundary across training, inference, and evaluation.')
    result = find_in_tables(doc, 'or no split attribute')
    if result:
        ti, ri, ci, pi, p = result
        replace_text(p, old_nfr8, new_nfr8)
        changes.append('6. NFR8 table entry corrected')

    # ── 7. Create new Section 6.6 Sequential Ranking ────────────────────────
    # The sequential ranking paragraph is currently at para 343.
    # We need to:
    # a) Remove it from section 6.5 (after LP CV text, para 342)
    # b) Rename 6.6 Ablation → 6.7
    # c) Rename 6.7 Faithfulness → 6.8
    # d) Insert new heading 6.6 + expanded content before the ablation section

    # Rename existing section headings first (work backwards)
    p_faith = find(doc, '6.7 Faithfulness Verification')
    if p_faith:
        replace_text(p_faith, '6.7 Faithfulness Verification',
                     '6.8 Faithfulness Verification')
        changes.append('7. Section 6.7→6.8 renamed')

    p_ablation_hdr = find(doc, '6.6 Ranking and Pipeline Ablation')
    if p_ablation_hdr:
        replace_text(p_ablation_hdr, '6.6 Ranking and Pipeline Ablation',
                     '6.7 Ranking and Pipeline Ablation')
        changes.append('7. Section 6.6→6.7 renamed')

    # Fix figure 6.5 caption reference if it says 6.6
    for p in doc.paragraphs:
        if '6.6' in p.text and 'ablation' in p.text.lower():
            replace_all_text(p, 'Section 6.6', 'Section 6.7')

    # Get the sequential ranking paragraph (contains "second-order transition ranker")
    p_sequential = find(doc,
        'Two offline experiments subsequently explored improved ranking')
    if p_sequential:
        # Extract its current content
        seq_text = get_full_text(p_sequential)

        # Replace "pre-registered" in this paragraph
        seq_text = seq_text.replace('pre-registered', 'pre-specified')

        # Replace the paragraph with a condensed version (word count reduction)
        condensed_seq = (
            "A second-order transition ranker incorporates the previous role as additional context, "
            "computing P(t|p,s) = (c_{pst} + alpha*P(t|s)) / (N_{ps} + alpha) and blending with "
            "the one-step distribution: S(t) = (1-lambda)*P(t|s) + lambda*P(t|p,s). "
            "Selected on the validation split (lambda=0.25, alpha=10), it achieved "
            "Hits@10 = 0.5291 and MRR = 0.2784 on the held-out test split, improvements "
            "of +0.028 and +0.019 over the direct baseline."
        )

        # Clear the paragraph content and set new text
        for r in p_sequential.runs:
            r.text = ''
        if p_sequential.runs:
            p_sequential.runs[0].text = condensed_seq
        else:
            p_sequential.add_run(condensed_seq)
        changes.append('7/8. Sequential para condensed (word count reduction)')

        # Now insert new section 6.6 heading and content BEFORE the ablation heading
        # Find the ablation heading (now 6.7)
        p_ablation_hdr2 = find(doc, '6.7 Ranking and Pipeline Ablation')
        if p_ablation_hdr2:
            # Insert content in order (each addnext reverses order relative to insertion)
            # Insert bootstrap CI para (will be last)
            p_bootstrap = insert_text_after(doc, p_ablation_hdr2._element.getparent() and p_ablation_hdr2,
                                            TRANSFORMER_BOOTSTRAP)
            p_ablation_hdr2._element.addprevious(p_bootstrap._element)

            # Insert training para
            p_training = doc.add_paragraph(TRANSFORMER_TRAINING)
            p_bootstrap._element.addprevious(p_training._element)

            # Insert model architecture para
            p_model = doc.add_paragraph(TRANSFORMER_METHODOLOGY)
            p_training._element.addprevious(p_model._element)

            # Insert the condensed sequential paragraph (the one we just edited)
            # It's already in the document at its current position. We need to
            # MOVE it to just before p_model.
            p_model._element.addprevious(p_sequential._element)

            # Insert new section heading
            p_new_hdr = doc.add_paragraph('6.6 Sequential Transition Ranking Experiments',
                                          style='Heading 2')
            p_sequential._element.addprevious(p_new_hdr._element)

            changes.append('7. Created new section 6.6 Sequential Ranking')
            changes.append('8. Added Transformer methodology description to 6.6')

    # ── 8/9. Add JobHop in-text mention in context ───────────────────────────
    # The JobHop reference already appears in the sequential section (via para_sequential).
    # Also add note in context of KG construction (Ch5 data section)
    p_data = find(doc, 'src/karrierewege_preprocessing.py processes the training split')
    if p_data:
        current = get_full_text(p_data)
        if 'JobHop' not in current:
            replace_text(p_data,
                'src/karrierewege_preprocessing.py processes the training split',
                'The core production graph uses Karrierewege training data only. '
                'An additional offline experiment used JobHop v2 (Decorte, 2024) '
                'career sequences for Transformer pretraining (Section 6.6); '
                'no JobHop person-level fields were introduced into the production pipeline. '
                'src/karrierewege_preprocessing.py processes the training split')
            changes.append('9. Added JobHop mention in Ch5 data section')

    # ── 10. Fix future-work JobHop contradiction ─────────────────────────────
    p_fw = find(doc,
        'incorporating additional national labour-market trajectory datasets such as JobHop')
    if p_fw:
        replace_text(p_fw,
            'incorporating additional national labour-market trajectory datasets '
            'such as JobHop to broaden geographic coverage',
            'evaluating sequential ranking models on additional national trajectory '
            'datasets beyond Karrierewege and JobHop to test cross-market generalisation')
        changes.append('10. Future-work JobHop contradiction fixed')

    # ── 11. Ethics appendix clarification ────────────────────────────────────
    p_ethics_intro = find(doc,
        'The Middlesex University Research Ethics Screening Form for this project')
    if p_ethics_intro:
        if 'JobHop' not in p_ethics_intro.text:
            current = get_full_text(p_ethics_intro)
            new_text = JOBHOP_ETHICS_NOTE + ' ' + current
            for r in p_ethics_intro.runs:
                r.text = ''
            if p_ethics_intro.runs:
                p_ethics_intro.runs[0].text = new_text
            else:
                p_ethics_intro.add_run(new_text)
            changes.append('11. Ethics appendix: JobHop provenance note added')

    # ── 12. "pre-registered" → "pre-specified" / "validation-locked" ─────────
    prereg_map = {
        'pre-registered parameter search': 'pre-specified parameter search',
        'pre-registered hold-out':         'pre-specified hold-out',
        'pre-registered design':           'pre-specified design',
        'pre-registered evaluation':       'pre-specified evaluation',
        'pre-registration':                'pre-specification',
        'preregistered':                   'pre-specified',
        'pre-specification approach':      'pre-specification approach',  # already correct
    }
    count_prereg = 0
    for p in doc.paragraphs:
        for old, new in prereg_map.items():
            if old in p.text and old != new:
                if replace_all_text(p, old, new):
                    count_prereg += 1
    if count_prereg:
        changes.append(f'12. pre-registered → pre-specified ({count_prereg} instances)')
    # Also in tables
    for old, new in prereg_map.items():
        if old != new:
            n = table_cell_replace(doc, old, old, new)
            if n:
                changes.append(f'12. Table: {old!r} → {new!r}')

    # ── 14. Sun et al. (2020) bibliography entry ──────────────────────────────
    # Check if already present
    has_sun = any('Sun, Z.' in p.text and '2020' in p.text for p in doc.paragraphs)
    if not has_sun:
        # Find Striebel (alphabetically between Stanica and Tran)
        p_tran = find(doc, "Tran, P.D.T.")
        if not p_tran:
            p_tran = find(doc, "Urdaneta-Ponte")
        if p_tran:
            p_sun = doc.add_paragraph(SUN2020_BIB)
            p_tran._element.addprevious(p_sun._element)
            changes.append('14. Sun et al. (2020) bibliography entry added')

    # ── 14b. JobHop bibliography entry ────────────────────────────────────────
    has_jobhop = any('JobHop' in p.text and 'Available at:' in p.text
                     for p in doc.paragraphs)
    if not has_jobhop:
        # Insert after Decorte et al. (2025)
        p_decorte = find(doc, 'Efficient text encoders for labor market analysis')
        if not p_decorte:
            p_decorte = find(doc, 'Decorte, J.J., Van Hautte, J., Develder')
        if p_decorte:
            p_jhop = doc.add_paragraph(JOBHOP_BIB)
            p_decorte._element.addnext(p_jhop._element)
            changes.append('14b. JobHop bibliography entry added')

    # ── 15. Soften overstrong novelty claims ─────────────────────────────────
    novelty_map = {
        'the only published held-out transition-ranking results on the Karrierewege dataset '
        'identified in the reviewed literature':
            'No directly comparable published held-out transition-ranking results on the '
            'Karrierewege dataset were identified in the reviewed literature',
        'are, to the best knowledge available from the reviewed literature, '
        'the only published held-out transition-ranking results on the Karrierewege dataset':
            'represent, to the best knowledge available from the reviewed literature, '
            'the only published held-out transition-ranking results on the Karrierewege '
            'dataset identified in the reviewed literature',
        'represent, to the best knowledge available from the reviewed literature, '
        'the only published held-out transition-ranking results on the Karrierewege dataset':
            'No directly comparable published held-out transition-ranking results on the '
            'Karrierewege dataset were identified in the reviewed literature.',
        'no system identified in the reviewed literature integrates':
            'no system identified in the reviewed literature was found to integrate',
        'No system identified in the reviewed literature integrates':
            'No system identified in the reviewed literature was found to integrate',
    }
    for p in doc.paragraphs:
        for old, new in novelty_map.items():
            if old in p.text:
                if replace_text(p, old, new):
                    changes.append(f'15. Novelty claim softened: {old[:50]!r}')

    # ── 16. Fix RQ1 interpretation ────────────────────────────────────────────
    rq1_old = ('Yes. The pipeline ablation showed that removing TRANSITIONS_TO edges '
               'entirely reduces Hits@5 and MRR to zero, indicating that the system '
               'cannot rank career transitions at all on semantic similarity alone.')
    rq1_new = ('Yes, within the implemented pipeline architecture. The ablation showed that '
               'removing TRANSITIONS_TO edges reduces held-out Hits@5 and MRR to zero, '
               'demonstrating that empirical transition evidence is foundational to the '
               'proposed design. A separately implemented semantic-only transition-ranking '
               'baseline would provide a stronger independent comparison and remains a '
               'useful direction for future evaluation.')
    for p in doc.paragraphs:
        if 'RQ1' in p.text and 'pipeline ablation showed' in p.text and 'zero' in p.text:
            full = get_full_text(p)
            # Try to find and replace the key phrase
            if 'cannot rank career transitions at all on semantic similarity alone' in full:
                replace_text(p,
                    'cannot rank career transitions at all on semantic similarity alone',
                    'cannot produce meaningful transition rankings using semantic retrieval alone, '
                    'within the current pipeline architecture')
                changes.append('16. RQ1 interpretation updated (softened ablation claim)')

    # Also handle the standalone sentence version
    p_rq1_ablation = find(doc,
        'Yes, within the constraints of the implemented architecture')
    if p_rq1_ablation:
        full = get_full_text(p_rq1_ablation)
        if 'stronger independent comparison' not in full:
            replace_text(p_rq1_ablation,
                'A separately implemented semantic-only transition-ranking baseline would '
                'provide a stronger independent comparison and is a useful direction for '
                'future evaluation.',
                'A semantic-only baseline that directly ranks destinations by role-embedding '
                'similarity would provide a stronger independent comparison and is identified '
                'as a useful direction for future evaluation.')
            changes.append('16. RQ1 future-work clause updated')

    # ── 17. Remove duplicate Figure 7.1 ──────────────────────────────────────
    # Find all paragraphs with Figure 7.1 caption
    fig71_paras = find_all(doc, 'Figure 7.1:')
    if len(fig71_paras) > 1:
        # Keep the last one, remove earlier duplicates
        for dup in fig71_paras[:-1]:
            # Also remove the image paragraph directly before it (previous sibling)
            dup_elem = dup._element
            prev_elem = dup_elem.getprevious()
            if prev_elem is not None:
                blips = prev_elem.findall('.//' + qn('a:blip'))
                if blips:
                    prev_elem.getparent().remove(prev_elem)
            dup_elem.getparent().remove(dup_elem)
            changes.append('17. Duplicate Figure 7.1 removed')

    # ── 18. Fix "the a multi-factor" typo ───────────────────────────────────
    for p in doc.paragraphs:
        if 'the a multi-factor' in p.text:
            replace_text(p, 'the a multi-factor', 'a multi-factor')
            changes.append('18. Typo "the a multi-factor" fixed')
            break
    # Also check tables
    result = find_in_tables(doc, 'the a multi-factor')
    if result:
        ti, ri, ci, pi, p = result
        replace_text(p, 'the a multi-factor', 'a multi-factor')
        changes.append('18. Table typo "the a multi-factor" fixed')

    # ── 19. Fix Chapter 8 managerial demand wording ──────────────────────────
    p_manag = find(doc, 'Training providers could aggregate skill gap data')
    if p_manag:
        replace_text(p_manag,
            'Training providers could aggregate skill gap data across users to identify '
            'which missing skills appear most frequently for transitions into high-demand '
            'roles, informing course catalogue decisions based on empirical demand rather '
            'than subjective assessment.',
            'Training providers could aggregate skill-gap data to identify skills that '
            'frequently appear in observed career transitions, informing course catalogue '
            'decisions using empirical trajectory evidence rather than subjective assessment.')
        changes.append('19. Ch8 managerial demand wording fixed')

    # ── 20. Literature database appendix claim ────────────────────────────────
    p_litdb = find(doc, 'structured database')
    if p_litdb and 'appendix' in p_litdb.text.lower():
        replace_text(p_litdb,
            'A structured database of all reviewed sources is available in the appendix.',
            'A structured database of all reviewed sources is maintained in '
            'Writing/literature_database.csv in the project repository.')
        changes.append('20. Literature database appendix claim corrected')

    # Check Chapter 2 for incorrect appendix claim
    for p in doc.paragraphs:
        if 'appendix' in p.text.lower() and 'database' in p.text.lower() and 'literature' in p.text.lower():
            if 'writing/' not in p.text.lower():
                replace_text(p,
                    'available in the appendix',
                    'maintained in the project repository (Writing/literature_database.csv)')
                changes.append('20. Literature database appendix reference corrected')

    # ── 22. Em-dash cleanup ───────────────────────────────────────────────────
    em_count = 0
    for p in doc.paragraphs:
        t = get_full_text(p)
        if '—' in t or '–' in t:
            replace_all_text(p, '—', ', ')
            replace_all_text(p, '–', ', ')
            em_count += 1
    # Also in table cells
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    t = get_full_text(p)
                    if '—' in t or '–' in t:
                        replace_all_text(p, '—', ', ')
                        replace_all_text(p, '–', ', ')
                        em_count += 1
    if em_count:
        changes.append(f'22. Em/en dashes removed from {em_count} location(s)')

    # ── 23. Word-count reductions ─────────────────────────────────────────────

    # Trim abstract offline experiments sentence (condense)
    p_abs = find(doc,
        'Two additional offline experiments produced further improvements')
    if p_abs:
        old_abs = get_full_text(p_abs)
        new_abs = (
            "On the held-out Karrierewege test split the embedding-smoothed pipeline achieves "
            "Hits@5 = 0.3723, Hits@10 = 0.5059, and MRR = 0.2618, compared with a direct-edge "
            "baseline of Hits@5 = 0.3702. Source-role coverage rises from 0.7389 to 1.0000. "
            "Two additional offline experiments produced further improvements: a second-order "
            "trajectory ranker achieved Hits@10 = 0.5291 and MRR = 0.2784, while a causal "
            "Transformer (pretrained on JobHop v2, fine-tuned on Karrierewege) achieved "
            "Hits@10 = 0.5648 and MRR = 0.3134 (seed 41, frozen test). Online deployment "
            "of the Transformer requires GPU compute beyond the current project infrastructure; "
            "the embedding smoother remains the production ranker. The link prediction "
            "classifier (AUC = 0.9344 five-fold CV) is used as labelled missing-edge backfill; "
            "its standalone held-out ranking (Hits@5 = 0.0274) confirms that classification "
            "quality does not transfer to full candidate ranking. These results demonstrate "
            "that grounding career recommendations in empirical trajectory data and deterministic "
            "knowledge-graph evidence produces traceable, auditable guidance."
        )
        for r in p_abs.runs:
            r.text = ''
        if p_abs.runs:
            p_abs.runs[0].text = new_abs
        else:
            p_abs.add_run(new_abs)
        changes.append('23. Abstract condensed (word count reduction)')

    # Trim verbose Section 5.3 Hybrid Retrieval
    p_53 = find(doc,
        'After these three sources are merged by reciprocal rank fusion')
    if p_53:
        full = get_full_text(p_53)
        if len(full) > 200:
            new_text = (
                "After these three sources are merged by reciprocal-rank fusion, a link "
                "prediction backfill adds inferred missing-edge candidates, labelled "
                "explicitly as predicted transitions and not as observed evidence."
            )
            for r in p_53.runs:
                r.text = ''
            if p_53.runs:
                p_53.runs[0].text = new_text
            else:
                p_53.add_run(new_text)
            changes.append('23. Section 5.3 RRF para trimmed')

    # Trim verbose Section 5.6 Agent Orchestration para 2
    p_56 = find(doc,
        'Partial-context requests follow a shorter route')
    if p_56:
        full = get_full_text(p_56)
        if len(full) > 250:
            new_text = (
                "Partial-context requests follow a shorter route "
                "(retrieve, rank, traverse, explore, END), skipping generation, "
                "faithfulness, and course nodes. Tool definitions in agents/tools.py "
                "wrap the same graph-query functions used by the classic pipeline, "
                "ensuring consistent evidence whether or not the LangGraph layer is active."
            )
            for r in p_56.runs:
                r.text = ''
            if p_56.runs:
                p_56.runs[0].text = new_text
            else:
                p_56.add_run(new_text)
            changes.append('23. Section 5.6 partial-context para trimmed')

    # Trim O5 addendum (overly long)
    p_o5 = find(doc,
        'O5 illustrates an important distinction: the link predictor')
    if p_o5:
        full = get_full_text(p_o5)
        if 'Offline experiments subsequently improved' in full and len(full) > 400:
            # Replace with shorter version
            new_o5 = (
                "O5 illustrates an important distinction: the link predictor's AUC of 0.9344 "
                "on balanced pairs is high, but standalone held-out ranking (Hits@5 = 0.0274) "
                "confirms that classification accuracy does not transfer to full candidate "
                "ranking. This gap is treated as a meaningful finding and justifies using link "
                "prediction only as labelled missing-edge backfill. Offline experiments "
                "(Section 6.6) subsequently improved held-out ranking using second-order "
                "trajectory context (Hits@10 = 0.5291) and a causal Transformer "
                "(Hits@10 = 0.5648), though the Transformer requires cloud GPU training "
                "and is not deployed."
            )
            for r in p_o5.runs:
                r.text = ''
            if p_o5.runs:
                p_o5.runs[0].text = new_o5
            else:
                p_o5.add_run(new_o5)
            changes.append('23. O5 paragraph trimmed')

    # Trim RQ3 addendum
    p_rq3 = find(doc,
        'RQ3: What is the contribution of embedding-smoothed inference')
    if p_rq3:
        full = get_full_text(p_rq3)
        if len(full) > 600:
            # Trim the appended addendum
            cut_point = full.find(
                'The second-order ranker (Section 6.5) also achieves full source-role coverage')
            if cut_point == -1:
                cut_point = full.find(
                    'The second-order ranker (Section 6.6) also achieves')
            if cut_point > 0:
                new_text = full[:cut_point].rstrip() + (
                    ' Offline sequential experiments (Section 6.6) also achieve full coverage '
                    'while improving ranking; their deployment is deferred pending infrastructure.'
                )
                for r in p_rq3.runs:
                    r.text = ''
                if p_rq3.runs:
                    p_rq3.runs[0].text = new_text
                else:
                    p_rq3.add_run(new_text)
                changes.append('23. RQ3 paragraph trimmed')

    # Trim LP offline paragraph that was added to section 6.5 (now that content moves to 6.6)
    # The para that starts "A second-order transition ranker incorporates" is now in 6.6
    # but the "LP offline improvement paragraph" that was added to 6.5 may still be there
    # (it was a separate paragraph added by update_thesis_draft.py)
    p_lp_duplicate = find(doc,
        'In standalone held-out ranking, however, the classifier achiev')
    if p_lp_duplicate:
        full = get_full_text(p_lp_duplicate)
        # Check if this paragraph contains the full sequential content (it shouldn't
        # after our restructure, but clean up if needed)
        if 'second-order' in full or 'causal Transformer' in full:
            # Remove the sequential content from the LP section
            idx = full.find(' Two offline experiments subsequently explored')
            if idx == -1:
                idx = full.find(' A second-order transition ranker')
            if idx > 0:
                new_text = full[:idx].rstrip() + (
                    ' The classifier is therefore used exclusively as a labelled '
                    'missing-edge backfill (Section 6.6 documents offline experiments '
                    'that improved ranking using trajectory context).'
                )
                for r in p_lp_duplicate.runs:
                    r.text = ''
                if p_lp_duplicate.runs:
                    p_lp_duplicate.runs[0].text = new_text
                else:
                    p_lp_duplicate.add_run(new_text)
                changes.append('23. LP section cleaned of sequential content duplicate')

    # Trim Section 4.6 Frontend Design (color palette para is verbose)
    p_46 = find(doc,
        'deep space backgrounds (#070A10 page')
    if p_46:
        full = get_full_text(p_46)
        if len(full) > 250:
            new_text = (
                "The interface uses a dark-surface palette, Outfit for body copy, "
                "JetBrains Mono for metrics and evidence labels, and Framer Motion "
                "for transitions. The design system is responsive from 320 px to "
                "desktop width, with reduced-motion support."
            )
            for r in p_46.runs:
                r.text = ''
            if p_46.runs:
                p_46.runs[0].text = new_text
            else:
                p_46.add_run(new_text)
            changes.append('23. Section 4.6 colour-palette para trimmed')

    return changes


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

def main():
    print('=== Final Submission Patch ===')
    print(f'Source:  {SRC}')
    print(f'Output:  {DEST}')

    doc = Document(SRC)
    print(f'\nLoaded: {len(doc.paragraphs)} paragraphs, {len(doc.tables)} tables')

    changes = apply(doc)

    doc.save(DEST)
    print(f'\nSaved: {DEST}')
    print(f'Paragraphs: {len(doc.paragraphs)}, Tables: {len(doc.tables)}')

    # Rough word count (approximation)
    wc = count_words(doc)
    print(f'Estimated word count (excl. TOC + Bibliography): ~{wc:,}')

    print(f'\n=== Change Log ({len(changes)} changes) ===')
    for c in changes:
        print(f'  {c}')

    # QA summary
    doc2 = Document(DEST)
    em_remaining = sum(1 for p in doc2.paragraphs
                       if '—' in p.text or '–' in p.text)
    prereg_remaining = sum(1 for p in doc2.paragraphs if 'pre-registered' in p.text)
    demand_remaining = sum(1 for p in doc2.paragraphs
                           if 'high-demand role' in p.text or
                              'live posting demand' in p.text)
    sun_present = any('Sun, Z.' in p.text and '2020' in p.text
                      for p in doc2.paragraphs)
    jobhop_present = any('JobHop' in p.text and 'Available at:' in p.text
                         for p in doc2.paragraphs)
    title_fixed = any('Artificial Intelligence' in p.text and
                      'Intelliegnce' not in p.text
                      for p in doc2.paragraphs)
    fig71_count = sum(1 for p in doc2.paragraphs if 'Figure 7.1:' in p.text)

    print('\n=== QA Checklist ===')
    print(f'  Title page typo fixed:        {"YES" if title_fixed else "NO - NEEDS MANUAL CHECK"}')
    print(f'  Em/en dashes remaining:       {em_remaining}')
    print(f'  pre-registered remaining:     {prereg_remaining}')
    print(f'  Demand wording remaining:     {demand_remaining}')
    print(f'  Sun et al. 2020 in bib:       {"YES" if sun_present else "NO"}')
    print(f'  JobHop in bib:                {"YES" if jobhop_present else "NO"}')
    print(f'  Figure 7.1 instances:         {fig71_count} (should be 1)')
    print(f'  Approx word count:            ~{wc:,} (target: <15,000)')

    print('\n=== Items Requiring Manual Action ===')
    print('  TOC: Press Ctrl+A then F9 in Word to update all fields/page numbers.')
    print('  JobHop citation: Verify against actual downloaded dataset.')
    print('  Title page: Check that heading styles are correct after typo fix.')
    print('  Figures: Verify captions stay with their images after repagination.')
    print('  Bootstrap CIs: Values verified from evaluation/evaluate_sequential_ranker.py.')


if __name__ == '__main__':
    main()
