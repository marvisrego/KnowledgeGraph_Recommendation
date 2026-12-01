#!/usr/bin/env python3
"""
fix_sections.py
Targeted fix on Thesis_Final_Submission.docx:
  1. Rename Heading 2 "6.6 Ranking..." -> "6.7 Ranking..."
  2. Rename Heading 2 "6.7 Faithfulness..." -> "6.8 Faithfulness..."
  3. Insert new Heading 2 "6.6 Sequential..." before the ablation heading
  4. Move the condensed sequential para + add Transformer methodology into 6.6
  5. Add "Section 6.6" cross-references where needed
"""
import os, sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from docx import Document
from docx.shared import Pt
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE = os.path.dirname(os.path.abspath(__file__))
DRAFT = os.path.join(BASE, 'Thesis_Final_Submission.docx')

TRANSFORMER_METHODOLOGY = (
    "The causal Transformer is a two-layer, four-head SASRec-style encoder "
    "(hidden size 128, feed-forward dimension 256, GELU activation, pre-layer "
    "normalisation, dropout 0.1) with a causal attention mask and a learnable "
    "temperature parameter. Career-history sequences are represented as ordered "
    "sequences of 768-dimensional PCA-reduced, L2-normalised role embeddings "
    "truncated to ten positions. An optional occupation-ID residual adds trainable "
    "per-role input and output matrices to allow identity-aware scoring."
)

TRANSFORMER_TRAINING = (
    "Training used AdamW (lr = 1e-3, weight decay = 1e-4, batch size = 1,024) "
    "with cross-entropy loss (label smoothing 0.1) and gradient clipping at "
    "norm 1.0. The model was pretrained for three epochs on JobHop v2 career "
    "sequences (Decorte, 2024), then fine-tuned on Karrierewege training prefixes "
    "for up to ten epochs with early stopping (patience two, lexicographic criterion: "
    "validation MRR, Hits@5, Hits@10). Four seeds (17, 29, 41, 53) were trained; "
    "seed 41 was selected with validation MRR 0.310251 and four-seed MRR standard "
    "deviation 0.000113. Fusion weights were chosen on the validation split only and "
    "their checksum recorded before the test split was evaluated once: single-role "
    "histories use equal weight between the neural ranker and the embedding smoother; "
    "multi-role histories use only the neural ranker. Person-level cluster bootstrap "
    "confidence intervals (500 resamples, 2.5th to 97.5th percentile) confirm that "
    "the Hits@10 improvement (+0.059, 95% CI [0.057, 0.061]) and MRR improvement "
    "(+0.052, 95% CI [0.050, 0.053]) relative to the embedding smoother both exclude "
    "zero. The artifact (20.7 MB) loaded in 143 ms; top-50 ranking latency was "
    "p50 31.5 ms, p95 32.5 ms in local measurement. Online deployment is not "
    "feasible within the current project budget; SEQUENTIAL_RANKING_ENABLED "
    "remains false and the embedding smoother remains the production ranker."
)


def find_heading(doc, text):
    """Find a Heading-style paragraph by text, skipping TOC entries."""
    for p in doc.paragraphs:
        if p.style.name.startswith('Heading') and text in p.text:
            return p
    return None


def set_para_text(para, text):
    """Replace all content of a paragraph with new text, keeping the first run's formatting."""
    for r in para.runs:
        r.text = ''
    if para.runs:
        para.runs[0].text = text
    else:
        para.add_run(text)


def find_para(doc, snippet):
    for p in doc.paragraphs:
        if snippet in p.text:
            return p
    return None


def add_para_before(doc, ref_para, text, style='Normal'):
    """Insert a new paragraph immediately before ref_para."""
    new_p = doc.add_paragraph(text, style=style)
    ref_para._element.addprevious(new_p._element)
    return new_p


