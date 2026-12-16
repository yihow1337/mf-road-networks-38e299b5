# SPDX-License-Identifier: MIT
"""Plain reference solver, written for clarity and independence, not speed.

It shares nothing with main.py: it reads line by line, keeps roads in a
dictionary of lists, and finds the nearest unsettled node with a linear scan
(no heap), so a bug in the fast solver's parsing, heap handling or packing
cannot hide behind the same code here.

Usage: python3 tests/reference.py < test.in > test.out
"""
import sys


def solve_text(text):
    lines = text.split("\n")
    pos = 0
    t = int(lines[pos])
    pos += 1
    answers = []
    for _ in range(t):
        n, m, s = (int(x) for x in lines[pos].split())
        pos += 1
        hubs = [int(x) for x in lines[pos].split()]
        pos += 1
        assert len(hubs) == s
        roads = {}
        for _ in range(m):
            u, v, w = (int(x) for x in lines[pos].split())
            pos += 1
            roads.setdefault(u, []).append((v, w))

        dist = {}
        for h in hubs:
            dist[h] = 0
        settled = set()
        while True:
            best = None
            best_d = None
            for node, d in dist.items():
                if node not in settled and (best_d is None or d < best_d):
                    best = node
                    best_d = d
            if best is None:
                break
            settled.add(best)
            for v, w in roads.get(best, ()):
                nd = best_d + w
                if v not in dist or nd < dist[v]:
                    dist[v] = nd
        answers.append("%d %d" % (len(dist), sum(dist.values())))
    return "\n".join(answers) + "\n"


if __name__ == "__main__":
    sys.stdout.write(solve_text(sys.stdin.read()))
