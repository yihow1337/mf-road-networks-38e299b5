# SPDX-License-Identifier: MIT
"""32 Road Networks: multi-source shortest paths.

Reads the one test file in the input directory (MAKEFUN_INPUT_DIR, else
/input), solves every map with a single Dijkstra started from all hubs at
distance 0, and writes one line per map ("reachable-count distance-sum") to
<id>.out in the output directory (MAKEFUN_OUTPUT_DIR, else /output).

Speed notes (the grader's image has no .pyc files, so every pure-Python
import is compiled again on every run):
  * only modules that are already loaded (os, sys) or written in C are
    imported: _heapq instead of heapq, _json instead of json;
  * the numbers are parsed by the C JSON scanner in one call, after the
    separators are turned into commas; anything unexpected in the input
    makes it raise, and the plain split()/int() path takes over;
  * the cyclic garbage collector is switched off (nothing here is cyclic);
  * the process leaves with os._exit once the answer file is closed, so the
    interpreter does not spend time freeing every object one by one.
"""
import gc
import os
import sys
from itertools import islice

try:
    from _heapq import heappush, heappop
except ImportError:  # no C accelerator: the pure-Python module still works
    from heapq import heappush, heappop

gc.disable()

_COMMAS = bytes.maketrans(b" \n", b",,")


class _ScanContext:
    """The attributes the C JSON scanner reads from its decoder."""
    strict = True
    object_hook = None
    object_pairs_hook = None
    parse_float = float
    parse_int = int
    parse_constant = None
    memo = None


def read_numbers(data):
    """Return every number of the input as one flat list of ints."""
    try:
        from _json import make_scanner
        if data[-1:] == b"\n" and data[-2:-1].isdigit():
            # The usual layout: the final LF becomes a comma, and a 0 that
            # nothing reads closes the array without copying the input.
            text = "[" + data.translate(_COMMAS).decode("ascii") + "0]"
        else:
            text = "[" + data.strip().translate(_COMMAS).decode("ascii") + "]"
        numbers = make_scanner(_ScanContext())(text, 0)[0]
        if type(numbers) is list:
            return numbers
    except Exception:
        pass
    return list(map(int, data.split()))


def solve(data):
    """Return the answer text for the whole test given its raw bytes."""
    # One iterator walks the flat number list; nothing is sliced or indexed.
    it = iter(read_numbers(data))
    out = []
    for _ in range(next(it)):
        n = next(it)
        m = next(it)
        s = next(it)
        hubs = list(islice(it, s))
        adj = [[] for _ in range(n)]
        # zip draws from its arguments left to right, so the outer zip takes
        # u and the inner one takes (v, w): each road arrives as (u, (v, w)).
        for u, e in islice(zip(it, zip(it, it)), m):
            adj[u].append(e)

        inf = n * 1000000 + 1
        dist = [inf] * n
        heap = []
        for h in hubs:
            if dist[h]:
                dist[h] = 0
                heap.append((0, h))
        while heap:
            d, u = heappop(heap)
            if d == dist[u]:
                for v, w in adj[u]:
                    nd = d + w
                    if nd < dist[v]:
                        dist[v] = nd
                        heappush(heap, (nd, v))
        unreached = dist.count(inf)
        out.append("%d %d\n" % (n - unreached, sum(dist) - inf * unreached))
    return "".join(out)


def main():
    env = os.environ
    in_dir = env.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = env.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = None
    try:
        for f in sorted(os.listdir(in_dir)):
            if f.endswith(".in"):
                name = f
                break
    except OSError:
        name = None
    if name is None:
        # No test file: behave like the brief's sample check (stdin -> stdout).
        sys.stdout.write(solve(sys.stdin.buffer.read()))
        sys.stdout.flush()
        return
    with open(os.path.join(in_dir, name), "rb") as f:
        data = f.read()
    res = solve(data).encode()
    with open(os.path.join(out_dir, name[:-3] + ".out"), "wb") as f:
        f.write(res)
    # The answer is on disk; skip the interpreter's object-by-object teardown.
    os._exit(0)


if __name__ == "__main__":
    main()
