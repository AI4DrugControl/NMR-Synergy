from dataclasses import dataclass
from functools import cache, cached_property
from math import perm


def falling(n, degree):
    values = [1]
    for i in range(degree):
        values.append(values[-1] * (n - i))
    return values


@dataclass(frozen=True)
class Library:
    targets: int
    others: int
    max_targets: int
    max_others: int

    @cached_property
    def denominator(self):
        return perm(self.targets, self.max_targets) * perm(self.others, self.max_others)

    def compositions(self, size):
        if not 0 <= size <= self.targets + self.others:
            raise ValueError('Library size outside the catalogue')
        return range(max(0, size - self.others), min(self.targets, size) + 1)

    @cache
    def factor(self, u, v, required):
        return self.denominator // (perm(self.targets, u + required) * perm(self.others, v))

    def weight(self, size, m, u, v, required):
        return (self.factor(u, v, required) * (m if required else 1)
                * perm(self.targets - m, u) * perm(self.others - size + m, v))

    def sweep(self, size, terms):
        coeff = {key: [(u, v, s, n * self.factor(u, v, s)) for (u, v, s), n in events.items()]
                 for key, events in terms.items()}
        for m in self.compositions(size):
            a = falling(self.targets - m, self.max_targets)
            b = falling(self.others - size + m, self.max_others)
            required = (1, m)
            yield m, {key: sum(c * required[s] * a[u] * b[v] for u, v, s, c in row)
                      for key, row in coeff.items()}


def winning_counts(full, rule='W'):
    return [m for m, hits in full.items() if hits[rule] > max(hits['G'], hits['R'])]


def interval(counts):
    if counts and counts[-1] - counts[0] + 1 != len(counts):
        raise ValueError('Disconnected winning set')
    return (counts[0], counts[-1]) if counts else (None, None)
