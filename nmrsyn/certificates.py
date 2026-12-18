from collections import Counter
from functools import partial
from itertools import combinations, product
from operator import add

from .optimization import cover, frontier, merge_groups, priority
from .ranking import bound, units


def certify(entry, groups, targets, design, size, full, wins):
    ms = design.compositions(size)
    weight = partial(design.weight, size)

    def event(ids):
        return len(ids & targets), len(ids - targets), 1

    win = wins[0] if entry else wins[-1]
    out = win + (-1 if entry else 1)
    if out not in ms:
        return None
    tests = range(win, ms.start - 1, -1) if entry else range(win, ms.stop)
    active = [[q for q in block if q.target in q.scores and
               (not entry or q.target in q.pool and len(q.pool) > 1)] for block in groups.values()]
    active = [block for block in active if block and len(block[0].scores) > 1]

    def gap(m):
        return full[m]['W'] - full[m]['G' if entry else 'R']

    def hit(m, e, shift=0):
        return 0 if e is None else weight(m, e[0], e[1] + shift, 1)

    def points(q, above):
        return event(above & q.pool) if q.target in q.pool else None, event(above)

    def witnesses(block):
        forced, edges = set(), set()
        for q in block:
            t = q.target
            orig = points(q, q.higher)
            for i in (q.pool if entry else q.scores.keys()) - {t}:
                high, low = (i, t) if i in q.higher else (t, i)
                pair = units([t, i])
                for n in (1, 2):
                    for hidden in combinations(pair, n):
                        if not forced.isdisjoint(hidden):
                            continue
                        seen = pair.difference(hidden)
                        a, b = (bound(q, high, seen, 0), -high), (bound(q, low, seen, 1), -low)
                        if a >= b:
                            continue
                        ranks = q.ranks | {high: a, low: b}
                        new = points(q, {j for j in ranks if ranks[j] > ranks[t]})
                        for m in (win, out):
                            w, r = (full[m][key] + hit(m, x) - hit(m, z)
                                    for key, x, z in zip('WR', new, orig))
                            if (w > max(full[m]['G'], r)) != (m == win):
                                if n == 1:
                                    forced.update(hidden)
                                else:
                                    edges.add(frozenset(hidden))
                                break
        return forced, frozenset(e for e in edges if forced.isdisjoint(e))

    def cases(q, seen, up, left=entry):
        t = q.target
        shared = q.pool - {t} if t in q.pool else set()
        lo, hi = (bound(q, t, seen, d) for d in (0, 1))
        rivals = {i: bound(q, i, seen, up ^ (i in shared)) + (i < t)
                  for i in (shared if left else q.scores.keys() - {t})}
        levels = {(lo, hi)[up if left else 1 - up]}
        if not left:
            levels.update(rivals[i] + up - 1 for i in shared)
        for x in levels:
            if lo <= x <= hi:
                yield x, *points(q, {i for i, v in rivals.items() if v > x})

    parts = [(block, *witnesses(block)) for block in active]
    forced = set().union(*(p[1] for p in parts))
    tau = sum(cover(edges) for _, _, edges in parts)
    result = dict(mandatory=len(forced), cover=tau, pair_bound=len(forced) + tau, minimum=None)
    floor = Counter()
    for block in active:
        for q in block:
            if q.target in q.pool:
                floor[next(cases(q, forced, 0, True))[1]] += 1
                floor[event(q.higher & q.pool)] -= 1
    if entry:
        if any(full[m]['Rmax'] > full[m]['G'] for m in tests):
            return result
    elif any(full[m]['W'] + sum(n * hit(m, e) for e, n in floor.items() if n)
             <= full[m]['G'] for m in tests):
        return result

    inside, outside = gap(win), -gap(out)

    def fits(a, b):
        return a < inside and b <= outside

    def local(block, must, edges):
        special = {q.target for q in block}
        special.update(i for q in block if q.target in q.pool for i in q.pool)
        other = set() if entry else block[0].scores.keys() - special
        extra = units(other)
        free = sorted(units(special) - must)
        by_id = {i: [e for e in edges if e & units([i])] for i in other}
        for bits in product((0, 1), repeat=len(free)):
            fixed = (must - extra) | {i for i, v in zip(free, bits) if v}
            known = fixed | extra
            if any(e.isdisjoint(known) for e in edges):
                continue
            rules, blocks = [], []
            for up, m in enumerate((win, out)):
                sign = 2 * up - 1
                for q in block:
                    w0, r0 = points(q, q.higher)
                    base = hit(m, w0) - (0 if entry else hit(m, r0))
                    block_rules = []
                    for x, w, r in cases(q, known, up):
                        block_rules.append((len(rules), hit(m, w) - base, r))
                        rules.append((q, x, up))
                    blocks.append((up, m, sign, block_rules))

            def risk(key):
                loss = [0, 0]
                for up, m, sign, variants in blocks:
                    loss[up] += max(sign * (v - (0 if entry else hit(m, r, sign * key[j])))
                                    for j, v, r in variants)
                return loss

            zero = (0,) * len(rules)
            if not fits(*risk(zero)):
                continue
            states = {zero: fixed}
            for i in sorted(other):
                pair = units([i])
                options = {}
                for choice in (set(), {(i, 1)}, {(i, 0)}, pair):
                    if not (pair & must) <= choice or any(e.isdisjoint(fixed | choice)
                            for e in by_id[i]):
                        continue
                    delta = tuple(int((bound(q, i, choice, d) + (i < q.target) > x)
                                      != (q.ranks[i][0] + (i < q.target) > x)) for q, x, d in rules)
                    options.setdefault(delta, choice)
                temp = {}
                for (key, used), (change, choice) in product(states.items(), options.items()):
                    new = tuple(map(add, key, change))
                    if new in temp and len(temp[new]) <= len(used) + len(choice):
                        continue
                    if new == key or fits(*risk(new)):
                        temp[new] = used | choice
                states = temp
                if not states:
                    break
            for key, chosen in states.items():
                yield len(chosen), *risk(key), chosen

    def verified(chosen):
        for up, positions in enumerate((tests[:1], tests[1:])):
            changes = Counter()
            for block in active:
                for q in block:
                    w, r = points(q, q.higher)
                    base = w, None if entry else r
                    states = frozenset((i, None if entry else j) for _, i, j in cases(q, chosen, up))
                    if states != {base}:
                        changes[base, states] += 1
            for m in positions:
                def value(pair):
                    return hit(m, pair[0]) - hit(m, pair[1])
                worst = max if up else min
                margin = gap(m) + sum(n * (worst(map(value, states)) - value(base))
                                      for (base, states), n in changes.items())
                if (margin > 0) == bool(up):
                    return False
        return True

    fronts = [frontier(sorted(local(*p), key=priority)) for p in parts]
    dp = merge_groups(fronts, inside, outside)
    if not dp:
        return result
    result['lower'] = dp[0][0]
    for n, _, _, path in dp:
        if n > result['lower']:
            break
        chosen = set()
        while path:
            path, read = path
            chosen.update(read)
        if n >= result['pair_bound'] and verified(chosen):
            result.update(minimum=n, selected=sorted('HC'[j] + str(i) for i, j in chosen))
            break
    return result
