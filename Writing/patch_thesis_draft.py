#!/usr/bin/env python3
"""
patch_thesis_draft.py
Patches Writing/Thesis_draft.docx IN-PLACE:
  1. Fix figure numbering in captions (6.1→3.1, etc.)
  2. Regenerate ALL matplotlib figures WITHOUT "Figure N:" in their titles
  3. Replace all embedded chart images in the docx with the corrected versions
  4. Add Figure 6.5: Ranking ablation chart (Section 6.6)
  5. Add Figure 7.1: System capability comparison (Section 7.4)

Reads and writes Thesis_draft.docx directly — no generation chain scripts used.
"""

import os, sys, json, shutil

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
DRAFT     = os.path.join(BASE_DIR, 'Thesis_draft.docx')
FIGS_DIR  = os.path.join(BASE_DIR, 'figures')
ARTIFACTS = os.path.join(BASE_DIR, '..', 'artifacts')
UI_DIR    = os.path.join(ARTIFACTS, 'ui-final')

C = {
    'direct':  '#1a3a5c', 'smoother': '#2e86c1',
    'second':  '#28b463', 'causal':   '#e74c3c',
    'accent':  '#f39c12', 'lp':       '#8e44ad',
    'bg':      '#f8f9fa', 'grid':     '#dee2e6',
    'teal':    '#117a65', 'gray':     '#7f8c8d',
    'navy':    '#154360',
}
plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 11,
    'axes.titlesize': 11, 'axes.labelsize': 10,
    'xtick.labelsize': 9,  'ytick.labelsize': 9,
})


# ─────────────────────────────────────────────────────────────────────────────
# ALL figure generators — NO "Figure N:" prefix in any title
# ─────────────────────────────────────────────────────────────────────────────

def gen_architecture(force=True):
    out = os.path.join(FIGS_DIR, 'architecture_block.png')
    if not force and os.path.exists(out):
        return out
    from matplotlib.patches import FancyBboxPatch
    fig, ax = plt.subplots(figsize=(14, 8))
    ax.set_xlim(0, 14); ax.set_ylim(0, 8); ax.axis('off')
    ax.set_facecolor(C['bg']); fig.patch.set_facecolor(C['bg'])

    def box(x, y, w, h, label, sub='', color='#1a3a5c', fs=10):
        r = FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.1',
                           facecolor=color, edgecolor='#333', linewidth=1.0, alpha=0.88)
        ax.add_patch(r)
        ax.text(x+w/2, y+h/2+(0.15 if sub else 0), label,
                ha='center', va='center', fontsize=fs, color='white', fontweight='bold')
        if sub:
            ax.text(x+w/2, y+h/2-0.28, sub,
                    ha='center', va='center', fontsize=8, color='#dce', style='italic')

    ax.text(0.7, 7.2, 'User', ha='center', fontsize=12, fontweight='bold', color='#333')
    ax.annotate('', xy=(0.7, 6.6), xytext=(0.7, 7.0),
                arrowprops=dict(arrowstyle='->', color='#444', lw=1.5))
    box(0.1, 5.5, 1.2, 1.0, 'React SPA', 'Vite + Tailwind v4', '#117a65', 9)
    ax.annotate('', xy=(0.7, 5.5), xytext=(0.7, 4.35),
                arrowprops=dict(arrowstyle='->', color='#444', lw=1.5))
    box(0.1, 3.1, 2.5, 1.2, 'Flask API Gateway', 'port 8001', '#1a3a5c', 9)
    ax.annotate('', xy=(4.1, 3.7), xytext=(2.6, 3.7),
                arrowprops=dict(arrowstyle='<->', color='#444', lw=1.5))
    box(4.1, 2.0, 5.8, 3.5,
        'LangGraph 12-node Pipeline',
        'Intent→Retrieve→Rank→Qualify\nTraverse→Effort→Skill Gap→Courses\nLearning Plan→Generate→Faithfulness→Explain',
        '#154360', 8)
    box(10.3, 6.0, 3.5, 1.4, 'Neo4j AuraDB', '19,241 nodes | 240,906 rels', '#1b4f72', 9)
    box(10.3, 4.2, 3.5, 1.4, 'Qdrant Cloud', '3,932 role vectors | 3,072 dims', '#1b4f72', 9)
    box(10.3, 2.4, 3.5, 1.4, 'Azure OpenAI', 'embed + chat + rerank', '#1b4f72', 9)
    ax.annotate('', xy=(10.3, 6.7), xytext=(2.6, 4.1),
                arrowprops=dict(arrowstyle='<->', color='#777', lw=1.2))
    ax.annotate('', xy=(10.3, 5.0), xytext=(2.6, 3.7),
                arrowprops=dict(arrowstyle='<->', color='#777', lw=1.2))
    ax.annotate('', xy=(10.3, 3.1), xytext=(2.6, 3.3),
                arrowprops=dict(arrowstyle='<->', color='#777', lw=1.2))

    for lbl, xy in [('graph', (6.1, 5.2)), ('vectors', (6.1, 4.2)), ('LLM', (6.1, 3.0))]:
        ax.text(*xy, lbl, fontsize=8, color='#555', ha='center')

    ax.set_title('GraphRAG Career Advisor — System Architecture (Three-Tier)',
                 fontsize=13, fontweight='bold', pad=12, color='#222')
    plt.tight_layout()
    fig.savefig(out, dpi=300, bbox_inches='tight')
    plt.close(fig)
    return out