def main():
    doc = Document(DRAFT)
    changes = []

    # 1. Rename actual headings (skipping TOC)
    p66 = find_heading(doc, '6.6 Ranking and Pipeline Ablation')
    if p66:
        set_para_text(p66, '6.7 Ranking and Pipeline Ablation')
        changes.append('Renamed heading 6.6 → 6.7')

    p67 = find_heading(doc, '6.7 Faithfulness Verification')
    if p67:
        set_para_text(p67, '6.8 Faithfulness Verification')
        changes.append('Renamed heading 6.7 → 6.8')

    # Also fix the TOC entries (update text if present)
    for p in doc.paragraphs:
        if p.style.name.startswith('toc') or 'toc' in p.style.name.lower():
            if '6.7 Faithfulness' in p.text:
                set_para_text(p, p.text.replace('6.7 Faithfulness', '6.8 Faithfulness'))
            elif '6.6 Ranking' in p.text:
                set_para_text(p, p.text.replace('6.6 Ranking', '6.7 Ranking'))

    # 2. Find the ablation heading (now renamed to 6.7)
    p67_ablation = find_heading(doc, '6.7 Ranking and Pipeline Ablation')
    if not p67_ablation:
        # fallback: find by partial text
        p67_ablation = find_heading(doc, 'Ranking and Pipeline Ablation')

    # 3. Find the condensed sequential paragraph (currently at para 343 in 6.5 area)
    p_seq = find_para(doc,
        'A second-order transition ranker incorporates the previous role')

    if p67_ablation and p_seq:
        # Insert content in REVERSE order before p67_ablation
        # (addprevious inserts immediately before; each call pushes the previous ones down)

        # 5. Training + bootstrap para (last = inserted last = appears lowest)
        p_train = doc.add_paragraph(TRANSFORMER_TRAINING)
        p67_ablation._element.addprevious(p_train._element)

        # 4. Model architecture para
        p_arch = doc.add_paragraph(TRANSFORMER_METHODOLOGY)
        p_train._element.addprevious(p_arch._element)

        # 3. Move the sequential paragraph to just before p_arch
        p_seq._element.getparent().remove(p_seq._element)
        p_arch._element.addprevious(p_seq._element)

        # 2. New section heading
        p_new_hdr = doc.add_paragraph('6.6 Sequential Transition Ranking Experiments',
                                       style='Heading 2')
        p_seq._element.addprevious(p_new_hdr._element)

        changes.append('Created new Heading 2: 6.6 Sequential Transition Ranking Experiments')
        changes.append('Added Transformer architecture paragraph to 6.6')
        changes.append('Added Transformer training/bootstrap paragraph to 6.6')

    # 4. Fix cross-references that say "Section 6.5" for sequential content
    for p in doc.paragraphs:
        if 'Section 6.5' in p.text and ('sequential' in p.text.lower() or
                                          'second-order' in p.text.lower() or
                                          'Transformer' in p.text):
            p.text.replace('Section 6.5', 'Section 6.6')
            for r in p.runs:
                if 'Section 6.5' in r.text:
                    r.text = r.text.replace('Section 6.5', 'Section 6.6')
            changes.append('Fixed cross-reference: Section 6.5 → 6.6')

    # Also fix inline reference in abstract/O5/RQ3
    for p in doc.paragraphs:
        if 'Section 6.5' in p.text and 'sequential' in p.text.lower():
            for r in p.runs:
                if 'Section 6.5' in r.text:
                    r.text = r.text.replace('Section 6.5', 'Section 6.6')
        if 'Section 6.6' in p.text and 'offline' in p.text.lower():
            pass  # already correct

    # 5. Remove "pre-registered" from the LP offline para that moved to 6.6
    for p in doc.paragraphs:
        if 'pre-registered parameter search' in p.text:
            for r in p.runs:
                if 'pre-registered' in r.text:
                    r.text = r.text.replace('pre-registered', 'pre-specified')
            changes.append('Fixed pre-registered in sequential para')

    doc.save(DRAFT)
    print(f'Saved: {DRAFT}')
    print(f'Paragraphs: {len(doc.paragraphs)}')

    # Verify
    doc2 = Document(DRAFT)
    print('\n=== Heading verification ===')
    for p in doc2.paragraphs:
        if p.style.name.startswith('Heading') and '6.' in p.text:
            print(f'  [{p.style.name}] {p.text}')

    for c in changes:
        print(f'  CHANGE: {c}')


if __name__ == '__main__':
    main()
