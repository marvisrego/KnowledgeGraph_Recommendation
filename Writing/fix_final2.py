#!/usr/bin/env python3
"""
fix_final2.py  --  Final QA fixes on Thesis_Final_Submission.docx (in-place):
  1. Rebuild the TOC as an auto-updating Word field
  2. Fix corrupted Section 7.4 paragraph
  3. Fix Table 2.1 inclusion-criteria duplication
  4. Add Sun et al. (2020) in-text citation
  5. Cut ~400 words from repetitive sections
"""
import os, sys, copy
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from docx import Document
from docx.shared import Pt
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE  = os.path.dirname(os.path.abspath(__file__))
DRAFT = os.path.join(BASE, 'Thesis_Final_Submission.docx')


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def full_text(para):
    return ''.join(r.text for r in para.runs)

def set_text(para, text):
    for r in para.runs: r.text = ''
    if para.runs:  para.runs[0].text = text
    else:          para.add_run(text)

def find_body(doc, snippet):
    """Find first non-TOC paragraph containing snippet."""
    for p in doc.paragraphs:
        if snippet in p.text and not p.style.name.startswith('toc'):
            return p
    return None

def find_all_body(doc, snippet):
    return [p for p in doc.paragraphs
            if snippet in p.text and not p.style.name.startswith('toc')]

def replace_body(doc, old, new):
    for p in doc.paragraphs:
        if old in p.text and not p.style.name.startswith('toc'):
            t = full_text(p)
            if old in t:
                set_text(p, t.replace(old, new, 1))
                return True
    return False

def replace_all_runs(para, old, new):
    t = full_text(para)
    if old in t:
        set_text(para, t.replace(old, new))
        return True
    return False


# ─────────────────────────────────────────────────────────────────────────────
# 1. Rebuild TOC as auto-updating Word field
# ─────────────────────────────────────────────────────────────────────────────

def rebuild_toc(doc, changes):
    """
    Delete all toc-style entries and insert a single { TOC } field paragraph
    that Word will populate when the user presses F9 / right-click Update Field.
    """
    # Find the TOC heading paragraph
    toc_heading = None
    for p in doc.paragraphs:
        if p.style.name == 'Heading 1' and 'Table of Contents' in p.text:
            toc_heading = p
            break
    if not toc_heading:
        return

    # Collect all toc-style paragraphs after the heading
    toc_paras = []
    found_toc = False
    for p in doc.paragraphs:
        if p is toc_heading:
            found_toc = True
            continue
        if found_toc:
            if p.style.name == 'Heading 1':  # next chapter heading
                break
            if p.style.name.startswith('toc') or p.style.name.lower() in ('toc 1','toc 2','toc 3'):
                toc_paras.append(p)
            elif p.text.strip() == '':
                toc_paras.append(p)  # empty spacers inside TOC area

    # Remove all collected toc paragraphs
    for p in toc_paras:
        p._element.getparent().remove(p._element)

    # Build a TOC field paragraph XML and insert after toc_heading
    # This creates a proper Word { TOC \o "1-3" \h \z \u } field
    toc_para_xml = OxmlElement('w:p')

    # Paragraph properties (use Normal style for the container)
    pPr = OxmlElement('w:pPr')
    pStyle = OxmlElement('w:pStyle')
    pStyle.set(qn('w:val'), 'Normal')
    pPr.append(pStyle)
    toc_para_xml.append(pPr)

    # Run: begin fldChar
    r_begin = OxmlElement('w:r')
    fc_begin = OxmlElement('w:fldChar')
    fc_begin.set(qn('w:fldCharType'), 'begin')
    fc_begin.set(qn('w:dirty'), 'true')
    r_begin.append(fc_begin)
    toc_para_xml.append(r_begin)

    # Run: instrText
    r_instr = OxmlElement('w:r')
    instr = OxmlElement('w:instrText')
    instr.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    instr.text = ' TOC \\o "1-3" \\h \\z \\u '
    r_instr.append(instr)
    toc_para_xml.append(r_instr)

    # Run: separate fldChar
    r_sep = OxmlElement('w:r')
    fc_sep = OxmlElement('w:fldChar')
    fc_sep.set(qn('w:fldCharType'), 'separate')
    r_sep.append(fc_sep)
    toc_para_xml.append(r_sep)

    # Run: placeholder text
    r_text = OxmlElement('w:r')
    t_node = OxmlElement('w:t')
    t_node.text = 'Right-click here and select "Update Field" to regenerate the Table of Contents.'
    r_text.append(t_node)
    toc_para_xml.append(r_text)

    # Run: end fldChar
    r_end = OxmlElement('w:r')
    fc_end = OxmlElement('w:fldChar')
    fc_end.set(qn('w:fldCharType'), 'end')
    r_end.append(fc_end)
    toc_para_xml.append(r_end)

    # Insert the TOC field paragraph right after the TOC heading
    toc_heading._element.addnext(toc_para_xml)
    changes.append('1. TOC field rebuilt (press F9 in Word to populate page numbers)')


