#!/usr/bin/env python3
"""
make_thesis_final.py
Targeted patches to Career_KG_Thesis_Improved.docx → Career_KG_Thesis_Final.docx.

Does NOT rewrite the thesis; makes only the specific corrections listed below.
"""

import os
import sys

# Force UTF-8 output on Windows to avoid cp1252 encoding errors
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from docx import Document
from docx.shared import Pt
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
INPUT_DOCX  = os.path.join(BASE_DIR, 'Career_KG_Thesis_Improved.docx')
OUTPUT_DOCX = os.path.join(BASE_DIR, 'Career_KG_Thesis_Final.docx')


# ═══════════════════════════════════════════════════════════════════
# Helpers
# ═══════════════════════════════════════════════════════════════════

def _full_text(para):
    """Concatenate text from all runs (handles run-fragmented phrases)."""
    return ''.join(run.text for run in para.runs)


def replace_in_para(para, old, new, case_sensitive=True):
    """
    Replace old→new in a paragraph.
    Consolidates all runs into one (preserves paragraph-level formatting,
    loses run-level bold/italic — acceptable for plain-text body paragraphs).
    Returns True if a replacement was made.
    """
    full = _full_text(para)
    if not case_sensitive:
        check = full.lower()
        target = old.lower()
    else:
        check = full
        target = old

    if target not in check:
        return False

    idx = check.index(target)
    new_full = full[:idx] + new + full[idx + len(old):]

    # Clear existing runs and set text in first run
    for run in para.runs:
        run.text = ''
    if para.runs:
        para.runs[0].text = new_full
    else:
        para.add_run(new_full)
    return True


def insert_caption_before_tbl(doc, tbl, caption_text):
    """Insert a bold-formatted caption paragraph immediately before the table."""
    tbl_elem = tbl._tbl
    body = doc.element.body
    body_children = list(body)

    if tbl_elem not in body_children:
        print(f'  WARNING: table not found directly in body — skipping caption: {caption_text[:50]}')
        return

    # Build the paragraph XML
    new_p = OxmlElement('w:p')

    # Paragraph properties (spacing)
    pPr = OxmlElement('w:pPr')
    spacing = OxmlElement('w:spacing')
    spacing.set(qn('w:before'), '120')   # 6 pt
    spacing.set(qn('w:after'), '60')     # 3 pt
    pPr.append(spacing)
    new_p.append(pPr)

    # Run with bold text
    r = OxmlElement('w:r')
    rPr = OxmlElement('w:rPr')
    bold = OxmlElement('w:b')
    sz = OxmlElement('w:sz')
    sz.set(qn('w:val'), '20')   # 10 pt = 20 half-points
    rPr.append(bold)
    rPr.append(sz)
    r.append(rPr)
    t = OxmlElement('w:t')
    t.text = caption_text
    t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    r.append(t)
    new_p.append(r)

    body.insert(body_children.index(tbl_elem), new_p)
    print(f'  Inserted caption before table: {caption_text[:60]}')


def set_header_row_repeat(table):
    """Mark the first row of a table as a repeating header row."""
    try:
        tr = table.rows[0]._tr
        trPr = tr.find(qn('w:trPr'))
        if trPr is None:
            trPr = OxmlElement('w:trPr')
            tr.insert(0, trPr)
        # Check if already set
        if trPr.find(qn('w:tblHeader')) is None:
            tblHeader = OxmlElement('w:tblHeader')
            tblHeader.set(qn('w:val'), '1')
            trPr.append(tblHeader)
    except (IndexError, AttributeError):
        pass


def replace_in_cell(cell, old, new):
    """Replace text in all paragraphs of a table cell."""
    changed = False
    for para in cell.paragraphs:
        if replace_in_para(para, old, new):
            changed = True
    return changed


# ═══════════════════════════════════════════════════════════════════
# Main patch function
# ═══════════════════════════════════════════════════════════════════

