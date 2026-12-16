# SPDX-License-Identifier: MIT
"""Seeded map generators that mirror the hidden-test families of RULES.txt.

Every generator returns (n, hubs, roads) with roads a list of (u, v, w).
finish() relabels the nodes in a random order and shuffles the roads, as the
rules say the hidden tests do; render() writes a whole test in the exact
input layout (single spaces, LF after every line, the last one too).
"""
import random

WMAX = 1000000


def finish(rng, n, hubs, roads):
    """Relabel nodes with a random permutation and shuffle the road order."""
    perm = list(range(n))
    rng.shuffle(perm)
    roads = [(perm[u], perm[v], w) for u, v, w in roads]
    rng.shuffle(roads)
    hubs = [perm[h] for h in hubs]
    rng.shuffle(hubs)
    return n, hubs, roads


def pick_hubs(rng, n, s=None, pool=None):
    if s is None:
        s = rng.randint(1, 10)
    pool = list(range(n)) if pool is None else list(pool)
    s = max(1, min(s, len(pool), 10))
    return rng.sample(pool, s)


def random_map(rng, n, m, s=None, wlo=0, whi=WMAX):
    roads = [(rng.randrange(n), rng.randrange(n), rng.randint(wlo, whi))
             for _ in range(m)]
    return finish(rng, n, pick_hubs(rng, n, s), roads)


