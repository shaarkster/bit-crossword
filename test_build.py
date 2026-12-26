#!/usr/bin/env python3
"""Tests of the words, the clues, the grids and the package (python3 test_build.py)."""
import re, unittest

import build
from tools import make_grids

WORDS = build.read_words("words/words.txt")
GRIDS = build.read_grids("words/grids.txt")


class Build(unittest.TestCase):
    def test_clues_unpack(self):
        """What the application's Clue does gives back every clue."""
        info = build.read_info("src/info.txt")
        clues, index, pairs, start = build.pack_clues(WORDS, info)
        for i, w in enumerate(WORDS):
            at = int.from_bytes(index[i // build.EVERY * 2:][:2], "big")
            lines = clues[at:].split(b"\0", 2 * build.EVERY)
            for k in (0, 1):
                line = lines[2 * (i % build.EVERY) + k]
                self.assertEqual(b"".join(build.unpack_clue(c, pairs) for c in line).decode(), w[2 + k])
        texts = clues[start:].split(b"\0")[:-1]
        self.assertEqual(["".join(build.unpack_clue(c, pairs).decode() for c in t) for t in texts], info)

    def test_index_fits(self):
        """The clues' places fit in the index's two bytes."""
        self.assertLess(len(build.pack_clues(WORDS)[0]), 65536)

    def test_clues_do_not_tell(self):
        for w, _, easy, hard in WORDS:
            for clue in (easy, hard):
                self.assertNotIn(w, re.findall("[A-Z]+", clue.upper()), clue)
                self.assertIn(len(clue), range(2, 45), clue)
            self.assertNotEqual(easy, hard)

    def test_grids(self):
        """Every grid hangs together, its words 3 to 9 letters, and its bits come back."""
        data, at = build.pack_grids(GRIDS), 0
        for n in build.SIZES:
            for g in GRIDS[n]:
                self.assertIsNotNone(make_grids.good([[c == "." for c in g[y * n:][:n]] for y in range(n)]), g)
                bits = "".join("{:08b}".format(b) for b in data[at:][:(n * n + 7) // 8])
                self.assertEqual("".join(".#"[int(b)] for b in bits[:n * n]), g)
                at += (n * n + 7) // 8
        self.assertEqual(at, len(data))

    def test_package(self):
        """The same bytes each time, and no larger than a small Newton can spare."""
        data, _ = build.package()
        self.assertEqual(data, build.package()[0])
        self.assertEqual(data[:8], b"package1")
        self.assertLess(len(data), 120 * 1024)


if __name__ == "__main__":
    unittest.main()
