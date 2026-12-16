import itertools
import random
import unittest
from functools import cache
from robust_corridor import Ride, plan


def oracle(tolls, moves):
    """Recursive adversary loop; never uses interval maxima shortcuts."""
    width = len(tolls[0])

    @cache
    def solve(t, x):
        if not 0 <= x < width or tolls[t][x] is None:
            return None
        if t == len(moves):
            return tolls[t][x], None, None
        choices = []
        for i, m in enumerate(moves[t]):
            children = [(solve(t+1, y), y) for y in range(x+m.lo, x+m.hi+1)]
            if any(child is None for child, _ in children):
                continue
            worst, neg_y = max((child[0], -y) for child, y in children)
            choices.append((tolls[t][x] + m.fee + worst, i, -neg_y))
        return min(choices) if choices else None

    return solve


class TestCorridor(unittest.TestCase):
    def check(self, tolls, actions):
        ref = oracle(tolls, actions)
        result = plan(tolls, actions)
        for t, row in enumerate(tolls):
            for x in range(len(row)):
                value, a, y = ref(t,x) or (None, None, None)
                self.assertEqual(result.cost[t][x], value)
                if t < len(actions):
                    self.assertEqual((result.action[t][x], result.worst[t][x]), (a,y))
                if t:
                    continue
                path = result.stress_path(x)
                if value is None:
                    self.assertIsNone(path)
                    continue
                self.assertEqual(len(path), len(tolls))
                paid = sum(tolls[i][z] for i,z in enumerate(path))
                for j, (z, u) in enumerate(zip(path,path[1:])):
                    m = actions[j][result.action[j][z]]
                    self.assertTrue(m.lo <= u-z <= m.hi)
                    paid += m.fee
                self.assertEqual(paid, value)

    def test_exhaustive(self):
        for cells in itertools.product([None, -1, 4], repeat=6):
            self.check([cells[:3], cells[3:]], [[Ride(-1,0), Ride(0,1), Ride(0,0,3)]])

    def test_multistage(self):
        rng = random.Random(4107)
        for _ in range(450):
            width = rng.randint(1, 12)
            stages = rng.randint(0, 5)
            tolls = [[rng.choice((None, -5, -3, 0, 2, 8, 9)) for x in range(width)]
                     for _ in range(stages+1)]
            actions = [[Ride(lo, lo+rng.randint(0,3), rng.randint(-2,3))
                        for lo in rng.choices(range(-3,4),k=rng.randrange(8))]
                       for _ in range(stages)]
            self.check(tolls, actions)

    def test_ties(self):
        p = plan([[0]*5, [3]*5], [[Ride(-1,1), Ride(0,0)]])
        self.assertEqual(p.action[0], (1,0,0,0,1))
        self.assertEqual(p.worst[0], (0,0,1,2,4))
        self.assertEqual(p.stress_path(3),(3,2))

    def test_blocked(self):
        p = plan([[0]*5,[0,0,None,1,0]], [[Ride(-1,1)]])
        self.assertEqual(p.cost[0], (None,)*5)
        self.assertIsNone(p.stress_path(1))
        self.assertEqual(plan([[1],[2]],[[]]).cost[0], (None,))

    def test_large_integers(self):
        n = 10**80
        p = plan([[n],[-n]], [[Ride(-n,n), Ride(0,0,n)]])
        self.assertEqual(p.cost[0], (n,))
        self.assertEqual(p.stress_path(0), (0,0))

    def test_bad_inputs(self):
        for rows, actions in [([], []), ([[]], []), ([[0],[0,1]], [[]]), ([[1],[2]], [])]:
            with self.assertRaises(ValueError):
                plan(rows, actions)
        with self.assertRaises(ValueError):
            Ride(4,2)
        with self.assertRaises(TypeError):
            Ride(True,2)
        with self.assertRaises(TypeError):
            plan([[0],[0]], [[2]])
        with self.assertRaises(TypeError):
            plan([[0.1]], [])
        with self.assertRaises(ValueError):
            plan([[0]], []).stress_path(-1)


if __name__ == '__main__':
    unittest.main()
