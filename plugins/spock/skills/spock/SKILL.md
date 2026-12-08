---
name: spock
license: MIT
description: "Write, check, prove, and debug .spock specs with spock, a modern, statically typed, natively compiled model checking and proof language, and check system execution traces against a spec. Use when checking a concurrent, distributed, or stateful protocol in .spock, running inductive proofs across unbounded types/constants (spock prove), verifying bounded symbolic runs (--symbolic), checking refinement specs or branching, past-time, or qualitative probability properties, or validating JSONL/Rust execution traces (spock trace / spock_trace). Not for drawing Mermaid statecharts of TLA+ specs (statechart) or building interactive HTML explainers (code-walkthrough)."
---

# spock

spock is a modern, statically typed, natively compiled model checking and proof language.
A spec says what state a system has and which steps it may take. `spock check` tries every
behavior of a model of the spec, and reports the shortest one that breaks an invariant or a
property. `spock prove` proves invariants by induction across unbounded types and constants.
`spock` (or `spock test`) runs a directory of models in parallel against each model's
`expect` (including bug models and unbounded proofs). `spock trace` checks a log of a real
run against the spec and its invariants.

## When to use spock vs statechart

- **Use `spock`** when you want a statically typed `.spock` specification, native compiled model checking (`spock check`), unbounded inductive proofs (`spock prove`), bounded SMT symbolic checking (`spock check --symbolic --depth N`), spec refinement (`refines`), `expect`-driven regression test suites (`spock test`), or runtime Rust/`spock_trace` trace validation without needing a full-graph diagram.
- **Diagram boundary**: `spock` emits only single counterexample, temporal lasso, CTI, or execution traces (human-readable text or `--json`); it does not dump the full reachable state graph or generate Mermaid statecharts. To render a single failing path or execution trace as a Mermaid `stateDiagram-v2`, pipe `--json` (or `.jsonl`) into [scripts/trace_to_mermaid.py](scripts/trace_to_mermaid.py) (e.g., `spock check spec.spock --json | python3 scripts/trace_to_mermaid.py --model bug --diff-only`).
- **Use `statechart`** when you want to check a **TLA+** model (with TLC or `everystate`) and generate a **full reachable Mermaid statechart** in plain reader words (with Python views, `breaks`/`mayBreak` marks, `--chart-budget`/`--witness`, `Assume_*` sensitivity reruns, or embedding into an interactive `code-walkthrough` explainer).
- **Use `abstraction-discovery`** when diagnosing recurring failure classes, distributed writers, or caller-enforced invariants to design, prove (`refines` / `spock prove`), and enforce a deeper abstraction while deleting displaced code.
- **Use `implementation-simplification`** when applying subtractive verification (reachability witnesses, guard implication / `refines` proofs, boundary audits, and negative controls) to safely delete redundant guards, shadow state, locks, or premature abstractions.
- Use `code-walkthrough` when the deliverable is an interactive HTML explainer page.

## References

Read the reference file that fits what you are authoring or debugging:

