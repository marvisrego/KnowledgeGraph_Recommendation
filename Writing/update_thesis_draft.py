#!/usr/bin/env python3
"""
update_thesis_draft.py
Patches Career_KG_Thesis_Improved.docx with supervisor-requested improvements:
  5. LP discussion: clarify low standalone ranking; mention offline improvements
  6. Replace Figure 4.1 activity diagram with architecture block diagram
  7. Insert evaluation charts and KG/UI screenshots throughout
  8. Add formal algorithm descriptions for TES, Skill-Gap, Embedding-Smoothed
  9. Formatting: figure captions, algorithm references
Output: Writing/Thesis_draft.docx
"""

import os, sys, subprocess, copy

# Force UTF-8 on Windows
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from docx import Document
from docx.shared import Inches, Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
INPUT_DOCX  = os.path.join(BASE_DIR, 'Career_KG_Thesis_Final.docx')
OUTPUT_DOCX = os.path.join(BASE_DIR, 'Thesis_draft.docx')
FIGS_DIR    = os.path.join(BASE_DIR, 'figures')
ARTIFACTS   = os.path.join(BASE_DIR, '..', 'artifacts')
UI_DIR      = os.path.join(ARTIFACTS, 'ui-final')


# ─────────────────────────────────────────────────────────────────────────────
# STEP 1: Generate figures (same code as notebook, runs standalone)
# ─────────────────────────────────────────────────────────────────────────────

