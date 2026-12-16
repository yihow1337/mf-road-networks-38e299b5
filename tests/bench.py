# SPDX-License-Identifier: MIT
"""Benchmark main.py the way the grader times it.

For one generated test per hidden family (tests/gen.py, sized like RULES.txt
says: 30k..80k roads each) it runs

    python3.13 -P -s main.py   with MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR set

several times and reports the child's CPU time (user + system, from wait4),
net of a do-nothing program timed the same way, plus the worst wall time.
It then times solve() in-process with time.process_time on the same tests
and on the full-bound case (T=32, N=5000, M=25000, S=10), which no hidden
test reaches but the brief allows.

Usage: python3 tests/bench.py [--runs K] [--nopyc] [--main FILE] [--nofull] [--check]
  --nopyc  hide the standard library's .pyc caches, as the grader's image
           (python:3.13-slim, read-only) has none: every import compiles.
  --check  also verify every output against tests/reference.py (slow).
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True  # keep __pycache__ out of the repository
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen  # noqa: E402

PY = shutil.which("python3.13") or sys.executable


def child_cpu(argv, env, cwd):
    """Run argv once; return (cpu seconds, wall seconds) of the child."""
    t0 = time.perf_counter()
    pid = os.posix_spawn(argv[0], argv, env)
    _, status, ru = os.wait4(pid, 0)
    wall = time.perf_counter() - t0
    if status != 0:
        raise RuntimeError("%r exited with status %d" % (argv, status))
    return ru.ru_utime + ru.ru_stime, wall


def load_solve(path):
    """Load solve() from a main.py without running its entry point."""
    ns = {"__name__": "bench_target", "__file__": path}
    with open(path) as f:
        exec(compile(f.read(), path, "exec"), ns)
    return ns["solve"]


def main():
    argv = sys.argv[1:]
    runs = int(argv[argv.index("--runs") + 1]) if "--runs" in argv else 15
    main_py = os.path.abspath(argv[argv.index("--main") + 1]) if "--main" in argv else \
        os.path.join(os.path.dirname(HERE), "main.py")
    nopyc = "--nopyc" in argv
    work = tempfile.mkdtemp(prefix="road_bench_")
    null_py = os.path.join(work, "null.py")
    with open(null_py, "w") as f:
        f.write("")
    env = dict(os.environ)
    if nopyc:
        env["PYTHONPYCACHEPREFIX"] = os.path.join(work, "no-pyc-here")
        env["PYTHONDONTWRITEBYTECODE"] = "1"

    tests = {k: gen.render(v) for k, v in gen.hidden_like_tests().items()}
    blobs = dict(tests)
    if "--nofull" not in argv:
        blobs["FULL-BOUND"] = gen.render(gen.full_bound_test())

    want = {}
    if "--check" in argv:
        import reference
        for name in tests:
            want[name] = reference.solve_text(tests[name].decode())

    print("main: %s   python: %s   runs: %d   nopyc: %s" % (main_py, PY, runs, nopyc))
    print("%-11s %5s %7s | %8s %8s %8s | %8s" % ("test", "maps", "roads", "null ms", "main ms", "net ms", "wall ms"))
    tot_null = tot_main = 0.0
    min_null = min_main = 0.0
    worst_wall = 0.0
    try:
        for name, data in blobs.items():
            in_dir = os.path.join(work, name, "input")
            out_dir = os.path.join(work, name, "output")
            os.makedirs(in_dir)
            os.makedirs(out_dir)
            with open(os.path.join(in_dir, name + ".in"), "wb") as f:
                f.write(data)
            e = dict(env, MAKEFUN_INPUT_DIR=in_dir, MAKEFUN_OUTPUT_DIR=out_dir)
            nulls = []
            mains = []
            walls = []
            for _ in range(runs):
                nulls.append(child_cpu([PY, "-P", "-s", null_py], e, work)[0])
                c, w = child_cpu([PY, "-P", "-s", main_py], e, work)
                mains.append(c)
                walls.append(w)
            if name in want:
                with open(os.path.join(out_dir, name + ".out")) as f:
                    if f.read() != want[name]:
                        raise SystemExit("WRONG ANSWER on " + name)
            nulls.sort()
            mains.sort()
            n_med = nulls[len(nulls) // 2]
            m_med = mains[len(mains) // 2]
            maps = int(data[:data.index(b"\n")])
            roads = data.count(b"\n") - 1 - 2 * maps
            print("%-11s %5d %7d | %8.2f %8.2f %8.2f | %8.1f"
                  % (name, maps, roads, n_med * 1e3, m_med * 1e3, (m_med - n_med) * 1e3, max(walls) * 1e3))
            if name in tests:
                tot_null += n_med
                tot_main += m_med
                min_null += nulls[0]
                min_main += mains[0]
                worst_wall = max(worst_wall, max(walls))
        print("TOTAL over %d hidden-like tests (median CPU): null %.1f ms, main %.1f ms, NET %.1f ms; worst wall %.1f ms"
              % (len(tests), tot_null * 1e3, tot_main * 1e3, (tot_main - tot_null) * 1e3, worst_wall * 1e3))
        print("TOTAL by fastest run of each (least noise): null %.1f ms, main %.1f ms, NET %.1f ms"
              % (min_null * 1e3, min_main * 1e3, (min_main - min_null) * 1e3))

        solve = load_solve(main_py)
        print("in-process solve() by time.process_time, best of 5:")
        tot = 0.0
        for name, data in blobs.items():
            best = None
            for _ in range(5):
                t0 = time.process_time()
                solve(data)
                dt = time.process_time() - t0
                best = dt if best is None or dt < best else best
            if name in tests:
                tot += best
            print("  %-11s %8.2f ms" % (name, best * 1e3))
        print("  sum over hidden-like tests: %.1f ms" % (tot * 1e3))
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