def gen_metrics_comparison(force=True):
    out = os.path.join(FIGS_DIR, 'metrics_comparison.png')
    if not force and os.path.exists(out):
        return out

    def _load(path, keys):
        with open(path) as f: d = json.load(f)
        for k in keys: d = d[k]
        return d

    d_dir = _load(os.path.join(ARTIFACTS,'karrierewege','evaluation.json'),
                  ['splits','test','metrics'])
    d_smo = _load(os.path.join(ARTIFACTS,'karrierewege','embedding_transition_fine_evaluation.json'),
                  ['test','hybrid'])
    d_2nd = _load(os.path.join(ARTIFACTS,'karrierewege','variable_order_evaluation.json'),
                  ['test','selected'])
    causal = dict(hits_at_1=0.194219, hits_at_3=0.351234,
                  hits_at_5=0.435648, hits_at_10=0.564807, mrr=0.313438)

    metrics = ['Hits@1','Hits@3','Hits@5','Hits@10','MRR']
    m_keys  = ['hits_at_1','hits_at_3','hits_at_5','hits_at_10','mrr']
    methods = ['Direct','Embedding\nSmoother','Second-order','Causal\nTransformer']
    colors  = [C['direct'],C['smoother'],C['second'],C['causal']]
    data    = [[d_dir.get(k,0) for k in m_keys],
               [d_smo.get(k,0) for k in m_keys],
               [d_2nd.get(k,0) for k in m_keys],
               [causal[k]      for k in m_keys]]

    x = np.arange(len(metrics)); w = 0.18
    fig, ax = plt.subplots(figsize=(12,6))
    fig.patch.set_facecolor(C['bg']); ax.set_facecolor(C['bg'])
    for i,(method,color,vals) in enumerate(zip(methods,colors,data)):
        bars = ax.bar(x+(i-1.5)*w, vals, w, label=method, color=color, alpha=0.88)
        for bar,v in zip(bars,vals):
            ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.004,
                    f'{v:.3f}', ha='center', va='bottom', fontsize=7, color='#333')
    ax.set_xlabel('Evaluation Metric'); ax.set_ylabel('Score')
    ax.set_title('Held-out Transition Ranking Performance\n'
                 '(Karrierewege test split, 3,039 ESCO candidates, no filtering)',
                 fontweight='bold')
    ax.set_xticks(x); ax.set_xticklabels(metrics)
    ax.yaxis.grid(True, color=C['grid'], alpha=0.6, linestyle='--'); ax.set_axisbelow(True)
    ax.legend(loc='upper left', fontsize=9); ax.set_ylim(0, 0.70)
    plt.tight_layout()
    fig.savefig(out, dpi=300, bbox_inches='tight')
    plt.close(fig)
    return out