def _gen_figures():
    """Generate all figure PNGs into FIGS_DIR. Skips if already present."""
    import json, numpy as np, matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    from matplotlib.patches import FancyBboxPatch

    os.makedirs(FIGS_DIR, exist_ok=True)

    C = {
        'direct':       '#1a3a5c',
        'smoother':     '#2e86c1',
        'second_order': '#28b463',
        'causal':       '#e74c3c',
        'lp':           '#8e44ad',
        'accent':       '#f39c12',
        'bg':           '#f8f9fa',
        'grid':         '#dee2e6',
    }
    plt.rcParams.update({
        'font.family': 'DejaVu Sans', 'font.size': 11,
        'axes.titlesize': 12, 'axes.labelsize': 11,
        'xtick.labelsize': 9, 'ytick.labelsize': 9,
    })

    # ── Figure 1: Architecture block diagram ─────────────────────────────────
    out1 = os.path.join(FIGS_DIR, 'architecture_block.png')
    if not os.path.exists(out1):
        fig, ax = plt.subplots(figsize=(14, 8))
        ax.set_xlim(0, 14); ax.set_ylim(0, 8); ax.axis('off')
        ax.set_facecolor(C['bg'])
        fig.patch.set_facecolor(C['bg'])

        def box(x, y, w, h, label, sublabel='', color='#1a3a5c', fontsize=10):
            r = FancyBboxPatch((x, y), w, h,
                               boxstyle='round,pad=0.1',
                               facecolor=color, edgecolor='#333', linewidth=1.0, alpha=0.88)
            ax.add_patch(r)
            ax.text(x + w/2, y + h/2 + (0.15 if sublabel else 0), label,
                    ha='center', va='center', fontsize=fontsize, color='white', fontweight='bold', wrap=True)
            if sublabel:
                ax.text(x + w/2, y + h/2 - 0.28, sublabel,
                        ha='center', va='center', fontsize=8, color='#dce', style='italic')

        def arr(x1, y1, x2, y2, label=''):
            ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                        arrowprops=dict(arrowstyle='->', color='#444', lw=1.5))
            if label:
                mx, my = (x1+x2)/2, (y1+y2)/2
                ax.text(mx+0.05, my+0.1, label, fontsize=8, color='#555')

        # User
        ax.text(0.7, 7.2, '👤 User', ha='center', fontsize=12, fontweight='bold', color='#333')
        ax.annotate('', xy=(0.7, 6.6), xytext=(0.7, 7.0),
                    arrowprops=dict(arrowstyle='->', color='#444', lw=1.5))

        # Presentation tier
        box(0.1, 5.5, 1.2, 1.0, 'React SPA', 'Vite + Tailwind v4', '#117a65', 9)
        arr(0.7, 5.5, 0.7, 4.35, 'HTTP')   # React → Flask

        # Logic tier
        box(0.1, 3.1, 2.5, 1.2, 'Flask API Gateway', 'port 8001 | /api/chat, /api/status', '#1a3a5c', 9)
        arr(2.6, 3.7, 4.1, 3.7)
        box(4.1, 2.0, 5.8, 3.5, 'LangGraph 12-node Pipeline',
            'Intent→Retrieve→Rank→Qualify\nTraverse→Effort→Skill Gap→Courses\nLearning Plan→Generate→Faithfulness→Explain',
            '#154360', 8)

        # Data tier
        box(10.3, 6.0, 3.5, 1.4, 'Neo4j AuraDB', '19,241 nodes | 240,906 rels', '#1b4f72', 9)
        box(10.3, 4.2, 3.5, 1.4, 'Qdrant Cloud', '3,932 role vectors | 3,072 dims', '#1b4f72', 9)
        box(10.3, 2.4, 3.5, 1.4, 'Azure OpenAI', 'embed + chat (gpt-5.4-nano) + rerank', '#1b4f72', 9)

        arr(2.6, 4.1, 10.3, 6.7, 'graph')
        arr(2.6, 3.7, 10.3, 5.0, 'vectors')
        arr(2.6, 3.3, 10.3, 3.1, 'LLM calls')

        ax.set_title('Figure 1: GraphRAG Career Advisor — System Architecture (Three-Tier)',
                     fontsize=13, fontweight='bold', pad=12, color='#222')
        plt.tight_layout()
        fig.savefig(out1, dpi=300, bbox_inches='tight')
        plt.close(fig)
        print('  Figure 1 saved:', out1)

    # ── Figure 2: Metrics comparison ─────────────────────────────────────────
    out2 = os.path.join(FIGS_DIR, 'metrics_comparison.png')
    if not os.path.exists(out2):
        def _load(path, accessor):
            with open(path) as f:
                d = json.load(f)
            for key in accessor:
                d = d[key]
            return d

        d_direct  = _load(os.path.join(ARTIFACTS,'karrierewege','evaluation.json'),
                          ['splits','test','metrics'])
        d_smooth  = _load(os.path.join(ARTIFACTS,'karrierewege','embedding_transition_fine_evaluation.json'),
                          ['test','hybrid'])
        d_2nd     = _load(os.path.join(ARTIFACTS,'karrierewege','variable_order_evaluation.json'),
                          ['test','selected'])

        causal_vals = {
            'hits_at_1': 0.194219, 'hits_at_3': 0.351234,
            'hits_at_5': 0.435648, 'hits_at_10': 0.564807,
            'mrr': 0.313438,
        }

        metrics    = ['Hits@1', 'Hits@3', 'Hits@5', 'Hits@10', 'MRR']
        m_keys     = ['hits_at_1', 'hits_at_3', 'hits_at_5', 'hits_at_10', 'mrr']
        methods    = ['Direct', 'Embedding\nSmoother', 'Second-order', 'Causal\nTransformer']
        colors_m   = [C['direct'], C['smoother'], C['second_order'], C['causal']]

        data = {
            'Direct':             [d_direct.get(k, 0) for k in m_keys],
            'Embedding\nSmoother':[d_smooth.get(k, 0) for k in m_keys],
            'Second-order':       [d_2nd.get(k, 0) for k in m_keys],
            'Causal\nTransformer':[causal_vals[k] for k in m_keys],
        }

        x = np.arange(len(metrics))
        width = 0.18
        fig, ax = plt.subplots(figsize=(12, 6))
        fig.patch.set_facecolor(C['bg'])
        ax.set_facecolor(C['bg'])

        for i, (method, color) in enumerate(zip(methods, colors_m)):
            vals = data[method]
            bars = ax.bar(x + (i - 1.5) * width, vals, width, label=method, color=color, alpha=0.88)
            for bar, v in zip(bars, vals):
                ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.004,
                        f'{v:.3f}', ha='center', va='bottom', fontsize=7, color='#333')

        # Baseline dotted lines
        for j, v in enumerate(data['Direct']):
            ax.axhline(y=v, xmin=(j*0.2), xmax=((j+1)*0.2), color=C['direct'],
                       linestyle=':', linewidth=0.8, alpha=0.5)

        ax.set_xlabel('Evaluation Metric')
        ax.set_ylabel('Score')
        ax.set_title('Figure 2: Held-out Transition Ranking Performance Comparison\n'
                     '(Karrierewege test split, 3,039 ESCO candidates, no filtering)',
                     fontsize=11, fontweight='bold')
        ax.set_xticks(x); ax.set_xticklabels(metrics)
        ax.yaxis.grid(True, color=C['grid'], alpha=0.6, linestyle='--')
        ax.set_axisbelow(True)
        ax.legend(loc='upper left', fontsize=9)
        ax.set_ylim(0, 0.70)
        plt.tight_layout()
        fig.savefig(out2, dpi=300, bbox_inches='tight')
        plt.close(fig)
        print('  Figure 2 saved:', out2)

    # ── Figure 3: LP CV vs ranking gap ──────────────────────────────────────
    out3 = os.path.join(FIGS_DIR, 'lp_cv_vs_ranking.png')
    if not os.path.exists(out3):
        with open(os.path.join(ARTIFACTS,'link_prediction','evaluation_report.json')) as f:
            lp = json.load(f)
        auc = lp['cross_validation']['mean_auc']
        ap  = lp['cross_validation']['mean_ap']

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
        fig.patch.set_facecolor(C['bg'])

        for ax in (ax1, ax2):
            ax.set_facecolor(C['bg'])
            ax.yaxis.grid(True, color=C['grid'], alpha=0.6, linestyle='--')
            ax.set_axisbelow(True)
            ax.set_ylim(0, 1.05)

        # Left: CV metrics
        labels1 = ['AUC\n(5-fold CV)', 'Avg. Precision\n(5-fold CV)']
        vals1   = [auc, ap]
        bars1   = ax1.bar(labels1, vals1, color=C['lp'], alpha=0.85, width=0.4)
        for bar, v in zip(bars1, vals1):
            ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01,
                     f'{v:.4f}', ha='center', va='bottom', fontsize=11, fontweight='bold')
        ax1.set_title('(a) 5-fold CV — Classification Quality\n(sampled negatives)',
                      fontsize=11, fontweight='bold')
        ax1.set_ylabel('Score')

        # Right: Held-out ranking
        labels2 = ['Hits@5\n(held-out)', 'Hits@10\n(held-out)', 'MRR\n(held-out)']
        vals2   = [0.0274, 0.0447, 0.0182]
        bars2   = ax2.bar(labels2, vals2, color=C['accent'], alpha=0.85, width=0.4)
        for bar, v in zip(bars2, vals2):
            ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.005,
                     f'{v:.4f}', ha='center', va='bottom', fontsize=11, fontweight='bold')
        ax2.set_title('(b) Standalone Held-out Ranking\n(3,039 candidates, no filtering)',
                      fontsize=11, fontweight='bold')

        fig.suptitle('Figure 3: Link Prediction — High Classification Quality vs. Low Standalone Ranking\n'
                     'LP designed for missing-edge coverage backfill, not primary ranking',
                     fontsize=11, fontweight='bold', y=1.02)
        plt.tight_layout()
        fig.savefig(out3, dpi=300, bbox_inches='tight')
        plt.close(fig)
        print('  Figure 3 saved:', out3)

    # ── Figure 4: LP feature importance ─────────────────────────────────────
    out4 = os.path.join(FIGS_DIR, 'lp_feature_importance.png')
    if not os.path.exists(out4):
        with open(os.path.join(ARTIFACTS,'link_prediction','evaluation_report.json')) as f:
            lp = json.load(f)
        fi = lp.get('feature_importance') or lp.get('feature_importances', {})
        names = list(fi.keys())
        gains = [fi[n] for n in names]
        order = sorted(range(len(gains)), key=lambda i: gains[i])
        names = [names[i].replace('_',' ').title() for i in order]
        gains = [gains[i] for i in order]
        alphas = [0.5 + 0.5 * (i / max(len(gains)-1, 1)) for i in range(len(gains))]
        colors_fi = [(*[int(c*255) for c in plt.cm.Blues(a)[:3]], 1) for a in alphas]

        fig, ax = plt.subplots(figsize=(10, 5))
        fig.patch.set_facecolor(C['bg']); ax.set_facecolor(C['bg'])
        bars = ax.barh(names, gains, color=C['lp'], alpha=0.82)
        for i, (bar, g) in enumerate(zip(bars, gains)):
            bars[i].set_alpha(0.4 + 0.6 * i / max(len(gains)-1, 1))
            ax.text(bar.get_width() + max(gains)*0.01, bar.get_y() + bar.get_height()/2,
                    f'{g:,.0f}', va='center', fontsize=9)
        ax.set_xlabel('Feature Gain (total split gain)')
        ax.set_title('Figure 4: LightGBM Link Predictor — Feature Importances by Gain',
                     fontsize=11, fontweight='bold')
        ax.xaxis.grid(True, color=C['grid'], alpha=0.6, linestyle='--')
        ax.set_axisbelow(True)
        plt.tight_layout()
        fig.savefig(out4, dpi=300, bbox_inches='tight')
        plt.close(fig)
        print('  Figure 4 saved:', out4)

    # ── Figure 5: KG statistics ───────────────────────────────────────────────
    out5 = os.path.join(FIGS_DIR, 'kg_statistics.png')
    if not os.path.exists(out5):
        node_types = {'Role':3932,'Skill':13939,'Element':95,
                      'ISCO Group':619,'Skill Group':640,'Qualification':12,'Job Zone':4}
        rel_types  = {'REQUIRES':155490,'TRANSITIONS_TO':18907,'SAME_ISCO_GROUP':12634,
                      'BROADER_THAN':24467,'NARROWER_THAN':24467,'BELONGS_TO':3039,
                      'SIMILAR_TO':132,'QUAL_REQUIRES':877,'IN_JOB_ZONE':893}

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
        fig.patch.set_facecolor(C['bg'])
        for ax in (ax1, ax2): ax.set_facecolor(C['bg'])

        n_labels = list(node_types.keys()); n_vals = list(node_types.values())
        order_n = sorted(range(len(n_vals)), key=lambda i: n_vals[i])
        bars1 = ax1.barh([n_labels[i] for i in order_n], [n_vals[i] for i in order_n],
                         color=C['direct'], alpha=0.82)
        for bar in bars1:
            ax1.text(bar.get_width() + 50, bar.get_y() + bar.get_height()/2,
                     f'{bar.get_width():,}', va='center', fontsize=9)
        ax1.set_xlabel('Node Count'); ax1.set_title('(a) Node Types', fontweight='bold')
        ax1.xaxis.grid(True, color=C['grid'], alpha=0.5, linestyle='--')
        ax1.set_axisbelow(True)

        r_labels = list(rel_types.keys()); r_vals = list(rel_types.values())
        order_r = sorted(range(len(r_vals)), key=lambda i: r_vals[i])
        bars2 = ax2.barh([r_labels[i] for i in order_r], [r_vals[i] for i in order_r],
                         color=C['smoother'], alpha=0.82)
        for bar in bars2:
            ax2.text(bar.get_width()*1.02, bar.get_y() + bar.get_height()/2,
                     f'{bar.get_width():,}', va='center', fontsize=8)
        ax2.set_xlabel('Relationship Count (log scale)')
        ax2.set_title('(b) Relationship Types', fontweight='bold')
        ax2.set_xscale('log')
        ax2.xaxis.grid(True, color=C['grid'], alpha=0.5, linestyle='--')
        ax2.set_axisbelow(True)

        fig.suptitle('Figure 5: Knowledge Graph Statistics — Validated AuraDB Build\n'
                     '(19,241 nodes | 240,906 relationships)', fontsize=11, fontweight='bold')
        plt.tight_layout()
        fig.savefig(out5, dpi=300, bbox_inches='tight')
        plt.close(fig)
        print('  Figure 5 saved:', out5)

    # ── Figure 6: Use-case diagram ────────────────────────────────────────────
    out6 = os.path.join(FIGS_DIR, 'use_case_diagram.png')
    if not os.path.exists(out6):
        fig, ax = plt.subplots(figsize=(13, 7))
        ax.set_xlim(0, 13); ax.set_ylim(0, 7); ax.axis('off')
        ax.set_facecolor('#f0f4f8'); fig.patch.set_facecolor('#f0f4f8')

        # System boundary
        from matplotlib.patches import Rectangle
        sys_box = Rectangle((2.8, 0.3), 7.5, 6.2, linewidth=2,
                             edgecolor='#2c3e50', facecolor='white', alpha=0.6)
        ax.add_patch(sys_box)
        ax.text(7.05, 6.35, 'GraphRAG Career Advisor', ha='center', fontsize=10,
                fontweight='bold', color='#2c3e50')

        def actor(x, y, name):
            # Stick figure
            ax.plot(x, y+0.55, 'o', ms=16, color='#566573', mfc='#aab7b8')
            ax.plot([x, x], [y+0.25, y+0.05], color='#566573', lw=2)  # body
            ax.plot([x-0.25, x+0.25], [y+0.35, y+0.35], color='#566573', lw=2)  # arms
            ax.plot([x, x-0.2], [y+0.05, y-0.18], color='#566573', lw=2)  # left leg
            ax.plot([x, x+0.2], [y+0.05, y-0.18], color='#566573', lw=2)  # right leg
            ax.text(x, y-0.38, name, ha='center', fontsize=9, fontweight='bold', color='#2c3e50')

        def uc(x, y, text, color='#2980b9'):
            from matplotlib.patches import Ellipse
            e = Ellipse((x, y), width=2.6, height=0.55, facecolor=color, edgecolor='#1a5276',
                        linewidth=1.0, alpha=0.82)
            ax.add_patch(e)
            ax.text(x, y, text, ha='center', va='center', fontsize=8, color='white', fontweight='bold')

        def connect(ax1, ay1, ux, uy, color='#555'):
            ax.plot([ax1, ux-1.3], [ay1, uy], color=color, lw=1.0, alpha=0.7)

        # Actors
        actor(1.4, 4.5, 'Student')
        actor(1.4, 1.8, 'Professional')
        actor(11.6, 4.5, 'System\nAdministrator')

        # Shared use cases
        uc(6.0, 5.7, 'Submit career query')
        uc(6.0, 4.8, 'Receive role recommendations')
        uc(6.0, 3.9, 'View skill gap analysis')
        uc(6.0, 3.0, 'Explore knowledge graph')
        uc(6.0, 2.1, 'View learning roadmap')
        uc(8.8, 5.0, 'Rebuild knowledge graph', color='#117a65')
        uc(8.8, 4.0, 'Monitor API status', color='#117a65')

        # Connections: Student
        for uy in [5.7, 4.8, 3.9, 3.0, 2.1]:
            connect(1.9, 4.7, 2.8, uy)
        # Professional
        for uy in [5.7, 4.8, 3.9, 3.0, 2.1]:
            connect(1.9, 2.0, 2.8, uy)
        # Admin
        for ux, uy in [(8.8, 5.0), (8.8, 4.0)]:
            ax.plot([11.1, ux+1.3], [4.7, uy], color='#555', lw=1.0, alpha=0.7)

        ax.set_title('Figure 6: Use Case Diagram — GraphRAG Career Advisor',
                     fontsize=12, fontweight='bold', pad=10, color='#2c3e50')
        plt.tight_layout()
        fig.savefig(out6, dpi=300, bbox_inches='tight')
        plt.close(fig)
        print('  Figure 6 saved:', out6)

    # ── Figure 7: Coverage improvement ────────────────────────────────────────
    out7 = os.path.join(FIGS_DIR, 'coverage_improvement.png')
    if not os.path.exists(out7):
        with open(os.path.join(ARTIFACTS,'karrierewege','evaluation.json')) as f:
            d_direct = json.load(f)
        direct_cov = d_direct['splits']['test']['metrics'].get('source_role_coverage', 0.7389)
        methods_c  = ['Direct\nTransitions', 'Embedding\nSmoother', 'Second-order\nRanker', 'Causal\nTransformer']
        coverages  = [direct_cov, 1.0000, 1.0000, 1.0000]
        colors_c   = [C['direct'], C['smoother'], C['second_order'], C['causal']]

        fig, ax = plt.subplots(figsize=(8, 5))
        fig.patch.set_facecolor(C['bg']); ax.set_facecolor(C['bg'])
        bars = ax.bar(methods_c, coverages, color=colors_c, alpha=0.85, width=0.5)
        for bar, v in zip(bars, coverages):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.008,
                    f'{v:.4f}', ha='center', va='bottom', fontsize=11, fontweight='bold')
        ax.axhline(y=1.0, color='#e74c3c', linestyle='--', linewidth=1.5, label='Full coverage (1.0000)')
        ax.set_ylabel('Source-Role Coverage')
        ax.set_ylim(0, 1.15)
        ax.set_title('Figure 7: Source-Role Coverage Improvement Across Methods\n'
                     '(Karrierewege test split — fraction of source roles with ranked evidence)',
                     fontsize=11, fontweight='bold')
        ax.yaxis.grid(True, color=C['grid'], alpha=0.6, linestyle='--')
        ax.set_axisbelow(True)
        ax.legend(fontsize=9)
        plt.tight_layout()
        fig.savefig(out7, dpi=300, bbox_inches='tight')
        plt.close(fig)
        print('  Figure 7 saved:', out7)

    print('All figures ready in', FIGS_DIR)