| Reference | Read when you need |
|---|---|
| [references/effective-specs-and-proofs.md](references/effective-specs-and-proofs.md) | Modeling discipline (writers, atomicity, over-approximation), what to model when the code shows no state (order, failures, messages, deploys, flows), checking a rule for every input with a model that takes no steps, mutation checks, writing inductive invariants from CTIs, and avoiding solver `unknown`s |
| [references/language-guide.md](references/language-guide.md) | End-to-end RFD0001 language walkthrough (`lost_update.spock`), Spock ↔ TLA+ operator table, actions (`one_of`, `require let`), temporal/fairness examples, and full `model` guide |
| [references/language-reference.md](references/language-reference.md) | Complete keywords, EBNF grammar, `Nat` and fixed-width integers (`u8`…`i64`), operator precedence, truncating `/` `%`, container methods, canonical ordering, runtime errors, and all `model` settings |
| [references/cli-and-json.md](references/cli-and-json.md) | All CLI options (`check`, `prove`, `test`, `trace`, `fmt`, `types`, `generate`), `expect` grading and exit codes, and exact `--json` schemas |
| [references/proofs-and-symbolic.md](references/proofs-and-symbolic.md) | `spock prove` vs `--symbolic`, the 9 obligation kinds, `--triage-depth`, vacuity checks, and SMT boundaries |
| [references/trace-validation.md](references/trace-validation.md) | NDJSON partial/hidden traces, coverage gates (`exit 16`), `spock types`, `spock generate`, recording and checking every run of a test suite (what to log, hidden-step placement, negative controls), `spock_trace` Rust API (`tracing::Layer`, `log::Logger`, JSON/OTel adapters) |
| [references/refinement-and-liveness.md](references/refinement-and-liveness.md) | Rooted `use`, `spec` & typed `refines`, temporal/fairness rules (`leads_to`, `weakly_fair`, `strongly_fair`), branching (`possibly`, `inevitably`, `within`), past (`once`, `since`) and probability (`random`, `almost_surely`) rules, lassos, and `symmetry` traps |
| [references/examples/README.md](references/examples/README.md) | Runnable, verified `.spock` reference corpus (`tcommit`, `tcommit_unbounded` proof, `two_phase`, allocators, `ewd840`, `paxos` tower, `disruptor_spmc`) |
| [scripts/trace_to_mermaid.py](scripts/trace_to_mermaid.py) | Render a single `spock check`/`prove`/`trace` `--json` report (or raw `.jsonl` trace) as a Mermaid `stateDiagram-v2` |

## Install

This skill is for spock built from upstream `main` (`888a5fd`, which still calls itself
`spock 0.13.0`). Install that build:

```console
$ cargo install --locked --git https://github.com/leostera/spock spock-cli
```

`cargo install --locked spock-cli` and `bun add -D spock-cli` install the published 0.13.0
release, which differs from main as below. Check the build before you trust a claim here:

| On main | In the 0.13.0 release |
|---|---|
| `exists x: T { p }` says "there is"; a Boolean `any` is an error | a Boolean `any x: T { p }`; no `exists` |
| `Nat`, the integers from 0 | no `Nat` |
| `use lib/other as o { .. }` from one source root | `use other { .. }` from the importer's directory |
| `check` and `prove` take paths and grade each model's `expect` (exit 0, 1, 15 or 150); `--ignore-expect` gives the raw exits | one file, raw exits (10 to 13 for a violation) |
| `check` and `prove --json` print a JSON line per model, with `expected`, `expectation_matched` and `passed` | one JSON object |
| bare `spock`, `check`, `prove` and `test` search `./spec` | bare `spock` tests `.` |
| `spock fmt`, `spock generate`, `--quiet`, `--root` | none of them |

The command is `spock`. `spock prove` and `spock check --symbolic` need `z3` (or `cvc5`) on
`PATH`. `spock skill` prints the upstream skill text, and `spock <command> --help` lists
every option.

## Work in this order

1. **Write the state and the steps.** The state is a struct. Each step is an action that
   returns the next state.
2. **Say what must hold.** An invariant is a function from a state to `Bool`. Add a temporal
   property only for "eventually", with the fairness it needs.
3. **Check a small model:** two or three processes, and the smallest constants that can show
   a problem. Small models find most bugs, in a fraction of a second.
4. **Read the behavior.** A violation prints the shortest behavior that reaches it. Decide
   whether the design or the spec is wrong, fix it, and check again.
5. **Make sure the check can fail.** Break the design on purpose, for example by removing a
   `require`, and see spock report it. An invariant that can't fail checks nothing.
6. **Grow the model** while checks stay fast. Add `symmetry` for interchangeable processes,
   or write an `inductive` invariant and run `spock prove` for unbounded verification.
7. **Check the code.** Log the real system's steps and run `spock trace` on the log, or check
   them in a Rust test with the `spock_trace` crate.

## An example

Workers take jobs from a pool and finish them. Save this as `jobs.spock`:

