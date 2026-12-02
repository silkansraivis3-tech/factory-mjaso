"""Run the factory's tests side by side and print only what failed, plus the slowest files.

    python plugin/run_tests.py                 every test_*.py under plugin/
    python plugin/run_tests.py course-visuals  only tests whose path contains one of the words
    python plugin/run_tests.py --jobs 4 --timeout 300

A test file passes when it exits 0; each file prints a line as it finishes. When few files fail (--retry), they are
re-run once at half the parallelism, so a failure that only happens under load is reported as flaky.
"""
import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.abspath(__file__))


def find(words):
    out = []
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x not in ("__pycache__", "node_modules", "vendor")]
        for f in files:
            p = os.path.join(d, f)
            if f.startswith("test_") and f.endswith(".py") and (not words or any(w in p for w in words)):
                out.append(p)
    return sorted(out)


def run(path, timeout):
    t = time.time()
    try:
        r = subprocess.run([sys.executable, path], cwd=os.path.dirname(path), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
        code, text = r.returncode, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired:
        code, text = "timeout", ""
    return path, code, time.time() - t, text


def tail(text, n=12):
    lines = [l for l in text.splitlines() if l.strip()]
    bad = [l for l in lines if l.lstrip().startswith(("FAIL", "not ok", "Traceback", "AssertionError")) or "Error" in l]
    return (bad or lines)[-n:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("words", nargs="*")
    ap.add_argument("--jobs", type=int, default=max(2, (os.cpu_count() or 4) - 1))
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--slow", type=int, default=10, help="how many of the slowest files to list")
    ap.add_argument("--retry", type=int, default=10, help="re-run the failures only when there are at most this many")
    a = ap.parse_args()
    tests = find(a.words)
    if not tests:
        sys.exit("no tests found")
    t0 = time.time()
    rel = lambda p: os.path.relpath(p, ROOT)
    results = []

    def one(p):
        r = run(p, a.timeout)
        results.append(r)
        print("%3d/%d %-4s %4.0f s  %s" % (len(results), len(tests), "ok" if r[1] == 0 else "FAIL", r[2], rel(p)),
              flush=True)
        return r

    with ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(one, tests))
    failed = [r for r in results if r[1] != 0]
    only_parallel = []
    if failed and len(failed) <= a.retry:
        print("re-running %d failed files, half as many at a time" % len(failed), flush=True)
        with ThreadPoolExecutor(max(1, a.jobs // 2)) as ex:
            again = list(ex.map(lambda r: run(r[0], a.timeout), failed))
        for r, g in zip(list(failed), again):
            if g[1] == 0:
                failed.remove(r)
                only_parallel.append(r[0])
    print()
    for path, code, secs, text in failed:
        print("FAIL %s (exit %s, %.0f s)" % (rel(path), code, secs))
        for l in tail(text):
            print("    " + l[:200])
    for p in only_parallel:
        print("FLAKY %s: failed in parallel, passed alone" % rel(p))
    print("\nslowest:")
    for path, code, secs, _ in sorted(results, key=lambda r: -r[2])[:a.slow]:
        print("  %5.0f s  %s" % (secs, rel(path)))
    print("\n%d files, %d passed, %d failed, %d flaky, %.0f s wall" % (
        len(results), len(results) - len(failed) - len(only_parallel), len(failed), len(only_parallel),
        time.time() - t0))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