def patch():
    doc = Document(INPUT_DOCX)
    paras = doc.paragraphs

    print(f'Loaded: {INPUT_DOCX}')
    print(f'Total paragraphs: {len(paras)}, Total tables: {len(doc.tables)}')
    print()

    changes = []

    # ── 1. Abstract: "Seven novel" → "Seven technical" ──────────────
    for i, para in enumerate(paras):
        full = _full_text(para)
        if 'Seven novel contributions' in full:
            if replace_in_para(para, 'Seven novel contributions', 'Seven technical contributions'):
                changes.append(f'[{i}] Abstract: Seven novel → Seven technical')

    # ── 2. Demand-weighted language ──────────────────────────────────
    demand_map = {
        'demand-weighted skill-gap scoring':
            'IDF-weighted skill-gap scoring using empirical career-transition evidence',
        'demand-weighted':
            'IDF-weighted',
        'demand-weigh':
            'IDF-weigh',
        'labour-market demand signals':
            'empirical career-transition evidence',
        'market-weighted evidence':
            'trajectory-informed evidence',
        'live labour-market demand':
            'empirical career-transition observations',
        'historical demand data':
            'historical career-transition observations',
        'demand signals':
            'trajectory-based evidence',
        'live posting demand':
            'observed career-transition data',
        'live job-vacancy demand':
            'empirical transition evidence',
    }
    for i, para in enumerate(paras):
        full = _full_text(para)
        for old, new in demand_map.items():
            if old in full:
                if replace_in_para(para, old, new):
                    changes.append(f'[{i}] Demand lang: "{old[:40]}" -> "{new[:40]}"')
                    # Reload full text after change
                    break

    # ── 3. Pre-registered → pre-specified ────────────────────────────
    prereg_map = {
        'pre-registered hold-out design':
            'pre-specified hold-out design',
        'pre-registered design':
            'pre-specified design',
        'pre-registered evaluation protocol':
            'pre-specified evaluation protocol',
        'pre-registration aspect':
            'pre-specification approach',
        'pre-registration':
            'pre-specification',
        'preregistered':
            'pre-specified',
        'preregistration':
            'pre-specification',
    }
    for i, para in enumerate(paras):
        for old, new in prereg_map.items():
            if old in _full_text(para):
                if replace_in_para(para, old, new):
                    changes.append(f'[{i}] Pre-reg: "{old}" -> "{new}"')
                    break

    # ── 4. "first published ... Karrierewege" → softer claim ─────────
    # Match any variant of the "first published...Karrierewege" phrase
    karrierewege_variants = [
        ('represent the first published quantitative held-out evaluation results '
         'on the Karrierewege dataset',
         'represent, to the best knowledge available from the reviewed literature, '
         'the only published held-out transition-ranking results on the Karrierewege dataset'),
        ('are the first published quantitative held-out evaluation results '
         'on the Karrierewege dataset',
         'are, to the best knowledge available from the reviewed literature, '
         'the only published held-out transition-ranking results on the Karrierewege dataset'),
        ('the first published quantitative held-out evaluation results '
         'on the Karrierewege dataset',
         'the only published held-out transition-ranking results on the Karrierewege dataset '
         'identified in the reviewed literature'),
    ]
    for i, para in enumerate(paras):
        full = _full_text(para)
        found = False
        for old_kw, new_kw in karrierewege_variants:
            if old_kw in full:
                if replace_in_para(para, old_kw, new_kw):
                    changes.append(f'[{i}] Softened "first published...Karrierewege" claim')
                    found = True
                break
        if found:
            break

    # ── 5. "first multi-factor operationalisation" → safer ───────────
    for i, para in enumerate(paras):
        if 'first multi-factor operationalisation' in _full_text(para):
            if replace_in_para(para,
                               'first multi-factor operationalisation',
                               'a multi-factor operationalisation'):
                changes.append(f'[{i}] Softened "first multi-factor operationalisation"')
            break

    # ── 6. RQ1 interpretation: add scope qualifier ───────────────────
    rq1_old = (
        'Yes. The pipeline ablation showed that removing TRANSITIONS_TO edges '
        'entirely reduces Hits@5 and MRR to zero.'
    )
    rq1_new = (
        'Yes, within the constraints of the implemented architecture. '
        'The pipeline ablation showed that removing TRANSITIONS_TO edges entirely '
        'reduces held-out ranking performance to zero, demonstrating that empirical '
        'transition evidence is foundational to the proposed system. '
        'A separately implemented semantic-only transition-ranking baseline would '
        'provide a stronger independent comparison and is a useful direction for '
        'future evaluation.'
    )
    for i, para in enumerate(paras):
        full = _full_text(para)
        if ('RQ1' in full or 'rq1' in full.lower()) and \
           'pipeline ablation showed' in full and 'MRR to zero' in full:
            if replace_in_para(para, rq1_old, rq1_new):
                changes.append(f'[{i}] RQ1: added scope qualifier for ablation finding')
            break

    # ── 7. Chapter 2 methodology reference fix ───────────────────────
    ch3_method_map = {
        'reserved for Chapter 3': 'described in Chapters 4 to 6',
        'Chapter 3 describes the methodology': (
            'Chapter 3 specifies the system requirements, while Chapters 4 to 6 '
            'describe the design, implementation and evaluation methodology'
        ),
        'detailed in Chapter 3': 'described in Chapters 4 to 6',
    }
    for i, para in enumerate(paras):
        for old, new in ch3_method_map.items():
            if old.lower() in _full_text(para).lower():
                if replace_in_para(para, old, new, case_sensitive=False):
                    changes.append(f'[{i}] Ch3 methodology ref fixed')
                    break

    # ── 8. Fix inclusion/exclusion table cell wording ────────────────
    # Table 0 is the inclusion/exclusion table (5 rows x 2 cols)
    if len(doc.tables) > 0:
        inc_tbl = doc.tables[0]
        incl_cell_fixes = {
            'top-tier conference papers (ACM, IEEE, AAAI)': (
                'peer-reviewed journal articles, conference papers and relevant book '
                'chapters with explicit technical methodology'
            ),
            'top-tier conference':
                'peer-reviewed conference',
            'Publications from 2014 onward': (
                'Priority was given to recent literature from 2014 onward, while '
                'earlier foundational studies were retained where directly relevant'
            ),
            'Publications from 2014 onwards': (
                'Priority was given to recent literature from 2014 onward, while '
                'earlier foundational studies were retained where directly relevant'
            ),
        }
        for row in inc_tbl.rows:
            for cell in row.cells:
                for old, new in incl_cell_fixes.items():
                    if old.lower() in '\n'.join(p.text for p in cell.paragraphs).lower():
                        for para in cell.paragraphs:
                            if replace_in_para(para, old, new, case_sensitive=False):
                                changes.append(f'  Table 0 cell: inclusion criteria fixed')
                                break

    # ── 9. Add captions before Chapter 2 tables ──────────────────────
    # Table 0: inclusion/exclusion (5x2)
    # Table 1: capability dimensions (6x4)
    # We identify them by their first-row content
    t0_found = t1_found = False
    for tbl in doc.tables:
        try:
            r0c0 = tbl.rows[0].cells[0].text.strip()
            nrows = len(tbl.rows)
            ncols = len(tbl.columns)
        except (IndexError, AttributeError):
            continue

        # Inclusion/exclusion table: 2 cols, first header is empty or "Inclusion"
        if not t0_found and ncols == 2 and nrows <= 8 and (
            'Inclusion' in r0c0 or r0c0 == ''
        ):
            insert_caption_before_tbl(
                doc, tbl,
                'Table 2.1: Literature review inclusion and exclusion criteria.'
            )
            t0_found = True
            changes.append('Inserted Table 2.1 caption before inclusion/exclusion table')
            continue

        # Capability dimensions table: 4 cols, header is "Capability Dimension"
        if not t1_found and ncols == 4 and 'Capability' in r0c0:
            insert_caption_before_tbl(
                doc, tbl,
                'Table 2.2: Comparison of capabilities identified in the reviewed literature.'
            )
            t1_found = True
            changes.append('Inserted Table 2.2 caption before capability comparison table')
            continue

    if not t0_found:
        print('  WARNING: Could not find inclusion/exclusion table for Table 2.1 caption.')
    if not t1_found:
        print('  WARNING: Could not find capability comparison table for Table 2.2 caption.')

    # ── 10. Set header-row repeat on ALL tables ───────────────────────
    for i, tbl in enumerate(doc.tables):
        set_header_row_repeat(tbl)
    changes.append(f'Set header-row repeat on {len(doc.tables)} tables')

    # ── 11. Alimam 2019 bibliography entry fix ───────────────────────
    alimam_correct = (
        'Alimam, M.A., Alimam, M.K. and Seghuiouer, H. (2019) '
        "'Career recommendation system for scientific students based on ontologies', "
        'Advances in Science, Technology and Engineering Systems Journal, '
        '4(4), pp. 29-41. Available at: https://doi.org/10.25046/AJ040404 '
        '(Accessed: 11 September 2026).'
    )
    for i, para in enumerate(paras):
        full = _full_text(para)
        if 'Abdellah, A.M.' in full and '2019' in full:
            for run in para.runs:
                run.text = ''
            if para.runs:
                para.runs[0].text = alimam_correct
            else:
                para.add_run(alimam_correct)
            changes.append(f'[{i}] Fixed bibliography: Abdellah 2019 → Alimam 2019')
            break

    # ── 12. Bibliography formatting: fix ALL-CAPS author names ───────
    # "STANICA" and similar all-caps should be sentence case
    bib_caps_map = {
        'STANICA': 'Stanica',
        'BRATOSIN': 'Bratosin',
        'MITREA': 'Mitrea',
        'BODEA': 'Bodea',
        'DASCALU': 'Dascalu',
    }
    for i, para in enumerate(paras):
        full = _full_text(para)
        changed_bib = False
        for old, new in bib_caps_map.items():
            if old in full:
                if replace_in_para(para, old, new):
                    changes.append(f'[{i}] Bib caps: {old} -> {new}')
                    changed_bib = True
                    # Reload full text
                    full = _full_text(para)

    # ── 13. Remove any stray "Abstract 2" heading ────────────────────
    paras_to_remove = []
    for i, para in enumerate(paras):
        t = para.text.strip()
        # A stray heading that says exactly "Abstract" or "Abstract 2" after para 25
        if i > 20 and t.lower() in ('abstract', 'abstract 2') and \
           para.style.name.startswith('Heading'):
            paras_to_remove.append((i, para))
    for i, para in paras_to_remove:
        para._element.getparent().remove(para._element)
        changes.append(f'[{i}] Removed stray heading: "{para.text}"')

    # ── 14. Final em-dash scan and cleanup ────────────────────────────
    em_count = 0
    for i, para in enumerate(paras):
        full = _full_text(para)
        if '—' in full or '–' in full:
            new_full = full.replace('—', ', ').replace('–', ', ')
            for run in para.runs:
                run.text = ''
            if para.runs:
                para.runs[0].text = new_full
            else:
                para.add_run(new_full)
            em_count += 1
    if em_count:
        changes.append(f'Removed em/en dashes from {em_count} paragraph(s)')

    # ── Save ──────────────────────────────────────────────────────────
    doc.save(OUTPUT_DOCX)
    print(f'Saved: {OUTPUT_DOCX}')
    print()

    # ── Report ────────────────────────────────────────────────────────
    print('Changes applied:')
    for c in changes:
        print(f'  {c}')
    print()
    return doc