def sparse_map(rng, n, s=None):
    m = min(25000, max(0, n + rng.randint(-n // 5, n // 5)))
    return random_map(rng, n, m, s)


def dense_map(rng, n, m, s=None):
    """Few nodes, many roads: parallel roads and self-loops are common."""
    roads = []
    for _ in range(m):
        u = rng.randrange(n)
        v = u if rng.random() < 0.03 else rng.randrange(n)
        roads.append((u, v, rng.randint(0, WMAX)))
    return finish(rng, n, pick_hubs(rng, n, s), roads)


def chain_map(rng, n, m, s=None, wlo=1, whi=1000):
    """A long chain with many shortcuts; hubs near the start.

    Chain steps are cheap and shortcuts expensive but long, so a Dijkstra
    first reaches most nodes over a shortcut and later improves them.
    """
    roads = []
    for i in range(n - 1):
        roads.append((i, i + 1, rng.randint(wlo, whi)))
    while len(roads) < m:
        if n < 3:
            roads.append((rng.randrange(n), rng.randrange(n), rng.randint(wlo, whi)))
            continue
        i = rng.randrange(n - 1)
        j = min(n - 1, i + rng.randint(2, max(2, n // 8)))
        span = j - i
        roads.append((i, j, min(WMAX, rng.randint(span * whi // 2, span * whi + whi))))
    roads = roads[:max(m, 0)] if m < len(roads) else roads
    hubs = pick_hubs(rng, n, s, range(min(n, max(1, n // 50 + 1))))
    return finish(rng, n, hubs, roads)


def long_map(rng, n, m, s=None):
    """Roads mostly 700,000..1,000,000 long on a chain: distances pass 2**32."""
    roads = []
    for i in range(n - 1):
        roads.append((i, i + 1, rng.randint(700000, WMAX)))
    while len(roads) < m:
        i = rng.randrange(n)
        j = min(n - 1, i + rng.randint(1, 3))
        w = rng.randint(700000, WMAX) if rng.random() < 0.9 else rng.randint(0, WMAX)
        roads.append((i, j if rng.random() < 0.8 else rng.randrange(n), w))
    hubs = pick_hubs(rng, n, s, range(min(n, 5)))
    return finish(rng, n, hubs, roads)


def grid_map(rng, rows, cols, s=None):
    """Street grid: most streets both ways (own length each way), some one-way, some missing."""
    n = rows * cols
    roads = []

    def street(a, b):
        r = rng.random()
        if r < 0.08:
            return
        if r < 0.22:
            if rng.random() < 0.5:
                a, b = b, a
            roads.append((a, b, rng.randint(1, 5000)))
            return
        roads.append((a, b, rng.randint(1, 5000)))
        roads.append((b, a, rng.randint(1, 5000)))

    for r in range(rows):
        for c in range(cols):
            i = r * cols + c
            if c + 1 < cols:
                street(i, i + 1)
            if r + 1 < rows:
                street(i, i + cols)
    roads = roads[:25000]
    return finish(rng, n, pick_hubs(rng, n, s), roads)


def parts_map(rng, n, m, parts=None, s=None):
    """Several parts, a few one-way roads between them, hubs in some parts only."""
    parts = parts or rng.randint(2, 8)
    parts = max(1, min(parts, n))
    part_of = [rng.randrange(parts) for _ in range(n)]
    members = [[] for _ in range(parts)]
    for i, p in enumerate(part_of):
        members[p].append(i)
    members = [g for g in members if g]
    roads = []
    for _ in range(m):
        g = rng.choice(members)
        roads.append((rng.choice(g), rng.choice(g), rng.randint(0, WMAX)))
    for _ in range(rng.randint(0, 3)):
        if len(members) > 1 and len(roads) < 25000:
            a, b = rng.sample(range(len(members)), 2)
            roads.append((rng.choice(members[a]), rng.choice(members[b]), rng.randint(0, WMAX)))
    hub_parts = rng.sample(range(len(members)), max(1, len(members) // 3))
    pool = [i for p in hub_parts for i in members[p]]
    return finish(rng, n, pick_hubs(rng, n, s, pool), roads)


def zero_map(rng, n, m, s=None):
    """Most roads have length 0 and the rest 1 to 5."""
    roads = [(rng.randrange(n), rng.randrange(n),
              0 if rng.random() < 0.75 else rng.randint(1, 5)) for _ in range(m)]
    return finish(rng, n, pick_hubs(rng, n, s), roads)


def twoway_map(rng, n, m, s=None):
    """Every road has a road back between the same two nodes, with its own length."""
    roads = []
    for _ in range(m // 2):
        u = rng.randrange(n)
        v = rng.randrange(n)
        roads.append((u, v, rng.randint(0, WMAX)))
        roads.append((v, u, rng.randint(0, WMAX)))
    return finish(rng, n, pick_hubs(rng, n, s), roads)


def edge_maps(rng):
    """The named edge cases of RULES.txt, one map each."""
    maps = []
    maps.append((1, [0], []))                                    # one node, no road
    n = rng.randint(2, 60)
    maps.append(finish(rng, n, pick_hubs(rng, n), []))           # no road at all
    n = rng.randint(1, 10)
    maps.append(finish(rng, n, list(range(n)),                   # every node a hub
                       [(rng.randrange(n), rng.randrange(n), rng.randint(0, WMAX))
                        for _ in range(rng.randint(0, 30))]))
    n = rng.randint(2, 50)
    maps.append(finish(rng, n, pick_hubs(rng, n),                # only self-loops
                       [(i, i, rng.randint(0, WMAX)) for i in range(n)]))
    n = rng.randint(3, 50)                                       # hub with no road out
    roads = [(rng.randrange(1, n), rng.randrange(n), rng.randint(0, WMAX))
             for _ in range(rng.randint(1, 100))]
    maps.append(finish(rng, n, [0], roads))
    n = rng.randint(2, 80)                                       # every road length 0
    maps.append(finish(rng, n, pick_hubs(rng, n),
                       [(rng.randrange(n), rng.randrange(n), 0)
                        for _ in range(rng.randint(1, 300))]))
    n = rng.randint(2, 6)                                        # many parallel roads
    maps.append(finish(rng, n, pick_hubs(rng, n, 1),
                       [(rng.randrange(n), rng.randrange(n), rng.randint(0, WMAX))
                        for _ in range(rng.randint(50, 400))]))
    n = rng.randint(2, 40)                                       # self-loop of length 0 on a hub, max weights
    maps.append(finish(rng, n, [0], [(0, 0, 0)] + [(i, i + 1, WMAX) for i in range(n - 1)]))
    return maps


def small_random_kind(rng, nmax=120):
    """One small map of a random family (sized for the slow reference)."""
    k = rng.randrange(12)
    n = rng.randint(1, nmax)
    if k == 0:
        return random_map(rng, n, rng.randint(0, 4 * n))
    if k == 1:
        return sparse_map(rng, n)
    if k == 2:
        return dense_map(rng, rng.randint(1, 25), rng.randint(0, 600))
    if k == 3:
        return chain_map(rng, n, rng.randint(n, 5 * n + 1))
    if k == 4:
        return long_map(rng, n, rng.randint(n, 3 * n + 1))
    if k == 5:
        return grid_map(rng, rng.randint(1, 12), rng.randint(1, 12))
    if k == 6:
        return parts_map(rng, n, rng.randint(0, 4 * n))
    if k == 7:
        return zero_map(rng, n, rng.randint(0, 5 * n))
    if k == 8:
        return twoway_map(rng, n, rng.randint(0, 4 * n))
    if k == 9:
        return rng.choice(edge_maps(rng))
    if k == 10:
        return random_map(rng, n, rng.randint(0, 3 * n), wlo=0, whi=rng.choice([0, 1, 2, 7]))
    return random_map(rng, n, rng.randint(0, 6 * n), s=1)


def render(maps):
    """Return the bytes of a test holding these maps, in the exact input layout."""
    out = [str(len(maps))]
    for n, hubs, roads in maps:
        out.append("%d %d %d" % (n, len(roads), len(hubs)))
        out.append(" ".join(map(str, hubs)))
        for u, v, w in roads:
            out.append("%d %d %d" % (u, v, w))
    return ("\n".join(out) + "\n").encode()


def hidden_like_tests(seed=2026):
    """One test per hidden family, sized like RULES.txt describes (30k..80k roads each)."""
    rng = random.Random(seed)
    tests = {}
    tests["chains"] = [chain_map(rng, rng.randint(2500, 4000), rng.randint(9000, 13000)) for _ in range(6)]
    tests["dense"] = [dense_map(rng, rng.randint(20, 300), rng.randint(11000, 25000)) for _ in range(4)]
    edge = edge_maps(rng) + [random_map(rng, rng.randint(200, 1800), rng.randint(1000, 4500)) for _ in range(17)]
    tests["edge"] = edge
    tests["long"] = [long_map(rng, rng.randint(3000, 5000), rng.randint(9000, 14000)) for _ in range(5)]
    mixed = []
    for i in range(12):
        n = rng.randint(200, 2700)
        mixed.append([random_map(rng, n, 3 * n), grid_map(rng, 30, n // 30 + 1), chain_map(rng, n, 3 * n),
                      parts_map(rng, n, 3 * n), zero_map(rng, n, 3 * n), twoway_map(rng, n, 3 * n)][i % 6])
    tests["mixed"] = mixed
    tests["onehub"] = [random_map(rng, rng.randint(1500, 4000), rng.randint(8000, 14000), s=1) for _ in range(6)]
    tests["grids"] = [grid_map(rng, 40, 40), grid_map(rng, 50, 60), grid_map(rng, 70, 71), grid_map(rng, 45, 80)]
    tests["parts"] = [parts_map(rng, rng.randint(2000, 4500), rng.randint(8000, 14000)) for _ in range(6)]
    tests["sparse"] = [sparse_map(rng, rng.randint(2000, 5000)) for _ in range(15)]
    tests["tenhubs"] = [random_map(rng, rng.randint(1500, 4000), rng.randint(8000, 14000), s=10) for _ in range(6)]
    tests["largest"] = [random_map(rng, 5000, 25000, s=10), random_map(rng, 4900, 24000, s=10)]
    t32 = []
    for i in range(32):
        n = rng.randint(200, 1200)
        t32.append([random_map(rng, n, 2 * n), grid_map(rng, 20, n // 20 + 1),
                    chain_map(rng, n, 2 * n), parts_map(rng, n, 2 * n)][i % 4])
    tests["t32"] = t32
    tests["twoway"] = [twoway_map(rng, rng.randint(1500, 4000), rng.randint(8000, 14000)) for _ in range(6)]
    tests["zero"] = [zero_map(rng, rng.randint(1000, 3000), rng.randint(3000, 6000)) for _ in range(15)]
    return tests


def full_bound_test(seed=7, t=32, n=5000, m=25000, s=10):
    """Every bound at once: T maps of N nodes, M roads and S hubs."""
    rng = random.Random(seed)
    return [random_map(rng, n, m, s) for _ in range(t)]
