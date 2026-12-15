---
name: spock
license: MIT
description: "Write, check, prove, lint, and debug .spock specs with spock, a modern, statically typed, natively compiled model checking and proof language, and test real code against a spec. Use when checking a concurrent, distributed, or stateful protocol in .spock, composing a spec from traits and generic implementations checked against every fault model (any Trait, impl Trait for), running inductive proofs across unbounded types/constants (spock prove), verifying bounded symbolic runs (--symbolic), checking refinement specs or branching, past-time, or qualitative probability properties, validating JSONL/Rust execution traces (spock trace / spock_trace, turmoil, tear), running test blocks against real code (spock test: model-driven stdio drivers or deterministic WASI simulation with injected faults), linting a spec (spock lint), or migrating a TLA+ or Quint spec to .spock (spock migrate). Not for drawing Mermaid statecharts of TLA+ specs (statechart) or building interactive HTML explainers (code-walkthrough)."
---

# spock

spock is a modern, statically typed, natively compiled model checking and proof language.
A spec says what state a system has and which steps it may take. `spock check` tries every
behavior of a model of the spec, and reports the shortest one that breaks an invariant or a
property. `spock prove` proves invariants by induction across unbounded types and constants.
Bare `spock` is `spock check`: it runs a directory of models in parallel against each
model's `expect` (including bug models and unbounded proofs). `spock trace` checks a log of
a real run against the spec and its invariants, and `spock test` runs the spec's `test`
blocks against the real code.

## When to use spock vs statechart

- **Use `spock`** when you want a statically typed `.spock` specification, native compiled model checking (`spock check`), one spec checked against several implementations of a part (traits), unbounded inductive proofs (`spock prove`), bounded SMT symbolic checking (`spock check --symbolic --depth N`), spec refinement (`refines`), `expect`-driven regression suites (`spock check`), or runtime trace validation (`spock trace`, `spock_trace`) without needing a full-graph diagram.
- **Diagram boundary**: `spock` prints single counterexamples, lassos, CTIs and traces, never the full state graph. Render one as a Mermaid `stateDiagram-v2` with [scripts/trace_to_mermaid.py](scripts/trace_to_mermaid.py): `spock check spec.spock --json | python3 scripts/trace_to_mermaid.py --model bug --diff-only`, or draw an example run: `spock trace gen spec.spock --model fixed | python3 scripts/trace_to_mermaid.py`.
- **Use `statechart`** when you want to check a **TLA+** model (with TLC or `everystate`) and generate a **full reachable Mermaid statechart** in plain reader words (with Python views, `breaks`/`mayBreak` marks, `--chart-budget`/`--witness`, `Assume_*` sensitivity reruns, or embedding into an interactive `code-walkthrough` explainer).
- **Use `abstraction-discovery`** to design, prove and enforce a deeper abstraction that removes a class of bugs, **`implementation-simplification`** to delete redundant guards, shadow state or locks with proofs and negative controls, and `code-walkthrough` for an interactive HTML explainer.

## References

Read the reference file that fits what you are authoring or debugging:

| Reference | Read when you need |
|---|---|
| [references/effective-specs-and-proofs.md](references/effective-specs-and-proofs.md) | Modeling discipline (writers, atomicity, over-approximation), what to model when the code shows no state (order, failures, messages, deploys, flows), checking a rule for every input with a model that takes no steps, mutation checks, what `spock lint` finds and misses, facts versus decisions and a test generator's blind spots (`notes/shared-blind-spots`), writing inductive invariants from CTIs, and avoiding solver `unknown`s |
| [references/traits-and-composition.md](references/traits-and-composition.md) | `trait`, `impl Trait for`, `any Trait` fields, `&self` and `self` (linearity), `spec fn`, the compile errors that keep a trait honest, models expanded over every implementation or naming one, keeping a bug implementation out, generics and `::<..>`, helper actions that return values, `::` and selective imports |
| [references/language-guide.md](references/language-guide.md) | End-to-end RFD0001 language walkthrough (`lost_update.spock`), coming from TLA+ (`VARIABLES`, `\E`, `EXCEPT`, `WF_vars`, `INSTANCE`), actions (`one_of`, `require let`), temporal/fairness examples, and full `model` guide |
| [references/language-reference.md](references/language-reference.md) | Complete keywords, EBNF grammar, `Nat`, fixed-width integers (`u8`…`i64`), `Rational`, `String`, `Char`, floats, closures and combinators, relations, `#ghost` fields, `Result` and `?`, generic `fn`s, operator precedence, truncating `/` `%`, container methods, canonical ordering, runtime errors, and all `model` settings |
| [references/cli-and-json.md](references/cli-and-json.md) | Every command and option (`check`, `prove`, `test`, `trace`, `lint`, `migrate`, `fmt`, `daemon`, `mcp`, `x`, `init`, `lsp`), what 0.18 removed, `spock.toml`, the reductions and `--exact`, memory limits, `expect` grading and exit codes, exact `--json` schemas, and the JSON lines on stderr |
| [references/proofs-and-symbolic.md](references/proofs-and-symbolic.md) | `spock prove` vs `--symbolic`, the 9 obligation kinds, `--triage-depth`, vacuity checks, and SMT boundaries |
| [references/trace-validation.md](references/trace-validation.md) | NDJSON partial/hidden traces, coverage gates (`exit 16`), `spock trace check`/`gen`, `spock x types`, what replaced `spock generate`, getting the 0.18 packages, the test-runner packages for 10 languages, recording and checking every run of a test suite (what to log, hidden-step placement, negative controls), `spock_trace` Rust API (`tracing::Layer`, `log::Logger`, JSON/OTel adapters, `turmoil` simulations, `dst` guests), and `tear_spock` / `tear-spock` |
| [references/testing-real-code.md](references/testing-real-code.md) | `test` blocks and `spock test` (0.18): every key and default, `mode = drive` (the stdio protocol, refused steps, `disabled_every`, shrinking), `mode = dst` (native or WASI guests, injected faults, `/dev/spock_ctl`), exit codes, replaying a seed, and a runnable example |
| [references/migrating.md](references/migrating.md) | Upgrading specs and scripts from 0.13–0.17 to 0.18: what 0.18 prints for each old form (Boolean `any`, `\|s\|` closures, `/` imports, `spock test` on models, `spock types` and `generate`, removed flags, JSON lines), the changes in each release, and moving a TLA+ or Quint spec over with `spock migrate`, checked against everystate on 17 specs |
| [references/refinement-and-liveness.md](references/refinement-and-liveness.md) | Rooted `use`, `spec` & typed `refines`, temporal/fairness rules (`leads_to`, `weakly_fair`, `strongly_fair`), branching (`possibly`, `inevitably`, `within`), past (`once`, `since`) and probability (`random`, `almost_surely`) rules, lassos, and `symmetry` traps |
| [references/examples/README.md](references/examples/README.md) | Runnable, verified `.spock` reference corpus (`tcommit`, `tcommit_unbounded` proof, `two_phase`, allocators, `ewd840`, `paxos` tower, `disruptor_spmc`, and the `store` trait with `acked_writes`) |
| [scripts/trace_to_mermaid.py](scripts/trace_to_mermaid.py) | Render a single `spock check`/`prove`/`trace` `--json` report (or a run's `.jsonl` lines, such as one `spock trace gen` prints, or a passing `possibly` witness) as a Mermaid `stateDiagram-v2`; it refuses the `test`, `lint` and `migrate` reports, which hold no run |

## Install

For spock 0.18.0 (`spock prove` and `--symbolic` also need `z3` or `cvc5` on `PATH`):

```console
$ cargo install --locked spock-cli --version 0.18.0
$ spock --version
spock 0.18.0
```

`npm install -D spock-cli@0.18.0` installs it too. `spock skill` prints the upstream skill
text, and `spock <command> --help` every option. Older specs and scripts need these changes
([references/migrating.md](references/migrating.md) gives what 0.18 prints for each):

| Before | Since |
|---|---|
| a Boolean `any x: T { p }` | `exists x: T { p }`; `any` only chooses steps (0.14) |
| `use other { .. }`, from the importer's directory | `use lib::other { .. }` from one source root (0.16; `lib/other` was 0.14) |
| `spock test` to check models | `spock check` grades every model's `expect` (0.14); since 0.18 `spock test` runs `test` blocks, and exits 0 on a spec with none |
| `check --json` printed one object | a JSON line per model (0.14), and JSON lines on stderr too (0.16) |
| every state explored | reductions skip states that can't matter; `--exact` turns them off (0.16) |
| `\|s: State\| s.done` closures | `fn(s: State) { s.done }`; `spock fmt` rewrites them, `check` refuses the old (0.17) |
| `spock types`, `spock generate`, `spockd` | `spock x types`; `generate` is gone (`spock trace gen` and `spock lint` come nearest); `spock daemon` (0.18). An old name is read as a path: exit 150 |
| — | `Nat`, `fmt`, `init`, `lsp` (0.14); traits (0.16); generic `fn`s, `Rational`, `#ghost` fields (0.17); `test` blocks, `lint`, `migrate`, `mcp`, `daemon`, `view`, `--max-memory` (0.18) |

## Work in this order

1. **Write the state and the steps.** The state is a struct. Each step is an action that
   returns the next state. Keep the facts the environment writes, a step for each field it
   can publish alone, apart from the decisions of the code under test.
2. **Say what must hold.** An invariant is a function from a state to `Bool`. Add a temporal
   property only for "eventually", with the fairness it needs.
3. **Check a small model:** two or three processes, and the smallest constants that can show
   a problem. Small models find most bugs.
4. **Read the behavior.** A violation prints the shortest behavior that reaches it. Decide
   whether the design or the spec is wrong, fix it, and check again.
5. **Make sure the check can fail.** Run `spock lint`: a dead action or arm is a step the
   invariants never see. Then break the design on purpose, as by removing a `require`, and
   see spock report it, since lint doesn't find an invariant that can't fail. For progress,
   check that eligible work is taken, and that a mutation refusing all of it breaks the rule.
6. **Grow the model** while checks stay fast. Add `symmetry` for interchangeable processes,
   put a part that can fail behind a `trait` and check each implementation (a store that
   loses writes, a network that drops messages), or write an `inductive` invariant and run
   `spock prove` for unbounded verification.
7. **Check the code.** Log the real system's steps and run `spock trace` on the log, check
   them in a Rust test with the `spock_trace` crate, or add a `test` block that `spock test`
   runs: it drives the code from the model, or runs a WASI build under injected faults. A
   test generator that changes fields together, or always in one order, never reaches the
   states between: pool its coverage, and keep one run that no generator wrote
   ([references/effective-specs-and-proofs.md](references/effective-specs-and-proofs.md)).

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
        eventually(fn(s: State) { s.done.len() == JOBS })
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
    fairness = [weakly_fair(fn(s: State) { s.next() })];
    deadlock = false;
}
```

```console
$ spock check jobs.spock
three_workers: ok, 80 distinct states, depth 9 (321 generated in 0.01 s) 🖖
ok    jobs.spock three_workers (ok)
finishes: ok, 44 distinct states, depth 7 (97 generated in 0.01 s) 🖖
ok    jobs.spock finishes (ok)
🖖 2 models: 2 passed, 0 failed (0.02 s)
```

Without `require self.status[w] == Idle;`, a busy worker drops a job: `spock check` prints the
shortest behavior that breaks `State::no_job_lost`, and exits 1 because the model expects `ok`.

## The language

### Declarations

- `type Worker;` is a set of atoms, which each model lists: `type Worker = {w1, w2};`.
  Atoms only compare for equality. Use `Map<Worker, V>` (or `Map<0..N, V>`) for per-entity
  or per-shard state rather than duplicating fields like `w1_state`, `w2_state`.
- `type Status = | Idle | Busy(Job) | Wait { since: Int }` is a variant, with positional or
  named payloads. A constructor is written bare (`Idle`) when its name is unique or the type
  expected where it stands says which, and as `Status::Idle` otherwise.
- `struct State { .. }` is a struct. A model's state type is the struct its `init` returns.
- `const N: Nat;` is given by each model. `const LAST: Int = N - 1;` is derived, and may
  call functions.
- `type Job = 0..N;` is a range, 0 to N - 1, and `0..=N` includes N.
- `use lib::other { type T = T; const N = N; }` uses `lib/other.spock` with those values, as
  `other::State` (or `use lib::other as o`). `use lib::other::{A, B as C};` and `::*` import
  items. Every `use` is read from one root: the nearest directory named `spec` above the
  file checked, else its directory, or `--root DIR`. `lib/other`, `..` and cycles are errors.
- `#sent: Int` in the state is a ghost field: history only invariants need. Invariants and
  other ghosts read it; a guard, an `if`, an action's argument or a real field that reads one
  is an error, a trace may leave it out, and the reductions drop it when nothing reads it.