# ─────────────────────────────────────────────────────────────────────────────
# STEP 2: Document editing helpers
# ─────────────────────────────────────────────────────────────────────────────

def _find_para(doc, snippet):
    """Return the first paragraph whose text contains snippet."""
    for p in doc.paragraphs:
        if snippet in p.text:
            return p
    return None


def _insert_after(doc, ref_para, text='', style='Normal', bold=False,
                   italic=False, font_size=None, align=None, color=None):
    """Create a new Normal paragraph immediately after ref_para and return it."""
    new_p = doc.add_paragraph(text, style=style)
    if new_p.runs and bold:
        new_p.runs[0].bold = True
    if new_p.runs and italic:
        new_p.runs[0].italic = True
    if new_p.runs and font_size:
        new_p.runs[0].font.size = Pt(font_size)
    if new_p.runs and color:
        new_p.runs[0].font.color.rgb = RGBColor(*color)
    if align is not None:
        new_p.alignment = align
    ref_para._element.addnext(new_p._element)
    return new_p


def _insert_picture_after(doc, ref_para, img_path, width_in=5.5, caption=None):
    """Insert a centred picture (and optional italic caption) after ref_para."""
    pic_p = doc.add_paragraph()
    pic_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = pic_p.add_run()
    run.add_picture(img_path, width=Inches(width_in))
    ref_para._element.addnext(pic_p._element)
    last = pic_p
    if caption:
        cap_p = doc.add_paragraph()
        cap_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap_run = cap_p.add_run(caption)
        cap_run.italic = True
        cap_run.font.size = Pt(9.5)
        pic_p._element.addnext(cap_p._element)
        last = cap_p
    return last