```rust
// Workers take jobs from a pool and finish them.

type Worker;

const JOBS: Nat;
type Job = 0..JOBS;

type Status = | Idle | Busy(Job)

struct State {
    todo: Set<Job>,
    status: Map<Worker, Status>,
    done: Set<Job>,
}

impl State {
    action init() -> State {
        State {
            todo: 0..JOBS,
            status: { w -> Idle for w: Worker },
            done: {},
        }
    }

    action take(self, w: Worker) -> State {
        require self.status[w] == Idle;
        let j = one_of(self.todo);
        Self { ..self, todo: self.todo - {j}, status: self.status.update(w, Busy(j)) }
    }

    action finish(self, w: Worker) -> State {
        require let Busy(j) = self.status[w];
        Self { ..self, status: self.status.update(w, Idle), done: self.done | {j} }
    }

    action next(self) -> State {
        any w: Worker { self.take(w), self.finish(w) }
    }

    // Every job is to do, being done, or done.
    fn no_job_lost(self) -> Bool {
        all j: Job {
            j in self.todo || j in self.done || exists w: Worker { self.status[w] == Busy(j) }
        }
    }

    // Jobs done stay done.
    fn done_stays_done(self, next: State) -> Bool {
        self.done <= next.done
    }

    fn all_done() -> Temporal {
        eventually(|s: State| s.done.len() == JOBS)
    }
}

model three_workers {
    type Worker = {w1, w2, w3};
    const JOBS = 4;
    init = State::init;
    next = State::next;
    invariants = [State::no_job_lost];
    step_properties = [State::done_stays_done];
    symmetry = [Worker];
    deadlock = false;
}

model finishes {
    type Worker = {w1, w2};
    const JOBS = 3;
    init = State::init;
    next = State::next;
    properties = [State::all_done];
    fairness = [weakly_fair(|s: State| s.next())];
    deadlock = false;
}
```

```console
$ spock check jobs.spock
three_workers: ok, 80 distinct states, depth 9 (321 generated in 0.01 s)
ok    jobs.spock three_workers (ok)
finishes: ok, 44 distinct states, depth 7 (97 generated in 0.02 s)
ok    jobs.spock finishes (ok)
2 models: 2 passed, 0 failed (0.04 s)
```

Without `require self.status[w] == Idle;`, a busy worker can take a second job and drop the
first. `spock check jobs_bug.spock --model three_workers` reports the shortest behavior that
violates `State::no_job_lost`, and exits 1 because the model expects `ok`. Without
`fairness`, `finishes` violates `State::all_done` by stuttering immediately after `State::init`.

## The language

### Declarations

- `type Worker;` is a set of atoms, which each model lists: `type Worker = {w1, w2};`.
  Atoms only compare for equality. Use `Map<Worker, V>` (or `Map<0..N, V>`) for per-entity
  or per-shard state rather than duplicating fields like `w1_state`, `w2_state`.
- `type Status = | Idle | Busy(Job) | Wait { since: Int }` is an enum/variant with optional
  positional or named payloads (matchable with `match` and `require let`). A constructor is
  written bare (`Idle`) when its name is unique in the file or the type expected where it
  stands says which, as in `self.status[w] == Idle`, and as `Status::Idle` otherwise.
- `struct State { .. }` is a struct. A model's state type is the struct its `init` returns.
- `const N: Nat;` is given by each model. `const LAST: Int = N - 1;` is derived, and may
  call functions.
- `type Job = 0..N;` is a range, 0 to N - 1, and `0..=N` includes N.
- `use lib/other { type T = T; const N = N; }` uses `lib/other.spock` with those values.
  Its names then take the last part as a prefix, as in `other::State`, or an alias:
  `use lib/other as o { .. }`. Every `use` is read from one source root: the nearest
  directory named `spec` above the file checked, else that file's directory, or `--root DIR`.
  `..`, absolute paths and cycles are errors.

Every declaration writes its type: struct fields, constants, and the parameters and result
of every function and action. A `let` takes the type of its value. An empty `{}`, `[]` or
`None` needs a place that gives its type, such as a field, a parameter, a result or the
other branch of an `if`.

### Types

