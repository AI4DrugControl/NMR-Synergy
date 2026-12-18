import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent
design = json.loads((root / 'data/design.json').read_text())
with (root / 'results/curves.csv').open() as f:
    rows = list(csv.DictReader(f))

ink, muted, accent = '#20282D', '#536069', '#005B62'
plt.rcParams.update({'font.family': ['Inter', 'DejaVu Sans'], 'font.size': 10, 'text.color': ink})
fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.65), sharey=True)
fig.subplots_adjust(left=.081, right=.977, bottom=.195, top=.767, wspace=.13)
panels = [('measured', 'Measured samples', [100, 140, 180, 220, 260]),
          ('crosspub', 'CrossPub-NMR', [0, 200, 400, 600, 800, 1000])]

for ax, (name, title, ticks) in zip(axes, panels):
    data = [(int(r['m']), float(r['gain_pp'])) for r in rows if r['dataset'] == name]
    x, y = zip(*data)
    right = x[-1] if name == 'measured' else ticks[-1]
    config = design[name]
    ax.text(0, 1.215, title, transform=ax.transAxes, weight='bold', fontsize=13)
    note = f"{config['queries']:,} queries   ·   {config['size']:,} library structures"
    ax.text(0, 1.095, note, transform=ax.transAxes, color=muted)
    ax.spines[:].set_visible(False)
    ax.set(xlim=(x[0], right), ylim=(-5.9, 10), yticks=[-4, 0, 4, 8])
    ax.set_xticks(ticks, [f'{v:,}' for v in ticks])
    ax.tick_params(length=0, pad=6, colors=muted)
    ax.set_axisbelow(True)
    ax.grid(axis='y', color='#D9DEE0', linewidth=.65)
    ax.axhline(0, color='#6B767C', linewidth=.85)
    ax.fill_between(x, [max(0, v) for v in y], color='#D3E6E3', linewidth=0)
    ax.plot(x, y, color=ink, lw=1.9)
    wins = [(m, v) for m, v in data if v > 0]
    ax.plot(*zip(*wins), color=accent, lw=2.1)
    for m, v in (wins[0], wins[-1]):
        ax.scatter(m, v, s=33, edgecolor=accent, facecolor='white', lw=1.45, zorder=5)
        ax.annotate(f'{m}', (m, v), xytext=(0, -12), textcoords='offset points',
                    ha='center', va='top', weight='bold', color=accent)
    m, v = max(wins, key=lambda pair: pair[1])
    ax.annotate(f'+{v:.2f} pp', (m, v), xytext=(0, 7), textcoords='offset points',
                ha='center', weight='bold', color=accent, fontsize=10.5)
    ax.set_xlabel('Targets in the library', labelpad=8, color=ink)

axes[0].set_ylabel('Top-1 gain (percentage points)', labelpad=8, color=ink)
fig.savefig(root / 'results/synergy.png', dpi=190, facecolor='white')
