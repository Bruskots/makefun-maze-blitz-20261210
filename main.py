#!/usr/bin/env python3
"""64-Maze Blitz solver — fast exact shortest paths for batches of grid mazes.

Reads a batch of mazes from /input/<id>.in (or stdin as a fallback) and writes
one answer per maze to /output/<id>.out (or stdout): the fewest 4-directional
steps from 'S' to 'E', or -1 when 'E' cannot be reached.

Two exact engines, picked per maze:

* bitset BFS — for open mazes. Each row of the frontier is one Python int
  (one bit per cell), so a whole BFS level costs O(rows) big-int ops in C.
  Very fast on wide open rooms, where a cell-by-cell BFS would visit every
  cell. Guarded by a row-iteration budget: if the search runs long (a long
  winding corridor disguised as an open maze) it aborts and falls back.
* bidirectional BFS — for corridor / wall-heavy mazes. Expands strictly one
  level at a time, alternating sides; the first level that yields a meeting
  candidate returns the minimum candidate of that level, which is provably
  the shortest path (the middle node of any shortest path is always met no
  later than any longer meeting).

Only the Python 3.13 standard library is used. No network access.
"""

import os
import sys

WALL = 35  # ord('#')

# Row-iteration budget for the bitset engine; past this, fall back to the
# bidirectional engine instead of grinding through a long corridor.
BITSET_BUDGET = 60000


def solve_bitset(open_rows, rows_n, sr, sc, er, ec):
    """Level-by-level BFS with one int bitmask per row.

    open_rows[r] has bit c set iff cell (r, c) is traversable.
    Returns the shortest distance, -1 if unreachable, or None if the
    row-iteration budget is exceeded (caller falls back).

    The row lists carry a zero sentinel at each end, so the hot loop needs
    no boundary tests when pulling the frontier rows above and below.
    """
    op = [0] + open_rows + [0]
    frontier = [0] * (rows_n + 2)
    visited = [0] * (rows_n + 2)
    sr += 1
    er += 1
    frontier[sr] = 1 << sc
    visited[sr] = frontier[sr]
    ebit = 1 << ec
    rlo = rhi = sr
    dist = 0
    spent = 0
    while True:
        dist += 1
        nxt = [0] * (rows_n + 2)
        any_frontier = False
        nlo = rows_n + 1
        nhi = 0
        # Real rows only (1..rows_n); the zero sentinels at 0 and
        # rows_n+1 can never hold frontier bits (op is 0 there).
        lo = rlo - 1
        if lo < 1:
            lo = 1
        hi = rhi + 1
        if hi > rows_n:
            hi = rows_n
        for r in range(lo, hi + 1):
            spent += 1
            if spent > BITSET_BUDGET:
                return None
            f = frontier[r]
            v = ((f << 1) | (f >> 1) | frontier[r - 1] | frontier[r + 1]) \
                & op[r] & ~visited[r]
            nxt[r] = v
            if v:
                any_frontier = True
                if r < nlo:
                    nlo = r
                if r > nhi:
                    nhi = r
        if not any_frontier:
            return -1
        if nxt[er] & ebit:
            return dist
        for r in range(nlo, nhi + 1):
            visited[r] |= nxt[r]
        frontier = nxt
        rlo = nlo
        rhi = nhi


