"""Export counted work and synthetic cost curves; no machine timing is plotted."""
from pathlib import Path
import json
import os
import tempfile

HERE = Path(__file__).resolve().parent
from complexity_models import DoublingBuffer, crossover


def render():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                         'svg.hashsalt': 'tech-complexity-models-20261031'})
    sizes = list(range(1, 65))
    buffer = DoublingBuffer()
    individual, cumulative = [], []
    for n in sizes:
        buffer.append(n)
        individual.append(buffer.last_cost)
        cumulative.append(buffer.copies + buffer.writes)
    curves = [10**(k / 20) for k in range(1, 161)]
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.4), constrained_layout=True)
    axes[0].plot(sizes, individual, color='#b34836', label='One append')
    axes[0].set(xlabel='Append number n', ylabel='Counted entry operations', title='Individual appends have resize spikes')
    axes[0].legend(fontsize=8, loc='upper left')
    axes[1].plot(sizes, cumulative, color='#215f9d', label='Cumulative declared operations')
    axes[1].plot(sizes, [3*n for n in sizes], '--', color='#777777', label='3n upper comparison')
    axes[1].set(xlabel='Number of appends n', ylabel='Counted entry operations', title='Total work stays below 3n')
    axes[1].legend(fontsize=8, loc='upper left')
    axes[2].loglog(curves, [n*n for n in curves], label='A(n) = n²', color='#b34836')
    axes[2].loglog(curves, [1_000_000*n for n in curves], label='B(n) = 1,000,000n', color='#215f9d')
    axes[2].scatter([1_000_000], [10**12], color='black', s=20, zorder=5)
    axes[2].annotate('Equal at n = 1,000,000', (1_000_000, 10**12), xytext=(30, 10**14),
                     arrowprops={'arrowstyle': '->'}, fontsize=9)
    axes[2].set(xlabel='Input size n (log scale)', ylabel='Synthetic work units (log scale)', title='Growth class alone does not pick a winner')
    axes[2].legend(fontsize=8, loc='lower right')
    for axis in axes: axis.grid(alpha=.2)
    fig.suptitle('Declared operation models — not elapsed time, allocation bytes or a runtime growth policy', fontsize=12)
    output = HERE.parent / 'figures'
    output.mkdir(exist_ok=True)
    paths = []
    for suffix in ['svg', 'png']:
        path = output / ('complexity-operation-models.' + suffix)
        fig.savefig(path, dpi=150, metadata={'Date': None} if suffix=='svg' else {'Software':'tech operation models'})
        paths.append(str(path))
    plt.close(fig)
    assert cumulative[8] == 24 and individual[8] == 9
    assert crossover(1_000_000) == (10**12, 10**12)
    return {'paths': paths, 'Matplotlib': matplotlib.__version__,
            'append_numbers': sizes, 'single_append_counts': individual, 'cumulative_counts': cumulative,
            'crossover': {'n': 1_000_000, 'work_each': 10**12},
            'scope': 'Exact declared entry-copy/write model plus analytic synthetic functions; neither curve is a benchmark.'}


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(prefix='tech-complexity-mpl-') as directory:
        os.environ['MPLCONFIGDIR'] = directory
        print(json.dumps(render(), indent=2))
