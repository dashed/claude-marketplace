# Migrating to spock 0.18

Verified against spock 0.18.0 built from the v0.18.0 tag (59c04aa) on 2026-12-14, and against
spock 0.17.0 where a row compares the two. The history of 0.13 → 0.14 and 0.16 → 0.17 comes
from upstream's [`docs/migration.md`](https://github.com/leostera/spock/blob/v0.18.0/docs/migration.md),
which has no section for 0.18, and from the release posts on spock.leostera.dev.

Contents: upgrade in this order · what 0.18 says about old input · 0.17 → 0.18 ·
0.16 → 0.17 · 0.14 → 0.16 · 0.13 → 0.14 · moving a TLA+ or Quint spec to spock

## Upgrade in this order

```sh
cargo install --locked spock-cli --version 0.18.0   # or: npm install -D spock-cli@0.18.0
spock fmt spec/            # rewrites |s| closures; doesn't touch a Boolean `any`
spock check spec/          # every model, graded against its `expect`
spock lint spec/           # actions, guards and arms that no reachable state takes
```

0.18.0 was published on 2026-12-14: `spock-cli`, `spock_trace` and `tear_spock` on crates.io,
`spock-cli`, `vitest-spock` and `tear-spock` on npm, and the `v0.18.0` GitHub release. Keep
the binary, the packages and the specs on one release.

1. Read each error from `spock check` against the next table. Most name their fix.
2. Fix scripts and CI next: a 0.13 script that runs `spock test` on models now passes
   without checking anything (below).
3. Compare state counts only under `--exact`, with TLC or with an older spock.
4. Before relying on the migrated spec, break it on purpose, as the skill's "Make sure the
   check can fail" says, and see the check fail.

## What 0.18 says about old input

Each row was run on spock 0.18.0. "Exit" is the raw exit of the command shown.

| Old input | What 0.18.0 does | Fix |
|---|---|---|
| `fn ready(self) -> Bool { any p: P { self.ready[p] } }` | exit `150`: ``error: `any` chooses steps, in an action; for a Boolean quantifier write `exists x: T { .. }` `` | `exists p: P { .. }`. `spock fmt` doesn't rewrite it |
| `eventually(\|s: State\| s.x == 2)`, `weakly_fair(\|s: State\| s.next())` | exit `150`: ``error: `|...|` closure syntax was replaced by `fn(...) { ... }`; run `spock fmt` to migrate automatically`` | `spock fmt FILE` writes `eventually(fn(s: State) { s.x == 2 })` |
| `use sub/counter as c;` | exit `150`: ``error: a module path separates its names with `::`, not `/`: write `use lib::a;` `` | `use sub::counter as c;` |
| `use counter as c;` in `spec/sub/main.spock`, for `spec/sub/counter.spock` | exit `150`: ``error: `use counter` names spec/counter.spock, which can't be read: No such file or directory (os error 2)`` | name it from the root: `use sub::counter as c;` |
| `spock test spec/` on a directory of models | exit `0`: ``spock test: no matching `test` blocks found``; with `--json`, `[]`. No model is checked | `spock check spec/` |
| `spock types f.spock` | exit `150`: `error: types: no such file or directory` | `spock x types f.spock` |
| `spock generate f.spock` | exit `150`: `error: generate: no such file or directory` | `spock lint f.spock`, or `spock trace gen f.spock --strategy coverage` |
| `spock trace drive f.spock ..` | exit `150`: `drive: No such file or directory (os error 2)`; `drive` is read as the spec | a `test` block with `mode = drive` ([`testing-real-code.md`](testing-real-code.md)) |
| `spock check f.spock --coi` (or `--por`, `--reduce`) | exit `2`: `error: unexpected argument '--coi' found` | drop it: both reductions are on by default. `--exact` turns them off |
| `spock check f.spock --ir` | exit `2`: `error: unexpected argument '--ir' found` | `spock x ir f.spock` |
| `spock prove f.spock --max-memory 1G` | exit `2`: `error: unexpected argument '--max-memory' found` | only `check` takes a memory limit |
| `[check] max_memory = "1G"` in `spock.toml` | exit `150`: ``unknown field `max_memory`, expected `max_distinct` or `gpu` `` | `--max-memory` or `$SPOCK_MAX_MEMORY` |
| `spock check spec/ --json-out out.json` | exit `2`: `error: unexpected argument '--json-out' found` | `spock check spec/ --json > out.json`. No release had `--json-out`, though the 0.16 post names it |
| `json.load` of `spock check spec/ --json` with two models | Python: `Extra data: line 2 column 1` | read one JSON object per line; a model passed when its `passed` is `true` |
| `spock trace --require-all-fields` on a trace that leaves out a `#ghost` field | exit `0`. 0.17.0 exited `16`: `state fields observed 1/2: never observed #total` | nothing; drop any workaround |
| `spockd start` | not installed | `spock daemon start` (`status`, `watch`, `stop`, `serve`) |

