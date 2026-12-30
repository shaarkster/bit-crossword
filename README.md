# Bit Crossword

A crossword application for Apple Newtons. Pick a grid from 4x4 to 15x15 and a
level, and the Newton makes you a new puzzle. Write the letters straight into
the squares with the pen, or bring up a small keyboard. It times you and keeps
your statistics. **Easy Touch** gives large keys and buttons to people whose hands
shake or are stiff.

![Choosing a puzzle, writing in the grid, and the slip when it is solved](docs/images/bit-crossword.png)

- [User guide](docs/user-guide.md): install it, how to play, all the options, update or delete it.
- [About Bit Crossword](docs/about.md): what it is and what it does.
- [In depth](docs/in-depth.md): how it is built and how it works.

## Status

It has been tested on a real Apple MessagePad 2100, and in the Einstein emulator
and newton-re, all running NewtonOS 2.1. It has **not yet been tried on NewtonOS 2.0**.

## Build it

GitHub tests and builds the package at every push, and publishes `BitCrossword.pkg`
under Releases for a version's tag (`v1`). To build it yourself:

You need Python 3.9 or later, and nothing else:

    python3 build.py            # makes build/BitCrossword.pkg
    python3 run_tests.py        # tests the words, the grids and the package

To add words of your own, add lines to `words/words.txt` and build again.

## Licence

[MIT](LICENSE).