def gen_lp_cv_vs_ranking(force=True):
    out = os.path.join(FIGS_DIR, 'lp_cv_vs_ranking.png')
    if not force and os.path.exists(out):
        return out
    with open(os.path.join(ARTIFACTS,'link_prediction','evaluation_report.json')) as f:
        lp = json.load(f)
    auc = lp.get('cv_auc_mean') or lp.get('cross_validation',{}).get('mean_auc', 0.9344)
    ap  = lp.get('cv_ap_mean')  or lp.get('cross_validation',{}).get('mean_ap',  0.8186)

    fig,(ax1,ax2) = plt.subplots(1,2,figsize=(12,5))
    fig.patch.set_facecolor(C['bg'])
    for ax in (ax1,ax2):
        ax.set_facecolor(C['bg'])
        ax.yaxis.grid(True,color=C['grid'],alpha=0.6,linestyle='--')
        ax.set_axisbelow(True); ax.set_ylim(0,1.05)

    for bar,v in zip(ax1.bar(['AUC\n(5-fold CV)','Avg. Precision\n(5-fold CV)'],
                              [auc,ap], color=C['lp'], alpha=0.85, width=0.4),
                     [auc,ap]):
        ax1.text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.01,
                 f'{v:.4f}', ha='center', va='bottom', fontsize=11, fontweight='bold')
    ax1.set_title('(a) Classification Quality\n(sampled negatives, 5-fold CV)', fontweight='bold')
    ax1.set_ylabel('Score')

    for bar,v in zip(ax2.bar(['Hits@5\n(held-out)','Hits@10\n(held-out)','MRR\n(held-out)'],
                              [0.0274,0.0447,0.0182], color=C['accent'], alpha=0.85, width=0.4),
                     [0.0274,0.0447,0.0182]):
        ax2.text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.005,
                 f'{v:.4f}', ha='center', va='bottom', fontsize=11, fontweight='bold')
    ax2.set_title('(b) Standalone Held-out Ranking\n(3,039 candidates, no filtering)',
                  fontweight='bold')
    ax2.text(0.5, 0.05,
             'High AUC ≠ strong ranking\nLP used for coverage backfill',
             transform=ax2.transAxes, ha='center', fontsize=9,
             style='italic', color='#555',
             bbox=dict(facecolor='white', alpha=0.7, boxstyle='round,pad=0.3'))

    fig.suptitle('Link Prediction — Classification Quality vs. Held-out Ranking Performance',
                 fontsize=12, fontweight='bold', y=1.01)
    plt.tight_layout()
    fig.savefig(out, dpi=300, bbox_inches='tight')
    plt.close(fig)
    return out


def gen_lp_feature_importance(force=True):
    out = os.path.join(FIGS_DIR, 'lp_feature_importance.png')
    if not force and os.path.exists(out):
        return out
    with open(os.path.join(ARTIFACTS,'link_prediction','evaluation_report.json')) as f:
        lp = json.load(f)
    fi    = lp.get('feature_importance') or lp.get('feature_importances') or {}
    names = list(fi.keys()); gains = [fi[n] for n in names]
    order = sorted(range(len(gains)), key=lambda i: gains[i])
    names = [names[i].replace('_',' ').title() for i in order]
    gains = [gains[i] for i in order]

    fig, ax = plt.subplots(figsize=(10,5))
    fig.patch.set_facecolor(C['bg']); ax.set_facecolor(C['bg'])
    bars = ax.barh(names, gains, color=C['lp'], alpha=0.82)
    for i,bar in enumerate(bars):
        bars[i].set_alpha(0.4 + 0.6*i/max(len(gains)-1,1))
        ax.text(bar.get_width()+max(gains)*0.01,
                bar.get_y()+bar.get_height()/2,
                f'{bar.get_width():,.0f}', va='center', fontsize=9)
    ax.set_xlabel('Feature Gain (total split gain)')
    ax.set_title('LightGBM Link Predictor — Feature Importances by Gain', fontweight='bold')
    ax.xaxis.grid(True, color=C['grid'], alpha=0.6, linestyle='--'); ax.set_axisbelow(True)
    plt.tight_layout()
    fig.savefig(out, dpi=300, bbox_inches='tight')
    plt.close(fig)
    return out