def _insert_algorithm(doc, ref_para, title, lines):
    """Insert a bordered algorithm box (as a 1-column table) after ref_para.
    Returns the table's paragraph that follows it (an empty spacer paragraph)."""
    # Add a spacer before
    pre = doc.add_paragraph()
    ref_para._element.addnext(pre._element)

    # Build a 1-column table
    table = doc.add_table(rows=0, cols=1)
    table.style = 'Table Grid'

    def add_row(text, bold_=False, font_size_=10):
        row = table.add_row()
        cell = row.cells[0]
        p = cell.paragraphs[0]
        run = p.add_run(text)
        run.bold = bold_
        run.font.size = Pt(font_size_)
        run.font.name = 'Courier New'
        return p

    add_row(title, bold_=True, font_size_=10)
    for line in lines:
        add_row(line, bold_=False, font_size_=9.5)

    # Set column width
    for row in table.rows:
        for cell in row.cells:
            cell.width = Inches(5.5)

    # Move table to be right after the spacer
    pre._element.addnext(table._tbl)

    # Add a spacer after
    post = doc.add_paragraph()
    table._tbl.addnext(post._element)
    return post


def _replace_text_in_para(para, old, new):
    """Replace old text with new text in a paragraph's runs."""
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


def _replace_inline_picture(para, doc, img_path, width_in=5.5):
    """Remove all existing inline picture(s) in a paragraph and add a new one."""
    # Clear the paragraph content
    p_elem = para._element
    # Remove all existing runs/drawing content
    for child in list(p_elem):
        tag = child.tag.split('}')[-1] if '}' in child.tag else child.tag
        if tag in ('r', 'bookmarkStart', 'bookmarkEnd'):
            p_elem.remove(child)
    # Now add a run with the new picture
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = para.add_run()
    run.add_picture(img_path, width=Inches(width_in))


