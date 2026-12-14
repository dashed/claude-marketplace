# A Third Oracle: Behavior

Optional. Use it when the code under test has a state model (a `.spock` spec, or a TLA+
model checked with `statechart`) and its steps can be logged. It comes from one pilot,
described at the end, so read its numbers as one data point. No script ships for it.

## What it sees

| Oracle | Answers | Blind to |
|---|---|---|
| Behavior (each test's runs checked against the model) | which of the model's arrows each test drives, in what order, and what each process knew at each step | what a test asserts about values; steps the trace doesn't log; behavior the model leaves out |

The fact matrix and branch coverage miss behavior in two places:

- **A failure path with no lines of its own.** When a failing step runs only through a
  shared `finally` or exception handler, coverage counts those lines as covered by every
  test that passes through them. In the pilot, three of the four untested failure paths
  were invisible to coverage this way. Their arrows showed as driven by no test.
- **A process killed by SIGKILL.** Coverage writes its data when a process exits, so a
  killed process leaves none. In the pilot, two tests whose processes were killed at
  different points had identical coverage. Their traces, written line by line, kept the
  step that differed.

## How

1. Record a trace of each run, per test, and check each with `spock trace`. The `spock`
   skill's `references/trace-validation.md`, "Recording Runs From a Test Suite", says what
   to log. Every run must match the model before this oracle says anything.
2. From each matched `behavior` (`spock trace --json`), keep only the steps with a `line`.
   A hidden step has `"line": null`, and its place is spock's guess. Key each kept step as
   `(before, action, after)` over the model fields that logged steps fix. That triple is an
   arrow.
3. Per test, compute its arrows, the arrows no other test drives, and a greedy cover: the
   computation `scripts/coverage_map.py` does for lines and arcs.
4. Find what no test drives. An action no logged step takes is a missing test.
   `spock trace gen --strategy bfs` writes a shortest run of the model to each action (spock
   0.18; `spock generate`, which also listed guards and writes, is gone), `spock lint` names
   the actions and arms no run can reach, and `statechart` draws every arrow of a TLA+ model.

## Deciding

- **Delete only where all three oracles agree:** no single-pinned fact, no unique coverage
  item, and no logged arrow that no surviving test drives.
- **An arrow no test drives is a missing test.** Write the test, then break the code the
  way the arrow's failure would (a mutant) and watch the new test fail.
- **This oracle can't cut a test whose value is in what it asserts.** In the pilot, 60
  tests drove the same ten arrows of the plain successful run. They checked report
  content, which only the fact matrix sees.

## Caveats

- **Count only logged steps.** In the pilot, counting spock's placement of hidden steps
  made a test look needed, though its logs showed nothing another test's didn't.
- **Choose the key's grain.** Keyed on the phase alone, the pilot merged a test where a
  cleanup process could stop a child with one where it couldn't. The field that decided it
  (whether the cleanup process knew the child's pid) went into the key.
- **Two oracles, not three, where coverage is blind.** The pilot's one cut candidate sat
  where coverage keeps nothing (SIGKILL). It cost under a second, so it stayed.
- **The recorder is code too.** If it wraps functions by name, a rename stops it silently.
  Gate the set of traces on action coverage.

## A Side Effect: Stronger Tests

Checking every run against the model makes each test that reaches the code an order check.
In the pilot, an old ordering bug put back failed 2 of 84 tests without the check and 64 of
the 73 tests that ran the command with it. The bug is a patch in the pilot's `mutants/`. Keep the check in CI only if the code logs its
own steps and spock runs there.

## The Pilot

The `statechart` skill's command runs as three processes: the command, a worker that runs
the model checker, and a janitor that cleans up if the command dies. Its pytest suite had
80 tests that ran (40 more need tools the run didn't have), and its lifecycle has a spock
model. A tracer logged each run from outside the code; all 87 runs, from 69 tests, matched
the model. The tracer, the trace model, the analysis script and the commands to re-run it
are in [`notes/statechart/conformance`](https://github.com/dashed/claude-marketplace/tree/master/notes/statechart/conformance).

- Of the 6 lifecycle tests, 5 each drove an arrow no other test drove. The sixth added
  nothing by all three oracles, and stayed (above).
- 4 of the command's 20 own steps had no test. Four new test cases now drive them, and two
  mutants showed that the new tests fail when the code is wrong.