def gen_kg_statistics(force=True):
    out = os.path.join(FIGS_DIR, 'kg_statistics.png')
    if not force and os.path.exists(out):
        return out
    node_types = {'Role':3932,'Skill':13939,'Element':95,'ISCO Group':619,
                  'Skill Group':640,'Qualification':12,'Job Zone':4}
    rel_types  = {'REQUIRES':155490,'TRANSITIONS_TO':18907,'SAME_ISCO_GROUP':12634,
                  'BROADER_THAN':24467,'NARROWER_THAN':24467,'BELONGS_TO':3039,
                  'SIMILAR_TO':132,'QUAL_REQUIRES':877,'IN_JOB_ZONE':893}

    fig,(ax1,ax2) = plt.subplots(1,2,figsize=(14,5))
    fig.patch.set_facecolor(C['bg'])
    for ax in (ax1,ax2): ax.set_facecolor(C['bg'])

    n_l = list(node_types.keys()); n_v = list(node_types.values())
    oi = sorted(range(len(n_v)), key=lambda i: n_v[i])
    bars = ax1.barh([n_l[i] for i in oi], [n_v[i] for i in oi], color=C['direct'], alpha=0.82)
    for bar in bars:
        ax1.text(bar.get_width()+50, bar.get_y()+bar.get_height()/2,
                 f'{bar.get_width():,}', va='center', fontsize=9)
    ax1.set_xlabel('Node Count'); ax1.set_title('(a) Node Types', fontweight='bold')
    ax1.xaxis.grid(True, color=C['grid'], alpha=0.5, linestyle='--'); ax1.set_axisbelow(True)

    r_l = list(rel_types.keys()); r_v = list(rel_types.values())
    oi2 = sorted(range(len(r_v)), key=lambda i: r_v[i])
    bars2 = ax2.barh([r_l[i] for i in oi2], [r_v[i] for i in oi2], color=C['smoother'], alpha=0.82)
    for bar in bars2:
        ax2.text(bar.get_width()*1.02, bar.get_y()+bar.get_height()/2,
                 f'{bar.get_width():,}', va='center', fontsize=8)
    ax2.set_xlabel('Relationship Count (log scale)')
    ax2.set_title('(b) Relationship Types', fontweight='bold')
    ax2.set_xscale('log')
    ax2.xaxis.grid(True, color=C['grid'], alpha=0.5, linestyle='--'); ax2.set_axisbelow(True)

    fig.suptitle('Knowledge Graph Statistics — Validated AuraDB Build\n'
                 '(19,241 nodes | 240,906 relationships)',
                 fontsize=11, fontweight='bold')
    plt.tight_layout()
    fig.savefig(out, dpi=300, bbox_inches='tight')
    plt.close(fig)
    return out


def gen_use_case(force=True):
    out = os.path.join(FIGS_DIR, 'use_case_diagram.png')
    if not force and os.path.exists(out):
        return out
    from matplotlib.patches import Rectangle, Ellipse
    fig, ax = plt.subplots(figsize=(13, 7))
    ax.set_xlim(0, 13); ax.set_ylim(0, 7); ax.axis('off')
    ax.set_facecolor('#f0f4f8'); fig.patch.set_facecolor('#f0f4f8')

    sys_box = Rectangle((2.8, 0.3), 7.5, 6.2, linewidth=2,
                         edgecolor='#2c3e50', facecolor='white', alpha=0.6)
    ax.add_patch(sys_box)
    ax.text(7.05, 6.35, 'GraphRAG Career Advisor', ha='center', fontsize=10,
            fontweight='bold', color='#2c3e50')

    def actor(x, y, name):
        ax.plot(x, y+0.55, 'o', ms=16, color='#566573', mfc='#aab7b8')
        ax.plot([x,x],[y+0.25,y+0.05], color='#566573', lw=2)
        ax.plot([x-0.25,x+0.25],[y+0.35,y+0.35], color='#566573', lw=2)
        ax.plot([x,x-0.2],[y+0.05,y-0.18], color='#566573', lw=2)
        ax.plot([x,x+0.2],[y+0.05,y-0.18], color='#566573', lw=2)
        ax.text(x, y-0.38, name, ha='center', fontsize=9,
                fontweight='bold', color='#2c3e50')

    def uc(x, y, text, color='#2980b9'):
        e = Ellipse((x,y), width=2.6, height=0.55,
                    facecolor=color, edgecolor='#1a5276', linewidth=1.0, alpha=0.82)
        ax.add_patch(e)
        ax.text(x, y, text, ha='center', va='center',
                fontsize=8, color='white', fontweight='bold')

    actor(1.4, 4.5, 'Student')
    actor(1.4, 1.8, 'Professional')
    actor(11.6, 4.5, 'System\nAdministrator')

    uc(6.0, 5.7, 'Submit career query')
    uc(6.0, 4.8, 'Receive role recommendations')
    uc(6.0, 3.9, 'View skill gap analysis')
    uc(6.0, 3.0, 'Explore knowledge graph')
    uc(6.0, 2.1, 'View learning roadmap')
    uc(8.8, 5.0, 'Rebuild knowledge graph', color='#117a65')
    uc(8.8, 4.0, 'Monitor API status',       color='#117a65')

    for uy in [5.7,4.8,3.9,3.0,2.1]:
        ax.plot([1.9,2.8],[4.7,uy], color='#555', lw=1.0, alpha=0.7)
        ax.plot([1.9,2.8],[2.0,uy], color='#555', lw=1.0, alpha=0.7)
    for ux,uy in [(8.8,5.0),(8.8,4.0)]:
        ax.plot([11.1,ux+1.3],[4.7,uy], color='#555', lw=1.0, alpha=0.7)

    ax.set_title('Use Case Diagram — GraphRAG Career Advisor',
                 fontsize=12, fontweight='bold', pad=10, color='#2c3e50')
    plt.tight_layout()
    fig.savefig(out, dpi=300, bbox_inches='tight')
    plt.close(fig)
    return out


