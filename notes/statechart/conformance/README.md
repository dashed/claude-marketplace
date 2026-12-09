# Checking statechart's Tests Against Its Lifecycle Model

A pilot of a third oracle for cutting tests: the behavior each test drives, measured as
arrows of a model. It also tests the idea that one conformance check can do the work of
many sequence assertions. The model is [`../spock/lifecycle.spock`](../spock/lifecycle.spock),
the spock port of the command's lifecycle model (`../lifecycle/CommandRunAudited.tla`). The
tests are [`tests/test_statechart.py`](../../../tests/test_statechart.py). Run on
2026-12-08 with spock `main` (`888a5fd`), Python 3.10 and pytest 9.0.

The [`test-sloc-cut`](../../../plugins/test-sloc-cut/skills/test-sloc-cut/SKILL.md) method
deletes a test only when two oracles agree that it adds nothing: the fact matrix (what each
test asserts) and per-test branch coverage (what code it runs). Neither sees behavior. The
command runs as three processes (command, worker and janitor), and the bugs the model found
were in their order and in what each one knows.

What the pilot taught is now in two skills: the third oracle in `test-sloc-cut`'s
[`references/behavior-oracle.md`](../../../plugins/test-sloc-cut/skills/test-sloc-cut/references/behavior-oracle.md),
and what to log in `spock`'s
[`references/trace-validation.md`](../../../plugins/spock/skills/spock/references/trace-validation.md)
("Recording Runs From a Test Suite").

## Method

1. **Log the steps without changing the code.** [`tracer/sitecustomize.py`](tracer/sitecustomize.py)
   runs in every process that Python starts while its folder is on `PYTHONPATH`. A profile
   hook waits for the call of the script's `main`, then wraps the names in its globals that
   take the model's steps: `subprocess.Popen`, `os.mkdir`, `_tell`, `kill_group`, `open`,
   `_rename`, `_print` and `_run` in the command, `kill_group` in the worker, and the return
   of `main` in the janitor. Each line is an action name and only what the process can see
   after it: whether the folders exist, the `stopped` flag, the exit code, and whether the
   janitor and the worker still run. The phase (`cmd`) is written only at the start and the
   end, so the order of the steps is for the model to judge, not the tracer.
   [`tracer/lifecycle_trace_plugin.py`](tracer/lifecycle_trace_plugin.py) gives each test
   its own folder, and each run of the command writes one file.
2. **Check each run.** `spock trace` checks each run against
   [`../spock/traced.spock`](../spock/traced.spock), which is `audited_safety` with the
   steps that no process logs made hidden: TLC ends, Ctrl-C, a process killed from outside,
   and `start_check`, because the command can die inside `Popen` after the worker exists.
3. **Map the runs onto the model.** [`chart/model.chart.json`](chart/model.chart.json)
   lists the model's 57 arrows over the command's phase, from the P6 probes
   (`notes/spock/diagrams/prototypes/probe_chart.py`). 20 are the command's own steps; the
   rest are outside events at each phase. [`analyze.py`](analyze.py) maps each matched run
   onto them.

**Count only logged steps.** For a hidden step, spock picks any placement that fits, so the
behavior it reports is one explanation of the run, not a record of it. With `stopped`
logged on only one line, spock placed the SIGINT test's Ctrl-C at the first step, though it
arrived while TLC ran; logging `stopped` on every line fixed that. Only logged steps count
as covered, and only in fields the logged steps fix:

- **chart arrows**, `(cmd, action, cmd)`. A hidden step can't change `cmd` except to
  `Killed`, so a logged step's phases are fixed;