# ─────────────────────────────────────────────────────────────────────────────
# 2. Fix corrupted Section 7.4 paragraph
# ─────────────────────────────────────────────────────────────────────────────

def fix_74(doc, changes):
    p74 = find_body(doc, "The closest prior system is Striebel et al.")
    if p74 is None:
        return
    new_text = (
        "The closest prior system is Striebel et al. (2026), which builds a heterogeneous "
        "knowledge graph for education-to-career course recommendation. That system achieves "
        "precision and recall on course selection but does not report Hits@K or MRR on career "
        "transition ranking, relies on static skill-to-course mappings rather than held-out "
        "trajectory data, and does not incorporate empirical role-transition observations. "
        "Nguyen et al. (2024) proposes a graph data warehouse for learning-path recommendation "
        "and evaluates it on synthetic paths rather than held-out real-world trajectories. Both "
        "systems are explainable but neither provides quantitative transition-prediction metrics "
        "comparable to Hits@K and MRR on a large held-out split. "
        "No directly comparable published held-out transition-ranking results on the Karrierewege "
        "dataset were identified in the reviewed literature, so direct numerical comparison is not "
        "possible. The present system achieves Hits@5 = 0.3723 and MRR = 0.2618 on the held-out "
        "split. Its evaluation follows standard knowledge-graph recommendation conventions such as "
        "Hits@K and MRR, providing a reproducible baseline for future work."
    )
    set_text(p74, new_text)
    changes.append('2. Section 7.4 corrupted paragraph replaced with clean version')


# ─────────────────────────────────────────────────────────────────────────────
# 3. Fix Table 2.1 inclusion-criteria duplication
# ─────────────────────────────────────────────────────────────────────────────

def fix_table_21(doc, changes):
    tbl0 = doc.tables[0]  # Table 0 = Inclusion/Exclusion
    for row in tbl0.rows:
        for cell in row.cells:
            ct = cell.text
            if 'peer-reviewed journal articles, peer-reviewed' in ct.lower():
                # Fix: replace the whole cell content
                for p in cell.paragraphs:
                    t = full_text(p)
                    if 'peer-reviewed journal articles, peer-reviewed' in t.lower():
                        set_text(p, 'Peer-reviewed journal articles, conference papers and '
                                    'relevant book chapters with explicit technical methodology.')
                        changes.append('3. Table 2.1 inclusion criteria duplication fixed')
                        break


# ─────────────────────────────────────────────────────────────────────────────
# 4. Add Sun et al. (2020) in-text citation
# ─────────────────────────────────────────────────────────────────────────────

