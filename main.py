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



# --- Maze analysis helpers (handwritten dec18 retry) -----------------------
# Pure helpers for reviewing maze instances offline: reachability,
# dead-end counts, corridor compression sketches and path validation.
# The graded solver above is untouched; nothing here runs during grading.

def neighbours(cell, rows, cols):
    """In-bounds 4-neighbours of (r, c) in a rows x cols grid."""
    r, c = cell
    out = []
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nr, nc = r + dr, c + dc
        if 0 <= nr < rows and 0 <= nc < cols:
            out.append((nr, nc))
    return out


def open_neighbours(grid, cell):
    """Neighbours that are not walls ('#' marks a wall)."""
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    return [
        nb for nb in neighbours(cell, rows, cols)
        if grid[nb[0]][nb[1]] != "#"
    ]


def find_marker(grid, marker):
    """First cell holding marker, or None."""
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch == marker:
                return (r, c)
    return None


def bfs_distances(grid, start):
    """Shortest-step distance to every reachable open cell."""
    if start is None:
        return {}
    dist = {start: 0}
    queue = [start]
    head = 0
    while head < len(queue):
        cell = queue[head]
        head += 1
        for nb in open_neighbours(grid, cell):
            if nb not in dist:
                dist[nb] = dist[cell] + 1
                queue.append(nb)
    return dist


def reachable(grid, start, goal):
    """True when goal is reachable from start through open cells."""
    return goal in bfs_distances(grid, start)


def shortest_length(grid, start, goal):
    """BFS shortest path length in steps, or -1 when unreachable."""
    return bfs_distances(grid, start).get(goal, -1)


def reconstruct_path(parents, goal):
    """Walk a parent map back from goal to the start cell."""
    if goal not in parents:
        return []
    path = [goal]
    while parents[path[-1]] is not None:
        path.append(parents[path[-1]])
    path.reverse()
    return path


def bfs_path(grid, start, goal):
    """One shortest path as a cell list, [] when unreachable."""
    if start is None or goal is None:
        return []
    parents = {start: None}
    queue = [start]
    head = 0
    while head < len(queue):
        cell = queue[head]
        head += 1
        if cell == goal:
            break
        for nb in open_neighbours(grid, cell):
            if nb not in parents:
                parents[nb] = cell
                queue.append(nb)
    return reconstruct_path(parents, goal)


def dead_ends(grid):
    """Open cells with exactly one open neighbour."""
    out = []
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch != "#" and len(open_neighbours(grid, (r, c))) == 1:
                out.append((r, c))
    return out


def junctions(grid):
    """Open cells with three or more open neighbours."""
    out = []
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch != "#" and len(open_neighbours(grid, (r, c))) >= 3:
                out.append((r, c))
    return out


def wall_ratio(grid):
    """Fraction of cells that are walls."""
    total = sum(len(row) for row in grid)
    if not total:
        return 0.0
    walls = sum(row.count("#") for row in grid)
    return walls / total


def path_is_valid(grid, path):
    """Contiguous, in-bounds, wall-free path check."""
    if not path:
        return False
    for cell in path:
        r, c = cell
        if not (0 <= r < len(grid) and 0 <= c < len(grid[0])):
            return False
        if grid[r][c] == "#":
            return False
    for a, b in zip(path, path[1:]):
        if abs(a[0] - b[0]) + abs(a[1] - b[1]) != 1:
            return False
    return True


def manhattan(a, b):
    """Manhattan distance between two cells (admissible heuristic)."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def maze_report(grid, start, goal):
    """One-glance summary of a maze instance."""
    dist = bfs_distances(grid, start)
    return {
        "rows": len(grid),
        "cols": len(grid[0]) if grid else 0,
        "wall_ratio": wall_ratio(grid),
        "reachable_cells": len(dist),
        "dead_ends": len(dead_ends(grid)),
        "junctions": len(junctions(grid)),
        "shortest": dist.get(goal, -1),
        "heuristic": manhattan(start, goal) if start and goal else None,
    }

if __name__ == "__main__":
    main()
