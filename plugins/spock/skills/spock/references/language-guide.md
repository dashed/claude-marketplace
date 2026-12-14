# Spock Language Guide (RFD0001)

Adapted from [leostera/spock `RFD0001-spock-language.md#guide-level-explanation`](https://github.com/leostera/spock/blob/main/docs/rfds/RFD0001-spock-language.md#guide-level-explanation) (MIT), in the language of spock 0.18.0 (the `v0.18.0` tag). See also [`language-reference.md`](language-reference.md) for the complete grammar, operator precedence, and runtime errors, [`traits-and-composition.md`](traits-and-composition.md) for traits, generics and imports, and [`proofs-and-symbolic.md`](proofs-and-symbolic.md) for explicit machine-integer modeling under SMT and 4-outcome CTI triage. [Coming from TLA+](#coming-from-tla) maps TLA+'s declarations to spock's.

## Guide-level explanation

### A spec

The lost update: two processes each add one to a shared counter, by reading it into a
register and then writing the register plus one.

```rust
// lost_update.spock

type Proc;

type Pc = | Read | Write | Done

struct State {
    x: Int,
    pc: Map<Proc, Pc>,
    reg: Map<Proc, Int>,
}

impl State {
    action init() -> State {
        State {
            x: 0,
            pc: { p -> Read for p: Proc },
            reg: { p -> 0 for p: Proc },
        }
    }

    action read(self, p: Proc) -> State {
        require self.pc[p] == Read;
        Self { ..self, reg: self.reg.update(p, self.x), pc: self.pc.update(p, Write) }
    }

    action write(self, p: Proc) -> State {
        require self.pc[p] == Write;
        Self { ..self, x: self.reg[p] + 1, pc: self.pc.update(p, Done) }
    }

    action next(self) -> State {
        any p: Proc { self.read(p), self.write(p) }
    }

    fn no_lost_update(self) -> Bool {
        all p: Proc { self.pc[p] == Done } ==> self.x == self.pc.len()
    }
}

model two_procs {
    type Proc = {a, b};
    init = State::init;
    next = State::next;
    invariants = [State::no_lost_update];
}
```

```console
$ spock check lost_update.spock --model two_procs
error: invariant State::no_lost_update is violated
  --> lost_update.spock:39:8
   |
39 |     fn no_lost_update(self) -> Bool {
   |        ^^^^^^^^^^^^^^
a shortest behavior to a state that violates it, 5 states:
  1  State::init
       x = 0
       pc = {a -> Read, b -> Read}
       reg = {a -> 0, b -> 0}
  2  State::read(a)
       pc[a] = Write
  3  State::read(b)
       pc[b] = Write
  4  State::write(a)
       x = 1
       pc[a] = Done
  5  State::write(b)
       pc[b] = Done
two_procs: 12 distinct states, depth 5 (13 generated in 0.04 s)
```

Each state is under the action that reached it, with its arguments. The first is printed
whole, and each later one as the parts its step changed, as `pc[a] = Write`. Values print as
spock writes them.

What to notice:

- **`type Proc;`** is an abstract type: a set of atoms the model chooses
  (`type Proc = {a, b};`). Atoms only compare for equality, so a model can declare their
  type symmetric.
- **`type Pc = | Read | Write | Done`** is a variant. Constructors may carry fields:
  `| Prepared { rm: RM }` or `| Some(Int)`.
- **The state is a struct**, and `init` returns one. The model's state type is whatever
  its `init` returns.
- **An action** returns the next state. `require c;` is a guard: where it is false, the
  action has no successor. `Self { ..self, f: e }` is `self` with the field `f`
  replaced; everything else stays. `self.pc.update(p, Write)` is the map `pc` with `p`'s
  value replaced.
- **`any`** is nondeterminism. `any p: Proc { .. }` takes a step for each process, and
  `any { a, b }` takes either step; `any p: Proc { a, b }` takes either, for each process.
  The successors are all of theirs. In a `Bool`, "there is" is `exists p: Proc { .. }`.
- **An invariant** is a function from the state to `Bool`.
- **A model** picks the constants, the abstract types, the actions and the properties.

### Types

| Type | Values |
|---|---|
| `Bool` | `true`, `false` |
| `Int` | 64-bit signed integers; overflow is an error in `spock check` (`spock prove` and `--symbolic` use unbounded mathematical integers without auto-wrap/saturation — model machine semantics explicitly per [`proofs-and-symbolic.md`](proofs-and-symbolic.md), RFD0009) |
| `lo..hi`, `lo..=hi` | integers in a range, with constant bounds |
| `Set<T>` | finite sets |
| `Map<K, V>` | finite maps: a set of keys and a value for each |
| `Seq<T>` | finite sequences, indexed from 0 |
| `(A, B)` | tuples |
| `Option<T>` | `None` or `Some(x)` |
| `struct S { .. }` | structs |
| `type T = \| A \| B { .. }` | variants |
| `type T;` | atoms, given by the model |

Every declaration writes its type: constants, struct fields, constructor fields, function
and action parameters and results. A `let` and a binder take the type of what they are
bound to, which is not inference: that type is already known.

A range is an `Int` with bounds. Arithmetic on ranges gives `Int`, and a range is checked
where types are checked at run time: on every reached state, the way TLC checks `TypeOK`.
Each field of the state whose type has a range anywhere in it (`pc: 0..3`,
`counts: Map<Proc, 0..N>`, a constructor's field) is an invariant named after the field
and its type, as declared: `State.pc: 0..=2`. These come before the model's invariants, in
field order, so a state whose `pc` holds `4` violates `State.pc: 0..=2`. Elsewhere, in
parameters, results and `let`, a range is an `Int`.

### Constants

```rust
const N: Int;                  // the model gives it
const LAST: Int = N - 1;       // derived
type Node = 0..N;              // a range type, 0 to N - 1
const QUORUMS: Set<Set<Node>> = majorities();   // derived by a function
```

A constant may use any other constant, and call functions, as long as no constant needs
itself.

### Functions and expressions

Functions are pure and may be recursive:

```rust
fn sum(s: Seq<Int>) -> Int {
    if s.len() == 0 { 0 } else { s.head() + sum(s.tail()) }
}
```

Expressions are Rust's, plus sets, maps and quantifiers:

| Spock | Meaning | TLA+ |
|---|---|---|
| `a && b`, `a \|\| b`, `!a`, `a ==> b` | logic | `/\`, `\/`, `~`, `=>` |
| `a == b`, `a != b` | equality, on any type | `=`, `#` |
| `x in s` | membership | `\in` |
| `s \| t`, `s & t`, `s - t`, `s <= t` | union, intersection, difference, subset | `\cup`, `\cap`, `\`, `\subseteq` |
| `{a, b}`, `{}`, `0..N`, `1..=N` | sets | `{a, b}`, `{}`, `0..N-1`, `1..N` |
| `{ f(x) for x in s if p(x) }` | set comprehension | `{f(x) : x \in {y \in s : p(y)}}` |
| `{ k -> v for k in s }`, `{a -> 1}` | maps | `[k \in s \|-> v]`, `a :> 1` |
| `{ (a, b) -> v for a: A, b: B }` | a map keyed by tuples | `[a \in A, b \in B \|-> v]` |
| `m[k]`, `m.keys()` | lookup, keys | `m[k]`, `DOMAIN m` |
| `m.update(k, v)`, `m.remove(k)` | `m` with `k`'s value `v`, `m` without `k` | `(k :> v) @@ m`, `[x \in DOMAIN m \ {k} \|-> m[x]]` |
| `[a, b]`, `s ++ t`, `s.push(x)` | sequences | `<<a, b>>`, `\o`, `Append` |
| `all x in s { p }`, `exists x: T { p }` | quantifiers | `\A`, `\E` |
| `any x: T { self.a(x) }` | a step for each `x` | `\E x \in T : A(x)` |
| `choose x in s { p }` | the least `x` with `p` | `CHOOSE` |
| `s.len()`, `s.subsets()`, `maps(s, t)` | size, powerset, all maps | `Cardinality`, `SUBSET`, `[s -> t]` |
| `if c { a } else { b }`, `match e { .. }` | conditionals | `IF`, `CASE` |
| `S { ..e, f: 1 }`, `Self { ..self, f }` | a struct with fields replaced | `[e EXCEPT !.f = 1]` |
| `s.update(i, v)` | a sequence with element `i` replaced | `[s EXCEPT ![i + 1] = v]` |
| `enabled(self.a(x))` | `a` has a successor | `ENABLED` |
| `steps_to(self.a(x), t)` | `t` is a successor of `a` | the action `A(x)`, of a step |

A binder is a name, or a tuple of names that takes each element apart:
`{ v for (b, v) in votes if b > 0 }`. A later binder's domain can't use those names, and
the binders of temporal formulas and fairness are names. A map comprehension's key is its
binder, or its binders' names in a tuple.

Braces after a match arm's `=>` start a block, as in Rust, so a set or a map as an arm's
value goes in parentheses: `Some(v) => ({ (v, t) for t in ts })`, `None => ({})`.

### Actions

An action's body is a few statements and then a step:

```rust
action send(self, m: Msg) -> State {
    require self.msgs.len() < CAPACITY;      // a guard
    let msgs = self.msgs | {m};              // a value
    Self { ..self, msgs }                    // the successor, with `msgs: msgs`
}

action receive(self) -> State {
    let m = one_of(self.msgs);               // a branch for each message
    let s = self.deliver(m);                 // a branch for each successor of deliver
    Self { ..s, msgs: s.msgs - {m} }
}
```

- `let x = one_of(s);` branches once for each element of `s`; on an empty set the action
  has no successor.
- `require let Some(x) = e;` is a guard that `e` matches the pattern, and binds the
  pattern's names for the rest of the action: `require let Req(Rd { adr }) = self.buf[p];`.
  A pattern that matches every value guards nothing, so it is an error; write `let`.
- `let t = self.other(..);` with `other` an action branches once for each of its
  successors.
- A step is a state expression, an action call, `any`, `if c { .. } else { .. }` or
  `match`, whose branches are again statements and a step.
- An `action` without `self` is an initial-state action, like `init`.

### Properties and fairness

A step property relates a state to its successor, TLA+'s `[][P]_vars`:

```rust
fn x_grows(self, next: State) -> Bool {
    next.x >= self.x
}
```

A temporal property is a function to `Temporal`. Its predicates are closures over states,
and quantifiers over constant domains work in it as in any expression:

```rust
fn termination() -> Temporal {
    all p: Proc {
        eventually(fn(s: State) { s.pc[p] == Done })
    }
}

fn mutex_progress() -> Temporal {
    all p: Proc {
        leads_to(fn(s: State) { s.pc[p] == Wait }, fn(s: State) { s.pc[p] == Critical })
    }
}
```

`always`, `eventually`, `leads_to`, `!`, `&&`, `||` and `==>` build temporal formulas.
A predicate may also be of a step, a closure over a state and its successor. TLA+'s
`[]<><<HCnxt>>_hr`, that infinitely many steps are `HCnxt` steps that change `hr`, is:

```rust
fn always_tick() -> Temporal {
    always(eventually(fn(s: State, next: State) { s.hc_nxt(next) && next.hr != s.hr }))
}
```

Under `eventually`, a step counts only if it changes the state, as in TLA+'s `<<A>>_state`,
and `next.hr != s.hr` narrows that to `hr`. A step predicate needs `always` or `eventually`
around it.

Fairness says which actions must eventually happen:

```rust
model two_procs_live {
    type Proc = {a, b};
    init = State::init;
    next = State::next;
    fairness = [all p: Proc { weakly_fair(fn(s: State) { s.step(p) }) }];
    properties = [State::termination];
}
```

`weakly_fair(a)` and `strongly_fair(a)` are TLA+'s `WF` and `SF` of the action the closure
calls. A step counts if it changes the state, or, with `changes: fn(s: State) { (s.x, s.y) }`,
if it changes that view.

A fairness may be a property too, as TLA+'s `PROPERTY Liveness` checks `WF_vars(Do(p))`: a
model's `properties` may name a `fn liveness() -> Fairness`, and `weakly_fair(..)` and
`strongly_fair(..)` may be part of a temporal formula. There `weakly_fair(a)` is
`always(eventually(!enabled <a>)) || always(eventually(<a>))` and `strongly_fair(a)` is
`eventually(always(!enabled <a>)) || always(eventually(<a>))`, where `enabled <a>` is that
`a` has a step that counts, and `<a>` that a step is one.

### Models

```rust
model name {
    type Proc = {a, b, c};         // atoms for each abstract type
    const N = 3;                   // a value for each constant without one
    init = State::init;
    next = State::next;
    assumptions = [enough_procs];  // fn() -> Bool of the constants, checked first
    invariants = [State::safe, State::no_overflow];
    inductive = [State::inv1, State::inv2];  // inductive invariant for `spock prove` (RFD0009)
    step_properties = [State::x_grows];
    constraints = [State::bounded];          // states outside it are checked, not explored
    step_constraints = [State::fair_step];   // so are the successors of steps outside it
    properties = [State::termination];
    fairness = [weakly_fair(fn(s: State) { s.next() })];
    symmetry = [Proc];
    view = State::view;            // states with one view count as one (RFD0007; 0.18)
    deadlock = false;              // true by default
    terminal = State::is_done;     // states where stopping isn't a deadlock
    hidden = [State::lose];        // steps a system's traces don't log
    expect = ok;                   // what `spock check` expects (default: ok)
}
```

Assumptions are TLA+'s `ASSUME`: functions of the constants alone, each of which must be
true, checked in order before any state. A model with assumptions may leave out `init` and
`next`. It then has no states, and checks only its assumptions, as a TLA+ model of ASSUMEs
alone does, so it can't list invariants or properties either.

`symmetry` lists types of atoms that the model may rename: two states that differ by a
renaming count as one (RFD0007). Spock refuses a constant that a renaming changes, but,
as TLC, doesn't check that the spec treats the atoms alike. `choose` among several atoms
of such a type is one place it may not: `choose` answers the least atom, which a renaming
changes, so the model can check fewer states than it should, unnoticed, as in TLC.

`view` names a `fn(self) -> T`: two states with the same view count as one, and the first
found stands for both, as TLC's `VIEW` (RFD0007, checked since 0.18). It can make a model
with a counter or a history finite. The view must keep every field that the invariants,
the properties and the next steps read: a dropped field can hide a violation, which spock
doesn't detect. A model with a view can't have branching or past properties, and `--gpu` checks it
on the CPU.

`hidden` lists actions that `next` takes steps of but a system doesn't log, as a lost
message. When spock checks a trace of the system against the model, any number of their
steps may come between two lines (RFD0008). Checking the model ignores them.

`terminal` names a `fn(self) -> Bool` of valid terminal states when `deadlock` is true: a
state with no successor where it holds isn't a deadlock (and stutters forever for liveness),
while stopping anywhere else still is. It can't be set alongside `deadlock = false;`.

A model may start from another in the same file with `..base;` first:
`model bug { ..fixed; const CHECK = false; }` keeps `fixed`'s types, constants and
settings, and replaces any it sets itself.

`spock check spec.spock --model name` checks the models of that name; without `--model` it
checks every model in the file, and without a path every model under `./spec`. `--workers
N` sets one worker budget for the whole run (all cores by default), `--max-distinct N`
stops a model with an error after `N` distinct states, and `--max-memory SIZE` stops it with
`Out of available memory` (exit 150); a floor of free memory is always kept. `--json` prints a JSON line per model
(RFD0003), and stderr is JSON lines too. `spock check` grades each model against its `expect` (below) and exits 0 when
every model gives what it expects, 1 when one doesn't, 15 when an answer is incomplete, and
150 for an error. With `--ignore-expect` (not in `--help` since 0.18, but still accepted), the exit codes are TLC's: 0 when nothing is
violated, 10 a false assumption, 11 a deadlock, 12 an invariant, 13 a property, and 150 an
error in the spec or while checking it.

`spock trace spec.spock run.jsonl --model name` checks a trace of a system's run against the
model (RFD0008), as JSON lines or as `spock check` prints a behavior. It exits 0 when a
behavior of the model matches the trace, 14 when none does, and 150 for an error in the spec
or the trace.

`spock check [PATHS...]` (and bare `spock`) checks every model in the given `.spock` files
and directories in parallel, comparing each outcome against its `expect` setting (`ok` by
default, or `deadlock`, `assumption`, `invariant`, `step_property` or `property`, the last
four optionally naming one of the model's items, as `expect = invariant(State::safe);`).
`spock prove` grades the same way, so a 0 can come with an expected counterexample.
`spock test` did this before 0.14.0. Since 0.18 it runs `test name { .. }` blocks against
real code instead ([`testing-real-code.md`](testing-real-code.md)): on a spec with no `test`
block it prints ``no matching `test` blocks found`` and exits 0, so it checks no model.

## Coming from TLA+

`spock migrate Spec.tla Spec.cfg -o spec.spock` (0.18) translates a TLA+ module and its
`.cfg`, or a Quint `.qnt` file, into a `.spock` file with one model. It infers the types,
turns primed formulas and `UNCHANGED` into actions that return `Self { ..self, .. }`, and
leaves out a `TypeOK` that the field types already check (`--keep-typeok` keeps it). Check
the result with `spock check spec.spock --exact` and compare its distinct states and depth
with TLC's. Read the result before you build on it, and use the table below to write
spock by hand.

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
| `INSTANCE M WITH N <- N` | `use lib::m { const N = N; }` |
| a module parameter swapped per `.cfg` (one network spec, several fault models) | a `trait` with an `impl` for each, and a field `any Trait` ([`traits-and-composition.md`](traits-and-composition.md)) |
| `TypeOK` | the declared types, with ranges |
