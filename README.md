*This project has been created as part of the 42 curriculum by hutokgoz.*

# Fly-in

Fly-in moves a fleet of drones from a start zone to an end zone in as
few turns as it can, while respecting every capacity and zone rule the
map declares.

## Description

A map file describes zones joined by connections. Every drone begins in
the start zone and has to reach the end zone. All of them move at the
same time, turn by turn, and the score is how many turns the last drone
needs.

One drone on its own is an ordinary shortest-path problem. A fleet is
not, because the drones block each other:

- a zone holds at most `max_drones` drones at a time, one by default;
- a connection carries at most `max_link_capacity` drones at a time;
- a `blocked` zone can never be entered;
- a `restricted` zone takes two turns to enter, and the drone sits on
  the connection in between, where it cannot stay any longer;
- a `priority` zone costs the same one turn as any other zone, but has
  to be preferred where there is a choice.

The start and end zones have no capacity limit. All drones may stand in
the start zone together, and any number of them may finish. So a good
schedule has to split the fleet across several routes and hold drones
back when waiting costs less than going around.

The program reads a map, plans the whole fleet, and prints the schedule
one line per turn with the zone names coloured. On the ten maps that come
with the subject it reaches the optimum every time.

## Instructions

You need Python 3.10 or later, a shell and `make`. One system package is
missing on a plain Ubuntu, `python3-venv`:

```bash
sudo apt install python3-venv
```

`make install` creates a virtual environment in `.venv` and installs
there. Recent distributions refuse writes to the system interpreter
(PEP 668), and every other rule in the Makefile goes through the same
`.venv` interpreter.

```bash
make install                                      # webcolors, flake8, mypy
make run                                          # the default map
make run MAP=maps/hard/03_ultimate_challenge.txt  # any other map
```

`webcolors` is the only package the program itself needs. `flake8` and
`mypy` are there for development.

```bash
make lint         # flake8 . and mypy with the flags the subject asks for
make lint-strict  # flake8 . and mypy --strict
make debug        # runs the program under pdb
make clean        # removes __pycache__ and .mypy_cache
```

A broken map stops the program with the line that caused it and what was
wrong with it. A map that parses but has no solution says so instead of
searching forever. Neither prints a traceback:

```
$ python3 fly_in.py bad_zone.txt
Error: line 4: invalid zone type 'sketchy', expected one of: normal, blocked, restricted, priority

$ python3 fly_in.py disconnected.txt
Error: no route joins 'start' to 'goal': the map is disconnected, or every route through it is blocked
```

## Example input and expected output

Here is `maps/easy/02_simple_fork.txt`:

```
nb_drones: 4

start_hub: start 0 0 [color=green]
hub: junction 1 0 [color=yellow max_drones=2]
hub: path_a 2 1 [color=blue]
hub: path_b 2 -1 [color=blue]
end_hub: goal 3 0 [color=red]

connection: start-junction [max_link_capacity=2]
connection: junction-path_a
connection: junction-path_b
connection: path_a-goal
connection: path_b-goal
```

The shape it describes:

```
                      ┌─ path_a ─┐
   start ──► junction ─┤          ├──► goal
    (∞)      (max 2)   └─ path_b ─┘    (∞)
         link cap 2
```

and what it prints, one line per turn, with an entry `D<ID>-<zone>` for
each drone that moved:

```
D1-junction D2-junction
D1-path_a D2-path_b D3-junction D4-junction
D1-goal D2-goal D3-path_a D4-path_b
D3-goal D4-goal
```

Four turns, which is the optimum for this map. `junction` takes two
drones at once because its capacity allows it, the fleet then splits over
`path_a` and `path_b`, and D3 and D4 sit in the start zone for a turn
instead of queueing behind the first two. A drone that does not move does
not appear on that line at all.

The same schedule laid out as zones against turns, which is how the
planner sees it:

```
             t = 0        t = 1   t = 2   t = 3   t = 4
  start      D1 D2 D3 D4  D3 D4
  junction                D1 D2   D3 D4
  path_a                          D1      D3
  path_b                          D2      D4
  goal                                    D1 D2   D3 D4
```

