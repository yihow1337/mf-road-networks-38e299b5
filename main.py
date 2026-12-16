# SPDX-License-Identifier: MIT
"""32 Road Networks: multi-source shortest paths.

Reads the one test file in the input directory (MAKEFUN_INPUT_DIR, else
/input), solves every map with a single Dijkstra started from all hubs at
distance 0, and writes one line per map ("reachable-count distance-sum") to
<id>.out in the output directory (MAKEFUN_OUTPUT_DIR, else /output).
"""
import os
import sys
from heapq import heappush, heappop


def solve(data):
    """Return the answer text for the whole test given its raw bytes."""
    a = list(map(int, data.split()))
    t = a[0]
    p = 1
    out = []
    for _ in range(t):
        n = a[p]
        m = a[p + 1]
        s = a[p + 2]
        p += 3
        hubs = a[p:p + s]
        p += s
        end = p + 3 * m
        adj = [[] for _ in range(n)]
        for u, e in zip(a[p:end:3], zip(a[p + 1:end:3], a[p + 2:end:3])):
            adj[u].append(e)
        p = end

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
        return
    with open(os.path.join(in_dir, name), "rb") as f:
        data = f.read()
    res = solve(data)
    with open(os.path.join(out_dir, name[:-3] + ".out"), "wb") as f:
        f.write(res.encode())


main()
