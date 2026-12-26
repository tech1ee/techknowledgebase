"""Render two exact synthetic populations with identical classic histogram fields."""
from pathlib import Path
from collections import Counter
import argparse
import json
import math
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt


def render(output_dir):
    population_a = [1 / 32] * 50 + [1 / 4] * 60
    population_b = [1 / 32] * 50 + [7 / 32] * 52 + [29 / 64] * 8
    boundaries = [.1, .5, math.inf]
    bucket_counts = lambda values: [sum(value <= bound for value in values) for bound in boundaries]
    assert bucket_counts(population_a) == bucket_counts(population_b) == [50, 110, 110]
    assert len(population_a) == len(population_b) == 110
    assert sum(population_a) == sum(population_b) == 16.5625
    def quantile(values):
        return sorted(values)[math.ceil(.99 * len(values)) - 1]
    actual_a, actual_b = quantile(population_a), quantile(population_b)
    assert actual_a == .25 and actual_b == .453125
    estimate = .1 + (.99 * 110 - 50) / (110 - 50) * (.5 - .1)
    assert .4926 < estimate < .4927
    output = Path(output_dir)
    paths = [output / ('netobs-histogram-ambiguity.' + suffix) for suffix in ['png', 'svg']]
    if any(path.exists() for path in paths):
        raise ValueError('use fresh output paths;do not overwrite existing evidence')
    output.mkdir(parents=True, exist_ok=True)
    matplotlib.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 12,
                                'svg.hashsalt': 'owned-netobs-histogram-v1'})
    fig, ax = plt.subplots(figsize=(10.4, 5.4))
    fig.subplots_adjust(left=.10, right=.97, bottom=.26, top=.78)
    fig.suptitle('Same histogram fields, different tails', y=.97, fontsize=19, fontweight='bold')
    fig.text(.5, .89, 'Both: 110 observations; sum 16.5625 s; cumulative buckets 50 at 0.1 s and 110 at 0.5 s',
             ha='center', fontsize=11)
    def cdf(values):
        counts = Counter(values)
        x, y, cumulative = [0], [0], 0
        for value in sorted(counts):
            cumulative += counts[value]
            x.append(value)
            y.append(cumulative / len(values))
        return x + [.55], y + [1]
    ax.axvspan(.1, .5, color='#64748b', alpha=.08)
    for values, color, label in [(population_a, '#0369a1', 'Population A: actual p99 = 0.250 s'),
                                  (population_b, '#c2410c', 'Population B: actual p99 = 0.453 s')]:
        x, y = cdf(values)
        ax.step(x, y, where='post', color=color, linewidth=2.5, label=label)
    ax.axvline(estimate, color='#7e22ce', linestyle='--', linewidth=1.8,
               label='Classic histogram estimate = 0.493 s')
    ax.axhline(.99, color='#475569', linestyle=':', linewidth=1)
    ax.text(.004, .96, '99%', fontsize=10, color='#475569')
    ax.scatter([.1, .5], [50 / 110, 1], color='#111827', zorder=5,
               label='Observed cumulative bucket endpoints')
    ax.annotate('50 / 110 by 0.1 s', (.1, 50 / 110), xytext=(.105, .32), fontsize=10,
                arrowprops={'arrowstyle': '-', 'color': '#475569'})
    ax.set(xlim=(0, .55), ylim=(0, 1.07), xlabel='Synthetic duration (seconds)',
           ylabel='Cumulative fraction')
    ax.set_xticks([0, .1, .2, .3, .4, .5])
    ax.grid(axis='y', alpha=.2)
    ax.spines[['top', 'right']].set_visible(False)
    ax.legend(loc='upper center', bbox_to_anchor=(.5, -.28), ncol=2, fontsize=10, frameon=False)
    fig.savefig(paths[0], dpi=160)
    fig.savefig(paths[1], metadata={'Date': None})
    plt.close(fig)
    return {'matplotlib': matplotlib.__version__, 'population_count': 110,
            'sum_seconds': 16.5625, 'cumulative_counts': [50, 110, 110],
            'actual_nearest_rank_p99': {'A': actual_a, 'B': actual_b},
            'classic_interpolated_p99': estimate, 'outputs': [str(path) for path in paths],
            'scope': 'Exact binary-fraction synthetic populations,not measured request latency. Identical count,sum and retained cumulative buckets do not identify exact p99.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-dir', required=True)
    args = parser.parse_args()
    print(json.dumps(render(args.output_dir), indent=2))