Waiting shows up as a drone staying on its row, the split shows up as the
two middle rows filling on the same turn, and `junction` carrying two
drones at once is its capacity being used.

When a drone is on its way into a `restricted` zone, the output names the
connection it is occupying, not a zone. You can see this in
`maps/medium/03_priority_puzzle.txt`:

```
  turn 1   start ──[ D3 ]──► slow_path1      D3-start-slow_path1
                   in flight                 (names the connection)

  turn 2   start ──────────► slow_path1      D3-slow_path1
                              [ D3 ]         (names the zone)
```

## Algorithm choices and implementation strategy

The program is a straight pipeline, and each stage hands the next one a
different shape of data:

```
  maps/*.txt
      │   text lines
      ▼
  MapParser     checks every line, builds the objects
      │   Hub, Connection
      ▼
  Graph         zones by name, plus the edges touching each
      │   adjacency
      ▼
  PathFinder    one route per drone, booked as it is found
      │   list[Plan], each a list of (turn, place) steps
      ▼
  Schedule      the same moves regrouped by turn
      │   dict keyed on turn
      ▼
  Reporter      one coloured line per turn
      │
      ▼
   stdout
```

`Simulation` builds the first four stages and the printer. `Schedule` is
the one it does not build: `Reporter` creates that itself, which is why
`src/simulation.py` never imports it.

### Planning the drones one at a time

I plan the drones in sequence instead of solving for the whole fleet at
once. Every route the search finds goes into a `ReservationTable`, and
the next drone searches against that table, reading earlier bookings as
occupied space.

Two of the things the subject asks for come out of this on their own.
The second drone finds the first drone's route full and goes somewhere
else, which is the distribution across paths. Waiting is one of the
moves the search can pick, and it wins whenever all the neighbours are
taken, which is the strategic waiting.

What I give up is a guarantee. Each drone gets its own earliest route,
and that says nothing about whether the fleet as a whole could do
better. On all ten maps in the subject it lands on the optimum, and I
can show that, but I cannot prove it holds for every map.

### The search state carries the turn

A shortest-path search normally asks which zone it is standing in. That
question is too weak here, because a zone can be full on turn 1 and
empty on turn 2. A state is the pair `(zone, turn)`.

Putting time in the state buys two things. Waiting becomes an ordinary
edge from `(zone, t)` to `(zone, t + 1)`, so nothing special handles it.
And since the turn sits inside the state, every route that arrives at a
state arrives on the same turn, which is what lets me compare two routes
at all.

### An ordered frontier

The costs are uneven. A normal or priority zone costs one turn, a
restricted zone costs two. A FIFO queue would hand me the route with the
fewest steps, and the score here is turns, so the frontier is a `heapq`
min-heap ordered on arrival turn.

### Priority zones

`priority` zones have to be preferred, yet they cost no less than a
normal zone, so I could not give them a discount on the turn count.
A frontier entry is the triple `(turn, plain_zones, zone)`, where
`plain_zones` counts how many non-priority zones the route has entered.
Python compares tuples from left to right, so the turn always decides
first, and `plain_zones` only separates routes that arrive on the same
turn.

This took the most care of anything in the file. That count is not part
of the state, so two routes can arrive at the same state carrying
different counts, and the search has to be free to come back to a state
when a smaller count turns up. A plain visited set would lock in
whichever route got there first, which is the easy mistake here.

### Occupancy is counted at the end of a turn

`ReservationTable` records how many drones stand in a zone when a turn
ends. One rule of the subject then needs no code of its own: a space
freed during this turn is available to another drone in the same turn, so
a single-file queue of drones advances a step per turn by itself. Three
drones down a corridor of capacity 1:

```
             t = 0      t = 1   t = 2   t = 3   t = 4
  start    D1 D2 D3     D2 D3   D3
  mid                   D1      D2      D3
  goal                          D1      D2      D3
```

On turn 2, D2 enters `mid` in the very turn D1 leaves it. Counting at the
end of the turn is what allows that.

Connections are keyed on their two zone names in sorted order, so a link
keeps one counter whichever direction it is crossed in.

