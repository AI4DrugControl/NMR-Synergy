from collections import Counter, defaultdict
from typing import NamedTuple

from .coverage import Library

SCALE = 10_000_000


class Query(NamedTuple):
    target: int
    pool: set
    scores: dict
    ranks: dict
    higher: set


def units(ids):
    return frozenset((i, j) for i in ids for j in (0, 1))


def bound(q, i, seen, high):
    h, c = q.scores[i]
    return 2 * ((h if (i, 0) in seen else high * SCALE) +
                2 * (c if (i, 1) in seen else high * SCALE))


def prepare(rows, k):
    groups = defaultdict(list)
    terms = {name: Counter() for name in ('G', 'R', 'Rmax', 'W', 'I')}
    library = {i for _, _, refs in rows for i, _, _ in refs}
    targets = library & {y for y, _, _ in rows}
    T, D = len(targets), len(library - targets)
    if not rows or not isinstance(k, int) or k < 1:
        raise ValueError('Expected nonempty queries and a positive candidate limit')

    def event(ids, required=1):
        return len(ids & targets), len(ids - targets), required

    for y, order, refs in rows:
        scores = {i: (h, c) for i, h, c in refs}
        if len(scores) != len(refs) or any(type(v) is not int or not 0 <= v <= SCALE
                                            for pair in scores.values() for v in pair):
            raise ValueError('Expected unique references and integer scores in [0, 10000000]')
        if any(type(i) is not int for i in [y, *order, *scores]) or (y in library and y not in scores):
            raise ValueError('Use integer IDs and supply every reference of the query formula')
        catalog = frozenset(scores)
        pool = catalog.intersection(order[:k])
        ranks = {i: (2 * (h + 2 * c), -i) for i, (h, c) in scores.items()}
        higher = {i for i in catalog if ranks[i] > ranks[y]} if y in catalog else set()
        groups[catalog].append(Query(y, pool, scores, ranks, higher))
        if order and order[0] == y:
            terms['G'][0, 0, 0] += 1
            for name in ('R', 'Rmax', 'W', 'I'):
                terms[name][event(catalog if name.startswith('R') else pool, 0)] += 1
        if y in catalog:
            terms['R'][event(higher)] += 1
            terms['Rmax'][0, 0, 1] += 1
        if y in pool:
            terms['W'][event(higher & pool)] += 1
            terms['I'][event(pool.intersection(order[:order.index(y)]))] += 1

    if sum(map(len, groups)) != len(library):
        raise ValueError('Formula catalogues must be identical or disjoint')
    design = Library(T, D, max(len(g & targets) for g in groups),
                     max(len(g - targets) for g in groups))
    return design, terms, groups, targets