def fix_sun_citation(doc, changes):
    # Check if already cited in body
    body_paras = [p for p in doc.paragraphs if not p.style.name.startswith('toc')]
    already_cited = any('Sun et al' in p.text for p in body_paras)
    if already_cited:
        changes.append('4. Sun et al. (2020) already cited in body — no change needed')
        return

    # Add in Section 6.4 (held-out evaluation) at the sentence about full candidate set
    p64 = find_body(doc,
        'Training-edge destinations for each source role were ranked by probability')
    if p64:
        t = full_text(p64)
        if 'Missing held-out destinations contributed zero' in t:
            new_t = t.replace(
                'Missing held-out destinations contributed zero to all ranking metrics, '
                'so the metrics are computed against the full difficulty of',
                'Missing held-out destinations contributed zero to all ranking metrics; '
                'the evaluation uses all 3,039 live ESCO candidates without filtering, '
                'consistent with the unfiltered protocol recommended by Sun et al. (2020). '
                'Metrics are computed against the full difficulty of')
            if new_t != t:
                set_text(p64, new_t)
                changes.append('4. Sun et al. (2020) in-text citation added to Section 6.4')
                return

    # Fallback: add in Section 6.6 sequential ranking section
    p66 = find_body(doc,
        'Selected on the validation split (lambda=0.25, alpha=10), it achieved')
    if p66:
        t = full_text(p66)
        new_t = t + (' Ranking is performed against the full set of 3,039 live ESCO '
                     'occupations without filtering (Sun et al., 2020).')
        set_text(p66, new_t)
        changes.append('4. Sun et al. (2020) in-text citation added to Section 6.6')


# ─────────────────────────────────────────────────────────────────────────────
# 5. Word count reductions (~400 words from repetitive sections)
# ─────────────────────────────────────────────────────────────────────────────