| Type | Values |
|---|---|
| `Bool` | `true`, `false` |
| `Int` | 64-bit signed integers (`spock check` stops with error on overflow); `--symbolic` and `spock prove` use mathematical unbounded integers (model overflow, wrapping, or saturation explicitly) |
| `Nat` | 0, 1, 2, …; a negative value is an error, never clamped |
| `lo..hi`, `lo..=hi` | integers in a range, with constant bounds |
| `u8` … `u64`, `i8` … `i64` | fixed-width integers, written `255u8`, `-128i8`; overflow is an error, `wrapping_add` wraps and `saturating_add` clamps |
| `Set<T>`, `Map<K, V>`, `Seq<T>` | finite sets, maps and sequences; sequences index from 0 |
| `(A, B)`, `Option<T>` | tuples, and `None` or `Some(x)` |

A state's field whose type has a range in it is checked on every state reached, as TLC
checks `TypeOK`. A state where `x: 0..=2` holds 3 violates the invariant `State.x: 0..=2`.

`Nat + Nat`, `*`, `/` and `%` give a `Nat`; `-` gives an `Int`, and `.to_nat()` turns it back,
or stops with an error if it is negative. `len()` is an `Int`. Fixed-width integers keep their
type through arithmetic and bitwise operators; convert with `.to_u8()` or `.to_int()`.
`spock prove` and `--symbolic` don't support them, and `--gpu` checks them on the CPU.
Details are in [references/language-reference.md](references/language-reference.md).

### Functions and actions

Functions and actions usually go in `impl State { .. }`, which names them `State::name`.
A method's first parameter is `self`.

```rust
fn sum(s: Seq<Int>) -> Int {                // pure, and may be recursive
    if s.len() == 0 { 0 } else { s.head() + sum(s.tail()) }
}

action init() -> State { .. }               // no `self`: the initial states

action receive(self, p: Proc) -> State {
    require self.pc[p] == Wait;             // a guard: no step where it is false
    require let Some(m) = self.inbox[p];    // a guard that a pattern matches
    let v = one_of(self.values);            // a branch for each element
    let s = self.deliver(p, m);             // a branch for each step of `deliver`
    Self { ..s, inbox: s.inbox.update(p, None), got: s.got | {v} }
}
```

- An action's body is statements and then a step. A step is a state, such as
  `Self { ..self, x: 1 }` or `State { .. }`, or a call of an action, or `any`, `if` or
  `match` around more steps.
- `Self { ..self, x: 1, m: self.m.update(k, v) }` is `self` with `x` and `m` replaced.
  Everything it doesn't name stays the same, so there is no `UNCHANGED`. `..base` comes
  first, `Self` is the type of the `impl`, and `Self { ..self, x }` is short for `x: x`.
- `m.update(k, v)` adds `k` to the map `m` or replaces its value, and `s.update(i, v)`
  replaces the element at index `i` of the sequence `s`, which must have one. A part of a
  part is an update in an update: `self.n.update(k, N { ..self.n[k], f: 2 })`.
- `any { self.a(), self.b() }` takes either step, `any p: Proc { self.a(p) }` takes a step
  for each process, and `any p: Proc { self.a(p), self.b(p) }` takes either, for each
  process. The successors are all of theirs. `any` only chooses steps: for "there is", a
  `Bool`, write `exists p: Proc { .. }`.
- A step is named by the innermost action it reaches through calls on `self` in tail
  position. Reports and traces use that name.
- A `fn` can't call an action, except inside `enabled(..)` and `steps_to(..)`, and actions
  can't be recursive. `one_of`, `require` and `any` around steps appear only in actions.

### Expressions