### Where the search stops

Since waiting is a legal move, the search would never end on a map no
drone can cross, so it needs a ceiling. A fixed number would make a
large fleet fail for no good reason, and the subject asks for any number
of drones to work, so the ceiling comes out of the map:
`2 * (drones + zones) + margin`. At worst a drone lets the rest of the
fleet pass in front of it at two turns each, and crossing the whole map
costs at most two turns per zone for the same reason, so no valid
schedule ever reaches that number. A map whose end zone cannot be
reached at all is caught before the search starts, by a plain traversal.

### Cost

Take `Z` zones, `C` connections, `N` drones, and a ceiling `T` that is
`O(N + Z)`. One drone's search costs `O((Z + C) · T · log(Z · T))`, and
the fleet costs `N` times that. Memory is `O((Z + C) · T)`.

I do not cache routes. The reservation table changes the moment a route
is booked, so a cached route is already wrong for the drone after it.
Recomputing is cheap enough in practice: the heaviest map, 25 drones
over 54 zones, plans in about 0.05 seconds.

## Visual representation

The subject accepts coloured terminal output, a graphical interface, or
both. I went with the terminal. The schedule prints with each zone name
in the colour its `color=` tag asks for, using 256-colour ANSI codes,
which means the coloured output is also the graded output. A second
window could fall out of step with the printed schedule; this cannot.

Any single word counts as a colour name, so a small lookup table would
leave most words uncoloured. `src/colors.py` asks `webcolors` instead,
which knows the 147 CSS3 names and takes `#rrggbb` too, then matches the
RGB against the 240 shades a 256-colour terminal has room for. A word
that names no colour, like `rainbow` in the challenger map, prints plain
and does not stop anything.

Three things this gives whoever is reading the output. A zone keeps the
same colour on every line, so you can follow one drone down the column
without reading names. The colour scheme belongs to whoever wrote the
map, and it survives into the terminal. And a drone flying toward a
restricted zone prints a connection name, which has no colour of its
own, so it stands out from the zone names around it.

A map with no `color=` tags at all prints as plain text, without a single
escape byte added. If you redirect the output somewhere that objects to
the escape codes, `sed 's/\x1b\[[0-9;]*m//g'` takes them out.

## Project structure

| File | Responsibility |
|---|---|
| `fly_in.py` | Launcher: puts the project root on the import path, then calls `Simulation.main` |
| `src/simulation.py` | `Simulation`: wires the modules together and prints any failure as a plain message |
| `src/models.py` | `ZoneType`, `Hub`, `Connection`: what a map describes |
| `src/map_parser.py` | Reads and validates the map file into those objects |
| `src/graph.py` | `Edge`, `Graph`: zones indexed by name, plus the links touching each |
| `src/path_finder.py` | `Step`, `Plan`, `ReservationTable`, `PathFinder`: the planning itself |
| `src/schedule.py` | `Schedule`: the plans regrouped by turn |
| `src/reporter.py` | `Reporter`: plans into the printed, coloured output |
| `src/colors.py` | `Palette`: a `color=` tag to an ANSI code |
| `src/error.py` | `ParseError` and `UnsolvableMapError` |

Every behaviour lives on a class; no module defines a function at top
level. Nothing outside the standard library touches the graph or the
planning, which use `heapq`, `dataclasses`, `enum` and `sys`.
`webcolors` is a table of colour names that only `src/colors.py` reads.
`make lint-strict` gets through all eleven files with `flake8` and
`mypy --strict` clean.

## Results

The subject gives the fewest turns each map physically allows. To
validate, a solution has to stay within 25 % of that number on the nine
easy, medium and hard maps; hitting it exactly is a bonus.

| Map | Turns | Optimum |
|---|---:|---:|
| `maps/easy/01_linear_path.txt` | 4 | 4 |
| `maps/easy/02_simple_fork.txt` | 4 | 4 |
| `maps/easy/03_basic_capacity.txt` | 4 | 4 |
| `maps/medium/01_dead_end_trap.txt` | 8 | 8 |
| `maps/medium/02_circular_loop.txt` | 10 | 10 |
| `maps/medium/03_priority_puzzle.txt` | 6 | 6 |
| `maps/hard/01_maze_nightmare.txt` | 13 | 13 |
| `maps/hard/02_capacity_hell.txt` | 16 | 16 |
| `maps/hard/03_ultimate_challenge.txt` | 26 | 26 |
| `maps/challenger/01_the_impossible_dream.txt` | 43 | 43 |