def cut_words(doc, changes):
    total_cut = 0

    # 5a. Trim Section 6.6 training para (too long at ~220 words)
    p66t = find_body(doc,
        'Training used AdamW (lr = 1e-3, weight decay = 1e-4, batch size = 1,024)')
    if p66t:
        t = full_text(p66t)
        if len(t.split()) > 170:
            new_t = (
                "Training used AdamW (lr = 1e-3, weight decay = 1e-4, batch size = 1,024) "
                "with cross-entropy loss (label smoothing 0.1) and gradient clipping at norm 1.0. "
                "The model was pretrained for three epochs on JobHop v2 sequences (Decorte, 2024), "
                "then fine-tuned on Karrierewege training prefixes for up to ten epochs with early "
                "stopping (patience two epochs, criterion: validation MRR then Hits@5 then Hits@10). "
                "Four seeds (17, 29, 41, 53) were trained; seed 41 was selected "
                "(validation MRR 0.310251, four-seed MRR SD 0.000113). "
                "Fusion weights (validation-selected, checksum-locked before test evaluation): "
                "single-role histories split equally between neural ranker and embedding smoother; "
                "multi-role histories use the neural ranker only. "
                "Person-level cluster bootstrap CIs (500 resamples, 2.5th,97.5th percentile): "
                "Hits@10 improvement +0.059 [0.057, 0.061]; MRR improvement +0.052 [0.050, 0.053]. "
                "Training requires GPU compute beyond the current project budget; "
                "SEQUENTIAL_RANKING_ENABLED remains false and the embedding smoother "
                "remains the production ranker."
            )
            cut = len(t.split()) - len(new_t.split())
            set_text(p66t, new_t)
            total_cut += cut
            changes.append(f'5a. Section 6.6 training para trimmed (-{cut} words)')

    # 5b. Trim Section 4.5 Research Contributions C5 (verbose link prediction description)
    p_c5 = find_body(doc,
        'C5. KG link prediction. Observed transitions are absent for infrequently')
    if p_c5:
        t = full_text(p_c5)
        if len(t.split()) > 70:
            new_t = (
                "C5. KG link prediction. Observed transitions are absent for infrequently "
                "co-occurring role pairs. A LightGBM classifier trained on nine structural "
                "and semantic features (AUC 0.9344, AP 0.8186 five-fold CV) predicts "
                "virtual missing-edge candidates as labelled backfill. "
                "Predicted edges are request-local and never written to AuraDB."
            )
            cut = len(t.split()) - len(new_t.split())
            if cut > 0:
                set_text(p_c5, new_t)
                total_cut += cut
                changes.append(f'5b. C5 contributions trimmed (-{cut} words)')

    # 5c. Trim Section 4.5 C6 (verbose faithfulness description)
    p_c6 = find_body(doc,
        'C6. Graph-provenance faithfulness and explanation chains.')
    if p_c6:
        t = full_text(p_c6)
        if len(t.split()) > 60:
            new_t = (
                "C6. Graph-provenance faithfulness and explanation chains. "
                "LLM outputs may reference unsupported entities. Post-generation "
                "faithfulness verification (src/faithfulness.py) resolves entity "
                "mentions against graph labels and checks BFS reachability within "
                "three hops, producing a score in [0,1]. Provenance chains "
                "(src/explainability.py) trace TRANSITIONS_TO, SIMILAR_TO, and "
                "REQUIRES edges from the user's role to each recommendation."
            )
            cut = len(t.split()) - len(new_t.split())
            if cut > 0:
                set_text(p_c6, new_t)
                total_cut += cut
                changes.append(f'5c. C6 contributions trimmed (-{cut} words)')

    # 5d. Trim Section 5.5 Link Prediction Training para 2 (cloud retraining detail)
    p55 = find_body(doc,
        'Automated cloud retraining is provided by train_link_prediction_cloud.py')
    if p55:
        t = full_text(p55)
        if len(t.split()) > 80:
            new_t = (
                "Automated cloud retraining is provided through "
                ".github/workflows/train-link-prediction.yml, a manual GitHub Actions job "
                "that loads the graph from AuraDB and vectors from Qdrant, applies "
                "source-role-disjoint cross-validation, enforces publication gates "
                "(AUC >= 0.87, AP >= 0.68), exports a portable JSON model artifact, "
                "and optionally opens a pull request against the dev branch."
            )
            cut = len(t.split()) - len(new_t.split())
            if cut > 0:
                set_text(p55, new_t)
                total_cut += cut
                changes.append(f'5d. Section 5.5 cloud retraining para trimmed (-{cut} words)')

    # 5e. Trim Section 5.4 verbose TES implementation detail
    p54 = find_body(doc,
        'src/transition_effort.py reads IDF weights and ISCO codes from node attributes')
    if p54:
        t = full_text(p54)
        if len(t.split()) > 70:
            new_t = (
                "src/transition_effort.py computes TES from IDF-weighted skill gap, "
                "hierarchical ISCO distance, empirical support, and skill transferability, "
                "re-normalising weights across available evidence components. "
                "Upskill time estimates are computed as five weeks per missing skill "
                "with a 40 per cent confidence range."
            )
            cut = len(t.split()) - len(new_t.split())
            if cut > 0:
                set_text(p54, new_t)
                total_cut += cut
                changes.append(f'5e. Section 5.4 TES para trimmed (-{cut} words)')

    # 5f. Trim Section 7.1 O3 elaboration (long explanation)
    p_o3 = find_body(doc,
        'O3 merits elaboration on the pre-specification approach')
    if p_o3:
        t = full_text(p_o3)
        if len(t.split()) > 60:
            new_t = (
                "All five objectives were met. O3 pre-specification: the 63-configuration "
                "hyperparameter search was conducted on the validation split only and the "
                "selected configuration was committed to ALL_STEPS.md before the test split "
                "was scored, providing a documented separation between selection and evaluation."
            )
            cut = len(t.split()) - len(new_t.split())
            if cut > 0:
                set_text(p_o3, new_t)
                total_cut += cut
                changes.append(f'5f. Section 7.1 O3 elaboration trimmed (-{cut} words)')

    # 5g. Trim Section 5.2 last KG Construction para (verbose)
    p52 = find_body(doc,
        'The core production graph uses Karrierewege training data only. An additional')
    if p52:
        t = full_text(p52)
        if len(t.split()) > 50:
            new_t = (
                "An additional offline Transformer experiment used JobHop v2 (Decorte, 2024) "
                "for pretraining only (Section 6.6); no JobHop data entered the production graph. "
                "src/karrierewege_preprocessing.py processes the training split in streaming "
                "chunks of 200,000 rows, extracting consecutive role pairs, computing "
                "transition counts, and writing TRANSITIONS_TO edges with support >= 5."
            )
            cut = len(t.split()) - len(new_t.split())
            if cut > 0:
                set_text(p52, new_t)
                total_cut += cut
                changes.append(f'5g. Section 5.2 KG data para trimmed (-{cut} words)')

    # 5h. Trim Chapter 8 summary (verbose repetition)
    p_summ = find_body(doc,
        'This thesis designed, implemented, and evaluated a Graph-RAG career recommendation')
    if p_summ:
        t = full_text(p_summ)
        if len(t.split()) > 120:
            new_t = (
                "This thesis designed, implemented, and evaluated a Graph-RAG career "
                "recommendation system over a typed occupational knowledge graph combining "
                "O*NET 30.3 and ESCO v1.2, enriched with 18,907 empirical transition edges "
                "from the Karrierewege dataset. Seven contributions address limitations "
                "identified in the literature review: empirical transition edges, skill-gap "
                "ranking, embedding-smoothed inference, Transition Effort Score, KG link "
                "prediction, faithfulness verification, and provenance explanation chains. "
                "The embedding-smoothed pipeline achieves Hits@10 = 0.5059 and MRR = 0.2618 "
                "on the held-out test split with full source-role coverage. Offline sequential "
                "experiments reached Hits@10 = 0.5648 but require GPU training and are not "
                "deployed. All results are grounded in graph evidence, making recommendations "
                "transparent and auditable."
            )
            cut = len(t.split()) - len(new_t.split())
            if cut > 0:
                set_text(p_summ, new_t)
                total_cut += cut
                changes.append(f'5h. Chapter 8 summary trimmed (-{cut} words)')

    changes.append(f'5. Total estimated cut: ~{total_cut} words')
    return total_cut


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