- **fine arrows**, which add `known` (the janitor has the worker's pid). Only the logged
  `tell_janitor` sets it, and it decides whether the janitor can stop the check.

An earlier version counted spock's full states. It said all six lifecycle tests were
needed, but part of that rested on placements spock chose.

## Results

80 tests passed and 40 were skipped (they need TLC or everystate), with the tracer on and
off. 69 tests ran the command into the lifecycle, in 87 runs; the other 11 stop at argument
checks or call functions directly.

| | |
|---|---|
| Runs that match the model | **87 of 87** |
| Chart arrows logged | 16 of 57 (6 more only inferred) |
| The command's own steps that no test drives | 4 of 20 |
| Tests that drive the plain successful run and nothing else | 60 |
| Greedy cover of the logged chart arrows / fine arrows | 5 / 6 tests |

**The lifecycle tests.** On logged fine arrows, the cover is 5 of the 6 lifecycle tests and
`test_engine_selection_with_fake_everystate`, which has runs whose check passes and fails.
The lifecycle test whose arrows another test also drives is `before-worker`: its 3 arrows
are inside `after-worker`'s 4.

| Test | What its logged steps show that no other test shows |
|---|---|
| `janitor-fails` | the janitor can't start: exit 2 before any folder |
| `janitor-dies` | the command can't give the janitor the pid: exit 2, check stopped |
| `after-worker` | killed before the janitor has the pid: the janitor removes the folders, and the worker sees its pipe close and stops the check |
| SIGKILL during the check | killed after the janitor has the pid: the janitor stops the check itself |
| SIGINT during the check | Ctrl-C: exit 130, nothing written |
| `before-worker` | nothing: the same steps as `after-worker`, without the worker's |

**Branch coverage agrees, but can't see most of it.** Measured per test across the three
processes (`COVERAGE_PROCESS_START`), the SIGKILL test is the only one that covers the
janitor reading the pid and stopping the check (`janitor.py` lines 23–25 and 32), as the
fine arrows say. `before-worker` and `after-worker` have identical coverage, but only
because coverage keeps nothing of a process that dies by SIGKILL: in both, only the
janitor's lines survive. The trace is written line by line, so it keeps the worker's step
in `after-worker`.

So all three oracles say `before-worker` adds nothing: same logged arrows, same measured
coverage, and the same four asserted facts (exit `-SIGKILL`, no processes, no folders, an
empty temp folder). It is the only cut candidate, and a weak one, as the coverage oracle
is blind there. It costs under a second, so the pilot keeps it.

**The plain tests.** 60 tests drive the same 10 arrows, the plain successful run. The model
says nothing about them: they check chart and report content, which the fact matrix
covers. A behavior oracle can't cut a test whose value is in what it asserts.

**Gaps.** Four of the command's own failure paths had no test:

| Arrow | Code | Branch coverage sees it? | Now tested by |
|---|---|---|---|
| `make_folders_fails` | `os.mkdir` of the temp folder raises, after the stage folder exists (`statechart.py:200`) | no: it has no lines of its own | `temp-fails` |
| `start_check_fails` | `Popen` of the worker raises | no: as above | `worker-fails` |
| `read_report_fails` | reading `done/report.md` fails | no: as above | `report-fails` |
| `rename_fails` | `--out` filled while the check ran (`statechart.py:250`) | yes | `test_a_file_put_into_out_while_tlc_runs_keeps_the_command_from_writing` |

Three of the four run only through the shared `finally` and `main`'s exception handler, so
coverage counts their lines as covered by other tests. The first three are new
`die_at.py` modes that make the call fail, in the parametrized
`test_a_command_that_cannot_finish_a_step_exits_2_and_leaves_no_check_and_no_folders`
(the old janitor test, renamed). Each new case asserts exit 2, the error on stderr, no
process left, no folder left and nothing written.

37 outside events have no logged step, for example the command killed after TLC ends (at
`Decide`, `ReadReport`, `Rename` or `Print`), or Ctrl-C before the wait. For a kill after
TLC ends, the janitor runs the lines the SIGKILL test runs, but it has also read `exited`,
which the model leaves out and which changes its branch only on Windows. They have no
tests.

**After the four tests.** 84 tests pass and 40 are skipped. 73 tests ran the command into
the lifecycle, in 91 runs, and all 91 match the model. Each of the command's 20 steps is
logged by some test, and each new case is in the greedy cover (10 tests), as each drives an
arrow no other test drives. Two mutants ([`mutants/`](mutants/)) show the new tests can
fail: without `shutil.rmtree(stage)` in `_run`'s `finally` (`no-stage-cleanup.patch`), 6
tests fail: the four new cases, the old `janitor-dies` case and the SIGINT test. With the
`--out` message removed (`no-out-message.patch`), only the new `--out` test fails.

## Negative Controls

**The check can fail.** The same 87 runs against the old order, with the report read after
the rename (`READ_BEFORE_RENAME = false`): the 77 runs that publish output diverge at line
8, the read. The 10 that never publish match both orders. With the four new tests, 79 of
the 91 runs diverge at line 8, and the 12 that never read the report match both orders.

**Conformance in place of a sequence assertion.** The old read-after-rename bug, put back
in `statechart.py` ([`mutants/read-after-rename.patch`](mutants/read-after-rename.patch)).
A test fails with the conformance check when pytest fails it or one of its runs diverges:

| | Before the four tests | Now |
|---|---|---|
| The plain suite | 1 of 80: `test_report_is_read_before_dest_is_published`, written for this bug | 2 of 84: that test and the new `report-fails` case |
| The suite with the conformance check | 62 of the 69 tests that run the command | 64 of the 73 tests that run the command, including both |

The first column came from a scratch copy that wasn't kept; the second comes from the
patch, with the commands below. Every test that publishes output now checks the order of
the steps as well. The dedicated test still asserts a fact that the model doesn't: stdout
has the report even when `--out/report.md` goes away.

## What It Would Take to Keep

To run in CI, the check needs spock `main` there, the tracer on `PYTHONPATH`, and
`analyze.py` (or one `spock trace` per run) after the tests. The tracer wraps names in
`statechart.py`'s globals, so renaming `_tell` or `_rename` breaks it silently: it logs
nothing, and the run no longer reaches the lifecycle. A real version would log from the
code (an environment variable, as `STATECHART_LOG` does now) and gate the result with
`--require-all-actions`.

## Re-run

From the repository root:

```sh
T=$(mktemp -d)
PYTHONPATH=$PWD/notes/statechart/conformance/tracer LIFECYCLE_TRACES=$T \
  uv run --config-file /dev/null --locked pytest tests/test_statechart.py --no-cov \
  -p lifecycle_trace_plugin
python3 notes/statechart/conformance/analyze.py "$T" --out "$T/results.json"
```

Check the same runs against the old order (the negative control). spock refuses a `use`
through a symlink, so copy both files:

```sh
B=$(mktemp -d)
cp notes/statechart/spock/lifecycle.spock "$B/"
sed 's/READ_BEFORE_RENAME = true/READ_BEFORE_RENAME = false/' \
  notes/statechart/spock/traced.spock > "$B/traced.spock"
for r in "$T"/*/run-*.jsonl; do
  spock trace "$B/traced.spock" "$r" --root "$B" >/dev/null 2>&1; echo $?
done | sort | uniq -c   # 14 is a run that diverges
```

Run the suite against the mutants, in a scratch worktree. With the tracer on, the first
gives both rows of the table: the plain suite's failures, and the tests with a run that
diverges.

```sh
R=$PWD P=$PWD/notes/statechart/conformance/mutants
W=$(mktemp -d)/mutant M=$(mktemp -d)
git worktree add --detach "$W" HEAD
cd "$W"
git apply "$P/read-after-rename.patch"
PYTHONPATH=$R/notes/statechart/conformance/tracer LIFECYCLE_TRACES=$M \
  uv run --config-file /dev/null --locked pytest tests/test_statechart.py --no-cov \
  -p lifecycle_trace_plugin -q | tail -1   # 2 failed
for d in "$M"/*/; do
  for r in "$d"run-*.jsonl; do
    [ -e "$r" ] || continue
    spock trace "$R/notes/statechart/spock/traced.spock" "$r" >/dev/null 2>&1 \
      || { echo "$d"; break; }
  done
done | wc -l                               # 64 tests with a run that diverges
git apply -R "$P/read-after-rename.patch"
for m in no-stage-cleanup no-out-message; do   # 6 failed, then 1 failed
  git apply "$P/$m.patch"
  uv run --config-file /dev/null --locked pytest tests/test_statechart.py --no-cov -q | tail -1
  git apply -R "$P/$m.patch"
done
cd "$R" && git worktree remove "$W"
```

Redraw the model's arrows (140 spock runs, about 11 s):

```sh
python3 notes/spock/diagrams/prototypes/probe_chart.py notes/statechart/spock/lifecycle.spock \
  --model tlc_stops_even_if_both_killed --view "self.cmd" --view-type CmdPhase \
  --words "$(cat notes/statechart/conformance/chart/cmd.words.json)" \
  --out notes/statechart/conformance/chart/model.chart.json
```

`tlc_stops_even_if_both_killed` has `traced`'s constants, init and next, and no `terminal`,
which the probes' `deadlock = false` rejects. The probes can't read `traced.spock`, whose
state type comes from `lifecycle.spock`.
