#!/usr/bin/env python3
"""Test it all (docs/in-depth.md, "Tests").

    python3 run_tests.py [--newton-re DIR]

test_build.py needs nothing but this directory.  With --newton-re, a built
checkout of the newton-re project, the application is used in a Newton as
well, without a window, at three screen sizes at once (tests/use.ns),
written in with the pen (tests/pen.ns) and used with Easy Touch on (tests/easy.ns).  A line a test; status 0 if all passed.
"""
import argparse, concurrent.futures, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
# a MessagePad 120 or 130, a 2000 or 2100, an eMate or a 2x00 turned
RUNS = [("use", "240x320"), ("use", "320x480"), ("use", "480x320"), ("pen", "320x480"),
        ("easy", "240x320"), ("easy", "320x480"), ("easy", "480x320")]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--newton-re")
    a = ap.parse_args()
    ok = subprocess.run([sys.executable, "test_build.py"], cwd=HERE, timeout=60).returncode == 0
    if not a.newton_re:
        print("not tried: the application in a Newton (--newton-re)")
        return 0 if ok else 1
    root = os.path.abspath(a.newton_re)
    newton = os.path.join(root, "build", "host", "host", "newton")
    env = dict(os.environ, NEWTON_SILENT="1")
    env.pop("DISPLAY", None)            # (without a window)
    with tempfile.TemporaryDirectory() as tmp:
        pkg = os.path.join(tmp, "BitCrossword.pkg")
        subprocess.run([sys.executable, "build.py", "-o", pkg], cwd=HERE, check=True, timeout=60)
        for name in ("common.ns", "penhelpers.ns"):
            shutil.copy(os.path.join(root, "src", "host", "demo", name), tmp)
        for name in ("drive.ns", "use.ns", "pen.ns", "easy.ns"):
            shutil.copy(os.path.join(HERE, "tests", name), tmp)

        def run(what):
            script, size = what
            cwd = os.path.join(tmp, script + size)
            os.mkdir(cwd)
            r = subprocess.run([newton, "--display", size, "--erase", "--store", "a.store", "--headless", "50", "--package", pkg,
                                "--script", os.path.join(tmp, script + ".ns")], cwd=cwd, env=env, timeout=60,
                               stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            return what, r.stdout.decode("utf-8", "replace")
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            for (script, size), out in pool.map(run, RUNS):
                good = script + ": done, 0 failed" in out and "Exception" not in out
                print("%s: tests/%s.ns at %s" % ("passed" if good else "FAILED", script, size))
                if not good:
                    print(out)
                ok = ok and good
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
