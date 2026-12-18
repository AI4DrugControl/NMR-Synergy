import csv
import json
from collections import defaultdict
from pathlib import Path

from nmrsyn.coverage import Library, interval, winning_counts
from nmrsyn.evidence import replay

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
RESULTS = ROOT / 'results'


def records(path, name):
    with path.open(newline='') as f:
        yield from (r for r in csv.DictReader(f) if r['dataset'] == name)


def load_counts(name):
    counts = defaultdict(dict)
    for r in records(DATA / 'ranking_counts.csv', name):
        event = tuple(int(r[key]) for key in ('excluded_targets', 'excluded_others', 'require_target'))
        counts[r['rule'] + r['k']][event] = int(r['count'])
    return counts


def check_grid(design, counts, grid):
    sweep = {key: v for key, v in counts.items() if key in ('G', 'R') or key.startswith('W')}
    for size in sorted({b for b, k in grid}):
        full = dict(design.sweep(size, sweep))
        for b, k in grid:
            if size != b:
                continue
            row = grid[b, k]
            wins = winning_counts(full, f'W{k}')
            first, last = interval(wins)
            expected = tuple(int(row[x]) if row[x] else None for x in
                             ('feasible_min', 'feasible_max', 'first', 'last', 'winning_counts'))
            if (min(full), max(full), first, last, len(wins)) != expected:
                raise ValueError(f'Grid mismatch for size {size}, K={k}')
            both = bool(wins and first > min(full) and last < max(full))
            if both != (row['status'] == 'both'):
                raise ValueError('Inconsistent crossing status')


def compare_costs(grid):
    costs = {key: tuple(int(r[x]) for x in ('entry_min', 'exit_lower', 'exit_upper'))
             for key, r in grid.items() if r['status'] == 'both'}
    down = up = bounded = 0
    for (b, k), (entry, lo, hi) in costs.items():
        if not 0 <= entry < lo <= hi:
            raise ValueError(f'Invalid evidence bounds for size {b}, K={k}')
        bounded += lo < hi
        if entry and (b, k + 1) in costs:
            nxt, lower, upper = costs[b, k + 1]
            if nxt:
                down += upper * entry < lo * nxt
                up += lower * entry > hi * nxt
    print(f'  {len(grid)} settings checked, {len(costs)} with both crossings, {bounded} bounded exits')
    print(f'  Adjacent K comparisons of exit/entry cost: {down} decreases, {up} increases')


def benchmark(name, queries, size, k, library):
    design = Library(**library)
    counts = load_counts(name)
    grid = {(int(r['size']), int(r['k'])): r for r in records(RESULTS / 'sensitivity.csv', name)}
    sizes = {b for b, _ in grid}
    if len(sizes) != 15 or set(grid) != {(b, j) for b in sizes for j in range(1, 11)}:
        raise ValueError('Incomplete sensitivity grid')
    terms = {key: counts[key] for key in ('G', 'R', 'Rmax')}
    terms.update({key: counts[f'{key}{k}'] for key in 'WI'})
    full = dict(design.sweep(size, terms))
    scale = queries * design.denominator
    curves = []
    for m, hits in full.items():
        gain = hits['W'] - max(hits['G'], hits['R'])
        scores = [hits[key] for key in 'GRWI'] + [gain]
        curves.append([name, m, *(f'{100 * x / scale:.10f}' for x in scores)])

    evidence = json.loads((DATA / f'{name}_evidence.json').read_text())
    checks = [dict(dataset=name, **replay(side, evidence[side], design, size, full))
              for side in ('entry', 'exit')]
    entry, exit_cost = (row['minimum'] for row in checks)
    main = grid[size, k]
    if (entry, exit_cost, exit_cost) != tuple(int(main[x]) for x in ('entry_min', 'exit_lower', 'exit_upper')):
        raise ValueError('Evidence minima differ from the study table')

    print(f'{name} | n={queries}, size={size}, K={k}')
    print(f'  Reranking {interval(winning_counts(full))}, membership {interval(winning_counts(full, "I"))}')
    print(f'  Minimum evidence at entry and exit: {entry}, {exit_cost}')
    check_grid(design, counts, grid)
    compare_costs(grid)
    return curves, checks


def main():
    curves, checks = [], []
    for name, config in json.loads((DATA / 'design.json').read_text()).items():
        rows, evidence = benchmark(name, **config)
        curves.extend(rows)
        checks.extend(evidence)
    with (RESULTS / 'curves.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['dataset', 'm', 'generation', 'retrieval', 'reranking', 'membership', 'gain_pp'])
        writer.writerows(curves)
    with (RESULTS / 'boundaries.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=checks[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(checks)


if __name__ == '__main__':
    main()
