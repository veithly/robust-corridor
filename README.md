# robust-corridor

Find a least-cost **feedback policy** along a one-dimensional corridor with a
finite number of transfers. After each decision the actual displacement can
be any integer in the ride's closed interval. The controller sees this outcome
before picking the next ride. A blocked cell, or even one possible destination
outside the corridor, rules out that ride.

Python 3.10+, standard library only. Copy `robust_corridor.py` into your project.

## Example: two transfers, four positions

```pycon
>>> from robust_corridor import Ride, plan
>>> tolls = [[0, 0, 0, 0], [4, 7, 2, 3], [0, None, 1, 0]]
>>> routes = [[Ride(0, 1), Ride(0, 0, 2)], [Ride(0, 0), Ride(-1, -1, 2)]]
>>> p = plan(tolls, routes)
>>> p.cost[0]
(6, 9, 3, 5)
>>> p.action[0]
(1, 0, 0, 1)
>>> p.stress_path(1)
(1, 1, 0)

```

At position 1, the first ride might leave the traveler in position 1 or
deliver them to 2. If they stay in 1, a later move to the left is necessary
because the final position 1 is closed. This worst path costs 7 in tolls and
2 in ride fees. If the first ride delivers them to 2 instead, the second
decision is to stay. This is not a fixed route optimized in advance.

* `tolls[t][x]` is an exact integer (negative is allowed) or `None` for closed.
  All layers have the same positive width. The last layer is also charged.
* `actions[t]` is an ordered iterable of `Ride(lo, hi, fee=0)`. It may be
  empty, making all starts at this layer infeasible.
* `cost[t][x]` is the optimal worst-case remaining cost or `None` if impossible.
  Nonterminal layers also have `action[t][x]`, the selected zero-based ride
  index, and `worst[t][x]`, one maximizing destination. Both are `None`
  for an infeasible start. Ties favor the first ride, then the lowest destination.

## Method

Backward induction minimizes the ride fee plus the maximum next-layer cost
over the ride's translated interval, then adds the current toll. A monotone
deque computes every maximum for a ride in one pass, regardless of interval
length. Clearing the deque at blocked positions and rejecting any window
containing the last block handles infeasibility exactly.

With width W, L layers, and A rides total over all stages, the algorithm uses
O(W(L+A)) arithmetic/comparison operations, O(W) scratch, and O(WL+A) storage
including materialized input and returned policy. Integer bit costs depend on
magnitude. No randomness or floating-point infinities are used.

## Verification

Run `python -B -m unittest -v` and `python -B -m doctest README.md` here.
Tests include 729 exhaustive small grids and 450 seeded multistage instances
compared against recursive enumeration of all possible landings.

MIT license.
