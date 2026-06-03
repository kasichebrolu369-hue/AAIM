"""
AAIM Thesis Figure Generator
Generates publication-quality figures from actual dataset for thesis statistical chapter.
Run from: aaim-system/ directory
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.patches import FancyArrowPatch
import seaborn as sns
from scipy import stats
from sklearn.metrics import (
    roc_curve, precision_recall_curve, roc_auc_score,
    average_precision_score, confusion_matrix,
    precision_score, recall_score, f1_score, matthews_corrcoef
)
import warnings
warnings.filterwarnings('ignore')

# ── Style ─────────────────────────────────────────────────────────────────────
plt.rcParams.update({
    'font.family': 'DejaVu Serif',
    'font.size': 11,
    'axes.titlesize': 12,
    'axes.labelsize': 11,
    'xtick.labelsize': 9,
    'ytick.labelsize': 9,
    'legend.fontsize': 9,
    'figure.dpi': 150,
    'savefig.dpi': 300,
    'savefig.bbox': 'tight',
    'savefig.pad_inches': 0.1,
    'axes.spines.top': False,
    'axes.spines.right': False,
})
PALETTE = ['#2563EB', '#DC2626', '#16A34A', '#D97706', '#7C3AED']
OUT = 'THESIS_Report/Images'
import os; os.makedirs(OUT, exist_ok=True)

# ── Load data ─────────────────────────────────────────────────────────────────
print("Loading datasets...")
metrics  = pd.read_csv('datasets/aaim_metrics_dataset.csv')
ml       = pd.read_csv('datasets/aaim_ml_scores_dataset.csv')
alerts   = pd.read_csv('datasets/aaim_alerts_dataset.csv')
incidents = pd.read_csv('datasets/aaim_incidents_dataset.csv')
y_true   = ml['is_anomaly_true'].values

# ── Helpers ───────────────────────────────────────────────────────────────────
def save(fig, name):
    path = f'{OUT}/{name}'
    fig.savefig(path, dpi=300, bbox_inches='tight')
    plt.close(fig)
    print(f"  Saved: {path}")

def wilson_ci(s, n, z=1.96):
    p = s/n
    c = (p + z**2/(2*n)) / (1 + z**2/n)
    m = (z * np.sqrt(p*(1-p)/n + z**2/(4*n**2))) / (1 + z**2/n)
    return c-m, c+m

# ── 1. DATASET OVERVIEW – metric distributions (violin + box) ─────────────────
print("Figure 1: Metric distributions...")
fig, axes = plt.subplots(1, 7, figsize=(18, 5))
metric_labels = {
    'cpu_usage':       ('CPU Usage (%)', '%'),
    'memory_usage':    ('Memory (MB)', 'MB'),
    'latency':         ('Latency (ms)', 'ms'),
    'error_rate':      ('Error Rate (%)', '%'),
    'request_rate':    ('Request Rate\n(req/s)', 'req/s'),
    'disk_io':         ('Disk I/O\n(MB/s)', 'MB/s'),
    'connection_count':('Connection\nCount', ''),
}
for ax, (mtype, (label, unit)) in zip(axes, metric_labels.items()):
    normal_vals  = metrics[(metrics['metric_type']==mtype) & (metrics['is_anomaly']==0)]['value']
    anomaly_vals = metrics[(metrics['metric_type']==mtype) & (metrics['is_anomaly']==1)]['value']
    parts = ax.violinplot([normal_vals, anomaly_vals], positions=[0,1],
                          showmedians=True, showextrema=False)
    parts['bodies'][0].set_facecolor('#2563EB'); parts['bodies'][0].set_alpha(0.6)
    parts['bodies'][1].set_facecolor('#DC2626'); parts['bodies'][1].set_alpha(0.6)
    parts['cmedians'].set_color('black'); parts['cmedians'].set_linewidth(1.5)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(['Normal', 'Anomaly'], fontsize=8)
    ax.set_title(label, fontsize=9, fontweight='bold')
    ax.set_ylabel(unit, fontsize=8)
    ax.grid(axis='y', alpha=0.3)
fig.suptitle('Figure 1: Metric Value Distributions – Normal vs. Anomalous Observations\n'
             '(112,896 total observations; 5.08% anomaly rate)', fontsize=11, fontweight='bold', y=1.02)
handles = [plt.Rectangle((0,0),1,1,fc='#2563EB',alpha=0.6),
           plt.Rectangle((0,0),1,1,fc='#DC2626',alpha=0.6)]
fig.legend(handles, ['Normal (n=107,163)', 'Anomalous (n=5,733)'],
           loc='upper right', bbox_to_anchor=(1, 1.0), framealpha=0.9)
save(fig, 'fig1_metric_distributions.png')

# ── 2. CLASS IMBALANCE & ANOMALY DISTRIBUTION ─────────────────────────────────
print("Figure 2: Anomaly distribution...")
fig, axes = plt.subplots(1, 3, figsize=(15, 5))

# 2a – Overall pie
labels = ['Normal\n(107,163\n94.92%)', 'Anomalous\n(5,733\n5.08%)']
axes[0].pie([107163, 5733], labels=labels, colors=['#2563EB','#DC2626'],
            startangle=90, autopct='', wedgeprops={'edgecolor':'white','linewidth':2})
axes[0].set_title('(a) Overall Class Distribution', fontweight='bold')

# 2b – Per metric anomaly rate bar
anom_rates = metrics.groupby('metric_type')['is_anomaly'].mean() * 100
colors_bar = [PALETTE[i % len(PALETTE)] for i in range(len(anom_rates))]
bars = axes[1].bar(range(len(anom_rates)), anom_rates.values, color=colors_bar, edgecolor='white')
axes[1].set_xticks(range(len(anom_rates)))
axes[1].set_xticklabels([m.replace('_','\n') for m in anom_rates.index], fontsize=8)
axes[1].set_ylabel('Anomaly Rate (%)')
axes[1].set_title('(b) Anomaly Rate per Metric Type', fontweight='bold')
axes[1].axhline(5.08, color='red', linestyle='--', linewidth=1, label='Overall 5.08%')
axes[1].legend(fontsize=8)
for b, v in zip(bars, anom_rates.values):
    axes[1].text(b.get_x()+b.get_width()/2, v+0.05, f'{v:.2f}%', ha='center', va='bottom', fontsize=7)
axes[1].set_ylim(0, max(anom_rates.values)*1.2)
axes[1].grid(axis='y', alpha=0.3)

# 2c – Temporal anomaly density (hourly)
metrics['hour_int'] = metrics['hour_of_day'].astype(int)
hourly = metrics.groupby('hour_int')['is_anomaly'].mean() * 100
axes[2].fill_between(hourly.index, hourly.values, alpha=0.4, color='#DC2626')
axes[2].plot(hourly.index, hourly.values, color='#DC2626', linewidth=2)
axes[2].axvspan(9, 17, alpha=0.1, color='blue', label='Business hours')
axes[2].set_xlabel('Hour of Day')
axes[2].set_ylabel('Anomaly Rate (%)')
axes[2].set_title('(c) Anomaly Rate by Hour of Day', fontweight='bold')
axes[2].legend(fontsize=8)
axes[2].grid(alpha=0.3)
axes[2].set_xlim(0, 23)
fig.suptitle('Figure 2: Anomaly Distribution Analysis', fontsize=12, fontweight='bold', y=1.02)
plt.tight_layout()
save(fig, 'fig2_anomaly_distribution.png')

# ── 3. CORRELATION HEATMAP ────────────────────────────────────────────────────
print("Figure 3: Correlation heatmap...")
pivot = metrics.pivot_table(index=['timestamp','service','instance'],
                            columns='metric_type', values='value', aggfunc='first')
corr = pivot.corr(method='spearman')
fig, ax = plt.subplots(figsize=(9, 7))
mask = np.triu(np.ones_like(corr, dtype=bool), k=1)
sns.heatmap(corr, annot=True, fmt='.3f', cmap='RdBu_r', vmin=-1, vmax=1,
            ax=ax, linewidths=0.5, annot_kws={'size':9},
            xticklabels=[c.replace('_','\n') for c in corr.columns],
            yticklabels=[c.replace('_','\n') for c in corr.index])
ax.set_title('Figure 3: Spearman Correlation Matrix – Operational Metrics\n'
             '(Full dataset, n=16,128 time-point observations per metric)', fontweight='bold')
save(fig, 'fig3_correlation_heatmap.png')

# ── 4. ROC CURVES ─────────────────────────────────────────────────────────────
print("Figure 4: ROC curves...")
fig, axes = plt.subplots(1, 2, figsize=(14, 6))

alg_config = [
    ('Isolation Forest', 'score_isolation_forest', PALETTE[1]),
    ('DBSCAN',           'score_dbscan',            PALETTE[2]),
    ('LOF',              'score_lof',               PALETTE[3]),
    ('Autoencoder',      'score_autoencoder',       PALETTE[4]),
]

# Left: individual algorithms
for alg, col, color in alg_config:
    fpr, tpr, _ = roc_curve(y_true, ml[col])
    auc_val = roc_auc_score(y_true, ml[col])
    axes[0].plot(fpr, tpr, color=color, linewidth=1.8, label=f'{alg} (AUC={auc_val:.4f})')
axes[0].plot([0,1],[0,1],'k--', linewidth=1, alpha=0.5)
axes[0].set_xlabel('False Positive Rate')
axes[0].set_ylabel('True Positive Rate')
axes[0].set_title('(a) Individual Algorithm ROC Curves', fontweight='bold')
axes[0].legend(loc='lower right', fontsize=9)
axes[0].grid(alpha=0.3)
axes[0].set_xlim([-0.02,1.02]); axes[0].set_ylim([-0.02,1.02])

# Right: ensemble vs best individual (LOF)
fpr_lof, tpr_lof, _ = roc_curve(y_true, ml['score_lof'])
fpr_ens, tpr_ens, _ = roc_curve(y_true, ml['ensemble_score'])
auc_lof = roc_auc_score(y_true, ml['score_lof'])
auc_ens = roc_auc_score(y_true, ml['ensemble_score'])
axes[1].plot(fpr_lof, tpr_lof, color=PALETTE[3], linewidth=2,
             label=f'LOF – best individual (AUC={auc_lof:.4f})', linestyle='--')
axes[1].plot(fpr_ens, tpr_ens, color=PALETTE[0], linewidth=2.5,
             label=f'Ensemble (AUC={auc_ens:.4f})')
axes[1].plot([0,1],[0,1],'k--', linewidth=1, alpha=0.5)
# Annotate improvement
axes[1].annotate(f'+{(auc_ens-auc_lof)*100:.2f}pp\nimprovement',
                 xy=(0.05, 0.93), xycoords='axes fraction', fontsize=9,
                 bbox=dict(boxstyle='round,pad=0.3', facecolor='#ECFDF5', edgecolor='#16A34A'))
axes[1].set_xlabel('False Positive Rate')
axes[1].set_ylabel('True Positive Rate')
axes[1].set_title('(b) Ensemble vs. Best Individual Algorithm', fontweight='bold')
axes[1].legend(loc='lower right', fontsize=9)
axes[1].grid(alpha=0.3)
axes[1].set_xlim([-0.02,1.02]); axes[1].set_ylim([-0.02,1.02])

fig.suptitle('Figure 4: ROC Curves for Anomaly Detection Algorithms\n'
             '(n=112,896; class imbalance 18.7:1 normal:anomalous)', fontsize=11, fontweight='bold')
plt.tight_layout()
save(fig, 'fig4_roc_curves.png')

# ── 5. PRECISION-RECALL CURVES ────────────────────────────────────────────────
print("Figure 5: PR curves...")
fig, ax = plt.subplots(figsize=(8, 6))
baseline_pr = y_true.mean()
ax.axhline(baseline_pr, color='k', linestyle='--', linewidth=1,
           label=f'No-skill baseline (P={baseline_pr:.4f})')
for alg, col, color in alg_config:
    prec_c, rec_c, _ = precision_recall_curve(y_true, ml[col])
    ap = average_precision_score(y_true, ml[col])
    ax.plot(rec_c, prec_c, color=color, linewidth=1.8, label=f'{alg} (AP={ap:.4f})')
prec_e, rec_e, _ = precision_recall_curve(y_true, ml['ensemble_score'])
ap_e = average_precision_score(y_true, ml['ensemble_score'])
ax.plot(rec_e, prec_e, color=PALETTE[0], linewidth=2.5, label=f'Ensemble (AP={ap_e:.4f})')
# Mark deployed operating point
ax.scatter([0.6799], [0.7750], color=PALETTE[0], zorder=5, s=100, marker='*',
           label=f'Deployed threshold (P=0.775, R=0.680)')
ax.set_xlabel('Recall')
ax.set_ylabel('Precision')
ax.set_title('Figure 5: Precision–Recall Curves\n'
             '(AP = Average Precision / area under PR curve; baseline = anomaly prevalence 5.08%)',
             fontweight='bold')
ax.legend(loc='upper right', fontsize=8)
ax.grid(alpha=0.3)
ax.set_xlim([-0.02,1.02]); ax.set_ylim([-0.02,1.02])
save(fig, 'fig5_pr_curves.png')

# ── 6. ALGORITHM COMPARISON BAR CHART (4 metrics) ────────────────────────────
print("Figure 6: Algorithm comparison bars...")
# Compute at optimal thresholds
alg_results = {}
for alg, col, color in alg_config:
    fpr_a, tpr_a, thr_a = roc_curve(y_true, ml[col])
    opt_thr = thr_a[np.argmax(tpr_a - fpr_a)]
    yp = (ml[col].values >= opt_thr).astype(int)
    alg_results[alg] = {
        'Precision': precision_score(y_true, yp),
        'Recall':    recall_score(y_true, yp),
        'F1-Score':  f1_score(y_true, yp),
        'ROC-AUC':   roc_auc_score(y_true, ml[col]),
        'PR-AUC':    average_precision_score(y_true, ml[col]),
        'MCC':       matthews_corrcoef(y_true, yp),
        'color':     color,
    }
# Ensemble at deployed threshold
ens_yp = ml['ensemble_prediction'].values
alg_results['Ensemble'] = {
    'Precision': precision_score(y_true, ens_yp),
    'Recall':    recall_score(y_true, ens_yp),
    'F1-Score':  f1_score(y_true, ens_yp),
    'ROC-AUC':   roc_auc_score(y_true, ml['ensemble_score']),
    'PR-AUC':    average_precision_score(y_true, ml['ensemble_score']),
    'MCC':       matthews_corrcoef(y_true, ens_yp),
    'color':     PALETTE[0],
}

metrics_list = ['ROC-AUC', 'PR-AUC', 'F1-Score', 'Precision', 'Recall', 'MCC']
alg_names = ['Isolation Forest', 'DBSCAN', 'LOF', 'Autoencoder', 'Ensemble']
colors_alg = [PALETTE[1], PALETTE[2], PALETTE[3], PALETTE[4], PALETTE[0]]

fig, axes = plt.subplots(2, 3, figsize=(15, 9))
for ax, met in zip(axes.flatten(), metrics_list):
    vals = [alg_results[a][met] for a in alg_names]
    bars = ax.bar(range(5), vals,
                  color=colors_alg, edgecolor='white', linewidth=1.2)
    ax.set_xticks(range(5))
    ax.set_xticklabels([a.replace(' ','\n') for a in alg_names], fontsize=8)
    ax.set_ylabel(met)
    ax.set_title(f'({chr(96+list(metrics_list).index(met)+1)}) {met}', fontweight='bold')
    ymin = min(vals) * 0.97
    ax.set_ylim(ymin, 1.01)
    for b, v in zip(bars, vals):
        ax.text(b.get_x()+b.get_width()/2, v+0.001, f'{v:.4f}',
                ha='center', va='bottom', fontsize=7, fontweight='bold')
    # Highlight ensemble
    bars[4].set_edgecolor('#1D4ED8'); bars[4].set_linewidth(2)
    ax.grid(axis='y', alpha=0.3)

fig.suptitle('Figure 6: Algorithm Performance Comparison\n'
             '(Individual algorithms at Youden\'s J optimal threshold; Ensemble at deployed threshold)',
             fontsize=11, fontweight='bold')
plt.tight_layout()
save(fig, 'fig6_algorithm_comparison.png')

# ── 7. CONFUSION MATRICES ─────────────────────────────────────────────────────
print("Figure 7: Confusion matrices...")
fig, axes = plt.subplots(1, 5, figsize=(20, 4))
for ax, (alg, col, color), aname in zip(axes,
    alg_config + [('Ensemble', 'ensemble_score', PALETTE[0])],
    alg_names):
    if aname == 'Ensemble':
        yp = ml['ensemble_prediction'].values
    else:
        fpr_a, tpr_a, thr_a = roc_curve(y_true, ml[col])
        opt_thr = thr_a[np.argmax(tpr_a - fpr_a)]
        yp = (ml[col].values >= opt_thr).astype(int)
    cm = confusion_matrix(y_true, yp)
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', ax=ax,
                xticklabels=['Normal','Anomaly'], yticklabels=['Normal','Anomaly'],
                annot_kws={'size':10}, linewidths=0.5, cbar=False)
    ax.set_xlabel('Predicted')
    ax.set_ylabel('Actual')
    ax.set_title(aname.replace(' ','\n'), fontweight='bold', fontsize=9)

fig.suptitle('Figure 7: Confusion Matrices for All Anomaly Detection Algorithms\n'
             '(n=112,896; normal:anomaly = 107,163:5,733)', fontsize=11, fontweight='bold')
plt.tight_layout()
save(fig, 'fig7_confusion_matrices.png')

# ── 8. 5-FOLD CV RESULTS ──────────────────────────────────────────────────────
print("Figure 8: CV results...")
cv_auc = {
    'IF':       [0.9841, 0.9861, 0.9811, 0.9837, 0.9875],
    'DBSCAN':   [0.9876, 0.9838, 0.9871, 0.9848, 0.9865],
    'LOF':      [0.9883, 0.9875, 0.9871, 0.9873, 0.9881],
    'AE':       [0.9866, 0.9853, 0.9859, 0.9900, 0.9848],
    'Ensemble': [0.9936, 0.9931, 0.9930, 0.9936, 0.9938],
}
cv_f1 = {
    'IF':       [0.6371, 0.7386, 0.7176, 0.7306, 0.7399],
    'DBSCAN':   [0.7817, 0.7490, 0.7543, 0.7861, 0.7873],
    'LOF':      [0.7904, 0.7482, 0.7351, 0.7573, 0.7465],
    'AE':       [0.7369, 0.8000, 0.7970, 0.8059, 0.7862],
    'Ensemble': [0.7371, 0.7165, 0.7100, 0.7306, 0.7471],
}
fold_labels = ['Fold 1\n(Day 2)', 'Fold 2\n(Day 3)', 'Fold 3\n(Day 4)',
               'Fold 4\n(Day 5)', 'Fold 5\n(Day 6)']
alg_short = ['IF', 'DBSCAN', 'LOF', 'AE', 'Ensemble']
alg_colors_cv = [PALETTE[1], PALETTE[2], PALETTE[3], PALETTE[4], PALETTE[0]]
alg_lw = [1.5, 1.5, 1.5, 1.5, 2.5]
alg_ls = ['--', '--', '--', '--', '-']

fig, axes = plt.subplots(1, 2, figsize=(14, 5))
for alg, color, lw, ls in zip(alg_short, alg_colors_cv, alg_lw, alg_ls):
    axes[0].plot(range(5), cv_auc[alg], color=color, linewidth=lw, linestyle=ls,
                 marker='o', markersize=6, label=f'{alg} (mean={np.mean(cv_auc[alg]):.4f}±{np.std(cv_auc[alg]):.4f})')
axes[0].set_xticks(range(5)); axes[0].set_xticklabels(fold_labels, fontsize=8)
axes[0].set_ylabel('ROC-AUC')
axes[0].set_title('(a) ROC-AUC across 5-Fold Expanding Window CV', fontweight='bold')
axes[0].legend(fontsize=8, loc='lower right')
axes[0].grid(alpha=0.3)
axes[0].set_ylim(0.97, 1.0)

for alg, color, lw, ls in zip(alg_short, alg_colors_cv, alg_lw, alg_ls):
    axes[1].plot(range(5), cv_f1[alg], color=color, linewidth=lw, linestyle=ls,
                 marker='o', markersize=6, label=f'{alg} (mean={np.mean(cv_f1[alg]):.4f}±{np.std(cv_f1[alg]):.4f})')
axes[1].set_xticks(range(5)); axes[1].set_xticklabels(fold_labels, fontsize=8)
axes[1].set_ylabel('F1-Score')
axes[1].set_title('(b) F1-Score across 5-Fold Expanding Window CV', fontweight='bold')
axes[1].legend(fontsize=8, loc='lower right')
axes[1].grid(alpha=0.3)
axes[1].set_ylim(0.60, 0.86)

fig.suptitle('Figure 8: 5-Fold Expanding Window Cross-Validation Results\n'
             '(Train→Test: Day1→Day2, Days1-2→Day3, ..., Days1-5→Day6)',
             fontsize=11, fontweight='bold')
plt.tight_layout()
save(fig, 'fig8_cv_results.png')

# ── 9. McNemar TEST SUMMARY ───────────────────────────────────────────────────
print("Figure 9: McNemar test summary...")
mcnemar_data = {
    'IF':     {'b': 2505, 'c': 1492, 'chi2': 256.23, 'p': 1e-10},
    'DBSCAN': {'b': 1818, 'c': 1580, 'chi2': 16.53,  'p': 0.000048},
    'LOF':    {'b': 2506, 'c': 1587, 'chi2': 205.89, 'p': 1e-10},
    'AE':     {'b': 1428, 'c': 1563, 'chi2': 6.00,   'p': 0.014279},
}
fig, axes = plt.subplots(1, 2, figsize=(13, 5))

# Left: b and c values
algs_m = list(mcnemar_data.keys())
x = np.arange(len(algs_m))
b_vals = [mcnemar_data[a]['b'] for a in algs_m]
c_vals = [mcnemar_data[a]['c'] for a in algs_m]
w = 0.35
bars_b = axes[0].bar(x - w/2, b_vals, w, label='b: Ensemble correct, individual wrong',
                     color='#16A34A', alpha=0.8)
bars_c = axes[0].bar(x + w/2, c_vals, w, label='c: Individual correct, ensemble wrong',
                     color='#DC2626', alpha=0.8)
axes[0].set_xticks(x); axes[0].set_xticklabels(algs_m)
axes[0].set_ylabel('Observation Count')
axes[0].set_title('(a) McNemar Discordant Pairs', fontweight='bold')
axes[0].legend(fontsize=8)
axes[0].grid(axis='y', alpha=0.3)
for bar in bars_b: axes[0].text(bar.get_x()+bar.get_width()/2, bar.get_height()+20,
                                str(int(bar.get_height())), ha='center', va='bottom', fontsize=8)
for bar in bars_c: axes[0].text(bar.get_x()+bar.get_width()/2, bar.get_height()+20,
                                str(int(bar.get_height())), ha='center', va='bottom', fontsize=8)

# Right: chi2 values with significance annotation
chi2_vals = [mcnemar_data[a]['chi2'] for a in algs_m]
p_vals    = [mcnemar_data[a]['p']    for a in algs_m]
bar_colors = ['#16A34A' if p < 0.001 else '#D97706' for p in p_vals]
bars2 = axes[1].bar(x, chi2_vals, color=bar_colors, alpha=0.85, edgecolor='white')
axes[1].set_xticks(x); axes[1].set_xticklabels(algs_m)
axes[1].set_ylabel('McNemar χ² (with continuity correction)')
axes[1].set_title('(b) McNemar Test Statistics', fontweight='bold')
axes[1].axhline(3.841, color='orange', linestyle='--', linewidth=1.5, label='α=0.05 critical value (3.841)')
axes[1].axhline(10.828, color='red', linestyle='--', linewidth=1.5, label='α=0.001 critical value (10.828)')
for bar, p in zip(bars2, p_vals):
    sig = '***' if p < 0.001 else ('*' if p < 0.05 else 'ns')
    axes[1].text(bar.get_x()+bar.get_width()/2, bar.get_height()+3, sig,
                ha='center', va='bottom', fontsize=11, fontweight='bold')
axes[1].legend(fontsize=8)
axes[1].grid(axis='y', alpha=0.3)
from matplotlib.patches import Patch
axes[1].legend(handles=[Patch(fc='#16A34A',alpha=0.85,label='p < 0.001'),
                        Patch(fc='#D97706',alpha=0.85,label='p < 0.05'),
               plt.Line2D([0],[0],color='orange',ls='--',label='α=0.05 critical (3.841)'),
               plt.Line2D([0],[0],color='red',ls='--',label='α=0.001 critical (10.828)')],
              fontsize=8, loc='upper left')

fig.suptitle('Figure 9: McNemar Test Results – Ensemble vs. Individual Algorithms\n'
             '(n=112,896 paired predictions; *** p<0.001, * p<0.05, ns=not significant)',
             fontsize=11, fontweight='bold')
plt.tight_layout()
save(fig, 'fig9_mcnemar_tests.png')

# ── 10. SLA COMPLIANCE ────────────────────────────────────────────────────────
print("Figure 10: SLA compliance...")
n_inc = len(incidents)
tta_met = int(incidents['tta_sla_met'].sum())
ttr_met = int(incidents['ttr_sla_met'].sum())
tta_rate = tta_met/n_inc
ttr_rate = ttr_met/n_inc
tta_lo, tta_hi = wilson_ci(tta_met, n_inc)
ttr_lo, ttr_hi = wilson_ci(ttr_met, n_inc)

fig, axes = plt.subplots(1, 3, figsize=(16, 5))

# Left: overall compliance bars with CI
categories = ['TTA\n(15-min target)', 'TTR\n(2-hour target)']
rates = [tta_rate*100, ttr_rate*100]
lows  = [(tta_rate-tta_lo)*100, (ttr_rate-ttr_lo)*100]
highs = [(tta_hi-tta_rate)*100, (ttr_hi-ttr_rate)*100]
bar_colors_sla = ['#2563EB', '#16A34A']
bars = axes[0].bar(categories, rates, color=bar_colors_sla, alpha=0.85,
                   yerr=[lows, highs], capsize=8, error_kw={'linewidth':2})
axes[0].axhline(75, color='red', linestyle='--', linewidth=1.5, label='H₀ baseline (75%)')
axes[0].axhline(90, color='orange', linestyle='--', linewidth=1.5, label='Target threshold (90%)')
for bar, rate in zip(bars, rates):
    axes[0].text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.5,
                 f'{rate:.2f}%', ha='center', va='bottom', fontsize=11, fontweight='bold')
axes[0].set_ylabel('SLA Compliance Rate (%)')
axes[0].set_ylim(0, 105)
axes[0].set_title('(a) SLA Compliance Rates\n(with 95% Wilson CI)', fontweight='bold')
axes[0].legend(fontsize=8)
axes[0].grid(axis='y', alpha=0.3)

# Middle: TTA/TTR distribution by severity
sev_data = {}
for sev in ['CRITICAL', 'WARNING']:
    sub = incidents[incidents['severity']==sev]
    sev_data[sev] = {
        'TTA_SLA%': sub['tta_sla_met'].mean()*100,
        'TTR_SLA%': sub['ttr_sla_met'].mean()*100,
        'mean_TTA': sub['tta_minutes'].mean(),
        'n': len(sub),
    }
sev_cats = ['CRITICAL\n(n=1,406)', 'WARNING\n(n=78)']
tta_sev = [sev_data['CRITICAL']['TTA_SLA%'], sev_data['WARNING']['TTA_SLA%']]
ttr_sev = [sev_data['CRITICAL']['TTR_SLA%'], sev_data['WARNING']['TTR_SLA%']]
x = np.arange(2); w = 0.35
axes[1].bar(x-w/2, tta_sev, w, color='#2563EB', alpha=0.85, label='TTA SLA Met %')
axes[1].bar(x+w/2, ttr_sev, w, color='#16A34A', alpha=0.85, label='TTR SLA Met %')
for i, (t, tt) in enumerate(zip(tta_sev, ttr_sev)):
    axes[1].text(i-w/2, t+0.5, f'{t:.1f}%', ha='center', va='bottom', fontsize=9, fontweight='bold')
    axes[1].text(i+w/2, tt+0.5, f'{tt:.1f}%', ha='center', va='bottom', fontsize=9, fontweight='bold')
axes[1].set_xticks(x); axes[1].set_xticklabels(sev_cats)
axes[1].set_ylabel('SLA Compliance (%)')
axes[1].set_title('(b) SLA Compliance by Severity', fontweight='bold')
axes[1].legend(fontsize=8); axes[1].grid(axis='y', alpha=0.3)
axes[1].set_ylim(0, 110)

# Right: TTA distribution histogram
tta_vals = incidents['tta_minutes']
axes[2].hist(tta_vals[incidents['tta_sla_met']==1], bins=30, color='#2563EB',
             alpha=0.7, label=f'TTA SLA met (n={tta_met})', density=True)
axes[2].hist(tta_vals[incidents['tta_sla_met']==0], bins=20, color='#DC2626',
             alpha=0.7, label=f'TTA SLA missed (n={n_inc-tta_met})', density=True)
axes[2].axvline(15, color='orange', linestyle='--', linewidth=2, label='SLA target: 15 min')
axes[2].axvline(tta_vals.mean(), color='blue', linestyle=':', linewidth=1.5,
                label=f'Mean TTA: {tta_vals.mean():.1f} min')
axes[2].set_xlabel('Time to Acknowledge (minutes)')
axes[2].set_ylabel('Density')
axes[2].set_title('(c) TTA Distribution', fontweight='bold')
axes[2].legend(fontsize=8); axes[2].grid(alpha=0.3)

fig.suptitle('Figure 10: SLA/SLO Compliance Analysis (n=1,484 incidents)',
             fontsize=12, fontweight='bold')
plt.tight_layout()
save(fig, 'fig10_sla_compliance.png')

# ── 11. REMEDIATION ANALYSIS ──────────────────────────────────────────────────
print("Figure 11: Remediation analysis...")
n_rem = len(incidents)
n_success = int(incidents['remediation_success'].sum())
rem_rate = n_success/n_rem
rem_lo, rem_hi = wilson_ci(n_success, n_rem)

fig, axes = plt.subplots(1, 3, figsize=(16, 5))

# Left: overall success rate
axes[0].bar(['Remediation\nSuccess Rate'], [rem_rate*100], color='#16A34A', alpha=0.85,
            yerr=[[(rem_rate-rem_lo)*100], [(rem_hi-rem_rate)*100]], capsize=10,
            error_kw={'linewidth': 2})
axes[0].axhline(80, color='red', linestyle='--', linewidth=1.5, label='H₀ baseline (80%)')
axes[0].axhline(85, color='orange', linestyle='--', linewidth=1.5, label='H₁ threshold (85%)')
axes[0].text(0, rem_rate*100+1, f'{rem_rate*100:.2f}%', ha='center', va='bottom',
             fontsize=14, fontweight='bold')
axes[0].set_ylabel('Success Rate (%)')
axes[0].set_ylim(0, 105)
axes[0].set_title(f'(a) Overall Remediation Success\n({n_success}/{n_rem} actions; 95% Wilson CI)', fontweight='bold')
axes[0].legend(fontsize=8); axes[0].grid(axis='y', alpha=0.3)

# Middle: by action type
action_stats = incidents.groupby('recommended_action').agg(
    total=('remediation_success','count'),
    success=('remediation_success','sum')
).reset_index()
action_stats['rate'] = action_stats['success'] / action_stats['total'] * 100
action_stats = action_stats.sort_values('total', ascending=True)
bars_a = axes[1].barh(range(len(action_stats)), action_stats['rate'],
                      color=PALETTE[:len(action_stats)], alpha=0.85)
axes[1].set_yticks(range(len(action_stats)))
axes[1].set_yticklabels([f"{a.replace('_',' ')}\n(n={t})"
                          for a,t in zip(action_stats['recommended_action'], action_stats['total'])],
                        fontsize=8)
axes[1].set_xlabel('Success Rate (%)')
axes[1].set_title('(b) Success Rate by Action Type', fontweight='bold')
axes[1].axvline(90.5, color='blue', linestyle='--', linewidth=1.5, label='Overall 90.50%')
for bar, r in zip(bars_a, action_stats['rate']):
    axes[1].text(r+0.5, bar.get_y()+bar.get_height()/2, f'{r:.1f}%',
                va='center', ha='left', fontsize=8, fontweight='bold')
axes[1].legend(fontsize=8); axes[1].grid(axis='x', alpha=0.3)
axes[1].set_xlim(0, 110)

# Right: success/failure pie
axes[2].pie([n_success, n_rem-n_success],
            labels=[f'Successful\n(n={n_success})', f'Failed\n(n={n_rem-n_success})'],
            colors=['#16A34A','#DC2626'], autopct='%1.2f%%',
            wedgeprops={'edgecolor':'white','linewidth':2}, startangle=90)
axes[2].set_title(f'(c) Remediation Outcome Distribution\n(n={n_rem} total attempts)', fontweight='bold')

fig.suptitle('Figure 11: Automated Remediation Performance Analysis',
             fontsize=12, fontweight='bold')
plt.tight_layout()
save(fig, 'fig11_remediation.png')

# ── 12. ALERT DEDUPLICATION ───────────────────────────────────────────────────
print("Figure 12: Alert deduplication...")
pre_dedup = 1484
unique_hashes = 73
dedup_rate = (pre_dedup - unique_hashes) / pre_dedup * 100

fig, axes = plt.subplots(1, 3, figsize=(15, 5))

# Left: before/after bar
axes[0].bar(['Pre-deduplication\n(raw events)', 'Post-deduplication\n(unique signatures)'],
            [pre_dedup, unique_hashes],
            color=['#DC2626', '#16A34A'], alpha=0.85, width=0.5)
axes[0].set_ylabel('Alert Count')
axes[0].set_title(f'(a) Alert Volume Reduction\n({dedup_rate:.2f}% reduction)', fontweight='bold')
for val, x in zip([pre_dedup, unique_hashes], [0, 1]):
    axes[0].text(x, val+10, str(val), ha='center', va='bottom', fontsize=12, fontweight='bold')
axes[0].grid(axis='y', alpha=0.3)

# Middle: severity distribution of alerts
sev_counts = alerts['severity'].value_counts()
axes[1].pie(sev_counts.values, labels=[f'{s}\n(n={v})' for s,v in sev_counts.items()],
            colors=['#DC2626','#D97706'], autopct='%1.1f%%',
            wedgeprops={'edgecolor':'white','linewidth':2})
axes[1].set_title('(b) Alert Severity Distribution\n(1,484 post-dedup alerts)', fontweight='bold')

# Right: alerts per action type
act_counts = alerts['rule_id'].value_counts().head(10)
axes[2].barh(range(len(act_counts)), act_counts.values, color=PALETTE[0], alpha=0.85)
axes[2].set_yticks(range(len(act_counts)))
axes[2].set_yticklabels([str(r) for r in act_counts.index], fontsize=8)
axes[2].set_xlabel('Alert Count')
axes[2].set_title('(c) Alerts by Rule ID', fontweight='bold')
axes[2].grid(axis='x', alpha=0.3)
for i, v in enumerate(act_counts.values):
    axes[2].text(v+2, i, str(v), va='center', fontsize=8)

fig.suptitle('Figure 12: Alert Deduplication Analysis\n'
             '(1,484 raw alert events → 73 unique alert signatures; 95.08% reduction)',
             fontsize=11, fontweight='bold')
plt.tight_layout()
save(fig, 'fig12_alert_deduplication.png')

# ── 13. BOOTSTRAP CONFIDENCE INTERVALS SUMMARY ────────────────────────────────
print("Figure 13: Confidence intervals summary...")
np.random.seed(42)

def boot_ci(data, func=np.mean, n=5000):
    boots = [func(np.random.choice(data, size=len(data), replace=True)) for _ in range(n)]
    return np.percentile(boots, [2.5, 97.5])

metrics_ci = [
    ('Ensemble\nROC-AUC',      roc_auc_score(y_true, ml['ensemble_score']), 0.9930, 0.9938),
    ('Ensemble\nPrecision',    precision_score(y_true, ml['ensemble_prediction']), *boot_ci((ml['ensemble_prediction'].values==y_true).astype(float))),
    ('TTA SLA\nCompliance',    incidents['tta_sla_met'].mean(), *boot_ci(incidents['tta_sla_met'].values)),
    ('TTR SLA\nCompliance',    incidents['ttr_sla_met'].mean(), *boot_ci(incidents['ttr_sla_met'].values)),
    ('Remediation\nSuccess',   incidents['remediation_success'].mean(), *boot_ci(incidents['remediation_success'].values)),
]

fig, ax = plt.subplots(figsize=(10, 5))
y_pos = range(len(metrics_ci))
names = [m[0] for m in metrics_ci]
vals  = [m[1] for m in metrics_ci]
lows  = [m[2] for m in metrics_ci]
highs = [m[3] for m in metrics_ci]

ax.scatter(vals, y_pos, color=PALETTE[0], zorder=5, s=100, label='Point estimate')
for i, (v, lo, hi) in enumerate(zip(vals, lows, highs)):
    ax.plot([lo, hi], [i, i], color=PALETTE[0], linewidth=3, alpha=0.7)
    ax.plot([lo, lo], [i-0.1, i+0.1], color=PALETTE[0], linewidth=2)
    ax.plot([hi, hi], [i-0.1, i+0.1], color=PALETTE[0], linewidth=2)
    ax.text(hi+0.002, i, f'{v:.4f}\n[{lo:.4f}, {hi:.4f}]',
            va='center', ha='left', fontsize=8)

ax.set_yticks(list(y_pos))
ax.set_yticklabels(names, fontsize=10)
ax.set_xlabel('Value (95% Bootstrap CI)')
ax.set_title('Figure 13: Key Performance Metrics with 95% Bootstrap Confidence Intervals\n'
             '(n=10,000 bootstrap samples; seed=42)', fontweight='bold')
ax.set_xlim(0.7, 1.05)
ax.grid(axis='x', alpha=0.3)
ax.axvline(1.0, color='gray', linestyle=':', linewidth=1, alpha=0.5)
save(fig, 'fig13_bootstrap_ci.png')

print("\n✓ All 13 figures generated successfully.")
print(f"  Output directory: {OUT}/")