def gen_coverage_improvement(force=True):
    out = os.path.join(FIGS_DIR, 'coverage_improvement.png')
    if not force and os.path.exists(out):
        return out
    with open(os.path.join(ARTIFACTS,'karrierewege','evaluation.json')) as f:
        d = json.load(f)
    direct_cov = d['splits']['test']['metrics'].get('source_role_coverage', 0.7389)
    methods  = ['Direct\nTransitions','Embedding\nSmoother',
                'Second-order\nRanker','Causal\nTransformer']
    covs     = [direct_cov, 1.0, 1.0, 1.0]
    colors_c = [C['direct'],C['smoother'],C['second'],C['causal']]

    fig, ax = plt.subplots(figsize=(8,5))
    fig.patch.set_facecolor(C['bg']); ax.set_facecolor(C['bg'])
    bars = ax.bar(methods, covs, color=colors_c, alpha=0.85, width=0.5)
    for bar,v in zip(bars,covs):
        ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.008,
                f'{v:.4f}', ha='center', va='bottom', fontsize=11, fontweight='bold')
    ax.axhline(y=1.0, color='#e74c3c', linestyle='--', linewidth=1.5,
               label='Full coverage (1.0000)')
    ax.set_ylabel('Source-Role Coverage'); ax.set_ylim(0,1.15)
    ax.set_title('Source-Role Coverage Improvement Across Methods\n'
                 '(Karrierewege test split)', fontweight='bold')
    ax.yaxis.grid(True, color=C['grid'], alpha=0.6, linestyle='--'); ax.set_axisbelow(True)
    ax.legend(fontsize=9)
    plt.tight_layout()
    fig.savefig(out, dpi=300, bbox_inches='tight')
    plt.close(fig)
    return out