def solve_bidir(grid, width, start, goal):
    """Bidirectional BFS on a wall-padded flat grid (bytes, '#' = wall).

    Expands one full level at a time, strictly alternating sides. When a
    level produces a meeting candidate, the smallest candidate of that
    level is the shortest path length. Returns -1 if unreachable.
    """
    n = len(grid)
    dist_a = [-1] * n
    dist_b = [-1] * n
    dist_a[start] = 0
    dist_b[goal] = 0
    fa = [start]
    fb = [goal]
    da = 0
    db = 0
    w = width
    while fa and fb:
        # Expand one level from the start side.
        da += 1
        nxt = []
        append = nxt.append
        best = -1
        for u in fa:
            v = u - 1
            if grid[v] != WALL and dist_a[v] == -1:
                dist_a[v] = da
                dv = dist_b[v]
                if dv != -1 and (best == -1 or da + dv < best):
                    best = da + dv
                append(v)
            v = u + 1
            if grid[v] != WALL and dist_a[v] == -1:
                dist_a[v] = da
                dv = dist_b[v]
                if dv != -1 and (best == -1 or da + dv < best):
                    best = da + dv
                append(v)
            v = u - w
            if grid[v] != WALL and dist_a[v] == -1:
                dist_a[v] = da
                dv = dist_b[v]
                if dv != -1 and (best == -1 or da + dv < best):
                    best = da + dv
                append(v)
            v = u + w
            if grid[v] != WALL and dist_a[v] == -1:
                dist_a[v] = da
                dv = dist_b[v]
                if dv != -1 and (best == -1 or da + dv < best):
                    best = da + dv
                append(v)
        if best != -1:
            return best
        fa = nxt
        if not fa:
            break
        # Expand one level from the goal side.
        db += 1
        nxt = []
        append = nxt.append
        best = -1
        for u in fb:
            v = u - 1
            if grid[v] != WALL and dist_b[v] == -1:
                dist_b[v] = db
                dv = dist_a[v]
                if dv != -1 and (best == -1 or db + dv < best):
                    best = db + dv
                append(v)
            v = u + 1
            if grid[v] != WALL and dist_b[v] == -1:
                dist_b[v] = db
                dv = dist_a[v]
                if dv != -1 and (best == -1 or db + dv < best):
                    best = db + dv
                append(v)
            v = u - w
            if grid[v] != WALL and dist_b[v] == -1:
                dist_b[v] = db
                dv = dist_a[v]
                if dv != -1 and (best == -1 or db + dv < best):
                    best = db + dv
                append(v)
            v = u + w
            if grid[v] != WALL and dist_b[v] == -1:
                dist_b[v] = db
                dv = dist_a[v]
                if dv != -1 and (best == -1 or db + dv < best):
                    best = db + dv
                append(v)
        if best != -1:
            return best
        fb = nxt
        if not fb:
            break
    return -1


def solve_one(rows, nrows, ncols):
    """Shortest S->E distance for one maze; rows are bytes tokens."""
    sr = sc = er = ec = -1
    walls = 0
    for i, row in enumerate(rows):
        j = row.find(b"S")
        if j != -1:
            sr = i
            sc = j
        j = row.find(b"E")
        if j != -1:
            er = i
            ec = j
        walls += row.count(b"#")
    total = nrows * ncols
    # Open mazes go to the bitset engine (guarded by its budget); the
    # rest go straight to bidirectional BFS.
    if total >= 2000 and (total - walls) * 20 >= total * 11:
        open_rows = []
        for row in rows:
            m = 0
            # Iterate right-to-left so that bit c is column c: then the
            # start bit is (1 << sc), the exit bit is (1 << ec), and a
            # left shift moves the frontier one column to the right.
            for ch in reversed(row):
                m = (m << 1) | (ch != WALL)
            open_rows.append(m)
        d = solve_bitset(open_rows, nrows, sr, sc, er, ec)
        if d is not None:
            return d
    # Bidirectional BFS on a wall-padded flat grid.
    width = ncols + 2
    pad = b"#" * width
    grid = pad + b"".join(b"#" + row + b"#" for row in rows) + pad
    start = (sr + 1) * width + sc + 1
    goal = (er + 1) * width + ec + 1
    return solve_bidir(grid, width, start, goal)


def solve_all(data):
    """Parse a whole batch (bytes) and return the list of answers."""
    toks = data.split()
    if not toks:
        return []
    t = int(toks[0])
    i = 1
    out = []
    for _ in range(t):
        r = int(toks[i])
        c = int(toks[i + 1])
        i += 2
        out.append(str(solve_one(toks[i:i + r], r, c)))
        i += r
    return out


def main():
    answers = None
    out_path = None
    if os.path.isdir("/input"):
        try:
            names = [f for f in os.listdir("/input") if f.endswith(".in")]
        except OSError:
            names = []
        if names:
            name = sorted(names)[0]
            with open(os.path.join("/input", name), "rb") as fh:
                data = fh.read()
            answers = solve_all(data)
            os.makedirs("/output", exist_ok=True)
            out_path = os.path.join("/output", name[:-3] + ".out")
    if answers is None:
        # Fallback: batch on stdin, answers on stdout (free-sample check).
        answers = solve_all(sys.stdin.buffer.read())
    text = "\n".join(answers)
    if text:
        text += "\n"
    if out_path is not None:
        with open(out_path, "w") as fh:
            fh.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
