from bisect import bisect_right
from collections import Counter
from functools import cache
from heapq import merge
from operator import itemgetter

priority = itemgetter(0, 1, 2)


@cache
def cover(edges):
    if not edges:
        return 0
    v = Counter(i for edge in edges for i in edge).most_common(1)[0][0]
    near = set().union(*(e for e in edges if v in e)) - {v}
    return min(len(s) + cover(frozenset(e for e in edges if e.isdisjoint(s)))
               for s in ({v}, near))


def frontier(rows):
    keys, values, best = [], [], []
    for n, a, b, selected in rows:
        j = bisect_right(keys, a)
        if j and values[j - 1] <= b:
            continue
        best.append((n, a, b, selected))
        i = j - int(j > 0 and keys[j - 1] == a)
        while j < len(keys) and values[j] >= b:
            j += 1
        keys[i:j], values[i:j] = [a], [b]
    return best


def merge_groups(fronts, inside, outside):
    def combine(item, pool):
        j, c, d, read = item
        for i, a, b, path in pool:
            if a + c < inside and b + d <= outside:
                yield i + j, a + c, b + d, (path, read)

    dp = [(0, 0, 0, None)]
    for f in sorted(fronts, key=lambda v: (any(z[1] for z in v), len(v))):
        dp = frontier(merge(*(combine(x, dp) for x in f), key=priority))
    return dp