# ─────────────────────────────────────────────────────────────────────────────
# STEP 3: Apply all changes
# ─────────────────────────────────────────────────────────────────────────────

ALGORITHM_1_LINES = [
    'Input:  U  = set of owned (normalized) skill identifiers',
    '        R  = set of essential required skills for target role r',
    '        w  : skill_id -> IDF weight  (default 1.0 for unknown skills)',
    'Output: SGM in [0, 1], or None if R is empty',
    '',
    '1.  if |R| = 0  then return None',
    '2.  M  <-  R \\ U                          {missing skills}',
    '3.  SGM <- (SUM_{s in M} w(s)) / (SUM_{s in R} w(s))',
    '4.  return SGM',
    '',
    '    Equation:  SGM = ( sum_{s in M} w_s ) / ( sum_{s in R} w_s )',
    '    Time complexity: O(|R|)',
    '    Missing-evidence contract: absent R or U returns None, never max difficulty.',
]

ALGORITHM_3_LINES = [
    'Input:  s  = source role identifier',
    '        G  = training-only knowledge graph (MultiDiGraph)',
    '        k  = neighbour count  (accepted: 25)',
    '        alpha = direct-evidence weight  (accepted: 0.91)',
    '        T  = softmax temperature  (accepted: 0.06)',
    'Output: ranked list of (target_role, P_hat) pairs',
    '',
    '1.  Dist(s)  <-  { P(t|s) : TRANSITIONS_TO edges, split = train }',
    '2.  E(s)     <-  embedding vector for role s  (text-embedding-3-large)',
    '3.  N_k(s)   <-  k nearest roles by cosine similarity in ESCO embedding space',
    '4.  for each n in N_k(s):',
    '       sim_n  <-  exp( cos(E(s), E(n)) / T ) / SUM_{m in N_k(s)} exp( cos(E(s), E(m)) / T )',
    '5.  Neighbour prior:  q_s(t) = SUM_{n in N_k(s)} sim_n * P(t|n)',
    '6.  Hybrid score:     P_hat(t|s) = alpha * P(t|s) + (1 - alpha) * q_s(t)',
    '7.  return roles ranked by P_hat(t|s) descending',
    '',
    '    Coverage: roles with no direct evidence (P(t|s) = 0) receive a smoothed',
    '    score from their semantically nearest neighbours.',
    '    Evidence type: "semantic_transition_backoff" for smoothed-only candidates.',
]