Every declaration writes its type: fields, constants, parameters and results. A `let` takes
the type of its value. An empty `{}`, `[]` or `None` needs a place that gives its type, such
as a field, a parameter, a result or the other branch of an `if`.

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
| `any Store<K, V>` | some implementation of a trait, which the model picks |
| `Rational` | exact fractions: `Rational::new(1, 3)`, `n.to_rational()`, or `0.5` where the type is `Rational`; printed `1/3` |
| `String`, `Char`, `f8` … `f64` | text, `"idle"` and `'a'`; IEEE floats, where a bare `0.1` is an `f64`, so `0.1 + 0.1 + 0.1 != 0.3` |
| `Result<T, E>`, `fn(A) -> B` | `Ok(x)` or `Err(e)`, unwrapped by `?`; functions and closures, `fn(x) { x + 1 }` |

A field whose type has a range in it is checked on every state reached, as TLC checks
`TypeOK`: `x: 0..=2` holding 3 violates the invariant `State.x: 0..=2`.

`Nat + Nat`, `*`, `/` and `%` give a `Nat`; `-` gives an `Int`, which `.to_nat()` turns back
(an error if negative). Fixed-width integers convert with `.to_u8()` or `.to_int()`, and SMT
refuses them. Details are in [references/language-reference.md](references/language-reference.md).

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
- A model's `init` and `next` return the state; another action may return any type, as
  `action coin() -> Bool { any { true, false } }` or `-> (Self, Ack)`, and
  `let (s, ack) = self.send(m);` takes a step for each value it returns.
