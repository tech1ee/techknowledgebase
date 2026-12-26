"""Render the declared unit-width water example, not a runtime benchmark.
Run: uv run --no-project --with matplotlib==3.10.8 render_monotonic_water_layers.py
"""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Patch
from monotonic_stack_models import trap_layers

assert trap_layers([3, 1, 2]) == 1
assert trap_layers([3, 1, 2, 3]) == 3
plt.rcParams.update({'svg.fonttype': 'none', 'svg.hashsalt': 'monotonic-water-layers',
                     'font.size': 11, 'font.family': 'DejaVu Sans'})
fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
old, new, bar = '#3b82f6', '#14b8a6', '#64748b'
for ax, heights, title in zip(axes, ([3, 1, 2], [3, 1, 2, 3]),
                              ('Before: water area 1', 'After the fourth wall: water area 3')):
    for i, height in enumerate(heights):
        ax.add_patch(Rectangle((i, 0), 1, height, facecolor=bar, edgecolor='white'))
    ax.add_patch(Rectangle((1, 1), 1, 1, facecolor=old, edgecolor='white'))
    ax.text(1.5, 1.5, '1', color='white', ha='center', va='center', weight='bold')
    if len(heights) == 4:
        ax.add_patch(Rectangle((1, 2), 2, 1, facecolor=new, edgecolor='white'))
        ax.text(2, 2.5, '+2', color='#092f2b', ha='center', va='center', weight='bold')
    ax.set(xlim=(-0.15, 4.15), ylim=(0, 3.35), title=title, xlabel='Bar index',
           xticks=[i + 0.5 for i in range(len(heights))], xticklabels=range(len(heights)),
           yticks=[0, 1, 2, 3], aspect='equal')
    ax.spines[['right', 'top']].set_visible(False)
axes[0].set_ylabel('Height in unit cells')
fig.legend(handles=[Patch(color=bar, label='Bar'), Patch(color=old, label='Existing water'),
                    Patch(color=new, label='New upper layer')],
           loc='lower center', ncol=3, frameon=False)
fig.suptitle('The new layer adds two cells without recounting the old cell', weight='bold')
fig.tight_layout(rect=(0, 0.12, 1, 0.93))
out = Path(__file__).resolve().parent.parent / 'figures'
out.mkdir(exist_ok=True)
for extension in ('png', 'svg'):
    metadata = {'Date': None} if extension == 'svg' else {}
    fig.savefig(out / ('monotonic-water-layers.' + extension), dpi=160, metadata=metadata)
plt.close(fig)
print(json.dumps({'renderer': 'Matplotlib', 'version': matplotlib.__version__,
                  'model_assertions': 2, 'figures': 1, 'declared_water_areas': [1, 3],
                  'new_upper_band_area': 2, 'benchmark_or_observed_data': False}))