| spock | Meaning |
|---|---|
| `a && b`, `a \|\| b`, `!a`, `a ==> b` | logic |
| `a == b`, `a != b`, `<`, `<=`, `+`, `-`, `*`, `/`, `%` | comparison and arithmetic |
| `x in s`, `s \| t`, `s & t`, `s - t`, `s <= t` | membership, union, intersection, difference, subset |
| `{a, b}`, `{}`, `0..N`, `1..=N`, `{ f(x) for x in s if p(x) }` | sets |
| `{ k -> v for k in s }`, `{ (a, b) -> 0 for a: A, b: B }`, `m[k]`, `m.keys()` | maps |
| `[a, b]`, `s ++ t`, `s.push(x)`, `s[i]`, `s.head()`, `s.tail()` | sequences |
| `s.len()`, `s.subsets()`, `maps(s, t)` | size, all subsets, all maps from `s` to `t` |
| `s.min()`, `s.max()` | the least and the greatest of a set of integers |
| `all x in s { p }`, `exists x: T { p }` | for all, there exists |
| `choose x in s { p }` | the least `x` with `p` |
| `if c { a } else { b }`, `match e { P => a, .. }` | conditionals; `match` must cover every value |
| `S { ..e, f: 1 }`, `m.update(k, v)`, `m.remove(k)`, `t.0` | update, tuple field |
| `enabled(self.a(x))` | `a(x)` can take a step |

- A binder is `x in s` or `x: T`, or a tuple of names: `{ v for (b, v) in votes }`.
- In a `match` arm, braces after `=>` start a block, so put a set or a map value in
  parentheses: `None => ({})`.
- A struct literal as the subject of an `if` or a `match` needs parentheses.

### Properties

```rust
fn safe(self) -> Bool { .. }                      // an invariant
fn grows(self, next: State) -> Bool { .. }        // a step property, of every step
fn progress() -> Temporal {                       // a temporal property
    all p: Proc {
        leads_to(|s: State| s.pc[p] == Wait, |s: State| s.pc[p] == Critical)
    }
}
```

Temporal formulas are built with `always(..)`, `eventually(..)`, `leads_to(a, b)`, `!`, `&&`,
`||` and `==>`, over closures of a state, `|s: State| ..`. A closure of a step,
`|s: State, next: State| ..`, needs `always` or `eventually` around it.

Three more kinds of property need a model without `symmetry`, `fairness` or `constraints`,
and a model with `random` may have only probability properties (details in
[references/refinement-and-liveness.md](references/refinement-and-liveness.md)):

- **Branching**: `always(possibly(State::settled))` says that from every reachable state some
  path can still settle; `inevitably(P)` says that every path does. `within(2) { .. }` allows
  at most two changes of state.
- **Past**: `always(State::shipped ==> once(State::signed))` says that every path that ships
  signed first. Also `historically`, `since`, `previously` and `prev_distinct`.
- **Probability**: `random ack in {false, true} { .. }` in an arm of `next` gives each value
  a chance, and `almost_surely(eventually(P))`, `positively_all(..)` and
  `positively_exists(..)` ask about every scheduler.

## Models

A model picks the values to check with and what must hold. A file may have several.

| Setting | Means |
|---|---|
| `..fixed;` | first in a model: inherit `fixed`'s types, constants and settings, overriding any redeclared |
| `type Worker = {w1, w2};` | the atoms of `type Worker;` |
| `const JOBS = 3;` | the value of a `const` declared without one |
| `init = State::init;`, `next = State::next;` | the initial states, and the steps |
| `invariants = [State::safe];` | functions of a state that must hold in every state reached |
| `inductive = [State::inv];` | inductive invariants stronger than `invariants`, proved by `spock prove` |
| `step_properties = [State::grows];` | functions of a step that must hold of every step |
| `properties = [State::all_done];` | temporal properties |
| `fairness = [weakly_fair(\|s: State\| s.next())];` | which actions must eventually take a step |
| `assumptions = [enough_jobs];` | `fn() -> Bool` of the constants, checked first |
| `constraints = [State::bounded];` | states outside one are checked, but not explored |
| `step_constraints = [State::fair_step];` | a step outside one is checked, but the state it reaches isn't explored |
| `symmetry = [Worker];` | states that differ by renaming workers count as one |
| `deadlock = false;` | a state with no step isn't a violation; it is by default |
| `terminal = State::is_done;` | valid terminal states (`fn(self) -> Bool`) when `deadlock` is true |
| `hidden = [State::lose];` | steps that a system's traces don't log |
| `expect = invariant(State::safe);` | what `check`, `prove` and `test` grade the model against (`ok` by default) |
| `spec = main;`, `refines = [other::main via State::as_other];` | behavior spec and refinement checking |