- `Self { ..self, x: 1, m: self.m.update(k, v) }` is `self` with `x` and `m` replaced.
  Everything it doesn't name stays the same, so there is no `UNCHANGED`. `..base` comes
  first, `Self` is the type of the `impl`, and `Self { ..self, x }` is short for `x: x`.
- `m.update(k, v)` adds `k` to a map or replaces its value; a part of a part is an update in
  an update: `self.n.update(k, N { ..self.n[k], f: 2 })`.
- `any { self.a(), self.b() }` takes either step, and `any p: Proc { self.a(p), self.b(p) }`
  takes either, for each process. `any` only chooses steps: "there is" is `exists`.
- A step is named by the innermost action it reaches through calls on `self` in tail position.
- A top-level `fn` may be generic, `fn first<T>(s: Seq<T>, d: T) -> T`, called as
  `first(q, 0)` or `first::<Int>(q, 0)`. Generic methods and actions aren't supported.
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
| `s.len()`, `s.subsets()`, `maps(s, t)`, `s.min()`, `s.max()` | size, all subsets, all maps from `s` to `t`, least and greatest |
| `all x in s { p }`, `exists x: T { p }`, `choose x in s { p }` | for all, there exists, the least `x` with `p` |
| `if c { a } else { b }`, `match e { P => a, .. }` | conditionals; `match` must cover every value |
| `S { ..e, f: 1 }`, `m.update(k, v)`, `m.remove(k)`, `t.0` | update, tuple field |
| `enabled(self.a(x))` | `a(x)` can take a step |
| `q.map(fn(x) { x * 2 })`, `.filter`, `.any`, `.all`, `.count`, `q.fold(0, fn(a, x) { a + x })` | combinators; `fold` and `find` only on sequences, `map_values` on maps, `and_then` on `Option` and `Result` |
| `r.closure()`, `r.reachable(a)`, `r.join(r)`, `.domain()`, `.range()`, `.transpose()` | relations, `Set<(A, B)>`; `reachable(a)` includes `a` |
| `P if c => ..`, `let S { x, .. } = e;`, `check(o)?` | `match` guard, destructuring, an `Err` or `None` returned early |

- A binder is `x in s` or `x: T`, or a tuple of names: `{ v for (b, v) in votes }`.
- A struct literal as the subject of an `if` or a `match` needs parentheses.