def gen_ablation(force=True):
    out = os.path.join(FIGS_DIR, 'ranking_ablation.png')
    if not force and os.path.exists(out):
        return out
    with open(os.path.join(ARTIFACTS,'karrierewege','ranking_ablation.json')) as f:
        data = json.load(f)
    cases = data.get('results', [])
    lmap  = {'professional_data':'Data\nAnalyst',
             'professional_software':'Software\nDeveloper',
             'professional_project':'Project\nManager',
             'student_computing':'CS\nStudent'}
    labels=[]; inv=[]; cands=[]; supp=[]
    for c in cases:
        m = c.get('metrics',{})
        labels.append(lmap.get(c['id'],c['id']))
        inv.append(m.get('accessibility_inversions_removed',0))
        cands.append(m.get('transition_candidates_added',0))
        supp.append(m.get('transition_supported_shortlist_roles',0))

    fig,(ax1,ax2) = plt.subplots(1,2,figsize=(12,5))
    fig.patch.set_facecolor(C['bg'])

    ax1.set_facecolor(C['bg'])
    bars1 = ax1.bar(labels, inv, color=C['teal'], alpha=0.85, width=0.5)
    for bar,v in zip(bars1,inv):
        ax1.text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.05,
                 str(v), ha='center', va='bottom', fontsize=11, fontweight='bold')
    ax1.set_title('(a) Accessibility Inversions Removed\nby Skill-Gap Ordering',fontweight='bold')
    ax1.set_ylabel('Inversions Corrected')
    ax1.set_ylim(0, max(inv)+1.5)
    ax1.yaxis.grid(True,color=C['grid'],alpha=0.6,linestyle='--'); ax1.set_axisbelow(True)
    ax1.text(0.5,-0.18,f'Total: {sum(inv)} inversions removed across 4 queries',
             transform=ax1.transAxes,ha='center',fontsize=9,style='italic',color='#555')

    ax2.set_facecolor(C['bg'])
    bars2 = ax2.bar(labels, cands, color=C['direct'], alpha=0.85, width=0.5)
    for i,(bar,v,s) in enumerate(zip(bars2,cands,supp)):
        ax2.text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.15,
                 str(v), ha='center', va='bottom', fontsize=11, fontweight='bold')
        if s > 0:
            bar.set_edgecolor(C['accent']); bar.set_linewidth(2.5)
            ax2.text(bar.get_x()+bar.get_width()/2, bar.get_height()/2,
                     f'{s} retained', ha='center', va='center',
                     fontsize=8, color='white', fontweight='bold')
    ax2.set_title('(b) Transition Candidates Added\n(orange border = survived reranking)',
                  fontweight='bold')
    ax2.set_ylabel('Candidates Added')
    ax2.set_ylim(0, max(cands)+2)
    ax2.yaxis.grid(True,color=C['grid'],alpha=0.6,linestyle='--'); ax2.set_axisbelow(True)

    fig.suptitle('Ranking Ablation — Four Diagnostic Queries\n'
                 'Semantic-only vs. transition-expanded vs. skill-gap ordered',
                 fontsize=11, fontweight='bold', y=1.02)
    plt.tight_layout()
    fig.savefig(out, dpi=300, bbox_inches='tight')
    plt.close(fig)
    return out


def gen_capability_comparison(force=True):
    out = os.path.join(FIGS_DIR, 'capability_comparison.png')
    if not force and os.path.exists(out):
        return out
    from matplotlib.patches import Patch
    capabilities = [
        'Empirical transition\nedges',
        'Skill-gap-aware\nranking',
        'Embedding-smoothed\ninference',
        'Transition effort\nmetric (TES)',
        'KG link\nprediction',
        'Faithfulness\nverification',
        'Provenance\nexplanations',
    ]
    systems = ['Striebel\net al. (2026)','Nguyen\net al. (2024)',
               'Urdaneta-Ponte\net al. (2021)','This\nSystem']
    support = np.array([
        [0,0,0,1],[0,0,1,1],[0,0,0,1],[0,0,0,1],
        [0,0,0,1],[0,0,0,1],[1,0,0,1],
    ])
    fig, ax = plt.subplots(figsize=(10, 5.5))
    fig.patch.set_facecolor(C['bg']); ax.set_facecolor(C['bg'])
    ax.imshow(support, cmap='RdYlGn', aspect='auto', vmin=0, vmax=1, alpha=0.85)
    ax.set_xticks(range(len(systems))); ax.set_xticklabels(systems, fontsize=9)
    ax.set_yticks(range(len(capabilities))); ax.set_yticklabels(capabilities, fontsize=9)
    for i in range(len(capabilities)):
        for j in range(len(systems)):
            v = support[i,j]
            ax.text(j, i, '✓' if v else '–', ha='center', va='center',
                    fontsize=14, color='white' if v else '#aaa', fontweight='bold')
    totals = support.sum(axis=0)
    for j,t in enumerate(totals):
        ax.text(j, len(capabilities)-0.05, f'{int(t)}/{len(capabilities)}',
                ha='center', va='bottom', fontsize=9, fontweight='bold',
                color=C['teal'] if t==len(capabilities) else C['gray'],
                transform=ax.transData)
    ax.set_xlim(-0.5, len(systems)-0.5)
    ax.set_ylim(-0.5, len(capabilities)-0.5+0.6)
    ax.set_title('System Capability Comparison — Reviewed Literature vs. This System\n'
                 '(green = present; red/dash = not reported in cited work)',
                 fontsize=11, fontweight='bold', pad=10)
    ax.legend(handles=[Patch(facecolor='#4caf50',label='Capability present'),
                       Patch(facecolor='#f44336',label='Not reported')],
              loc='lower right', fontsize=8, framealpha=0.85)
    plt.tight_layout()
    fig.savefig(out, dpi=300, bbox_inches='tight')
    plt.close(fig)
    return out


