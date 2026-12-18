from .certificates import certify as solve
from .coverage import winning_counts
from .ranking import prepare


def analyze(rows, size, k=5, certify=True):
    design, terms, groups, targets = prepare(rows, k)
    full = dict(design.sweep(size, terms))
    wins = winning_counts(full)
    scale = design.denominator * len(rows)
    curves = [[m, *(100 * hits[x] / scale for x in 'GRWI')] for m, hits in full.items()]
    summary = dict(first=wins[0] if wins else None, last=wins[-1] if wins else None, wins=len(wins))
    if certify and wins:
        for side in ('entry', 'exit'):
            summary[side] = solve(side == 'entry', groups, targets, design, size, full, wins)
    return summary, curves