ALGORITHM_2_LINES = [
    'Input:  r_s = source role,  r_t = target role',
    '        U   = owned skills,  G = graph,  w = IDF map,  calibration',
    'Output: TES in [0, 1], effort_band in {Low, Moderate, High}',
    '',
    '1.  SGM  <-  Algorithm 1(U, R_t, w)            {skill gap magnitude}',
    '2.  DD   <-  1 - min(common_digits, depth) / depth',
    '             where depth = min(4, max(|isco_s|, |isco_t|))',
    '             {hierarchical ISCO occupational distance}',
    '3.  ES   <-  min(1, P(t|s) * log2(1 + count(s,t)))',
    '             if smoother only: ES = smoother_score * 0.5',
    '             {empirical transition support}',
    '4.  TF   <-  (SUM_{s in shared} w(s)) / (SUM_{s in R_t} w(s))',
    '             {IDF-weighted transferability of owned skills}',
    '5.  Let W = {(w1=0.35, SGM), (w2=0.15, DD), (w3=0.25, 1-ES), (w4=0.25, 1-TF)}',
    '    Remove components with None evidence',
    '    Renormalize: W_norm_i = w_i / SUM_j w_j  over available components',
    '6.  TES  <-  SUM_i  W_norm_i * v_i            (clamped to [0, 1])',
    '7.  band <-  calibration.band(TES)',
    '             default thresholds: Low [0, 0.3), Moderate [0.3, 0.6), High [0.6, 1]',
    '8.  return TES, band',
    '',
    '    Default weights: w1=0.35 (skill gap), w2=0.15 (domain), ',
    '    w3=0.25 (empirical), w4=0.25 (transferability).',
    '    Missing-evidence safety: unavailable components are renormalised out.',
]

LP_OFFLINE_PARA = (
    "Two offline experiments subsequently explored improved ranking approaches beyond the "
    "embedding smoother. A second-order transition ranker uses the previous role in the "
    "user's career history as additional context, computing "
    "P(t|p,s) = (c_{pst} + alpha*P(t|s)) / (N_{ps} + alpha) "
    "and blending with the one-step distribution: "
    "S(t) = (1 - lambda)*P(t|s) + lambda*P(t|p,s). "
    "On the held-out test split it achieved Hits@10 = 0.5291 and MRR = 0.2784, "
    "improvements of +0.028 and +0.019 over the direct baseline, validated by a "
    "pre-registered parameter search on the validation split only. "
    "A causal Transformer with a learned occupation-ID residual, pretrained on JobHop v2 "
    "external sequences and fine-tuned on Karrierewege training trajectories, achieved "
    "Hits@10 = 0.5648 and MRR = 0.3134 (seed 41, frozen test, 122,918 prefixes, "
    "full 3,039 candidate set). Paired person-bootstrap 95 per cent confidence intervals "
    "exclude zero for the Hits@10 improvement (+0.059, CI [0.057, 0.061]) and MRR "
    "improvement (+0.052, CI [0.050, 0.053]) relative to the embedding smoother. "
    "However, training the Transformer requires GPU compute and cloud storage not "
    "available within the current project budget; deployment is therefore deferred. "
    "SEQUENTIAL_RANKING_ENABLED remains false in the production configuration, and "
    "the embedding smoother remains the authoritative transition ranker. The low absolute "
    "metric values across all methods reflect the evaluation protocol: all 3,039 live "
    "ESCO v1.2.1 occupations are candidates with no filtering, which mirrors the "
    "realistic deployment setting but makes the task inherently harder than filtered "
    "or sampled-negative benchmarks (Sun et al., 2020)."
)

O5_ADDENDUM = (
    " Offline experiments subsequently improved held-out ranking: a second-order "
    "trajectory ranker achieved Hits@10 = 0.5291 and MRR = 0.2784, while a causal "
    "Transformer fine-tuned on Karrierewege training sequences achieved Hits@10 = 0.5648 "
    "and MRR = 0.3134 (seed 41, frozen test). The Transformer requires cloud GPU training "
    "and its deployment is deferred pending infrastructure; the link predictor and "
    "embedding smoother remain production components."
)

RQ3_ADDENDUM = (
    " The second-order ranker (Section 6.5) also achieves full source-role coverage by "
    "construction and improves Hits@10 to 0.5291 using trajectory context, while a causal "
    "Transformer further improves to 0.5648. The absolute metric ceiling is partly "
    "attributable to the difficulty of the evaluation: no candidate filtering is applied, "
    "and Karrierewege is an observational dataset from the German labour market, so "
    "missing held-out destinations contribute zero credit and geographic bias may "
    "affect generalisation (see Section 7.5)."
)


ABSTRACT_OLD = (
    "On the held-out Karrierewege test split the embedding-smoothed pipeline achieves "
    "Hits@5 = 0.3723, Hits@10 = 0.5059, and MRR = 0.2618, compared with a direct-edge "
    "baseline of Hits@5 = 0.3702. More importantly, source-role coverage rises from "
    "0.7389 to 1.0000, demonstrating that semantic smoothing extends transition evidence "
    "to previously unsupported source roles while maintaining ranking quality. "
    "The link prediction classifier achieves AUC = 0.9344 on five-fold cross-validation; "
    "standalone held-out ranking (Hits@5 = 0.0274) confirms that classification accuracy "
    "does not translate directly to ranking quality, and that link prediction is best used "
    "as labeled missing-edge backfill. These results demonstrate that grounding career "
    "recommendations in empirical trajectory data and deterministic knowledge-graph "
    "evidence produces traceable, auditable guidance."
)

ABSTRACT_NEW = (
    "On the held-out Karrierewege test split the embedding-smoothed pipeline achieves "
    "Hits@5 = 0.3723, Hits@10 = 0.5059, and MRR = 0.2618, compared with a direct-edge "
    "baseline of Hits@5 = 0.3702. Source-role coverage rises from 0.7389 to 1.0000, "
    "demonstrating that semantic smoothing extends transition evidence to previously "
    "unsupported source roles while maintaining ranking quality. "
    "Two additional offline experiments produced further improvements: a second-order "
    "trajectory ranker using career-history context achieved Hits@10 = 0.5291 and "
    "MRR = 0.2784 on the same held-out split, while a causal Transformer pre-trained on "
    "external job sequences and fine-tuned on Karrierewege training data achieved "
    "Hits@10 = 0.5648 and MRR = 0.3134 (seed 41, frozen test, 122,918 prefixes). "
    "Online deployment of the Transformer is not feasible within the current project "
    "because training requires GPU compute and cloud storage beyond the available "
    "infrastructure; the embedding smoother therefore remains the production ranker. "
    "The link prediction classifier achieves AUC = 0.9344 on five-fold cross-validation; "
    "standalone held-out ranking (Hits@5 = 0.0274) confirms that classification accuracy "
    "does not translate directly to ranking quality, and that link prediction is best used "
    "as labelled missing-edge coverage backfill. These results demonstrate that grounding "
    "career recommendations in empirical trajectory data and deterministic knowledge-graph "
    "evidence produces traceable, auditable guidance."
)