# ─────────────────────────────────────────────────────────────────────────────
# Docx helpers
# ─────────────────────────────────────────────────────────────────────────────

def _find_para(doc, snippet):
    for p in doc.paragraphs:
        if snippet in p.text:
            return p
    return None


def _replace_caption(doc, old_prefix, new_prefix):
    for p in doc.paragraphs:
        if p.text.strip().startswith(old_prefix):
            full = ''.join(r.text for r in p.runs)
            new_full = new_prefix + full[len(old_prefix):]
            for r in p.runs: r.text = ''
            if p.runs: p.runs[0].text = new_full
            else: p.add_run(new_full)
            print(f'  Renamed caption: {old_prefix!r} → {new_prefix!r}')
            return True
    print(f'  WARNING caption not found: {old_prefix!r}')
    return False


def _replace_image_before_caption(doc, caption_snippet, new_img, width_in=5.5):
    """Find the image paragraph immediately before a caption and replace its picture."""
    paras = doc.paragraphs
    for i, p in enumerate(paras):
        if caption_snippet in p.text and i > 0:
            img_p = paras[i-1]
            blips = img_p._element.findall('.//' + qn('a:blip'))
            if blips:
                # Remove all w:r run children (which contain the drawing)
                p_elem = img_p._element
                for r_elem in list(p_elem.findall(qn('w:r'))):
                    p_elem.remove(r_elem)
                img_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                img_p.add_run().add_picture(new_img, width=Inches(width_in))
                print(f'  Replaced image before: {caption_snippet[:55]!r}')
                return True
    print(f'  WARNING image not found before: {caption_snippet[:55]!r}')
    return False


def _insert_picture_after(doc, ref_para, img_path, width_in=5.5, caption=None):
    pic_p = doc.add_paragraph()
    pic_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pic_p.add_run().add_picture(img_path, width=Inches(width_in))
    ref_para._element.addnext(pic_p._element)
    last = pic_p
    if caption:
        cap_p = doc.add_paragraph()
        cap_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap_run = cap_p.add_run(caption)
        cap_run.italic = True; cap_run.font.size = Pt(9.5)
        pic_p._element.addnext(cap_p._element)
        last = cap_p
    return last


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

