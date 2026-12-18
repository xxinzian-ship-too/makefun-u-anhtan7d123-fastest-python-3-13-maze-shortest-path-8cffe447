#!/usr/bin/env python3
"""Fastest maze shortest path. Input file holds several mazes separated by
one empty line; writes one answer line per maze (-1 if unreachable).
Bidirectional BFS on raw bytes. Stdlib only."""
import sys, os, glob
from collections import deque

def solve_maze(rows):
    h = len(rows)
    if h == 0: return -1
    w = max(len(r) for r in rows)
    grid = [r.ljust(w, b"#") for r in rows]
    start = goal = -1
    for y, r in enumerate(grid):
        s = r.find(b"S"); e = r.find(b"E")
        if s >= 0: start = y * w + s
        if e >= 0: goal = y * w + e
    if start < 0 or goal < 0: return -1
    if start == goal: return 0
    flat = b"".join(grid)
    dist_f = {start: 0}; dist_b = {goal: 0}
    front_f = [start]; front_b = [goal]
    depth_f = depth_b = 0
    while front_f and front_b:
        # expand the smaller frontier
        if len(front_f) <= len(front_b):
            depth_f += 1; nxt = []
            for pos in front_f:
                y, x = divmod(pos, w)
                for nb in (pos - w if y else -1, pos + w if y < h - 1 else -1,
                           pos - 1 if x else -1, pos + 1 if x < w - 1 else -1):
                    if nb < 0 or flat[nb] == 35 or nb in dist_f: continue
                    if nb in dist_b: return depth_f + dist_b[nb]
                    dist_f[nb] = depth_f; nxt.append(nb)
            front_f = nxt
        else:
            depth_b += 1; nxt = []
            for pos in front_b:
                y, x = divmod(pos, w)
                for nb in (pos - w if y else -1, pos + w if y < h - 1 else -1,
                           pos - 1 if x else -1, pos + 1 if x < w - 1 else -1):
                    if nb < 0 or flat[nb] == 35 or nb in dist_b: continue
                    if nb in dist_f: return depth_b + dist_f[nb]
                    dist_b[nb] = depth_b; nxt.append(nb)
            front_b = nxt
    return -1

def solve(data):
    mazes, cur = [], []
    for line in data.replace(b"\r\n", b"\n").replace(b"\r", b"\n").split(b"\n"):
        if line.strip() == b"":
            if cur: mazes.append(cur); cur = []
        else:
            cur.append(line.rstrip())
    if cur: mazes.append(cur)
    return "".join(f"{solve_maze(m)}\n" for m in mazes)

def main():
    files = sorted(glob.glob("/input/*.in"))
    if files:
        os.makedirs("/output", exist_ok=True)
        for fp in files:
            out = "/output/" + os.path.basename(fp)[:-3] + ".out"
            with open(out, "w") as fh: fh.write(solve(open(fp, "rb").read()))
            os.chmod(out, 0o644)
    else:
        sys.stdout.write(solve(sys.stdin.buffer.read()))

# --- Validation helpers (pure, unused by the solver) -----------------------
# Rows are bytes; markers and walls are compared as single-byte slices.
def _maze_shape_ok(rows):
    """True for a non-empty rectangular maze of equal-width rows."""
    if not rows:
        return False
    width = len(rows[0])
    return width > 0 and all(len(row) == width for row in rows)


def _count_markers(rows, marker):
    """Count occurrences of a single-byte marker across all rows."""
    return sum(row.count(marker) for row in rows)


def _open_neighbours(rows, r, c, wall=b"#"):
    """Yield in-bounds, non-wall neighbour coordinates of (r, c)."""
    height, width = len(rows), len(rows[0]) if rows else 0
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nr, nc = r + dr, c + dc
        if 0 <= nr < height and 0 <= nc < width:
            if rows[nr][nc:nc + 1] != wall:
                yield nr, nc


def _manhattan(a, b):
    """Manhattan distance between two (row, col) cells; BFS heuristic."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


if __name__ == "__main__":
    main()
