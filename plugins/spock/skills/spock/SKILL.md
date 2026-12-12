---
name: spock
license: MIT
description: "Write, check, prove, and debug .spock specs with spock, a modern, statically typed, natively compiled model checking and proof language, and check system execution traces against a spec. Use when checking a concurrent, distributed, or stateful protocol in .spock, composing a spec from traits and generic implementations checked against every fault model (any Trait, impl Trait for), running inductive proofs across unbounded types/constants (spock prove), verifying bounded symbolic runs (--symbolic), checking refinement specs or branching, past-time, or qualitative probability properties, or validating JSONL/Rust execution traces (spock trace / spock_trace, turmoil, tear). Not for drawing Mermaid statecharts of TLA+ specs (statechart) or building interactive HTML explainers (code-walkthrough)."
---

# spock

spock is a modern, statically typed, natively compiled model checking and proof language.
A spec says what state a system has and which steps it may take. `spock check` tries every
behavior of a model of the spec, and reports the shortest one that breaks an invariant or a
property. `spock prove` proves invariants by induction across unbounded types and constants.
Bare `spock` is `spock check`: it runs a directory of models in parallel against each
model's `expect` (including bug models and unbounded proofs). `spock trace` checks a log of
a real run against the spec and its invariants.

## When to use spock vs statechart

- **Use `spock`** when you want a statically typed `.spock` specification, native compiled model checking (`spock check`), one spec checked against several implementations of a part (traits), unbounded inductive proofs (`spock prove`), bounded SMT symbolic checking (`spock check --symbolic --depth N`), spec refinement (`refines`), `expect`-driven regression suites (`spock check`), or runtime trace validation (`spock trace`, `spock_trace`) without needing a full-graph diagram.
- **Diagram boundary**: `spock` prints single counterexamples, lassos, CTIs and traces, never the full state graph. Render one as a Mermaid `stateDiagram-v2` with [scripts/trace_to_mermaid.py](scripts/trace_to_mermaid.py): `spock check spec.spock --json | python3 scripts/trace_to_mermaid.py --model bug --diff-only`.
- **Use `statechart`** when you want to check a **TLA+** model (with TLC or `everystate`) and generate a **full reachable Mermaid statechart** in plain reader words (with Python views, `breaks`/`mayBreak` marks, `--chart-budget`/`--witness`, `Assume_*` sensitivity reruns, or embedding into an interactive `code-walkthrough` explainer).
- **Use `abstraction-discovery`** to design, prove and enforce a deeper abstraction that removes a class of bugs, **`implementation-simplification`** to delete redundant guards, shadow state or locks with proofs and negative controls, and `code-walkthrough` for an interactive HTML explainer.

## References

Read the reference file that fits what you are authoring or debugging:

| Reference | Read when you need |
|---|---|
| [references/effective-specs-and-proofs.md](references/effective-specs-and-proofs.md) | Modeling discipline (writers, atomicity, over-approximation), what to model when the code shows no state (order, failures, messages, deploys, flows), checking a rule for every input with a model that takes no steps, mutation checks, writing inductive invariants from CTIs, and avoiding solver `unknown`s |
| [references/traits-and-composition.md](references/traits-and-composition.md) | `trait`, `impl Trait for`, `any Trait` fields, `&self` and `self` (linearity), `spec fn`, the compile errors that keep a trait honest, models expanded over every implementation or naming one, keeping a bug implementation out, generics and `::<..>`, helper actions that return values, `::` and selective imports |
| [references/language-guide.md](references/language-guide.md) | End-to-end RFD0001 language walkthrough (`lost_update.spock`), coming from TLA+ (`VARIABLES`, `\E`, `EXCEPT`, `WF_vars`, `INSTANCE`), actions (`one_of`, `require let`), temporal/fairness examples, and full `model` guide |
| [references/language-reference.md](references/language-reference.md) | Complete keywords, EBNF grammar, `Nat`, fixed-width integers (`u8`…`i64`), `Rational`, `String`, `Char`, floats, closures and combinators, relations, `#ghost` fields, `Result` and `?`, generic `fn`s, operator precedence, truncating `/` `%`, container methods, canonical ordering, runtime errors, and all `model` settings |
| [references/cli-and-json.md](references/cli-and-json.md) | All CLI options (`check`, `prove`, `trace`, `fmt`, `types`, `generate`, `init`, `lsp`), `spock.toml`, the state-space reductions and `--exact`, `expect` grading and exit codes, exact `--json` schemas, and the JSON lines on stderr |
| [references/proofs-and-symbolic.md](references/proofs-and-symbolic.md) | `spock prove` vs `--symbolic`, the 9 obligation kinds, `--triage-depth`, vacuity checks, and SMT boundaries |
| [references/trace-validation.md](references/trace-validation.md) | NDJSON partial/hidden traces, coverage gates (`exit 16`), `spock types`, `spock generate`, the test-runner packages for 10 languages, recording and checking every run of a test suite (what to log, hidden-step placement, negative controls), `spock_trace` Rust API (`tracing::Layer`, `log::Logger`, JSON/OTel adapters, `turmoil` simulations), and `tear_spock` / `tear-spock` |
| [references/refinement-and-liveness.md](references/refinement-and-liveness.md) | Rooted `use`, `spec` & typed `refines`, temporal/fairness rules (`leads_to`, `weakly_fair`, `strongly_fair`), branching (`possibly`, `inevitably`, `within`), past (`once`, `since`) and probability (`random`, `almost_surely`) rules, lassos, and `symmetry` traps |
| [references/examples/README.md](references/examples/README.md) | Runnable, verified `.spock` reference corpus (`tcommit`, `tcommit_unbounded` proof, `two_phase`, allocators, `ewd840`, `paxos` tower, `disruptor_spmc`, and the `store` trait with `acked_writes`) |
| [scripts/trace_to_mermaid.py](scripts/trace_to_mermaid.py) | Render a single `spock check`/`prove`/`trace` `--json` report (or raw `.jsonl` trace, or a passing `possibly` witness) as a Mermaid `stateDiagram-v2` |

## Install

This skill is for spock 0.17.0, and was checked with a build of the `v0.17.0` tag:

```console
$ cargo install --locked spock-cli --version 0.17.0
$ cargo install --locked --git https://github.com/leostera/spock --tag v0.17.0 spock-cli
```

`npm install -D spock-cli@0.17.0` and `curl -fsSL https://spock.leostera.dev/install.sh | sh`
also install it. `main` after the tag adds `test` blocks with `spock test`, `spock trace
check|gen|drive`, `spock mcp`, `spockd` and `spock migrate` (TLA+ to `.spock`), none of them
released or covered here. Older specs need these changes:

| Before | Since |
|---|---|
| a Boolean `any x: T { p }` | `exists x: T { p }`; `any` only chooses steps (0.14) |
| `use other { .. }`, from the importer's directory | `use lib::other { .. }` from one source root (0.16; `lib/other` was 0.14) |
| `spock test`; one file and raw exits for `check` | `spock check` grades every model's `expect`; `spock test` exits 2 (0.14) |
| `check --json` printed one object | a JSON line per model (0.14), and JSON lines on stderr too (0.16) |
| every state explored | reductions skip states that can't matter; `--exact` turns them off (0.16) |
| `\|s: State\| s.done` closures | `fn(s: State) { s.done }`; `spock fmt` rewrites them, `check` refuses the old (0.17) |
| — | `Nat`, `fmt`, `init`, `lsp`, `generate` (0.14); traits (0.16); generic `fn`s, `Rational`, `#ghost` fields (0.17) |

`spock prove` and `--symbolic` need `z3` (or `cvc5`) on `PATH`. `spock skill` prints the
upstream skill text, and `spock <command> --help` lists every option.

## Work in this order

1. **Write the state and the steps.** The state is a struct. Each step is an action that
   returns the next state.
2. **Say what must hold.** An invariant is a function from a state to `Bool`. Add a temporal
   property only for "eventually", with the fairness it needs.
3. **Check a small model:** two or three processes, and the smallest constants that can show
   a problem. Small models find most bugs.
