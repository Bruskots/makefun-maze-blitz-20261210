[![make.fun](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![Rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/Bruskots/makefun-maze-blitz-20261210/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![Reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/Bruskots/makefun-maze-blitz-20261210/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

# 64-Maze Blitz solver

Entry for the [make.fun bounty "64-Maze Blitz: Fastest Python Solver Wins"](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142) ($2 prize pool).

`main.py` reads a batch of grid mazes and prints the fewest 4-directional steps
from `S` to `E` for each one (`-1` if `E` cannot be reached). Pure Python 3.13
standard library, no network.

## How to run

The grader runs one test at a time: it places the batch in `/input/<id>.in` and
reads the answers from `/output/<id>.out`. Just run:

```sh
python3 main.py
```

For a quick local check, pipe a batch through stdin instead and the answers
come back on stdout:

```sh
python3 main.py < sample.txt
```

Input format: line 1 is `T` (1–64 mazes). Each maze starts with `R C`
(2–120 each), then `R` lines of `C` characters (`.` open, `#` wall, `S` start,
`E` exit). Output is one integer per maze, one per line.

## How it is fast

Two exact engines, picked per maze:

- **Bitset BFS** for open mazes: each row of the search frontier is one Python
  integer (one bit per cell), so a whole BFS level costs O(rows) big-int
  operations done in C. Guarded by a row-iteration budget — a long winding
  corridor disguised as an open maze aborts to the second engine instead.
- **Bidirectional BFS** for corridor / wall-heavy mazes: expands one full
  level at a time, strictly alternating sides. The first level that yields a
  meeting candidate returns the smallest candidate of that level, which is
  provably the shortest path.

Local timings (this machine, Python 3.12, per-test cap 0.75 s): a 245k-cell
batch of 120×120 mazes runs in ~0.13–0.18 s; a batch of 17 Hamiltonian-snake
mazes in ~0.10 s.

## Tests

All three public examples (`ex1-brief`, `ex2-edges`, `p1-practice`) pass, and
61 randomized mazes (open rooms, walls, corridors, true Hamiltonian snakes,
unreachable, `S` next to `E`, 2×120 / 120×2 edge sizes) match an independent
reference BFS exactly.

## License

MIT — see [LICENSE](LICENSE).
