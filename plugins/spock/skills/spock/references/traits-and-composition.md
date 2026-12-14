# Composing Specs: Traits, Generics, Linearity, and Imports

Spock (since 0.16.0) lets a spec name a part of the system by what it can do, a `trait`, and
check the rest of the spec against each implementation of it: a store that keeps every write,
one that may lose a write, a network that drops or duplicates a message. Every claim here was
checked with spock 0.16.0 (`main` at `fb6b99b`), and again with the `v0.17.0` and `v0.18.0`
tags (traits didn't change in 0.18), and the examples are in [`examples/`](examples/): `store.spock`, `acked_writes.spock` and
`acked_writes_liar.spock`.

Contents: a trait and its implementations · holding one in the state (`any Trait`) · the
rules that keep a trait honest · models: every implementation, or one · generics · helper
actions that return values · imports · traces, JSON and other commands · mistakes

## A Trait and Its Implementations

```rust
// store.spock: a library, with no models
type Ack = | Stored | Lost

trait Store<K, V> {
    action init() -> Self;
    action put(self, k: K, v: V) -> (Self, Ack);   // consumes the store, returns the next one
    fn get(&self, k: K) -> Option<V>;              // borrows it: reads, changes nothing
    spec fn holds(&self, k: K, v: V) -> Bool;      // for invariants and properties only
}

struct Lossy<K, V> { data: Map<K, V> }

impl<K, V> Store<K, V> for Lossy<K, V> {
    action init() -> Self { Lossy { data: {} } }
    action put(self, k: K, v: V) -> (Self, Ack) {
        any {
            (Lossy { data: self.data.update(k, v) }, Stored),
            (self, Lost),
        }
    }
    fn get(&self, k: K) -> Option<V> {
        if k in self.data.keys() { Some(self.data[k]) } else { None }
    }
    spec fn holds(&self, k: K, v: V) -> Bool { k in self.data.keys() && self.data[k] == v }
}
```

- A trait lists `action`s, `fn`s and `spec fn`s, each with its signature and no body.
  `impl Trait for Struct { .. }` gives every one a body.
- `self` **consumes** the value: an action that takes `self` returns the next one, here in a
  tuple with an `Ack`. `&self` **borrows** it: a `fn` that reads and changes nothing.
- A `spec fn` is for invariants and properties, which may look inside an implementation
  through it. An action that calls one is an error:
  `` `Store<Key, 0..=1>::holds` is a `spec fn` and cannot be called in an action ``.
- An action of an implementation is a step like any other: `any { .. }` in it gives a
  successor for each arm, so `Lossy` keeps the write or loses it.

## Holding One in the State (`any Trait`)

```rust
// acked_writes.spock
use store::{Store, Mem, Lossy, Ack};

type Key = | K1 | K2
type Val = 0..=1;

struct State {
    store: any Store<Key, Val>,      // some implementation of Store, which a model picks
    acked: Map<Key, Val>,
}

impl State {
    action init() -> State {
        let store = Store::<Key, Val>::init();
        State { store, acked: {} }
    }

    action write(self, k: Key, v: Val) -> State {
        require self.store.get(k) == None && !(k in self.acked.keys());
        let (store, ack) = self.store.put(k, v);
        match ack {
            Ack::Stored => Self { ..self, store, acked: self.acked.update(k, v) },
            Ack::Lost => Self { ..self, store },
        }
    }

    fn acked_held(self) -> Bool {
        all k in self.acked.keys() { self.store.holds(k, self.acked[k]) }
    }
}
```

`Store::<Key, Val>::init()` names the trait's action; the model decides which
implementation's `init` it is. The `::<..>` is needed: nothing infers a type argument.

## The Rules That Keep a Trait Honest

The compiler checks these, so a spec can't model a store that its code couldn't have:

| Mistake | Error |
|---|---|
| Reading an implementation's field through `any Trait`: `self.store.data[k]` | `` `any store::Store<Key, 0..=1>` is opaque; its fields cannot be read directly `` |
| Using the store after `put` consumed it: `store: self.store` | ``use of moved value `self.store` `` |
| Dropping the new store: `Ack::Lost => Self { ..self }` keeps the old one | ``use of moved value `self.store` `` (`..self` reads it) |
| A `require` after a call that consumed the store | ``cannot guard with `require` after consuming trait action `..::put`; handle its result explicitly with `match` or `if` `` |
| Calling a `spec fn` in an action | `` `..::holds` is a `spec fn` and cannot be called in an action `` |

The last rule but one matters most. In TLA+, a guard after a call can throw away the steps
where the call failed, so a spec "handles" `Lost` by never taking it. Spock refuses that
`require`: every result of the call becomes a successor, and the spec must say what each one
does. Put guards before the call, as `write` does.

## Models: Every Implementation, or One

```rust
// No implementation named: one model for each implementation the file imports.
model every_store {
    init = State::init;
    next = State::next;
    invariants = [State::acked_held];
    deadlock = false;
}

// One implementation, named.
model lossy {
    ..every_store;
    type Store<Key, Val> = Lossy;
}
```

```console
$ spock check acked_writes.spock
every_store[store::Store<Key, Val>=store::Mem]: ok, 9 distinct states, depth 3 (13 generated in 0.03 s)
every_store[store::Store<Key, Val>=store::Lossy]: ok, 9 distinct states, depth 3 (25 generated in 0.02 s)
lossy: ok, 9 distinct states, depth 3 (25 generated in 0.02 s)
```

- A model that names no implementation becomes one model for each implementation **the file
  being checked imports**, named `model[Trait<..>=Impl]`. `store.spock` also defines `Liar`,
  which `acked_writes.spock` doesn't import, so no model checks it.
- `--model every_store` selects all of its models, and `--filter Lossy` matches the part in
  brackets. Each gets the model's `expect`.
- Name the implementation with `type Store<Key, Val> = Lossy;`, as `lossy` does. From
  another file, name the trait through the module: `type app::Store<app::Key, app::Val> = Liar;`.
- **Keep a bug implementation out of the models that expect `ok`.** Every model of a file
  that names no implementation is checked against every implementation the file imports, a
  broken one too. Put the bug model in its own file that imports only the broken one, and
  name it there, as `acked_writes_liar.spock` does:

```rust
// acked_writes_liar.spock
use acked_writes as app;
use store::Liar;

model liar {
    type app::Store<app::Key, app::Val> = Liar;
    init = app::State::init;
    next = app::State::next;
    invariants = [app::State::acked_held];
    deadlock = false;
    expect = invariant(app::State::acked_held);
}
```

  Reusing `app::State` needs `acked_writes.spock` to leave no type or constant for a model
  to give: a model can give atoms only to its own file's abstract types
  (`only a local abstract type can be given atoms`). That is why `Key` is a variant there.
- **Make sure each check can fail.** With `Ack::Lost` also recording the write in `acked`,
  the `Lossy` models break `acked_held`, and the `Mem` model still passes. One store that
  never fails would have hidden the bug; a lossy one found it.

## Generics

`type`, `struct`, `trait` and `impl` take type parameters: `type Res<T, E> = | Ok(T) | Err(E)`,
`struct Mem<K, V> { .. }`, `trait Store<K, V> { .. }`,
`impl<K, V> Store<K, V> for Mem<K, V> { .. }`, and a field `any Store<Key, Val>`.

- Every use is made concrete before checking. A trait's action takes its type arguments
  from `::<..>` or from the type expected where it stands: `Store::<Key, Val>::init()`, or
  `let s: any Store<Key, Val> = Store::init();`. A bare `let s = Store::init();` is refused
  (`there's no function Store::init`). Since 0.17 a constructor infers its own from the
  expected type, so `r: Res<Int, Bad>` takes `Res::Ok(1)`, as it does `Res::<Int, Bad>::Ok(1)`.
- Since 0.17 a top-level `fn` takes type parameters of its own, inferred from its arguments:
  `fn first<T>(s: Seq<T>, d: T) -> T`, called as `first(q, 0)` or `first::<Int>(q, 0)`.
  A method of an `impl` or an action with its own (`fn first<T>(self, ..)`,
  `action pick<T>(self, ..)`) parses but fails to check: ``there's no type T``. In 0.16 a
  `fn` with one was a parse error. Put the parameter on the `impl` or the trait instead.
- Generics and traits cost nothing at run time. The compiler turns an `any Trait` field into
  the fields of its implementation, so the CPU and GPU checkers, the reductions and the SMT
  prover see the same state as a spec written without them. `spock check --symbolic` works
  on generic traits.

## Helper Actions That Return Values

A model's `init` and `next` return the state. Any other action may return any type, and a
caller binds what it returns with a pattern, a step for each value:

```rust
action coin() -> Bool { any { true, false } }

action flip(self) -> State {
    let h = State::coin();               // two successors: h is true, and h is false
    Self { ..self, heads: h }
}

action send(self, m: Msg) -> (Self, Ack) { .. }
let (next, ack) = self.send(m);          // a tuple, taken apart
```

## Imports

Every `use` is read from one source root: the nearest directory named `spec` above the
file checked, else that file's directory, or `--root DIR`. Module paths use `::`.

| Import | Brings in |
|---|---|
| `use lib::db;` | the module, as `db::Thing` |
| `use lib::db as d;` | the module, as `d::Thing` |
| `use lib::db { type T = T; const N = N; }` | the module with its abstract types and constants given (TLA+'s `INSTANCE .. WITH`) |
| `use lib::db::Mem;` | one item, as `Mem` |
| `use lib::db::{Db, Mem as M};` | several items, one renamed |
| `use lib::db::*;` | every item |

- Importing an implementation's struct turns on its `impl`, for the models of the file.
  That is how a file chooses which implementations its models are checked against.
- Two modules may import the same module (a diamond); a module without givens is read once
  and shared.
- `use lib/db;` is the 0.14 and 0.15 spelling, and now an error:
  ``a module path separates its names with `::`, not `/`: write `use lib::a;` ``. A leading
  `::` or `/`, `..`, a link out of the root and a cycle are errors too.

## Traces, JSON, and Other Commands

- **Report JSON**: an `any Trait` field is written as the implementation's own struct, as in
  `{"store": {"data": []}, "acked": []}`, with no name of the implementation. An action from
  another module has its module in its name: `"acked_writes::State::write"`.
- **`spock trace`** needs one implementation. `--model every_store` is refused with
  ``trait store::Store<Key, 0..=1> has multiple implementations; choose one with `--model ..` ``;
  pass the whole bracketed name, `--model 'every_store[store::Store<Key, Val>=store::Mem]'`,
  or a model that names one (`--model lossy`).
- **`spock x types`** (`spock types` before 0.18) writes a TypeScript type for the implementation the model names, as `Spock_store__Lossy_Key__0___1_` for `--model lossy`.
- **Formatting**: `spock fmt` puts `any k: Key, v: Val { .. }` on several awkward lines;
  `any k: Key { any v: Val { .. } }` formats cleanly.

## Mistakes to Avoid

- **A bug implementation in a file whose models expect `ok`.** It turns every model that
  names no implementation into one more failing model. Give the bug model its own file.
- **One honest implementation.** A spec checked only against a store that never fails says
  nothing about failures. Check it against a lossy one, and see the check fail on a mutant.
- **A `require` after a call that consumed a value.** It is refused; guard before the call,
  and `match` on the result after it.
- **Type parameters on a `fn` or an `action`.** Put them on an `impl` or a trait.
- **`--model NAME` for `spock trace` on a model that names no implementation.** Pick one.
