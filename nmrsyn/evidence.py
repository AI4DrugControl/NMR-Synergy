from .coverage import winning_counts
from .optimization import cover, merge_groups


def replay(side, evidence, design, size, full):
    left = side == 'entry'
    wins = winning_counts(full)
    win = wins[0] if left else wins[-1]
    neighbor = win + (-1 if left else 1)
    tests = range(win, min(full) - 1, -1) if left else range(win, max(full) + 1)

    def gap(m):
        return full[m]['W'] - full[m]['G' if left else 'R']

    def hit(m, event):
        return design.weight(size, m, *event) if event else 0

    tau = sum(n * cover(frozenset(map(frozenset, edges))) for n, edges in evidence['graphs'])
    pair_bound = evidence['forced'] + tau
    fronts, selected = [], [0, 0, 0]
    for count, index, options in evidence['options']:
        fronts.extend([[(*point, None) for point in options]] * count)
        for j, value in enumerate(options[index]):
            selected[j] += count * value
    optima = merge_groups(fronts, gap(win), -gap(neighbor))
    if not optima or optima[0][0] != selected[0] or selected[0] < pair_bound:
        raise ValueError('Inconsistent minimum evidence cost')

    for m in tests:
        if left:
            separated = full[m]['Rmax'] <= full[m]['G']
        else:
            floor = sum(n * hit(m, e) for e, n in evidence['floor'])
            separated = full[m]['W'] + floor > full[m]['G']
        if not separated:
            raise ValueError(f'Baseline separation failed at {m}')

        def value(pair):
            return hit(m, pair[0]) - hit(m, pair[1])

        outside = m != win
        extreme = max if outside else min
        changes = evidence['variations'][outside]
        delta = sum(n * (extreme(map(value, states)) - value(base)) for base, states, n in changes)
        if m in (win, neighbor) and (delta if outside else -delta) != selected[1 + outside]:
            raise ValueError('Selected losses do not match score envelopes')
        if (gap(m) + delta > 0) == outside:
            raise ValueError(f'Unstable {side} at {m}')

    return dict(side=side, m=win, forced=evidence['forced'], cover=tau, pair_bound=pair_bound,
                minimum=selected[0], checked_counts=len(tests))