## 0.17 → 0.18

Specs need no change. In this marketplace, all 87 models gave the same verdict, distinct
states, depth and counterexample length on 0.17.0 and 0.18.0, with and without `--exact`.
Scripts, flags and packages do change.

**Commands.**

- `spock test` runs `test name { .. }` blocks against real code
  ([`testing-real-code.md`](testing-real-code.md)). On a spec with none it exits `0`. In
  0.14 to 0.17 `spock test` was a usage error (exit `2`: ``error: `spock test` was removed;
  run `spock check` with the same arguments``), and upstream's `docs/migration.md` still
  says so. In 0.18 that is no longer true.
- `spock types` → `spock x types`, and `spock check --ir` → `spock x ir`. `spock generate`
  is gone: `spock lint` reports what no reachable state takes, and `spock trace gen
  --strategy coverage` writes traces that take every action it can.
- Unreleased `main` between 0.17.0 and 0.18.0 had a `spockd` binary and `spock trace drive`.
  0.18.0 has `spock daemon` and `test` blocks with `mode = drive` in their place.
  `spock trace check SPEC TRACE` is the same as `spock trace SPEC TRACE`.
- An old command name is read as a path by bare `spock`, so it exits `150`, not `2`.
- `--coi`, `--por` and `--reduce` are gone (exit `2`). `--no-coi`, `--no-por`,
  `--ignore-expect` and `--dump-smt` still work, but `--help` no longer lists them.

