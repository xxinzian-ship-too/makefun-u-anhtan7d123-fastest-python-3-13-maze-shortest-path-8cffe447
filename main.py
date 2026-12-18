#!/usr/bin/env python3
"""Fastest maze shortest-path solver (handwritten dec18 fix).

Input file: one or more rectangular mazes separated by exactly one
blank line.  Cells are '#' wall, '.' open, 'S' start, 'E' exit.
For every maze print the fewest 4-directional moves from S to E,
or -1 when E is unreachable.

Method: bidirectional breadth-first search on the raw bytes of one
maze.  The grid is flattened to a single bytes object with stride
C + 1 (the newline byte acts as a natural barrier between rows, so
a step of +-1 can never wrap into the next row: it lands on the
newline, which is not an open cell).  Two frontiers grow from S and
from E, always expanding the smaller one; visited distances live in
two int arrays indexed by flat position.  The search stops as soon
as a frontier step touches a cell the other side has already
reached, which is the classic meeting condition for unit edges.

Everything is kept in flat lists and local variables because the
hidden tests are timed: no per-cell objects, no tuple coordinates,
no function call per neighbour.
"""
import os
import sys
from array import array
from pathlib import Path

WALL = 35   # '#'
OPEN = 46   # '.' (open cells need no test: not wall/newline)
START = 83  # 'S'
EXIT = 69   # 'E'
NEWLINE = 10


def solve_one(grid, rows, cols):
    """Shortest S->E distance in one maze, or -1.

    grid is bytes of length rows * (cols + 1) - 1 (lines joined by
    single newlines, no trailing newline).  Flat index p is row
    p // stride, column p % stride, with stride = cols + 1.
    """
    stride = cols + 1
    start = grid.find(START)
    goal = grid.find(EXIT)
    if start < 0 or goal < 0:
        return -1
    size = len(grid)
    # Distance arrays; -1 means unreached.  array('i') keeps the
    # memory footprint small for the 400k-cell mazes.
    dist_a = array("i", [-1]) * size
    dist_b = array("i", [-1]) * size
    dist_a[start] = 0
    dist_b[goal] = 0
    front_a = [start]
    front_b = [goal]
    depth_a = 0
    depth_b = 0
    best = None
    # Neighbour offsets in flat coordinates.
    steps = (-stride, stride, -1, 1)
    while front_a and front_b:
        # Once the two search depths already add up to the best
        # meeting found, no shorter meeting can still appear.
        if best is not None and depth_a + depth_b >= best:
            return best
        # Always grow the smaller frontier: fewer cells touched.
        if len(front_a) <= len(front_b):
            depth_a += 1
            nxt = []
            append = nxt.append
            for pos in front_a:
                for step in steps:
                    q = pos + step
                    if q < 0 or q >= size:
                        continue
                    cell = grid[q]
                    if cell == WALL or cell == NEWLINE:
                        continue
                    if dist_b[q] >= 0:
                        cand = depth_a + dist_b[q]
                        if best is None or cand < best:
                            best = cand
                    if dist_a[q] < 0:
                        dist_a[q] = depth_a
                        append(q)
            front_a = nxt
        else:
            depth_b += 1
            nxt = []
            append = nxt.append
            for pos in front_b:
                for step in steps:
                    q = pos + step
                    if q < 0 or q >= size:
                        continue
                    cell = grid[q]
                    if cell == WALL or cell == NEWLINE:
                        continue
                    if dist_a[q] >= 0:
                        cand = depth_b + dist_a[q]
                        if best is None or cand < best:
                            best = cand
                    if dist_b[q] < 0:
                        dist_b[q] = depth_b
                        append(q)
            front_b = nxt
    return best if best is not None else -1


def solve_all(data):
    """Answers for every maze in the file bytes, one per line."""
    answers = []
    # Mazes are separated by exactly one empty line: b"\n\n".
    for block in data.strip(b"\n").split(b"\n\n"):
        if not block:
            continue
        first_newline = block.find(NEWLINE)
        if first_newline < 0:
            cols = len(block)
            rows = 1
        else:
            cols = first_newline
            rows = block.count(NEWLINE) + 1
        answers.append(str(solve_one(block, rows, cols)))
    return "\n".join(answers) + ("\n" if answers else "")


def find_input():
    """The single /input/<id>.in file, or None for local stdin use."""
    input_dir = Path(os.environ.get("MAKEFUN_INPUT_DIR", "/input"))
    if input_dir.is_dir():
        for candidate in sorted(input_dir.glob("*.in")):
            return candidate
    return None


def main():
    source = find_input()
    if source is None:
        # Local check path: read stdin, write stdout.
        data = sys.stdin.buffer.read()
        sys.stdout.write(solve_all(data))
        return 0
    data = source.read_bytes()
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / (source.stem + ".out")
    target.write_text(solve_all(data), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