4. **Read the behavior.** A violation prints the shortest behavior that reaches it. Decide
   whether the design or the spec is wrong, fix it, and check again.
5. **Make sure the check can fail.** Break the design on purpose, for example by removing a
   `require`, and see spock report it. An invariant that can't fail checks nothing.
6. **Grow the model** while checks stay fast. Add `symmetry` for interchangeable processes,
   put a part that can fail behind a `trait` and check each implementation (a store that
   loses writes, a network that drops messages), or write an `inductive` invariant and run
   `spock prove` for unbounded verification.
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

Without `require self.status[w] == Idle;`, a busy worker takes a second job and drops the
first: `spock check` reports the shortest behavior that violates `State::no_job_lost`, and
exits 1 because the model expects `ok`. Without `fairness`, `finishes` stutters after `init`.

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
- `trait`, `impl Trait for` and a field `any Trait` put a part of the system behind an
  interface; see [Composing specs with traits](#composing-specs-with-traits).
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
- `any { self.a(), self.b() }` takes either step, `any p: Proc { self.a(p) }` takes a step
  for each process, and `any p: Proc { self.a(p), self.b(p) }` takes either, for each
  process. The successors are all of theirs. `any` only chooses steps: for "there is", a
  `Bool`, write `exists p: Proc { .. }`.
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
- In a `match` arm, braces after `=>` start a block, so put a set or a map value in
  parentheses: `None => ({})`.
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

Three more kinds of property need a model without `symmetry`, `fairness` or `constraints`,
and a model with `random` may have only probability properties (details in
[references/refinement-and-liveness.md](references/refinement-and-liveness.md)):

- **Branching**: `always(possibly(State::settled))` says that from every reachable state some
  path can still settle; `inevitably(P)` says that every path does. `within(2) { .. }` allows
  at most two changes of state. `possibly_fair(P)` asks for a path to `P` that a fair run
  can go on from, and is the one that a model with `fairness` accepts. A passing `possibly`
  shows a shortest path to `P` in the JSON report's `witnesses`.
- **Past**: `always(State::shipped ==> once(State::signed))` says that every path that ships
  signed first. Also `historically`, `since`, `previously` and `prev_distinct`.
- **Probability**: `random ack in {false, true} { .. }` in an arm of `next` gives each value
  a chance, and `almost_surely(eventually(P))`, `positively_all(..)` and
  `positively_exists(..)` ask about every scheduler.

## Composing specs with traits

Put a part that can fail behind a trait, and check the rest of the spec against each
implementation: a store that keeps every write, and one that may lose one. The whole
example, its bug model and the errors are in
[references/traits-and-composition.md](references/traits-and-composition.md).

```rust
trait Store<K, V> {
    action init() -> Self;
    action put(self, k: K, v: V) -> (Self, Ack);   // consumes the store, returns the next
    fn get(&self, k: K) -> Option<V>;              // borrows it
    spec fn holds(&self, k: K, v: V) -> Bool;      // for invariants and properties only
}

struct State { store: any Store<Key, Val>, acked: Map<Key, Val> }

action write(self, k: Key, v: Val) -> State {        // in impl State
    let (store, ack) = self.store.put(k, v);
    match ack {
        Ack::Stored => Self { ..self, store, acked: self.acked.update(k, v) },
        Ack::Lost => Self { ..self, store },
    }
}
```

- A model that names no implementation is checked once for each implementation the file
  imports, as `every_store[store::Store<Key, Val>=store::Lossy]`. Name one with
  `type Store<Key, Val> = Lossy;`. A broken implementation goes in its own file, with the
  bug model that names it, so the models that expect `ok` don't get it.
- The compiler refuses a field read through `any Store`, a store used after `put` consumed
  it, a new store not kept, a `require` after `put` (it would throw away the `Lost` steps),
  and a `spec fn` in an action.
- `type`, `struct`, `trait` and `impl` take type parameters, and a trait's are written out:
  `Store::<Key, Val>::init()`. Of functions, only a top-level `fn` takes its own.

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
| `type Store<Key, Val> = Mem;` | the implementation of a trait; without it, one model for each the file imports |
| `deadlock = false;` | a state with no step isn't a violation; it is by default |
| `terminal = State::is_done;` | valid terminal states (`fn(self) -> Bool`) when `deadlock` is true |
| `hidden = [State::lose];` | steps that a system's traces don't log |
| `expect = invariant(State::safe);` | what `check` and `prove` grade the model against (`ok` by default) |
| `spec = main;`, `refines = [other::main via State::as_other];` | behavior spec and refinement checking |

- **Model inheritance.** `model bug { ..fixed; const CHECK = false; expect = invariant(State::safe); }`
  keeps everything `fixed` set and replaces only what it names.
- **Fairness.** `weakly_fair(a)` is TLA+'s `WF`: an action that stays enabled eventually
  takes a step. `strongly_fair(a)` is `SF`: an action enabled again and again eventually
  takes one. For each process, write
  `fairness = [all p: Proc { weakly_fair(fn(s: State) { s.step(p) }) }];`.
- **Deadlock and terminal states.** Deadlock is checked by default: a reachable state with
  no step is a violation. Set `terminal = State::is_done;` when valid terminal states may
  stop (without writing a manual `action done` stutter) while unexpected deadlocks must
  still fail, or `deadlock = false;` when any state may stop.
- **Refinement.** `spec main { init = ..; next = ..; fairness = [..]; }` names a behavior;
  `refines = [other::main via State::as_other];` checks this spec implements `other`'s.
- **Unbounded proof models.** A model may leave types (`type RM;`) and constants unbound to
  prove safety for all sizes: `spock check` sends it to `spock prove`, and `expect = ok`
  then needs `deadlock = false;` and no liveness property.

## Running checks

| Command | Does |
|---|---|
| `spock [PATHS..]` | is `spock check`: every model under `./spec` (or the paths) against its `expect`, in parallel |
| `spock check [PATHS..]` | checks every model in the files or directories, grades it against its `expect`, and prints each counterexample |
| `spock check FILE --gpu` | checks safety on the GPU (Metal on macOS, CUDA on Linux) when it can, and on the CPU otherwise |
| `spock check FILE --symbolic --depth N` | bounded symbolic check with SMT, up to N steps |
| `spock prove [PATHS..]` | proves each model by induction (EPR, then z3 or cvc5), then grades its `expect` |
| `spock trace FILE TRACE` | checks a run's log (a file, or `-` for stdin) against a model |
| `spock fmt [--check] [PATHS..]` | formats specs, or with `--check` exits 1 if one needs it |
| `spock types`, `spock generate FILE --model NAME` | TypeScript types for trace lines; the actions, guards and writes a test should reach |
| `spock init`, `spock lsp` | writes a `spock.toml` (`[check]` `max_distinct`, `gpu`); serves editors diagnostics, hover and formatting |
| `--filter SUBSTR`, `--root DIR`, `--workers N`, `--max-distinct N` | models whose `FILE MODEL` contains SUBSTR; the `use` root; one worker budget; an error after N states |
| `--quiet`, `--json`, `--no-cache` | dots, then only the surprises; JSON lines on stdout and on stderr; no cache |
| `--exact` (`--no-coi`, `--no-por`) | explores every state, as TLC does; by default `check` skips some (below) |
| `--ignore-expect` | `check` and `prove` exit with the raw outcome, as below |

`check` and `prove` grade each model: they exit 0 when every model gives what its `expect`
says, even a counterexample, 1 when one doesn't, 15 when an answer is incomplete (a solver
`unknown`, or a rule left in `unchecked`), and 150 on an error. So a 0 is not a safe model:
read the outcome. With `--ignore-expect`, `check` and `prove` exit 0,
10 (false assumption), 11 (deadlock), 12 (invariant or proof obligation), 13 (step or
temporal property), 15 (unknown) or 150. `spock trace` never reads `expect`: it exits 0 on a
match, 12 or 13 when a rule breaks along it, 14 when no behavior matches, 16 when a coverage
gate fails, and 150 on an error. A wrong command line, `spock test` included, exits 2.