- **Model inheritance.** Start a bug or variant model from a base model with `..fixed;`
  first: `model bug { ..fixed; const CHECK = false; expect = invariant(State::safe); }`.
  It keeps everything `fixed` set and replaces only what it names.
- **Fairness.** `weakly_fair(a)` is TLA+'s `WF`: an action that stays enabled eventually
  takes a step. `strongly_fair(a)` is `SF`: an action enabled again and again eventually
  takes one. For each process, write
  `fairness = [all p: Proc { weakly_fair(|s: State| s.step(p)) }];`.
- **Deadlock and terminal states.** Deadlock is checked by default: a reachable state with
  no step is a violation. Set `terminal = State::is_done;` when valid terminal states may
  stop (without writing a manual `action done` stutter) while unexpected deadlocks must
  still fail, or `deadlock = false;` when any state may stop.
- **Constraints** bound a model whose state grows forever, such as a counter or a queue.
- **Refinement.** `spec main { init = ..; next = ..; fairness = [..]; }` names a behavior, and
  a model may say `spec = main;` in place of `init`, `next` and `fairness`.
  `refines = [other::main via State::as_other];` checks that this spec implements `other`'s
  `main`, through a function from this state to the other's.
- **Unbounded proof models.** Set `inductive = [State::inv1, ..];` when an inductive
  invariant is stronger than `invariants`. A model may leave types (`type RM;`) and
  constants (`const N: Int;`) unbound to prove safety for all sizes: `spock check` and
  `spock test` send it to `spock prove`, and `expect = ok` then needs `deadlock = false;`
  and no liveness property. So finite checks and proofs live side by side in one file.

## Running checks

| Command | Does |
|---|---|
| `spock`, `spock test [PATHS..]` | checks every model under `./spec` (or the paths) against its `expect`, in parallel |
| `spock check [PATHS..]` | checks every model in the files or directories, grades it against its `expect`, and prints each counterexample |
| `spock check FILE --model NAME` | checks the models with that name |
| `spock check FILE --gpu` | checks safety on the GPU (Metal on macOS, CUDA on Linux) when it can, and on the CPU otherwise |
| `spock check FILE --symbolic --depth N` | bounded symbolic check with SMT, up to N steps |
| `spock prove [PATHS..]` | proves each model by induction (EPR, then z3 or cvc5), then grades its `expect` |
| `spock trace FILE TRACE` | checks a run's log (a file, or `-` for stdin) against a model |
| `spock fmt [--check] [PATHS..]` | formats specs, or with `--check` exits 1 if one needs it |
| `spock types FILE --model NAME` | writes TypeScript types for the model's JSON trace lines |
| `spock generate FILE --model NAME --json` | lists the actions, guards and writes a test of the code should reach |
| `--filter SUBSTR`, `--root DIR` | selects models whose `FILE MODEL` contains SUBSTR; reads every `use` from DIR |
| `--workers N`, `--max-distinct N` | one worker budget for the whole run; stops with an error after N distinct states |
| `--quiet`, `--json`, `--no-cache` | dots, then only the surprises; JSON (a line per model for `check` and `prove`); no cache |
| `--ignore-expect` | `check` and `prove` exit with the raw outcome, as below |

`check` and `prove` grade each model: they exit 0 when every model gives what its `expect`
says, even a counterexample, 1 when one doesn't, 15 when an answer is incomplete (a solver
`unknown`, or a rule left in `unchecked`), and 150 on an error. `test` exits 0, 1 or 150. So a
0 is not a safe model: read the outcome. With `--ignore-expect`, `check` and `prove` exit 0,
10 (false assumption), 11 (deadlock), 12 (invariant or proof obligation), 13 (step or
temporal property), 15 (unknown) or 150. `spock trace` never reads `expect`: it exits 0 on a
match, 12 or 13 when a rule breaks along it, 14 when no behavior matches, 16 when a coverage
gate fails, and 150 on an error. A wrong command line exits 2.

