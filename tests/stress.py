# SPDX-License-Identifier: MIT
"""Randomized stress test: main.py against the plain reference solver.

Each round writes one random test (1..32 maps of random families) into an
empty input directory and runs main.py the way the grader does:

    python3.13 -P -s main.py   with MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR set

then compares the output file with tests/reference.py line by line.

Usage: python3 tests/stress.py [rounds] [seed] [--big]
  --big adds a few full-size maps (5,000 nodes, 25,000 roads); slow, because
  the reference scans for the nearest node instead of using a heap.
"""
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True  # keep __pycache__ out of the repository
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen  # noqa: E402
import reference  # noqa: E402

MAIN = os.path.join(os.path.dirname(HERE), "main.py")
PY = shutil.which("python3.13") or sys.executable


def run_main(data, work):
    """Run main.py on one test's bytes as the grader does; return its output bytes."""
    in_dir = os.path.join(work, "input")
    out_dir = os.path.join(work, "output")
    for d in (in_dir, out_dir):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
    with open(os.path.join(in_dir, "case.in"), "wb") as f:
        f.write(data)
    env = dict(os.environ, MAKEFUN_INPUT_DIR=in_dir, MAKEFUN_OUTPUT_DIR=out_dir)
    proc = subprocess.run([PY, "-P", "-s", MAIN], env=env, cwd=work,
                          stdin=subprocess.DEVNULL, capture_output=True)
    if proc.returncode != 0:
        raise RuntimeError("main.py exited %d: %s" % (proc.returncode, proc.stderr.decode()[-2000:]))
    with open(os.path.join(out_dir, "case.out"), "rb") as f:
        return f.read()


def check(data, work, label):
    want = reference.solve_text(data.decode())
    got = run_main(data, work).decode()
    if got != want:
        bad = os.path.join(tempfile.gettempdir(), "road_stress_fail.in")
        with open(bad, "wb") as f:
            f.write(data)
        gl = got.split("\n")
        wl = want.split("\n")
        for i in range(max(len(gl), len(wl))):
            g = gl[i] if i < len(gl) else "<missing>"
            w = wl[i] if i < len(wl) else "<missing>"
            if g != w:
                print("MISMATCH %s map %d: got %r want %r (input saved to %s)" % (label, i, g, w, bad))
                break
        return False
    return True


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    big = "--big" in sys.argv
    rounds = int(args[0]) if args else 300
    seed = int(args[1]) if len(args) > 1 else 12345
    rng = random.Random(seed)
    work = tempfile.mkdtemp(prefix="road_stress_")
    t0 = time.time()
    maps_done = 0
    fails = 0
    try:
        for r in range(rounds):
            kind = r % 10
            if kind == 0:
                maps = gen.edge_maps(rng)
                rng.shuffle(maps)
            elif kind == 1:
                maps = [gen.small_random_kind(rng, 12) for _ in range(32)]
            elif kind == 2:
                maps = [gen.small_random_kind(rng, 400) for _ in range(rng.randint(1, 4))]
            else:
                maps = [gen.small_random_kind(rng) for _ in range(rng.randint(1, 32))]
            maps_done += len(maps)
            if not check(gen.render(maps), work, "round %d" % r):
                fails += 1
                break
        if big and not fails:
            brng = random.Random(seed + 1)
            bigs = [
                [gen.random_map(brng, 5000, 25000, 10)],
                [gen.long_map(brng, 5000, 12000), gen.chain_map(brng, 4000, 12000)],
                [gen.grid_map(brng, 70, 71), gen.parts_map(brng, 4500, 14000), gen.sparse_map(brng, 5000)],
                [gen.dense_map(brng, 300, 25000), gen.zero_map(brng, 3000, 6000), gen.twoway_map(brng, 4000, 14000)],
            ]
            for i, maps in enumerate(bigs):
                maps_done += len(maps)
                if not check(gen.render(maps), work, "big %d" % i):
                    fails += 1
                    break
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print("stress: %d rounds, %d maps, seed %d, big=%s, %d failure(s), %.1fs"
          % (rounds, maps_done, seed, big, fails, time.time() - t0))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