### Properties

```rust
fn safe(self) -> Bool { .. }                      // an invariant
fn grows(self, next: State) -> Bool { .. }        // a step property, of every step
fn progress() -> Temporal {                       // a temporal property
    all p: Proc {
        leads_to(fn(s: State) { s.pc[p] == Wait }, fn(s: State) { s.pc[p] == Critical })
    }
}
```

Temporal formulas are built with `always(..)`, `eventually(..)`, `leads_to(a, b)`, `!`, `&&`,
`||` and `==>`, over closures of a state, `fn(s: State) { .. }`. A closure of a step,
`fn(s: State, next: State) { .. }`, needs `always` or `eventually` around it.

Branching (`always(possibly(State::settled))`: from every state some path can still
settle; `inevitably`, `within(2) { .. }`), past (`always(State::shipped ==>
once(State::signed))`; `historically`, `since`) and probability properties (`random x in
s { .. }` in `next`, `almost_surely(eventually(P))`) need a model without `symmetry`,
`fairness` or `constraints` (`possibly_fair(P)` accepts `fairness`). A passing `possibly`
shows a path to `P` in the JSON report's `witnesses`. Details are in
[references/refinement-and-liveness.md](references/refinement-and-liveness.md).

## Composing specs with traits

Put a part that can fail behind a `trait`, hold it in a field `any Store<Key, Val>`, and
check the rest of the spec against each implementation: a store that keeps every write, and
one that may lose one. In the trait, `action put(self, k: K, v: V) -> (Self, Ack)` consumes
the store and returns the next one, `fn get(&self, k: K)` borrows it, and a `spec fn` is
for invariants and properties only. A caller writes `let (store, ack) = self.store.put(k, v);`,
keeps `store`, and `match`es on `ack`.

- A model that names no implementation is checked once for each implementation the file
  imports, as `every_store[store::Store<Key, Val>=store::Lossy]`. Name one with
  `type Store<Key, Val> = Lossy;`. A broken implementation goes in its own file, with the
  bug model that names it, so the models that expect `ok` don't get it.
- The compiler refuses a field read through `any Store`, a store used after `put` consumed
  it, a new store not kept, a `require` after `put` (it would throw away the `Lost` steps),
  and a `spec fn` in an action.
- `type`, `struct`, `trait` and `impl` take type parameters, and a trait's are written out:
  `Store::<Key, Val>::init()`. Of functions, only a top-level `fn` takes its own. The whole
  example and the errors are in [references/traits-and-composition.md](references/traits-and-composition.md).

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
| `fairness = [weakly_fair(fn(s: State) { s.next() })];` | which actions must eventually take a step |
| `assumptions = [enough_jobs];` | `fn() -> Bool` of the constants, checked first |
| `constraints = [State::bounded];` | states outside one are checked, but not explored |
| `step_constraints = [State::fair_step];` | a step outside one is checked, but the state it reaches isn't explored |
| `symmetry = [Worker];` | states that differ by renaming workers count as one |
| `view = State::v;` | states with the same `v(self)` count as one, as TLC's `VIEW` (0.18) |
| `type Store<Key, Val> = Mem;` | the implementation of a trait; without it, one model for each the file imports |
| `deadlock = false;` | a state with no step isn't a violation; it is by default |
| `terminal = State::is_done;` | valid terminal states (`fn(self) -> Bool`) when `deadlock` is true |
| `hidden = [State::lose];` | steps that a system's traces don't log |
| `expect = invariant(State::safe);` | what `check` and `prove` grade the model against (`ok` by default) |
| `spec = main;`, `refines = [other::main via State::as_other];` | behavior spec and refinement checking |

- **Fairness.** `weakly_fair(a)` is TLA+'s `WF` (an action that stays enabled eventually
  takes a step), `strongly_fair(a)` is `SF` (enabled again and again). For each process:
  `fairness = [all p: Proc { weakly_fair(fn(s: State) { s.step(p) }) }];`.
- **Unbounded proof models.** A model that leaves a type or a constant unbound goes to
  `spock prove`; its `expect = ok` needs `deadlock = false;` and no liveness property.

## Running checks

