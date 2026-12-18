import json
import unittest
from itertools import combinations, product
from pathlib import Path

from nmrsyn import analyze
from nmrsyn.optimization import cover, merge_groups

ROWS = json.loads(Path(__file__).with_name('example.json').read_text())


def hits(row, library):
    target, order, refs = row
    scores = {i: (h + 2 * c, -i) for i, h, c in refs if i in library}
    available = [i for i in order[:2] if i in scores]
    first = order[0]
    return (first == target, max(scores, key=scores.get, default=first) == target,
            max(available, key=scores.get, default=first) == target,
            (available[0] if available else first) == target)


class AnalysisTest(unittest.TestCase):
    def test_all_sublibraries(self):
        targets = {y for y, _, _ in ROWS}
        catalogue = {i for _, _, refs in ROWS for i, _, _ in refs}
        summary, curves = analyze(ROWS, 5, 2)
        for m, *values in curves:
            subsets = [s for s in combinations(catalogue, 5) if len(targets.intersection(s)) == m]
            outcomes = [hits(row, s) for s in subsets for row in ROWS]
            for observed, column in zip(values, zip(*outcomes)):
                self.assertAlmostEqual(observed, 100 * sum(column) / len(column))
        self.assertEqual((summary['first'], summary['last']), (2, 3))
        for key, cost in [('entry', 6), ('exit', 11)]:
            self.assertEqual(summary[key]['minimum'], cost)
            self.assertEqual(len(set(summary[key]['selected'])), cost)

    def test_strict_win_and_fallback(self):
        result, curves = analyze(ROWS, 3, 1)
        self.assertEqual(result['wins'], 0)
        self.assertTrue(all(g == w == i for _, g, r, w, i in curves))
        self.assertEqual(analyze(ROWS, 0)[1], [[0, 50, 50, 50, 50]])

    def test_ties(self):
        refs = [[1, 4, 0], [2, 0, 2]]
        _, curve = analyze([[1, [2, 1], refs]], 2)
        self.assertEqual(curve, [[1, 0, 100, 100, 0]])

    def test_pair_and_group_constraints(self):
        edges = frozenset(map(frozenset, [(0, 1), (1, 2), (2, 0), (2, 3)]))
        self.assertEqual(cover(edges), 2)
        groups = [[(0, 3, 4, None), (1, 0, 1, None), (2, 0, 0, None)],
                  [(1, 2, 2, None), (3, 0, 0, None)]]
        for inside, outside in product(range(1, 7), repeat=2):
            minimum = min(x[0] + y[0] for x, y in product(*groups)
                          if x[1] + y[1] < inside and x[2] + y[2] <= outside)
            self.assertEqual(merge_groups(groups, inside, outside)[0][0], minimum)


if __name__ == '__main__':
    unittest.main()