def main():
    print('=== Thesis Draft Patcher ===')
    os.makedirs(FIGS_DIR, exist_ok=True)

    # 1. Regenerate ALL matplotlib figures (force=True removes old embedded titles)
    print('\n[1/4] Regenerating all figures without embedded figure numbers ...')
    imgs = {
        'architecture':   gen_architecture(),
        'metrics':        gen_metrics_comparison(),
        'lp_gap':         gen_lp_cv_vs_ranking(),
        'lp_fi':          gen_lp_feature_importance(),
        'kg_stats':       gen_kg_statistics(),
        'use_case':       gen_use_case(),
        'coverage':       gen_coverage_improvement(),
        'ablation':       gen_ablation(),
        'capability':     gen_capability_comparison(),
    }
    print(f'  {len(imgs)} figures ready.')

    # 2. Load draft
    print('\n[2/4] Loading Thesis_draft.docx ...')
    doc = Document(DRAFT)
    print(f'  {len(doc.paragraphs)} paragraphs, {len(doc.tables)} tables.')

    # 3. Fix caption numbering
    print('\n[3/4] Fixing figure caption numbering ...')
    _replace_caption(doc, 'Figure 6.1: Use Case Diagram',
                          'Figure 3.1: Use Case Diagram')
    _replace_caption(doc, 'Figure 6.2: Held-out transition ranking performance',
                          'Figure 6.1: Held-out transition ranking performance')
    _replace_caption(doc, 'Figure 6.3: Source-role coverage improvement.',
                          'Figure 6.2: Source-role coverage improvement.')
    _replace_caption(doc, 'Figure 6.4: Link prediction',
                          'Figure 6.3: Link prediction')
    _replace_caption(doc, 'Figure 6.5: LightGBM link predictor',
                          'Figure 6.4: LightGBM link predictor')
    # Ablation and capability may already be correct or absent (first run)
    # We'll insert them fresh below regardless

    # 4a. Replace ALL existing chart images with the corrected (no-number) versions
    print('\n[4/4] Replacing embedded chart images and inserting new figures ...')

    _replace_image_before_caption(doc,
        'Figure 4.1: GraphRAG Career Advisor',
        imgs['architecture'], width_in=5.8)

    _replace_image_before_caption(doc,
        'Figure 3.1: Use Case Diagram',
        imgs['use_case'], width_in=5.5)

    _replace_image_before_caption(doc,
        'Figure 5.1: Knowledge Graph statistics',
        imgs['kg_stats'], width_in=5.8)

    _replace_image_before_caption(doc,
        'Figure 5.2: Career Advisor main interface',
        imgs['metrics'],  # not replacing screenshots — skip
        width_in=5.5) if False else None   # screenshots kept as-is

    _replace_image_before_caption(doc,
        'Figure 6.1: Held-out transition ranking performance',
        imgs['metrics'], width_in=5.8)

    _replace_image_before_caption(doc,
        'Figure 6.2: Source-role coverage improvement.',
        imgs['coverage'], width_in=4.5)

    _replace_image_before_caption(doc,
        'Figure 6.3: Link prediction',
        imgs['lp_gap'], width_in=5.8)

    _replace_image_before_caption(doc,
        'Figure 6.4: LightGBM link predictor',
        imgs['lp_fi'], width_in=5.0)

    # 4b. Remove stale ablation/capability figures if already present, then re-insert
    def _remove_figure_block(doc, caption_snippet):
        """Remove the image+caption pair for a figure if it already exists."""
        paras = doc.paragraphs
        for i, p in enumerate(paras):
            if caption_snippet in p.text:
                cap_elem = p._element
                # previous paragraph = the image
                if i > 0:
                    img_elem = paras[i-1]._element
                    img_elem.getparent().remove(img_elem)
                cap_elem.getparent().remove(cap_elem)
                print(f'  Removed existing block: {caption_snippet[:50]!r}')
                return True
        return False

    _remove_figure_block(doc, 'Figure 6.5: Ranking ablation')
    _remove_figure_block(doc, 'Figure 7.1: System capability')

    # Insert Figure 6.5: Ablation (after 6.6 body paragraph)
    p_abl = _find_para(doc, 'Gap ranking corrected five accessibility inversions')
    if p_abl:
        _insert_picture_after(doc, p_abl, imgs['ablation'], width_in=5.8,
            caption=(
                'Figure 6.5: Ranking ablation across four diagnostic queries. '
                '(a) Skill-gap ordering corrected five accessibility inversions '
                'across all queries. '
                '(b) Transition expansion added empirical candidates; orange borders '
                'indicate a candidate survived Cohere reranking into the final shortlist.'
            ))
        print('  Inserted Figure 6.5 (ablation) after Section 6.6.')

    # Insert Figure 7.1: Capability comparison (after 7.4 body paragraph)
    p_prior = _find_para(doc, 'The closest prior system is Striebel et al.')
    if p_prior:
        _insert_picture_after(doc, p_prior, imgs['capability'], width_in=5.5,
            caption=(
                'Figure 7.1: System capability comparison. '
                'Green cells indicate the capability is present in the cited work; '
                'red/dashes indicate it is not reported. '
                'This system combines all seven capabilities in a single deployed pipeline; '
                'no reviewed system was found to do so.'
            ))
        print('  Inserted Figure 7.1 (capability comparison) after Section 7.4.')

    # Save
    doc.save(DRAFT)
    print(f'\n✓  Saved — {len(doc.paragraphs)} paragraphs, {len(doc.tables)} tables.')


if __name__ == '__main__':
    main()