| Command | Does |
|---|---|
| `spock [PATHS..]`, `spock check [PATHS..]` | checks every model under `./spec` (or the paths) in parallel, grades it against its `expect`, and prints each counterexample |
| `spock check FILE --gpu`, `--symbolic --depth N` | checks safety on the GPU (Metal, CUDA) when it can; a bounded symbolic check with SMT, up to N steps |
| `spock prove [PATHS..]` | proves each model by induction (EPR, then z3 or cvc5), then grades its `expect` |
| `spock test [PATHS..]` | runs the `test` blocks against the real code ([below](#test-the-real-code)) |
| `spock trace FILE TRACE`, `spock trace gen FILE` | checks a run's log (a file, or `-` for stdin) against a model; writes runs the model allows |
| `spock lint [PATHS..]` | finds actions and `if`/`match` arms that no reachable state takes, guards that never refuse alone, and missing `symmetry` |
| `spock migrate Spec.tla [Spec.cfg]` | translates a TLA+ module (or a Quint `.qnt`) to one `.spock` model; read it, and check it with `--exact` |
| `spock fmt [--check] [PATHS..]` | formats specs, or with `--check` exits 1 if one needs it |
| `spock daemon`, `spock mcp`, `spock lsp`, `spock init` | a warm cache that `trace` uses; MCP tools on stdio; editor diagnostics; a `spock.toml` (`[check]` `max_distinct`, `gpu`) |
| `spock x types\|ir\|dump-smt\|memory` | TypeScript types for trace lines, the lowered IR, the SMT-LIB of `--symbolic`, the host's free RAM |
| `--filter SUBSTR`, `--root DIR`, `--workers N`, `--max-distinct N`, `--max-memory SIZE` | models whose `FILE MODEL` contains SUBSTR; the `use` root; one worker budget; an error after N states, or above SIZE (`16G`, `75%`), and a floor of free RAM is kept anyway |
| `--quiet`, `--json`, `--no-cache` | dots, then only the surprises; JSON lines on stdout and on stderr; no cache |
| `--exact` | explores every state, as TLC does; by default `check` skips some (below) |

`check` and `prove` grade each model: they exit 0 when every model gives what its `expect`
says, even a counterexample, 1 when one doesn't, 15 when an answer is incomplete (a solver
`unknown`, or a rule left in `unchecked`), and 150 on an error. So a 0 is not a safe model:
read the outcome. With `--ignore-expect` (hidden, still accepted) they exit with the raw
outcome: 0, 10 (false assumption), 11 (deadlock), 12 (invariant or proof obligation), 13
(step or temporal property), 15 (unknown) or 150. `spock trace` never reads `expect`: it
exits 0 on a match, 12 or 13 when a rule breaks along it, 14 when no behavior matches, 16
when a coverage gate fails, and 150 on an error. `spock test` exits 0 when every test passes
or there is none, and 1 when one fails. `spock lint` exits 0 even with warnings. A wrong
command line exits 2.

- **Reductions.** `spock check` leaves out fields nothing depends on, and takes one order of
  steps that can't affect each other: the same verdict, but fewer states than TLC's. Since
  0.18 a search that doesn't end `ok` runs again without the order reduction, so its
  counterexample is a shortest one (in 0.16 and 0.17 it could be longer, with wrong step
  names: [#58](https://github.com/leostera/spock/issues/58)).
- The same model, options and build answer from the cache, and say so on stderr: use
  `--no-cache` when timing. A counterexample to induction from `spock prove` may be unreachable.
- `--json` prints a line per model (`outcome`, `distinct`, `trace`, `expected`, `passed`,
  `witnesses`, ..) and makes stderr JSON lines too. Commands, schemas and value encoding are
  in [references/cli-and-json.md](references/cli-and-json.md).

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

A line without an action is any step, or none; a left-out field wasn't observed. Steps the
system can't log, such as a lost message, go in the model's `hidden`. Log a step while the
code still holds its lock, and make a short trace fail with `--require-all-actions` or
`--require-all-fields` (exit 16). A Rust test records with `spock_trace`, and packages for
Tear, pytest, Jest, Vitest, Go and seven more languages check each run:
[references/trace-validation.md](references/trace-validation.md).

## Test the real code

A `test` block names a model and a program; `spock test` runs the program over many seeds
and checks each run against the model, step by step (`spock check` ignores it).

```rust
test pool_drive {
    model = two_slots;
    mode = drive;              // spock picks each step; `dst` (the default): the program does
    runtime = python;          // or rust, js, bun, node, ruby, go, beam, exec, wasm
    entry = "driver/pool.py";  // from the project root (the nearest spock.toml, Cargo.toml, ..)
    seeds = 20;
    steps = 12;
}
test pool_leak { ..pool_drive; args = ["--bug-leak"]; expect = diverges; }
```

- **`mode = drive`**: spock sends each step as a JSON line on stdin (`reset`, `step`, `quit`),
  the driver answers the state with `took`, `refused` or `unsupported`, and spock shrinks a
  failing run. A step the code takes but the model refuses is found only with
  `disabled_every = N`.
- **`mode = dst`**: the program, or a `.wasm` guest in spock's own WASI host, writes trace
  lines for each seed under injected `faults` (`crash`, `drop`, `duplicate`, `reorder`,
  `partition`, in percent).
- `expect` is `ok`, `diverges`, `coverage`, `invariant(..)`, `property(..)` or
  `refused_enabled`; `coverage = strict`, the default, needs every action and field seen.
  A pass shows these runs only. The protocols and a runnable example with eight tests are in
  [references/testing-real-code.md](references/testing-real-code.md).

## Mistakes to avoid

- **A Boolean `any`.** `any` chooses steps. In a `Bool`, "there is" is `exists x: T { .. }`;
  a Boolean `any` is an error.
- **A bug model with two properties.** The check stops at the first property that breaks,
  and lists the others in `unchecked`, so the model fails its grade (exit 15) even when the
  property it expects broke. Give each bug model only the property it expects to break.
- **No `./spec`.** Bare `spock`, `check` and `prove` exit 150 without one: pass the paths.
- **`spock test` to check models.** Since 0.18 it runs only `test` blocks: on a spec with
  none it prints ``no matching `test` blocks found`` and exits 0, having checked nothing.
- **An old command name.** `spock types f.spock` or `spock generate f.spock` is bare `spock`
  with two paths, and exits 150 (`types: no such file or directory`).
- **Comparing state counts without `--exact`.** The reductions report fewer states than TLC
  or an older spock. A trace from 0.16 or 0.17 may also be longer than the shortest (#58).
- **A state space that never ends.** An `Int` or `Nat` field that only grows runs until the
  host's free RAM is low, or `--max-memory`, and stops with `Out of available memory` (exit
  150). Give the field a range, add a constraint, or pass `--max-distinct`.
- **"eventually" without fairness.** A behavior may then stop at any point, so it fails.
- **Symmetry.** spock refuses liveness under `symmetry`, and `choose` over a symmetric type
  answers the least atom, which a renaming changes, so the check may miss states, as in TLC.
- **Braces around one value make a set.** `let ok = { s.x > 0 };` is a set of one `Bool`;
  group with parentheses. The braces of `fn(..) { .. }`, `if`, `all`, `exists` and `any` are
  blocks, and so are those after `=>`, so a set there is `({ .. })`.
- **Sequences index from 0,** there is no sequence comprehension, and subset is `<=`. A spec
  can't name a model's atom `w1`; a model's `const` can.
- **A view that drops a field a rule reads.** The search keeps the first state of each view,
  so it can miss a violation, with no warning. Keep every field that rules, guards and steps
  read, and compare with the model without the view on a small size.

## Credits

Adapted from [leostera/spock](https://github.com/leostera/spock) (`crates/spock/SKILL.md`), licensed under MIT (`LICENSE` at the plugin root), at commit `afda2d8`, updated to `v0.11.0` (`36478e0`), then to `main` at `888a5fd` and at `fb6b99b` (0.16.0), to `v0.17.0`, and to `v0.18.0` (`59c04aa`). Added the `references/` suite (agent spec/proof-writing playbook, traits and composition, full language grammar, CLI/JSON schemas, symbolic & inductive proofs, `spock_trace` API/adapters, `test` blocks with a runnable example, and refinement/liveness) distilled from upstream RFDs and crate sources, cross-routing to `statechart` and `code-walkthrough`, narrowed frontmatter triggers (`Use when` / `Not for`), and removed interactive emoji flourishes.