- A check of the same model with the same options by the same build answers from the cache,
  and says so on stderr. Use `--no-cache` when timing. `--gpu` never uses the cache.
- A failed `spock prove` looks for a path from `init` to each counterexample to induction, up
  to `--triage-depth N` (default 6). A path is a witness; none within N steps is not a proof
  that none exists. See [references/proofs-and-symbolic.md](references/proofs-and-symbolic.md).
- A `--json` report has `version`, `spec`, `model`, `outcome`, `distinct`, `generated`,
  `depth`, `seconds`, `unchecked`, `trace` (a list of `{ action, args, state }`), and
  `expected`, `expectation_matched` and `passed`. `outcome.kind` is `ok`, `assumption`,
  `invariant`, `step_property`, `property`, `deadlock` or `error`. A lasso adds `back_to` and
  `back_step`. `trace_kind` says when the trace isn't a run that breaks the rule: a
  `branching_prefix`, or a `probability_initial` state.
- In JSON, a struct is an object, a set, a sequence or a tuple is an array, a map is an
  array of `[key, value]` pairs, an atom or a constructor without fields is its name, a
  constructor with fields is `{ "Name": fields }`, as in `{ "Busy": 0 }`, and a fixed-width
  integer is `{"type": "u8", "value": "255"}`.

## Check a run of the system

Log each step of a real run as a line of JSON: the action, its arguments after `self`, and
what the code can see of the state after the step. The first line is the initial state. A
line may leave out any field, and the spec fills it in with every value it allows:

```json
{"state":{"todo":[0,1,2],"done":[]}}
{"action":"take","args":["w1"],"state":{"todo":[1,2]}}
{"action":"take","args":["w1"],"state":{"todo":[2]}}
```

Run `spock trace jobs.spock run.jsonl --model finishes` (pass `-` for stdin). It also
checks the model's range types, `invariants` and `step_properties` along the trace.

- A line without an action is any step, or none. Leave a field out to say it wasn't
  observed; `null` is `None` in an `Option` (and an unknown positional argument in `args`),
  and an error for any other state field, as is `{}` for a struct that has fields. A line
  may give one key of a map as a path: `{"status[w1]": "Idle"}`.
- Steps the system can't log, such as a lost message, go in the model's `hidden`. Any
  number of them may come between two lines.
- Log a step while the code still holds what makes it atomic, such as its lock. Otherwise
  another step can come between the change and its line.
- Make a short trace fail with `--require-all-actions`, `--require-actions a,b`,
  `--require-all-fields`, `--require-fields f,g` and `--max-stutters N` (exit 16).

`spock types jobs.spock --model finishes > jobs-trace.ts` writes TypeScript types that catch
a misspelled action or a wrong argument in a recorder; they check a line's shape, not
whether the step can happen. In a Rust test, record with the `spock_trace` crate
(`spock_trace = "0.13"`), from explicit calls or from `tracing` or `log` events; see
[references/trace-validation.md](references/trace-validation.md).

## Mistakes to avoid

- **A Boolean `any`.** `any` chooses steps. In a `Bool`, "there is" is `exists x: T { .. }`;
  a Boolean `any` is an error.
- **Reading a 0 exit as safe.** `spock check` exits 0 when a bug model breaks the rule its
  `expect` names. Read the outcome, or pass `--ignore-expect`.
- **A bug model with two properties.** The check stops at the first property that breaks,
  and lists the others in `unchecked`, so the model fails its grade (exit 15) even when the
  property it expects broke. Give each bug model only the property it expects to break.
- **No `./spec`.** Bare `spock`, `check`, `prove` and `test` look in `./spec`, and exit 150
  when there is none. Pass the files or directories.
- **A state space that never ends.** A field of type `Int` or `Nat` that only grows makes the check
  run until memory runs out. Give the field a range, add a constraint, or pass
  `--max-distinct`.
