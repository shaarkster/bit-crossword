# Bit Crossword in depth

What Bit Crossword is, why it was built, how it is put together, how it works and what can be chosen in it, for anyone who wants to change it.

It is a crossword application for NewtonOS 2: one package, written in NewtonScript, that makes its own puzzles from a list of words, a set of empty grids and two clues a word. The [user guide](user-guide.md) shows it from the outside.

## Why it was built

To solve crosswords on a Newton as on paper: by writing in the squares. From that came what shaped it:

- **It makes its own puzzles.** A Newton has no easy way to fetch new ones, and a stored set runs out. So the package holds words, clues and empty grids, and the Newton puts them together.
- **It is small.** A Newton has little room, and everything goes in as one package. The clues are compressed, the words packed as bare letters and the grids as bits.
- **It is an ordinary Newton package.** It uses what NewtonOS 2.0 offers, so one file serves a MessagePad, an eMate, Einstein and newton-re.
- **The pen comes first, the keyboard is a choice.**
- **It should not shut people out.** Someone with Parkinson's may be unable to write in a square or hit a small key. Easy Touch is for them.

## What can be chosen

| Option | Kept in | Values | What it changes |
|---|---|---|---|
| Size | `settings.size` | 4 to 15 | the grids to draw from |
| Level | `settings.level` | 1 Easy, 2 Medium, 3 Hard | the words (1,354 or 1,606), and the clues: plain, some of each, tricky |
| Starting letters | `settings.starters` | nil, true | about one square in six filled in when a puzzle is made |
| Keyboard | `settings.keys` | nil, true | the small keyboard under the grid |
| Easy Touch | `settings.touch.on` | nil, true | the large screen (see [Easy Touch](#easy-touch)) |
| its keys | `touch.eight` | nil, true | all the letters, or eight |
| its wait | `touch.wait` | 0, 30, 60, 120 ticks | how long after a tap another is ignored |
| its pen | `touch.lift` | nil, true | a button works when it is touched, or when the pen lifts |
| its writing | `touch.pen` | nil, true | whether the grid reads writing |
| its times | `touch.clock` | nil, true | whether times are shown |

## The files

| | |
|---|---|
| `src/app.ns` | the application, in NewtonScript, and its icon beside it |
| `src/info.txt` | the text of Game Information, a heading and its sentences to a block |
| `words/words.txt` | the words and their clues |
| `words/grids.txt` | the empty grids, made by `tools/make_grids.py` |
| `build.py` | packs the words and grids and makes the package |
| `newton/` | a NewtonScript compiler and a package writer, in Python |
| `test_build.py`, `tests/`, `run_tests.py` | the tests |

`python3 build.py` needs only Python 3.9 and writes `build/BitCrossword.pkg`. The same files always give the same bytes.

## What is in the package

About 121,800 bytes:

| Part | Bytes | What it is |
|---|---:|---|
| Clues | 34,389 | 3,212 clues and Game Information, compressed |
| Words | 8,739 | 1,606 words, a byte a letter |
| Grids | 1,481 | 102 grids, a bit a square |
| Clue index | 402 | where every eighth word's clues begin |
| Pair table | 318 | what the compressed bytes stand for |
| The rest | about 76,000 | the program, the icon, the package's own tables |

### Words

`words.txt` has a line a word: `WORD|easy clue|hard clue`. A `*` after the word marks a less common one, which Easy leaves out. `build.py` stops on a line that is wrong or a word that is there twice.

In the package the words are only letters, all those of 3 letters, then of 4, up to 9, the common ones first in each length. So word *k* of length *n* begins at a place that is worked out, not looked up, and Easy only has to use the first part of each length.

### Clues

Clues are compressed by *byte pairs*. The builder finds the commonest pair of bytes in all the clues, gives it a byte that no clue uses, replaces it everywhere, and begins again, 159 times. The result is about 0.6 of the size. To read a clue back, `Unpack` replaces each such byte by its two, and those by theirs. Only the clue being shown is unpacked.

Each word has its easy clue and then its hard one, each ended by a zero byte. `Clue` goes to the nearest place in the index and counts zeros from there.

Game Information follows the last clue: a heading and a text for each part, packed the same way, so 3,800 letters take about 2,100 bytes. `build.py` tells the application where they begin.

### Grids

A grid is a bit a square, 1 for black. `tools/make_grids.py` makes them on the computer because good ones are slow to find. It draws many at random and keeps those where:

- every word has 3 to 9 letters, and every white square is in a word;
- all the white squares hang together;
- a copy of the application's own search fills it in at least 10 of 12 tries with only the Easy words, with little work.

Most look the same turned upside down (odd sizes) or across the diagonal (even sizes). There are 4 to 10 of each size.

## Making a puzzle

This is `GenStart`, `GenLook`, `GenTry` and `GenEnd` in `app.ns`.

1. A grid of the size is drawn at random. Each place for a word gets the list of all words of its length.
2. The next place to fill is the one with the fewest words left, counted against how many others it crosses. The hard places are so filled while there is still choice.
3. A word is drawn from its list at random. Each place it crosses keeps only the words with the right letter there.
4. If a place has none left, the word is taken out, those lists are put back, and another is tried, at most twelve.
5. After 8 tries a word and 20 more, it gives up and starts again with another grid.

It works a third of a second at a time, between the Newton's other work, so the bar moves and **Cancel** can be tapped.

In Einstein on a PC a 15x15 took 1.1 seconds. On a real MessagePad 2100 it took under 2 seconds.

## The program

One base view, `bcBase`, holds the data and all that is done with it. Its children only draw and take taps:

| View | What it is |
|---|---|
| `bcPage` | choosing the size and level; making a puzzle |
| `bcClue` | the clue and its arrows |
| `bcGrid` | the grid; pen and hardware keys |
| `bcFoot` | the crossing word's clue |
| `bcKeys` | the keyboard |
| `bcList` | all the clues |
| `bcScrolled`, `bcScroller` | what the next three share: a page that scrolls when it is taller than the screen, and the Newton's own scroller |
| `bcStats`, `bcInfo`, `bcPaused` | the statistics, Game Information, a paused puzzle |
| `bcSlip` | the slip when a puzzle is finished, and About |
| `bcPauser` | the pause button; it also keeps the clock |
| `bcStatus` | the i, the five buttons and the Action button (`bcAction`). On a screen less than 300 wide the Keyboard button is the Newton's own picture of one and the clock is left out, as there is no room for them |
| `bcZoned` | what the next four share: large buttons that follow the pen |
| `bcHead`, `bcPad`, `bcBar`, `bcMenu` | Easy Touch: the clue and its arrows, the keys, the buttons at the foot, a menu |
| `bcTouch` | the choices of Easy Touch |

`Arrange` works out where everything goes from the size of the screen, upright or on its side. Squares are 15 to 40 pixels; what doesn't fit is scrolled to. The clue goes beside the grid only on a screen wider than 400; on a 320x240 one it stays above, and the New page closes up its lines. When a letter goes in, only the word it is in is drawn again.

A word chosen, by a tap, an arrow or the list of clues, begins at its first empty square (`FirstOpen`). In the word chosen already, `Tap` takes the very square, so that a letter can be put right. Writing (`Tap2`) always goes to the square it is written in.

A page that calls `ShowPart` may have slots of its own (`rows`, `Lay`) with the names of the base's. So `ShowPart` starts again as the base itself when it is called from another view.

### Easy Touch

`easy` says whether it is on, and `settings.touch` holds its choices. `ArrangeEasy` takes the place of `Arrange`: the keys get about half of what is under the clue, and the grid the rest, in squares of 28 pixels or more. Where that leaves too little (`strip`: a screen under 300 pixels either way), the head shows only the squares of the word, and the grid comes when asked for (`whole`).

Each of its views gives a list of buttons from `Zones`: the text, the place, and which method of the base's to call with what. `bcZoned` draws them and follows the pen:

1. A touch within `touch.wait` ticks of the last one is ignored (`Early`).
2. The button under the pen is drawn black. If it is a letter, `trying` shows it in the square without putting it in.
3. As the pen slides, that changes. Off the buttons there is none.
4. When the pen lifts, the button under it does its work. With `touch.lift` off, step 3 is left out.

The buttons touch each other, though they are drawn with a gap, so there is no dead space between keys.

`Put` notes each letter it changes in `undos`, a hundred at most, with the word and square it was for. `TakeBack` puts the last back, but never over a revealed letter. The list isn't saved.

`Eight` gives the right letter and seven others, in order. They are worked out from the square and the letter, not at random, so they are the same each time and nothing is given away by coming back.

The time is counted as ever. `Timed` only says whether to show it.

### Reading the pen

A stroke of 5 pixels or less is a tap. Anything else goes to the Newton's recognizer, and `viewWordScript` gets a list of what it may be. Several things are put right there:

- The grid asks for letters only, with a small dictionary of the 26 letters and a `symbolSet` (`kPen`). Otherwise "I" and "a", the only words of one letter, come before nearly every other letter. This matters most in newton-re with "Rosetta + Ink": its ink reader reads whole words, and is not asked about a field that is limited to some characters.
- A figure or sign that looks like a letter counts as that letter: 0 is O, 5 is S.
- A letter read as its two halves is put together: "tl" in one square is an H.
- The Newton is not asked for its scrub gesture, because it takes M, N, W and sometimes U for one. `ToAndFro` counts how often a stroke turns back: six times or more is a scrub. Five is one as well, unless it was read as an M or a W.
- Letters written quickly in several squares come as one word. Each goes in the square it was written in.

Measured in newton-re with 130 capitals by many writers (the UJI pen characters), a letter to a square:

| | Read right |
|---|---:|
| As they were written | 95% |
| "Fuzzed": slanted, stretched, bent and turned at random | 91% |

It is the same with newton-re's ink reader on or off. No letter was lost. The usual mistakes are I and J, U and V, and H and K. In a grid only the letter matters, so a wrong one can be written over.

### What is saved

A soup, `BitCrossword:cmrichmond`, has an entry with the settings and one for each size and level played:

| Slot | What it holds |
|---|---|
| `kind` | `'game` |
| `size`, `level` | 4 to 15; 1, 2 or 3 |
| `sol` | the answer, a letter a square, row by row, `.` for black |
| `fill` | the same as filled in so far, a space for empty |
| `mark` | the same: `x` wrong, `r` revealed, `q` a starting letter |
| `made`, `solved` | when it was made; true when solved, `'shown` when revealed |
| `time`, `helped`, `counted` | ticks spent on it; letters revealed; whether it is in the statistics |

It is saved about two seconds after the last letter, and when the application closes. The clues are not saved: they are found again from the words.

The soup stays when the package is deleted, because the Newton only takes a new version once the old one is gone. The `DeletionScript` just unregisters the soup's definition. `DeleteAll`, behind the **Delete All Puzzles** button, removes the puzzles; the settings entry, with the statistics, stays.

So a new version must be able to read the entries of the older ones. A word that has since left the list has "?" for its clue.

### The note in the Notepad

The Action button is the Newton's own (`protoRoutingSlip`, the ROM's name for the Guide's `protoActionButton`), left of the close box. Its list comes from the application's `routeScripts`: one entry, Save to Notepad. There is no routing format and no target, so the Newton offers no Mail, Print or Beam, and nothing has to be registered or taken away with the package. The note itself can be mailed, printed or beamed from the Notepad. `ShowPart` hides the button unless the grid or the clues are showing, and `ToNotepad` checks again, so a paused puzzle is never saved.

`ToNotepad` draws the grid into a bitmap with `MakeBitmap` and `DrawIntoBitmap`, 15 to 24 pixels a square so that it fits a screen 240 wide. `Marks`, which draws what is in a square, is shared with the grid on the screen. The clues go under it as text, and the Notepad's own `MakeTextNote` and `NewNote` make the note.

### The clock

`Tick` adds the time since it was last called to the puzzle's `time`. The pause button's view calls it every three seconds, and so does every touch. Nothing is added when:

- the grid or the clues aren't what is showing;
- another application is in front (`GetView('viewFrontMostApp)`).

A gap counts for ten seconds at most, because a longer one means the Newton was off. So the time can be a few seconds out. After five minutes without a touch, `Tend` puts the time back to what it was at the last touch and pauses.

### When a puzzle is finished

`Finished` decides, counts and shows the slip. A puzzle is solved unless **Reveal puzzle** was used, or more letters were revealed than put in. The statistics are in the settings' entry, in `stats`:

| Slot | What it holds |
|---|---|
| `won` | 36 numbers: puzzles solved, 4x4 Easy, Medium, Hard, then 5x5 and so on |
| `best` | the same for best times, in ticks (sixtieths of a second) |
| `lost` | puzzles revealed |
| `run`, `longest` | solved in a row, now and at most |
| `time` | ticks spent on the solved ones; the average is this divided by how many |

## Changing it

- **And, or:** NewtonScript gives `and` and `or` the same rank, from left to right. `a or b and c` is `(a or b) and c`: use brackets.
- **Words:** edit `words/words.txt` and build. After a large change, make new grids with `python3 tools/make_grids.py`, which takes about half a minute.
- **Names:** NewtonScript ignores capitals in names, and a view finds its parent's slots unless it has its own. A slot `last` in `bcBase` was hidden by the clue list's function `Last`.
- **Placing text:** `TextBox` goes by a view's `viewBounds` before `viewJustify` moves it. A view that is centered must work out its own bounds.
- **A name to avoid:** the Extras Drawer opens an application by sending it `Toggle()`. A function of that name in `bcBase` that wants an argument stops it from opening.
- **A new version:** raise `VERSION` in `build.py` and push a tag to match, `v2` for 2: GitHub builds the package and publishes it as that release. The Newton still wants the old one deleted first; the puzzles stay.

## Tests

    python3 run_tests.py --newton-re ../newton-re/newton-re

- `test_build.py`: every clue unpacks to what was written, no clue has its answer in it, every grid is sound, and the package comes out the same twice.
- `tests/use.ns`: in newton-re, makes a puzzle of every size, then taps, types, checks, reveals, closes, opens, solves, reveals, pauses, saves to the Notepad through the Action button's list, and deletes. It checks that the button is away while a page or a paused puzzle is showing. It checks the clock and the statistics, and that Game Information is laid out, scrolls and ends where it should. It runs at 240x320, 320x480 and 480x320.
- `tests/easy.ns`: Easy Touch, at the same three sizes: turned on, its keys, sliding from one to another, a tap too soon, Undo, the menus, Grid, eight letters, the choices, closed and opened, turned off. It checks that no two buttons overlap and that each is as large as it should be.
- `tests/pen.ns`: writes T, O, I and H with the pen and scrubs one out.

In a full grid, the right letter written over a wrong one must solve the puzzle: `easy.ns` checks that too.

Without `--newton-re` only the first is run.

Tried by hand in Einstein: installing, opening, making puzzles, the pen, the keyboard, checking, revealing, the next puzzle, the clues, turning the screen, saving to the Notepad, deleting, updating with a puzzle half done, the i button, pausing, the clock with Names in front, and revealing a puzzle.

All the pages, and a 15x15, were looked at in Einstein at 240x320, 320x240, 320x480, 480x320, 480x640 and 768x1024.

Easy Touch was tried by hand in Einstein at 320x240 and 480x640: turning it on, sliding between keys, tapping quickly, a scribble on the grid, Undo, the menus, and saving to the Notepad.

It has also been tested successfully on a real MessagePad 2100.

**Not tested:** Easy Touch by anyone it is meant for, NewtonOS 2.0, a storage card, and a real keyboard on a Newton.