def main():
    print('=== Fix Final 2 ===')
    doc = Document(DRAFT)
    print(f'Loaded {len(doc.paragraphs)} paragraphs, {len(doc.tables)} tables')
    changes = []

    rebuild_toc(doc, changes)
    fix_74(doc, changes)
    fix_table_21(doc, changes)
    fix_sun_citation(doc, changes)
    cut_words(doc, changes)

    doc.save(DRAFT)
    print(f'Saved: {DRAFT}')
    print(f'Paragraphs: {len(doc.paragraphs)}')

    # Quick word count
    words = 0
    in_bib = False; in_toc = False
    for p in doc.paragraphs:
        if p.style.name == 'Heading 1':
            in_bib = 'Bibliography' in p.text
            in_toc = 'Table of Contents' in p.text
        if not in_bib and not in_toc and not p.style.name.startswith('toc'):
            words += len(p.text.split())
    for tbl in doc.tables:
        r0 = tbl.rows[0].cells[0].text[:15] if tbl.rows else ''
        skip = any(r0.startswith(x) for x in ['Student Name','Please answer','Based on'])
        if not skip:
            for row in tbl.rows:
                for cell in row.cells:
                    words += len(cell.text.split())
    print(f'\nEstimated word count (excl TOC+Bib): ~{words:,}')

    print('\n=== Change Log ===')
    for c in changes:
        print(f'  {c}')

    # QA
    doc2 = Document(DRAFT)
    sun_body = any('Sun et al' in p.text
                   for p in doc2.paragraphs if not p.style.name.startswith('toc'))
    toc_field = any('TOC' in p.text or 'Update Field' in p.text
                    for p in doc2.paragraphs)
    tbl_dup = any('peer-reviewed journal articles, peer-reviewed' in cell.text.lower()
                  for tbl in doc2.tables for row in tbl.rows for cell in row.cells)
    fig74_corrupted = any('0.2618 No directly' in p.text for p in doc2.paragraphs)

    print('\n=== QA ===')
    print(f'  Sun et al. cited in body:  {sun_body}')
    print(f'  TOC field present:          {toc_field}')
    print(f'  Table 2.1 dup removed:      {not tbl_dup}')
    print(f'  7.4 corruption fixed:       {not fig74_corrupted}')
    print('\n  MANUAL ACTION: Open Word → Ctrl+A → F9 → Update entire table → OK')


if __name__ == '__main__':
    main()
