"""Generate the results figure for the presentation: our Macro-F1 vs the
single-agent baseline, per domain, over our frozen open-access subsets.

Dev-only (needs matplotlib, not in requirements.txt). Headline numbers are the
3-run means reported in the experiment ledger; update RESULTS as experiments land.
Run: .venv/bin/python -m scripts.plot_results  ->  assets/results.png
"""

from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'assets' / 'results.png'

# domain: (ours_mean, ours_std, subset_baseline, published_fullset_baseline, subset_n)
RESULTS = {
    'Co-crystals\n(малые молекулы)': (0.478, 0.001, 0.345, 0.296, 9),
    'Nanozymes\n(наноматериалы)': (0.560, 0.035, 0.2538, 0.164, 19),
    'SelTox\n(наноматериалы)': (0.516, 0.029, 0.1787, 0.045, 11),
}


def main() -> None:
    labels = list(RESULTS)
    ours = [RESULTS[d][0] for d in labels]
    errs = [RESULTS[d][1] for d in labels]
    base = [RESULTS[d][2] for d in labels]
    pub = [RESULTS[d][3] for d in labels]

    x = range(len(labels))
    w = 0.36
    fig, ax = plt.subplots(figsize=(8, 5))

    b1 = ax.bar([i - w / 2 for i in x], base, w, label='Single-agent бейзлайн (подвыборка)', color='#b0b7c3')
    b2 = ax.bar([i + w / 2 for i in x], ours, w, yerr=errs, capsize=5, label='Наше решение (среднее 3 прогонов ± разброс)', color='#2e7d32')

    for i, p in enumerate(pub):
        ax.hlines(p, i - w, i + w, colors='#888', linestyles='dashed', linewidth=1)
        ax.text(i + w, p, f' ChemX полный набор {p:.3f}', va='center', fontsize=8, color='#666')

    for rects in (b1, b2):
        for r in rects:
            ax.text(r.get_x() + r.get_width() / 2, r.get_height() + 0.008, f'{r.get_height():.3f}',
                    ha='center', va='bottom', fontsize=9)

    for i, d in enumerate(labels):
        delta = RESULTS[d][0] - RESULTS[d][2]
        ax.text(i, max(ours[i], base[i]) + 0.06, f'+{delta:.3f}', ha='center', fontsize=11, fontweight='bold', color='#2e7d32')

    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.set_ylabel('Macro-F1')
    ax.set_ylim(0, max(ours) + 0.28)
    ax.set_title('Качество экстракции: наше решение vs single-agent бейзлайн\n(open-access подвыборки; бейзлайн пересчитан на тех же статьях)')
    ax.legend(loc='upper right')
    ax.grid(axis='y', alpha=0.3)
    fig.tight_layout()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=150)
    print(f'wrote {OUT}')


if __name__ == '__main__':
    main()