Every map comes out at its exact optimum, including the optional
challenger map.

## Resources

**Python**

- [`heapq`](https://docs.python.org/3/library/heapq.html). The min-heap
  the frontier is built on, including why the heap holds tuples and how
  they get compared.
- [`dataclasses`](https://docs.python.org/3/library/dataclasses.html)
  and [`enum`](https://docs.python.org/3/library/enum.html), for `Hub`,
  `Connection`, `Step`, `Plan` and `ZoneType`.
- [PEP 257](https://peps.python.org/pep-0257/) for docstring
  conventions and [PEP 484](https://peps.python.org/pep-0484/) for type
  hints.
- [mypy documentation](https://mypy.readthedocs.io/en/stable/) for what
  `--strict` actually turns on.

**Pathfinding**

- Computerphile,
  [*Dijkstra's Algorithm*](https://www.youtube.com/watch?v=GazC3A4OQTE).
  Why the frontier has to be ordered by cost instead of by insertion.
  This is the algorithm the project actually runs.
- [*Dijkstra's Algorithm, Visualized*](https://www.youtube.com/watch?v=-p6_jQgsbTU).
  A step-by-step run that shows the priority queue and the relaxation of
  each edge, which is what `plan_one` does once per popped state.
- [*How Dijkstra's Algorithm Works*](https://www.youtube.com/watch?v=EFg3u_E6eHU).
  The intuition, shorter than the other two.
- [*Graph Data Structure 4: Dijkstra's Shortest Path Algorithm*](https://www.youtube.com/watch?v=pVfj6mxhdMw).
  Works through the table of distances by hand, which helped when I was
  checking what my own frontier was holding.
- Computerphile,
  [*A\* Search Algorithm*](https://www.youtube.com/watch?v=ySN5Wnu88nE).
  Context rather than a reference: A\* is Dijkstra plus an estimate of
  the distance still to go. This project adds no such estimate, so it
  stays Dijkstra, and the video is the clearest statement of what the
  difference is.

**Terminal output**

- [*ANSI Escape Sequences*](https://gist.github.com/fnky/458719343aabd01cfb17a3a4f7296797),
  fnky's reference gist. Where `\033[38;5;{n}m` and the reset
  `\033[0m` come from, and the one page that spells out the 256-colour
  form this project prints.
- [`console_codes(4)`](https://www.man7.org/linux/man-pages/man4/console_codes.4.html),
  the Linux manual page, also readable offline with
  `man 4 console_codes`. The authoritative list of what the console does
  with an SGR sequence, including the `38` parameter that selects a
  256-colour foreground.
- [`webcolors`](https://github.com/ubernostrum/webcolors) on GitHub, and
  its [documentation](https://webcolors.readthedocs.io/). The package
  `src/colors.py` uses to turn a CSS colour name into RGB.

### AI Usage

In this project, I used Claude in five different ways.

- **Planning and background research.** Determining the approach before
  writing any code: planning the drones one by one based on a shared
  reservation table, defining the `(region, round)` pair as a search state, and
  sorting the boundaries by arrival round instead of using a FIFO queue.
  Finding the references listed above also resulted from the same discussion.
- **Documentation.** The docstrings in the `src/` directory and this README file were prepared.
- **Debugging.** By tracing the `src/path_finder.py` file with
  actual values taken from a map, we identified a check that read the
  takeoff region instead of the destination, a missing `+1` in the wait check, and
  why an `Edge` object cannot be a dictionary key.
- **Linting.** The `make lint-strict` command was run, and errors reported by `flake8` and
  `mypy --strict` were fixed; these included
  an untyped parameter and a missing
  return value.
- **Testing.** All ten test cases were run, and the number of iterations for each
  was compared to the published optimal value.