**Counterexamples.** Since 0.18 a search that doesn't end `ok` runs again without
partial-order reduction, so its counterexample is a shortest one, with the right step names
([leostera/spock#58](https://github.com/leostera/spock/issues/58)). The marketplace's
`notes/spock/reductions/por_trace.spock` gives 6 states, all `inc_a`, on 0.17.0, and 3
states on 0.18.0. A liveness cycle takes no detours
([#59](https://github.com/leostera/spock/issues/59)): 16 states on 0.17.0, 4 on 0.18.0, for
the issue's lock. A passing model still reports reduced counts. See "The reductions" in
[`cli-and-json.md`](cli-and-json.md) and [`refinement-and-liveness.md`](refinement-and-liveness.md).

**Memory.** `spock check` keeps 10% of the host's RAM free, at least 512 MiB and at most
4 GiB (`spock x memory` prints it). `--max-memory 64M` or `SPOCK_MAX_MEMORY=64M` sets a lower
limit. A model that reaches it stops with ``FAIL .. expected ok, got error: Out of available
memory``, exit `150`, and the result isn't cached. An `Int` field that only grows used to run
until the host ran out of memory. Put a `constraints` bound on it.

**Traces and packages.** `--require-all-fields` and `coverage.spec_fields` leave out ghost
fields. Take `spock_trace` 0.18.0 with spock 0.18.0 ([`trace-validation.md`](trace-validation.md)).

**New, nothing to change:** `test` blocks, `spock lint`, `spock migrate`, `spock mcp`,
`spock daemon`, and `view = State::v;`. A view that leaves out a field a rule reads can
hide a violation without a warning ([`language-reference.md`](language-reference.md)).

## 0.16 → 0.17

0.17 removes `|x| expr` and `|| expr` closures. `fn(..) { .. }` is the only form. Run
`spock fmt` over your specs before `spock check`. It rewrites them in place, and
`spock fmt --check` exits `1` (`would format FILE`) while any are left.

| 0.16 | 0.17 and later (written by `spock fmt`) |
|---|---|
| `eventually(\|s: State\| s.done)` | `eventually(fn(s: State) { s.done })` |
| `weakly_fair(\|s: State\| s.step(p))` | `weakly_fair(fn(s: State) { s.step(p) })` |
| `always(\|s: State, t: State\| t.x >= s.x)` | `always(fn(s: State, t: State) { t.x >= s.x })` |
| `\|\| default_val()` | `fn() { default_val() }` |

`spock fmt` also lays out the whole file again (a field per line, four spaces). Commit the
rewrite apart from other changes. New in 0.17: generic `fn`s and `fn(A) -> B` values,
relation operators (`.closure()`, `.reachable(start)`), `#ghost` fields, `Result` and `?`,
`match` guards, `Rational`, sized floats, `Char` and `String`. With 0.17.0,
`spock trace --require-all-fields` counted ghost fields (fixed in 0.18).

## 0.14 → 0.16

0.15 changed only packaging (an npm wrapper loop and how release archives were uploaded).

- **Module paths use `::` (0.16).** `use lib/ledger;` → `use lib::ledger;`. Selective
  imports are new: `use lib::db::{Db, Mem};`. Every path starts at one source root: the
  nearest directory named `spec` above the entry file, else the entry's directory, or
  `--root DIR`.
- **Reductions are on by default (0.16).** `spock check` leaves out fields that can't change
  a verdict and orders of independent steps, so it can report several times fewer states
  than 0.15 or TLC. A script that asserts a state count needs `--exact`. In 0.16 and 0.17
  a counterexample could be longer than the shortest (#58, fixed in 0.18).
- **`--json` writes only JSON lines (0.16),** on stdout and stderr. A spec that doesn't
  load gives one report line on stdout (`"outcome":{"kind":"error",..}`) and
  `{"detail":"error: .."}` on stderr.
- **New:** traits, generic implementations checked against every fault model, and helper
  actions that return values ([`traits-and-composition.md`](traits-and-composition.md)).

## 0.13 → 0.14

**`spock check` replaces `spock test` for models.** Every path and option of the old
`spock test` means the same to `spock check`, and bare `spock` runs `spock check`. A 0.13
script that still says `spock test` exits `0` on 0.18 and checks nothing: change it.

```sh
0.13: spock test spec/ --filter bank --json
0.14 and later: spock check spec/ --filter bank --json
```

**`expect` is graded.** `check` and `prove` compare each model's result with its `expect`
and exit `0` when all match, `1` on an unexpected answer, `15` when something is unknown
or unchecked, and `150` on an error. `--ignore-expect` gives the raw exits (`0`, `10`
assumption, `11` deadlock, `12` invariant or proof obligation, `13` property, `15`, `150`).
A bug model with `expect = invariant(State::never_two);` exits `0` graded and `12` raw. A
graded pass says each answer was the expected one, not that every model is safe.

**JSON lines.** `--json` prints one report per model with `expected`, `expectation_matched`
and `passed`, not 0.13's single `{version, passed, failed, results}` object. Count the lines
whose `passed` is `true`. The skill's `scripts/trace_to_mermaid.py` refuses the 0.13 object
(``a spock 0.13 `spock test --json` summary has no traces``).

**Language.**

- A Boolean `any` becomes `exists`. `any` now only chooses steps, and `spock fmt` doesn't
  pick which ones to change.
- `Nat` is built in. Rename your own `Nat` type first. A negative value is an error, not a
  wrap: `-1 is not a Nat: a Nat is never negative`, exit `150`.
- Imports start from one root: `use lib/x` in 0.14, `use lib::x` since 0.16. Upstream's
  migration guide shows the 0.16 spelling in its 0.14 section.

**Tools.** `spock fmt` (`--check` exits `1` when a file would change), `spock lsp` for
editors, and `spock init` (a commented `spock.toml` with `[check] max_distinct` and `gpu`).
Flags win over the file field by field. `--config FILE` picks one file and `--no-config`
ignores it. An unknown key or bad TOML exits `150`.

## Moving a TLA+ or Quint spec to spock

```sh
spock migrate Spec.tla Spec.cfg -o spec.spock   # the .cfg next to Spec.tla by default
spock check spec.spock --exact                  # distinct states and depth, as TLC counts them
everystate Spec.tla                             # or TLC: compare the two
```

`migrate` prints what it optimized and ends with a `verify:` line naming the `--exact`
check. Its options and `--json` are in "`spock migrate`" in [`cli-and-json.md`](cli-and-json.md).
The TLA+ ↔ spock table for writing by hand is "Coming from TLA+" in
[`language-guide.md`](language-guide.md).

**Checked on 17 TLA+ specs in this marketplace,** with everystate 0.4.6 (TLC wasn't
installed). These are the statechart skill's examples, its notes, and the
`implementation-simplification` and `abstraction-discovery` examples. 16 migrated, and on
all 16 `spock check --exact` matched everystate's distinct states. Where both found a
violation, they found the same rule with a counterexample of the same length.

| Spec | Distinct states (spock `--exact` = everystate) |
|---|---|
| `TCommit`, `TwoPhase` | 34 (depth 7), 288 (depth 11) |
| `Simple` (TeachingConcurrency), `EWD840`, `SyncTerminationDetection` | 723, 302, 129 |
| `MCConsensus`, `MCVoting`, `MCPaxos` | 4, 77, 25 |
| `SimpleAllocator`, `SchedulingAllocator`, `AllocatorRefinement` | 400, 1,690, 1,690 |
| `BeforeDispatch`, `CommandRunAudited`, `CommandRunFixed` | 14, 199, 278 |
| `BeforePool`, `CommandRun` | violate `NoUnderflow` (2 states) and `OutputOnlyOnSuccess` (10 states), on both checkers |

**What it translates:**

- Types are inferred: a set of strings becomes an enum and a constant set becomes an atom type.
- `TypeOK` is left out when the field types enforce it ("enforced statically by State field
  types"); `--keep-typeok` keeps it.
- `CONSTANT` values become model values. `ASSUME` becomes `assumptions`,
  `CHECK_DEADLOCK FALSE` becomes `deadlock = false;`, and `SYMMETRY` becomes `symmetry`.
- `WF_vars(..)` becomes `fairness`, and `PROPERTIES` stay, including a refinement through
  `INSTANCE` (EWD840's `TDSpec` became a `Temporal` function).
- Names become snake case (`TCommit` → model `t_commit`).

**What it leaves to you:**

- **A primed variable read in another update**, as in
  `LET rem == Held \ (s1Broke \cup s2Broke') IN phase' = ..`. It writes
  `/* TODO: prime self.s2broke */ false`, prints
  ``typecheck errors (1): - expected `Set<Rules>`, found `Bool` `` and exits `1`. `-o` still
  writes the file. Compute the new value once with `let`, and use it in both places.
- **A parameter type it can't infer** defaults to `Int`, with a diagnostic
  (`could not uniquely infer type for param i of PrevResources; defaulting to Int`) and a
  `/* TODO */` comment. The spec still checks. Give it the right type.
- **No `.cfg`.** The model gets no constant values, and `migrate` exits `1`:
  ``model simple needs a value for N: `const N = ..;` ``.
- **Quint (`.qnt`)** has no `.cfg`, so the model lists no `invariants` and checks deadlock.
  A two-counter Quint module migrated to 12 states, and stopped with `error: deadlock`
  (raw exit `11`). Its `val small` became `fn small(self) -> Bool`, and its `step` became
  `next`. Add `invariants = [State::small];` and `deadlock = false;` yourself.
- **The literal style.** The output keeps the TLA+ shape: `require (self.x < 3);`, parenthesized
  conjunctions, and a closure per fairness condition. `spock fmt` keeps parentheses. Rewrite
  the parts you will maintain. Then run `spock lint` and a mutation check, because a
  translation that matches TLC's counts can still carry a spec bug from the original.