- **Forgetting `terminal = State::is_done;` or `deadlock = false;`** for a system that is
  meant to stop. Use `terminal` when only valid final states may stop (and unexpected
  deadlocks should still fail), or `deadlock = false;` when any state may stop.
- **"eventually" without fairness.** Without fairness, a behavior may stop taking steps at
  any point, so an `eventually` that doesn't hold at the start fails there.
- **Symmetry with temporal properties.** spock refuses to check liveness under symmetry.
  Put temporal properties in a model without `symmetry`.
- **`choose` over a symmetric type.** It answers the least atom, which a renaming changes, so
  the check may miss states, as in TLC.
- **Braces around one value make a set.** `|s: State| { s.x > 0 }` is a set of one `Bool`.
  Write `|s: State| s.x > 0`, and group with parentheses. In a `match` arm, braces start a
  block, so a set there is `({ .. })`.
- **Sequences index from 0,** and there is no sequence comprehension. Subset is `<=`.
- **Atoms belong to models.** A spec can't name a model's atoms, such as `w1`, but a model's
  `const` can. `min` and `max` take only integers.
- **`_` is a value only in traces,** where it means unknown.
- **Views.** `view = ..` isn't supported by the engine yet.

## Coming from TLA+

| TLA+ | spock |
|---|---|
| `VARIABLES x, pc` | `struct State { x: Int, pc: Map<Proc, Pc> }` |
| `CONSTANT Proc`, and `Proc <- {a, b}` in the `.cfg` | `type Proc;`, and `type Proc = {a, b};` in a model |
| `Init`, `Next` | `action init() -> State`, `action next(self) -> State` |
| `\E p \in Proc : A(p)`, when `A` is an action | `any p: Proc { self.a(p) }` |
| `\E p \in Proc : P(p)`, when `P` is a predicate | `exists p: Proc { self.p(p) }` |
| `\A p \in Proc : pc[p] = "done"` | `all p: Proc { self.pc[p] == Done }` |
| an enabling condition | `require cond;` |
| `x' = x + 1 /\ pc' = [pc EXCEPT ![p] = "done"] /\ UNCHANGED y` | `Self { ..self, x: self.x + 1, pc: self.pc.update(p, Done) }` |
| `[x \in S \|-> e]`, `DOMAIN f`, `[S -> T]` | `{ x -> e for x in S }`, `f.keys()`, `maps(S, T)` |
| `SUBSET S`, `Cardinality(S)`, `CHOOSE x \in S : P` | `S.subsets()`, `S.len()`, `choose x in S { P }` |
| `<<a, b>>`, `Append(s, x)`, `s \o t`, `Head(s)`, `Tail(s)` | `[a, b]`, `s.push(x)`, `s ++ t`, `s.head()`, `s.tail()` |
| `[]P`, `<>P`, `P ~> Q`, `[][A]_vars` | `always(..)`, `eventually(..)`, `leads_to(..)`, a step property |
| `WF_vars(Next)`, `SF_vars(A)` | `weakly_fair(State::next)`, `strongly_fair(State::a)` |
| `ASSUME`, `INVARIANT`, `PROPERTY`, `CONSTRAINT`, `SYMMETRY` | `assumptions`, `invariants`, `properties`, `constraints`, `symmetry` in a model |
| `INSTANCE M WITH N <- N` | `use lib/m { const N = N; }` |
| `TypeOK` | the declared types, with ranges |

## Credits

Adapted from [leostera/spock](https://github.com/leostera/spock) (`crates/spock/SKILL.md`), licensed under MIT (`LICENSE` at the plugin root), at commit `afda2d8`, updated to `v0.11.0` (`36478e0`), then to unreleased `main` (`888a5fd`). Added the `references/` suite (agent spec/proof-writing playbook, full language grammar, CLI/JSON schemas, symbolic & inductive proofs, `spock_trace` API/adapters, and refinement/liveness) distilled from upstream RFDs and crate sources, cross-routing to `statechart` and `code-walkthrough`, narrowed frontmatter triggers (`Use when` / `Not for`), and removed interactive emoji flourishes.