# ═══════════════════════════════════════════════════════════════════
# Quality check
# ═══════════════════════════════════════════════════════════════════

def quality_check(docx_path):
    sep = '-' * 55
    print(sep)
    print('Quality Check')
    print(sep)
    doc = Document(docx_path)

    issues = []
    em_count = 0
    para_words = 0

    bad_phrases = [
        ('demand-weighted',        'demand/market language'),
        ('pre-registered',         'pre-registered terminology'),
        ('preregistered',          'pre-registered terminology'),
        ('Seven novel contributions', 'novelty label in abstract'),
        ('first published',        'first published claim'),
        ('first multi-factor',     'first multi-factor claim'),
        ('no published system',    'no published system claim'),
        ('Abdellah, A.M.',         'wrong Alimam bibliography entry'),
        ('[FIGURE',                'raw placeholder'),
        ('[TABLE',                 'raw placeholder'),
        ('TODO',                   'draft placeholder'),
    ]

    for i, para in enumerate(doc.paragraphs):
        t = para.text
        para_words += len(t.split())
        if '—' in t or '–' in t:
            em_count += 1
        for phrase, label in bad_phrases:
            if phrase.lower() in t.lower():
                issues.append(f'  [Para {i}] {label}: ...{t[max(0,t.lower().index(phrase.lower())-20):t.lower().index(phrase.lower())+50]}...')

    # Also check table cells
    table_words = 0
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                table_words += len(cell.text.split())

    total_words = para_words + table_words
    print(f'  Paragraph word count: {para_words:,}')
    print(f'  Table cell word count: {table_words:,}')
    print(f'  Total estimate: {total_words:,}')
    print(f'  Total paragraphs: {len(doc.paragraphs)}')
    print(f'  Total tables: {len(doc.tables)}')

    if em_count:
        issues.append(f'  {em_count} paragraph(s) still contain em/en dashes')

    if issues:
        print()
        print('REMAINING ISSUES:')
        for iss in issues:
            print(iss)
    else:
        print()
        print('  No issues found.')

    print(sep)


# ═══════════════════════════════════════════════════════════════════
# Entry point
# ═══════════════════════════════════════════════════════════════════

if __name__ == '__main__':
    print('Applying targeted final patches...')
    patch()
    quality_check(OUTPUT_DOCX)
    print('Done.')
