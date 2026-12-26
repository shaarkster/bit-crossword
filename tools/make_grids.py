#!/usr/bin/env python3
"""Make words/grids.txt: the empty grids Bit Crossword fills.

Draws many grids of each size, lets a copy of the application's own search
(src/app.ns, Gen...) fill each a dozen times from words/words.txt, and keeps those
filled most surely with the least work.  Run it again after a large change
to the words.  It takes under a minute.

    python3 tools/make_grids.py [-o words/grids.txt]
"""
import argparse, concurrent.futures, os, random, sys, time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from build import read_words

KEEP, SHORTEST, LONGEST = 10, 3, 9
SECONDS = 16                # for each size


def runs(g):
    """The words' cells: across, then down."""
    n, out = len(g), []
    for down in (0, 1):
        for a in range(n):
            cur = []
            for b in range(n + 1):
                c = (b, a) if down else (a, b)
                if b < n and g[c[0]][c[1]]:
                    cur.append(c)
                else:
                    if len(cur) > 1:
                        out.append(cur)
                    cur = []
    return out


def good(g):
    """The words' cells if each word has a fair length, every white square is in
    a word, and all hang together; else None."""
    rs = runs(g)
    cells = {c for r in rs for c in r}
    if any(not SHORTEST <= len(r) <= LONGEST for r in rs) or len(cells) != sum(map(sum, g)):
        return None
    seen, todo = set(), [min(cells)]
    while todo:
        c = todo.pop()
        if c in cells and c not in seen:
            seen.add(c)
            todo += [(c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)]
    return rs if len(seen) == len(cells) else None


def cuts(n):
    """Every way to cut a line of n into words: its black squares, all in odd places."""
    out = []

    def go(start, done):
        if SHORTEST <= n - start <= LONGEST:
            out.append(tuple(done))
        for p in range(start + SHORTEST, n - 2):
            if p % 2 and p - start <= LONGEST:
                go(p + 1, done + [p])
    go(0, [])
    return out


def lattice(n, r):
    """Every other line a word; the same upside down (odd sizes) or across the diagonal (even)."""
    g = [[not (y % 2 and x % 2) for x in range(n)] for y in range(n)]
    ways, lines = cuts(n), range(0, n, 2)
    flip = lambda w: tuple(sorted(n - 1 - p for p in w))

    def side():
        out = {}
        for y in lines:
            if y not in out:
                out[y] = r.choice([w for w in ways if flip(w) == w] if y * 2 == n - 1 else ways)
                out[n - 1 - y] = flip(out[y])
        return out
    if n % 2:
        across, down = side(), side()
    else:
        across = down = {y: r.choice(ways) for y in lines}
    for y in lines:
        for p in across[y]:
            g[y][p] = False
        for p in down[y]:
            g[p][y] = False
    return g


def dense(n, r):
    """A small grid with only a few black squares, the same upside down."""
    g = [[True] * n for _ in range(n)]
    for _ in range(r.randint(1, n * n // 5)):
        y, x = r.randrange(n), r.randrange(n)
        g[y][x] = g[n - 1 - y][n - 1 - x] = False
    return g


def fill(rs, words, r, limit):
    """==> (filled?, letters looked at)."""
    at = {}
    for k, cells in enumerate(rs):
        for i, c in enumerate(cells):
            at.setdefault(c, []).append((k, i))
    cross = [[(i, k2, i2) for i, c in enumerate(cells) for k2, i2 in at[c] if k2 != k] for k, cells in enumerate(rs)]
    done, looked, steps = {}, 0, 0

    def go(dom):
        nonlocal looked, steps
        if len(done) == len(rs):
            return True
        k = min((k for k in range(len(rs)) if k not in done), key=lambda k: len(dom[k]) * 8 // (1 + len(cross[k])))
        left = list(dom[k])
        for _ in range(min(12, len(left))):
            w = left.pop(r.randrange(len(left)))
            if w in done.values():
                continue
            steps += 1
            if steps > limit:
                return None
            new, ok = list(dom), True
            for i, k2, i2 in cross[k]:
                if k2 not in done:
                    looked += len(new[k2])
                    new[k2] = [x for x in new[k2] if x[i2] == w[i]]
                    if not new[k2]:
                        ok = False
                        break
            if ok:
                done[k] = w
                x = go(new)
                if x is not False:
                    return x
                del done[k]
        return False
    return bool(go([words[len(c)] for c in rs])), looked


def best(n):
    r = random.Random(n)
    words = {}
    for w, common, _, _ in read_words(os.path.join(HERE, "words", "words.txt")):
        if common:                          # (as an Easy puzzle has them)
            words.setdefault(len(w), []).append(w)
    seen, found = set(), []
    end, t = time.time() + SECONDS, 0
    while time.time() < end:
        t += 1
        g = dense(n, r) if n < 9 and t % 4 else lattice(n, r)
        key = "\n".join("".join(".#"[not c] for c in row) for row in g)
        rs = good(g)
        if key in seen or not rs:
            continue
        seen.add(key)
        if sum(len(c) == 3 for c in rs) > len(rs) * (1 if n < 7 else .6):
            continue
        tries = []                          # (a weak one is given up early)
        while len(tries) < 12 and sum(not x[0] for x in tries) < 2:
            tries.append(fill(rs, words, r, 8 * len(rs) + 20))
        ok = sum(t[0] for t in tries)
        if len(tries) == 12:
            found.append((sum(t[1] for t in tries) // ok, ok, len(rs), key))
    # the small ones: the fuller the better, if they are filled without much work
    if n < 7:
        found.sort(key=lambda f: (f[3].count("#") + f[0] // 4000, f[0]))
    else:
        found.sort(key=lambda f: f[0] * (1 + f[3].count("#") * 2 / n / n))
    return n, found[:KEEP]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("-o", "--output", default=os.path.join(HERE, "words", "grids.txt"))
    a = ap.parse_args()
    out = ["# Bit Crossword's empty grids, made by tools/make_grids.py ('#' is a black square)\n"]
    with concurrent.futures.ProcessPoolExecutor() as pool:
        for n, found in pool.map(best, range(4, 16)):
            print("%dx%d: %d grids, %s words, letters looked at %s, filled %s of 12" % (
                n, n, len(found), sorted({f[2] for f in found}), [f[0] for f in found], [f[1] for f in found]))
            out += ["\n%s\n" % f[3] for f in found]
    with open(a.output, "w", encoding="ascii") as f:
        f.writelines(out)


if __name__ == "__main__":
    main()
