#!/usr/bin/env python3
"""Build Bit Crossword's package (docs/in-depth.md).

Purpose
    Makes BitCrossword.pkg, a NewtonOS 2 application package, from
    src/app.ns, words/words.txt and words/grids.txt.  The words, the clues
    and the grids are packed into a few binaries (pack_words, pack_clues,
    pack_grids say how); newton/script.py compiles the source and
    newton/objects.py lays the package out.
Inputs
    The files above and the icon beside the source.  Python 3.9 or later,
    and nothing else.
Output
    The package (-o, default build/BitCrossword.pkg); the same files give
    the same bytes.
Invocation
    python3 build.py [-o OUT.pkg]
"""
import argparse, collections, os, re, shutil, struct, sys, tempfile

from newton.objects import pack
from newton.script import ScriptError, Source

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = "BitCrossword"
COPYRIGHT = "Bit Crossword, MIT License"
INFO = "Bit Crossword"
VERSION = 1
DATE = 3881001600        # 2026-12-25, in seconds from 1904: fixed, so a build can be repeated
LENGTHS, SIZES = range(3, 10), range(4, 16)
EVERY = 8                # words from one entry of the clues' index to the next
CODES = [*range(1, 32), *range(128, 256)]       # the bytes that stand for a pair


def read_words(path):
    """==> [(WORD, common?, easy clue, hard clue)], checked."""
    out, seen = [], set()
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            m = re.fullmatch(r"([A-Z]{3,9})(\*?)\|([ -{}~]+)\|([ -{}~]+)", line)
            if not m or m[1] in seen:
                raise ValueError("%s, line %d: %s" % (path, i, "twice in the list" if m else "not WORD|easy clue|hard clue"))
            seen.add(m[1])
            out.append((m[1], not m[2], m[3], m[4]))
    # as the application has them: by length, the common ones first
    return sorted(out, key=lambda w: (len(w[0]), not w[1], w[0]))


def read_grids(path):
    """==> {size: [grid, ...]}, a grid its rows joined, '#' black."""
    out = {n: [] for n in SIZES}
    with open(path, encoding="ascii") as f:
        blocks = "".join(line for line in f if not line.startswith("# ")).split("\n\n")
    for b in blocks:
        rows = b.split()
        if not rows:
            continue
        n = len(rows)
        if n not in out or any(len(r) != n or set(r) - set(".#") for r in rows):
            raise ValueError("%s: not a square grid of . and #:\n%s" % (path, b))
        out[n].append("".join(rows))
    if not all(out.values()):
        raise ValueError("%s: a size has no grid" % path)
    return out


def pack_words(words):
    """The letters alone: every word of 3 letters, then of 4, and so on."""
    return "".join(w[0] for w in words).encode("ascii")


def read_info(path):
    """==> [heading, text, ...] of Game Information, a '|' where a line ends."""
    with open(path, encoding="ascii") as f:
        pages = [b.split("\n") for b in f.read().strip().split("\n\n")]
    if any(len(b) < 2 or "|" in "".join(b) for b in pages):
        raise ValueError("%s: a page is a heading and lines of text, without a |" % path)
    return [t for b in pages for t in (b[0], "|".join(b[1:]))]


def pack_clues(words, info=()):
    """==> (clues, index, pairs, where the texts of info begin in clues).  Each word's easy clue then its hard one, each
    ended by a zero byte.  Again and again the commonest pair of bytes is
    replaced by one byte of CODES; pairs holds the two that each stands for.
    index: where every EVERYth word's clues begin, in two bytes."""
    lines = [bytearray(c.encode("ascii")) for w in words for c in w[2:]] + [bytearray(t.encode("ascii")) for t in info]
    pairs = bytearray()
    for code in CODES:
        seen = collections.Counter()
        for s in lines:
            seen.update(zip(s, s[1:]))
        (a, b), times = max(seen.items(), key=lambda x: (x[1], x[0]))
        if times < 4:
            break
        pairs += bytes((a, b))
        for s in lines:
            i = 0
            while i < len(s) - 1:
                if s[i] == a and s[i + 1] == b:
                    s[i:i + 2] = bytes((code,))
                i += 1
    clues, index = bytearray(), b""
    for i in range(len(words)):
        if i % EVERY == 0:
            index += struct.pack(">H", len(clues))
        clues += lines[2 * i] + b"\0" + lines[2 * i + 1] + b"\0"
    at = len(clues)
    for t in lines[2 * len(words):]:
        clues += t + b"\0"
    return bytes(clues), index, bytes(pairs), at


def unpack_clue(code, pairs):
    """The bytes a packed byte stands for (the application's Unpack)."""
    if code not in CODES:
        return bytes((code,))
    i = 2 * CODES.index(code)
    return unpack_clue(pairs[i], pairs) + unpack_clue(pairs[i + 1], pairs)


def pack_grids(grids):
    """A bit a square, 1 black, each grid from a byte of its own."""
    out = b""
    for n in SIZES:
        for g in grids[n]:
            bits = "".join("01"[c == "#"] for c in g)
            bits += "0" * (-len(bits) % 8)
            out += int(bits, 2).to_bytes(len(bits) // 8, "big")
    return out


def package():
    """==> (the package's bytes, what went into it)."""
    words = read_words(os.path.join(HERE, "words", "words.txt"))
    grids = read_grids(os.path.join(HERE, "words", "grids.txt"))
    info = read_info(os.path.join(HERE, "src", "info.txt"))
    clues, index, pairs, at = pack_clues(words, info)
    files = {"words.bin": pack_words(words), "clues.bin": clues, "index.bin": index, "pairs.bin": pairs,
             "grids.bin": pack_grids(grids)}
    # what the source needs to find its way in them, lengths 0-9 and sizes 0-15
    count = [sum(len(w[0]) == n for w in words) for n in range(10)]
    common = [sum(len(w[0]) == n and w[1] for w in words) for n in range(10)]
    tables = "bcVersion := %d;\nbcInfoAt := %d;\nbcInfoPages := %d;\nbcCount := %s;\nbcCommon := %s;\nbcGrids := %s;\n" % (
        VERSION, at, len(info) // 2, count, common, [len(grids.get(n, ())) for n in range(16)])
    with tempfile.TemporaryDirectory() as tmp:
        tree = os.path.join(tmp, "src")
        shutil.copytree(os.path.join(HERE, "src"), tree)
        for name, data in files.items():
            with open(os.path.join(tree, name), "wb") as f:
                f.write(data)
        with open(os.path.join(tree, "app.ns"), encoding="utf-8") as f:
            part = Source(f.read() + "\n" + tables, tree).value("part")
    data = pack(part, NAME, COPYRIGHT, INFO, VERSION, DATE)
    return data, {"words": len(words), "grids": sum(map(len, grids.values())), **{k: len(v) for k, v in files.items()}}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("-o", "--output", default=os.path.join(HERE, "build", "BitCrossword.pkg"))
    a = ap.parse_args()
    try:
        data, parts = package()
    except (ScriptError, OSError, ValueError) as e:
        sys.exit("build.py: %s" % e)
    os.makedirs(os.path.dirname(os.path.abspath(a.output)), exist_ok=True)
    with open(a.output, "wb") as f:
        f.write(data)
    print("build.py: %s" % ", ".join("%s %d" % x for x in parts.items()))
    print("build.py: %d bytes -> %s" % (len(data), a.output))
    return 0


if __name__ == "__main__":
    sys.exit(main())