- **Reductions.** `spock check` leaves out fields nothing depends on, and takes one order of
  steps that can't affect each other: the same verdict, but fewer states than TLC's, and a
  counterexample that can be wrong (see [Mistakes to avoid](#mistakes-to-avoid)).
- A check of the same model with the same options by the same build answers from the cache,
  and says so on stderr. Use `--no-cache` when timing. `--gpu` never uses the cache.
- A failed `spock prove` looks for a path from `init` to each counterexample to induction, up
  to `--triage-depth N` (default 6); none found is not a proof that none exists.
- `--json` prints a line per model (`outcome`, `distinct`, `trace`, `expected`, `passed`,
  `witnesses`, ..) and makes stderr JSON lines too. There is no `--json-out`: redirect
  stdout. Schemas and value encoding are in [references/cli-and-json.md](references/cli-and-json.md).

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
`--require-all-fields` (exit 16). `spock types` writes TypeScript types for the lines.
In a Rust test, record with `spock_trace = "0.17"` (explicit calls, `tracing` or `log`
events, or a `turmoil` simulation over many seeds). `tear_spock` and `tear-spock` check each
run of a Tear test, so Tear shrinks a failing one, and packages for pytest, Jest, Vitest, Go
and seven more languages do the same: [references/trace-validation.md](references/trace-validation.md).

## Mistakes to avoid

- **A Boolean `any`.** `any` chooses steps. In a `Bool`, "there is" is `exists x: T { .. }`;
  a Boolean `any` is an error.
- **A bug model with two properties.** The check stops at the first property that breaks,
  and lists the others in `unchecked`, so the model fails its grade (exit 15) even when the
  property it expects broke. Give each bug model only the property it expects to break.
- **No `./spec`.** Bare `spock`, `check` and `prove` exit 150 without one: pass the paths.
- **Reading a trace found under the reductions.** In 0.16.0 and 0.17.0 it may be longer than
  the shortest, with wrong step names ([#58](https://github.com/leostera/spock/issues/58)).
  Check again with `--exact` first, and compare state counts with `--exact`.
- **A bug implementation imported next to good ones.** A model that names no implementation
  is checked with each one the file imports. Give the bug model its own file.
- **A `require` after a call that consumed a trait value.** It is refused: guard before the
  call, and `match` on what it returns.
- **A state space that never ends.** An `Int` or `Nat` field that only grows runs the check out
  of memory. Give the field a range, add a constraint, or pass `--max-distinct`.
- **"eventually" without fairness.** A behavior may then stop at any point, so it fails.
- **Symmetry.** spock refuses liveness under `symmetry`, and `choose` over a symmetric type
  answers the least atom, which a renaming changes, so the check may miss states, as in TLC.
- **Braces around one value make a set.** `let ok = { s.x > 0 };` is a set of one `Bool`;
  group with parentheses. The braces of `fn(..) { .. }`, `if`, `all`, `exists` and `any` are
  blocks, and so are those after `=>`, so a set there is `({ .. })`.
- **Sequences index from 0,** there is no sequence comprehension, and subset is `<=`.
- **Atoms belong to models:** a spec can't name a model's atom `w1`; a model's `const` can.
- **`_` is a value only in traces,** where it means unknown, and `view = ..` isn't supported.

## Credits

Adapted from [leostera/spock](https://github.com/leostera/spock) (`crates/spock/SKILL.md`), licensed under MIT (`LICENSE` at the plugin root), at commit `afda2d8`, updated to `v0.11.0` (`36478e0`), then to `main` at `888a5fd` and at `fb6b99b` (0.16.0), and to `v0.17.0`. Added the `references/` suite (agent spec/proof-writing playbook, traits and composition, full language grammar, CLI/JSON schemas, symbolic & inductive proofs, `spock_trace` API/adapters, and refinement/liveness) distilled from upstream RFDs and crate sources, cross-routing to `statechart` and `code-walkthrough`, narrowed frontmatter triggers (`Use when` / `Not for`), and removed interactive emoji flourishes.