def _apply_changes(doc):
    """Apply all supervisor-requested changes to doc in-place."""
    figs = FIGS_DIR
    ui   = UI_DIR

    # ── Abstract: add offline metrics ────────────────────────────────────────
    p_abs = _find_para(doc, 'On the held-out Karrierewege test split the embedding-smoothed pipeline achieves')
    if p_abs:
        _replace_text_in_para(p_abs, ABSTRACT_OLD, ABSTRACT_NEW)
        print('  Updated abstract with offline metrics.')

    # ── 6. Architecture block diagram (replace Figure 4.1) ───────────────────
    p219 = _find_para(doc, 'Figure 4.1 shows the control flow as an activity diagram')
    if p219:
        _replace_text_in_para(p219,
            'Figure 4.1 shows the control flow as an activity diagram.',
            'Figure 4.1 shows the overall system architecture as a block diagram '
            'illustrating the three-tier design: the React SPA presentation layer, '
            'the Flask API and LangGraph pipeline logic tier, and the cloud data tier '
            '(Neo4j AuraDB, Qdrant Cloud, Azure OpenAI).')
        print('  Updated Figure 4.1 reference text.')

    p220 = None
    for p in doc.paragraphs:
        from docx.oxml.ns import qn as _qn
        if p._element.findall('.//' + _qn('a:blip')):
            p220 = p
            break
    if p220:
        arch_img = os.path.join(figs, 'architecture_block.png')
        if os.path.exists(arch_img):
            _replace_inline_picture(p220, doc, arch_img, width_in=5.8)
            print('  Replaced Figure 4.1 image with architecture block diagram.')

    p221 = _find_para(doc, 'Figure 4.1: Inference pipeline activity diagram')
    if p221:
        _replace_text_in_para(p221,
            'Figure 4.1: Inference pipeline activity diagram.',
            'Figure 4.1: GraphRAG Career Advisor — System Architecture. '
            'The presentation tier (React SPA) communicates with the Flask API gateway. '
            'The logic tier comprises the 7-step classic pipeline and the optional '
            '12-node LangGraph orchestration layer. The data tier provides the '
            'knowledge graph (Neo4j AuraDB), role vectors (Qdrant Cloud), and '
            'language model services (Azure OpenAI).')
        print('  Updated Figure 4.1 caption.')

    # ── 7a. Use case diagram (after Section 3.3) ─────────────────────────────
    p_uc = _find_para(doc, 'UC3: Exploratory browsing without a stated goal')
    if p_uc:
        uc_img = os.path.join(figs, 'use_case_diagram.png')
        if os.path.exists(uc_img):
            last = _insert_picture_after(doc, p_uc, uc_img, width_in=5.5,
                caption='Figure 3.1: Use Case Diagram — three actor types and seven use cases.')
            print('  Inserted use case diagram after UC3.')

    # ── 8a. Skill-Gap algorithm (after Section 4.4.2) ────────────────────────
    p_sgr = _find_para(doc, 'The final shortlist orders roles by accessibility descending')
    if p_sgr:
        last = _insert_algorithm(doc, p_sgr,
            'Algorithm 1: IDF-Weighted Skill-Gap Calculation  (src/skill_gap.py)',
            ALGORITHM_1_LINES)
        print('  Inserted Algorithm 1 (Skill-Gap) after 4.4.2.')

    # ── 8b. Embedding-Smoothed algorithm (after Section 4.4.3) ──────────────
    p_smr = _find_para(doc, "The embedding smoother's principal contribution is coverage")
    if p_smr:
        last = _insert_algorithm(doc, p_smr,
            'Algorithm 3: Embedding-Smoothed Transition Inference  (src/transition_embedding.py)',
            ALGORITHM_3_LINES)
        print('  Inserted Algorithm 3 (Embedding-Smoother) after 4.4.3.')

    # ── 8c. TES algorithm (after Section 4.4.4) ──────────────────────────────
    p_tesr = _find_para(doc, 'The final score is clamped to [0.0, 1.0] and assigned')
    if p_tesr:
        last = _insert_algorithm(doc, p_tesr,
            'Algorithm 2: Transition Effort Score (TES)  (src/transition_effort.py)',
            ALGORITHM_2_LINES)
        print('  Inserted Algorithm 2 (TES) after 4.4.4.')

    # ── 7b. KG statistics chart (after 5.2 last para on enrichment) ──────────
    p_kg = _find_para(doc, 'KG attribute enrichment (src/kg_enrichment.py) adds IDF weights')
    if p_kg:
        kg_img = os.path.join(figs, 'kg_statistics.png')
        if os.path.exists(kg_img):
            last = _insert_picture_after(doc, p_kg, kg_img, width_in=5.8,
                caption='Figure 5.1: Knowledge Graph statistics — node type counts (left) '
                        'and relationship type counts on a log scale (right), validated AuraDB build '
                        '(19,241 nodes, 240,906 relationships).')
            print('  Inserted KG statistics chart after 5.2.')

    # ── 7c. UI screenshots (after 5.7 Source Code) ───────────────────────────
    p_src = _find_para(doc, 'The complete source code is available at https://github.com')
    if p_src:
        home_img  = os.path.join(ui, 'home-desktop.png')
        graph_img = os.path.join(ui, 'graph-desktop.png')
        if os.path.exists(home_img):
            last = _insert_picture_after(doc, p_src, home_img, width_in=5.5,
                caption='Figure 5.2: Career Advisor main interface (desktop view) — '
                        'welcome state with composer and sidebar status panel.')
            if os.path.exists(graph_img):
                _insert_picture_after(doc, last, graph_img, width_in=5.5,
                    caption='Figure 5.3: Knowledge Graph Viewer (/graph route) — '
                            'Cytoscape.js canvas with sampled roles, skills, and transition edges.')
            print('  Inserted UI screenshots after 5.7.')

    # ── 7d. Metrics comparison chart (after 6.4 last para) ───────────────────
    p_eval = _find_para(doc, 'Smoothed-only source roles are presented as semantic-transition-backoff')
    if p_eval:
        metrics_img  = os.path.join(figs, 'metrics_comparison.png')
        coverage_img = os.path.join(figs, 'coverage_improvement.png')
        if os.path.exists(metrics_img):
            last = _insert_picture_after(doc, p_eval, metrics_img, width_in=5.8,
                caption='Figure 6.2: Held-out transition ranking performance — five metrics across '
                        'four methods (Karrierewege test split, 3,039 ESCO candidates, no filtering). '
                        'Dotted lines show direct-baseline values for comparison.')
            if os.path.exists(coverage_img):
                _insert_picture_after(doc, last, coverage_img, width_in=4.5,
                    caption='Figure 6.3: Source-role coverage improvement. Only the direct-transitions '
                            'baseline leaves 26.1 per cent of source roles without ranked evidence; '
                            'all smoothed and trajectory-based methods achieve full coverage.')
            print('  Inserted metrics comparison and coverage charts after 6.4.')

    # ── 7e. LP charts (after 6.5) ─────────────────────────────────────────────
    p_lp_sec = _find_para(doc, 'In standalone held-out ranking, however, the classifier achiev')
    if p_lp_sec:
        lp_gap_img = os.path.join(figs, 'lp_cv_vs_ranking.png')
        lp_fi_img  = os.path.join(figs, 'lp_feature_importance.png')
        if os.path.exists(lp_gap_img):
            last = _insert_picture_after(doc, p_lp_sec, lp_gap_img, width_in=5.8,
                caption='Figure 6.4: Link prediction — 5-fold CV classification quality (left) '
                        'versus standalone held-out ranking performance (right). The high AUC '
                        'confirms structural feature quality; the low ranking score reflects '
                        'the classifier\'s role as a coverage backfill, not a primary ranker.')
            if os.path.exists(lp_fi_img):
                _insert_picture_after(doc, last, lp_fi_img, width_in=5.0,
                    caption='Figure 6.5: LightGBM link predictor — feature importances by total '
                            'split gain. Neighbour Transition Evidence and Embedding Cosine '
                            'Similarity are the dominant features, confirming that structural '
                            'proximity drives prediction quality.')
            print('  Inserted LP charts after 6.5.')

    # ── 5. LP offline improvement paragraph (appended to 6.5 section) ────────
    p_lp_end = _find_para(doc, 'In standalone held-out ranking, however, the classifier achiev')
    if p_lp_end:
        _insert_after(doc, p_lp_end, LP_OFFLINE_PARA)
        print('  Inserted LP offline improvement paragraph.')

    # ── 5. Update O5 paragraph in 7.1 ────────────────────────────────────────
    p_o5 = _find_para(doc, "O5 illustrates an important distinction: the link predictor")
    if p_o5:
        full = ''.join(r.text for r in p_o5.runs)
        # Append addendum at the end
        if O5_ADDENDUM[:30] not in full:
            if p_o5.runs:
                p_o5.runs[-1].text += O5_ADDENDUM
            else:
                p_o5.add_run(O5_ADDENDUM)
            print('  Updated O5 paragraph with offline improvement mention.')

    # ── 5. Update RQ3 paragraph in 7.2 ───────────────────────────────────────
    p_rq3 = _find_para(doc, 'RQ3: What is the contribution of embedding-smoothed inference')
    if p_rq3:
        full = ''.join(r.text for r in p_rq3.runs)
        if RQ3_ADDENDUM[:30] not in full:
            if p_rq3.runs:
                p_rq3.runs[-1].text += RQ3_ADDENDUM
            else:
                p_rq3.add_run(RQ3_ADDENDUM)
            print('  Updated RQ3 paragraph with offline details.')

    return doc


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────

def main():
    print('=== GraphRAG Thesis Updater ===')
    print(f'Input:  {INPUT_DOCX}')
    print(f'Output: {OUTPUT_DOCX}')

    # 1. Generate figures
    print('\n[1/3] Generating figures ...')
    _gen_figures()

    # 2. Load docx
    print('\n[2/3] Loading thesis ...')
    if not os.path.exists(INPUT_DOCX):
        print(f'ERROR: {INPUT_DOCX} not found.')
        sys.exit(1)
    doc = Document(INPUT_DOCX)
    print(f'  Paragraphs: {len(doc.paragraphs)}')

    # 3. Apply changes
    print('\n[3/3] Applying changes ...')
    doc = _apply_changes(doc)

    # 4. Save
    doc.save(OUTPUT_DOCX)
    print(f'\n✓  Saved to {OUTPUT_DOCX}')
    print(f'   Paragraphs after edits: {len(doc.paragraphs)}')


if __name__ == '__main__':
    main()
