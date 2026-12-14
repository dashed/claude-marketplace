# Runnable `.spock` Reference Examples

Curated, locally verified `.spock` specifications adapted from [leostera/spock](https://github.com/leostera/spock/tree/main/specs) (`MIT` license; `tcommit_unbounded.spock` adapted from `crates/spock/tests/prove.rs`, `MIT`). `store.spock`, `acked_writes.spock` and `acked_writes_liar.spock` were written for this skill, after the trait specs in upstream `bench/traits/` and `crates/spock/tests/generics.rs`.

Run the entire suite from this directory or repo root:

```sh
spock check --no-cache plugins/spock/skills/spock/references/examples
spock prove --no-cache plugins/spock/skills/spock/references/examples/tcommit_unbounded.spock
```

`tcommit_unbounded.spock` is a `spock prove` model, so it needs `z3` on `PATH` (`brew install z3`); without it, `spock check` reports that model as an error.

The specs need spock 0.17.0 or 0.18.0: they use `exists` (0.14), `::` module paths and traits (0.16), and `fn(..) { .. }` closures (0.17). Name the directory: bare `spock` looks in `./spec`. `store.spock` has no models, so a directory run skips it. Use `spock check`, not `spock test`: since 0.18 `spock test` runs `test` blocks, and these files have none, so it prints ``no matching `test` blocks found``, exits 0 and checks nothing.

`spock fmt --check` would rewrite 11 of the 14 files (one variant per line, struct literals on several lines). Their layout is older than the formatter, and 0.17.0 and 0.18.0 format them the same; upstream's `examples/` is in the same state (13 of 23 files). A reformatted copy checks with the same counts. `spock lint` finds no warning in the 22 models. Its 27 notes suggest a `symmetry` where a model has none, say that `paxos.spock`'s `one_acceptor` has a `symmetry` over types of one atom, which merges nothing, that each half of `write`'s guard in `acked_writes.spock` never refuses alone, and that the model with the `Mem` store never takes the `Lost` arm.

## Verified Inventory (`23/23` models pass with spock 0.18.0, the `v0.18.0` tag. The first 22 have the same outcomes, counts and depths as on 0.17.0, with or without `--exact`, and the same counts as on 0.16.0; the first 18 have the same counts as on `0.11.0`, with or without `--exact`)

| Spec | Models & verified result | What it demonstrates |
|---|---|---|
| [`tcommit.spock`](tcommit.spock) | `three_rms`: `34` distinct states | Abstract transaction commit with `Map<RM, RMState>` and universal quantifiers |
| [`tcommit_unbounded.spock`](tcommit_unbounded.spock) | `unbounded`: `proved 38/38 obligations` (`spock prove`) | Unbound `type RM;` & `const N: Int;`, `assumptions`, `inductive = [State::ind_inv]` |
| [`two_phase.spock`](two_phase.spock) | `three_rms`: `288` distinct states | Coordinator + participant protocol with payloaded variant messages |
| [`simple_allocator.spock`](simple_allocator.spock) | `three_clients`: `400` distinct states | Resource allocator with `Set<Resource>`, `fairness = State::fairness`, `leads_to` |
| [`scheduling_allocator.spock`](scheduling_allocator.spock) | `three_clients`, `refinement`: `1,690` distinct states | Cross-file `use simple_allocator`, schedule ordering, `refines = [simple_allocator::main via ...]` |
| [`sync_termination_detection.spock`](sync_termination_detection.spock) | `seven`: `129` distinct states | `0..N` range types, `assumptions`, `weakly_fair`, `leads_to` |
| [`ewd840.spock`](ewd840.spock) | `ring_of_3` (`302`), `json` (`1,566`) | `use sync_termination_detection`, model inheritance (`..ring_of_3;`), `refines` |
| [`consensus.spock`](consensus.spock) | `inductive`, `three_values`, `live`: `4` distinct states each | Minimal consensus spec checking inductive invariant + liveness |
| [`voting.spock`](voting.spock) | `three_acceptors` (`77`), `three_ballots` (`6,752`) | Quorum predicates, `symmetry = [Acceptor, Value]`, `refines = [consensus::main via ...]` |
| [`paxos.spock`](paxos.spock) | `one_acceptor` (`25`), `three_acceptors` (`3,921`), `three_ballots` (`185,369`) | 3-layer refinement tower (`paxos` → `voting` → `consensus`) + symmetry reduction |
| [`disruptor_spmc.spock`](disruptor_spmc.spock) | `spmc`: `8,496` distinct states | Lock-free LMAX SPMC ring buffer with slot indices, lap counters, and fairness |
| [`store.spock`](store.spock) | a library, no models | `trait Store<K, V>` with `self` / `&self` / `spec fn`, and generic implementations `Mem`, `Lossy` and `Liar` |
| [`acked_writes.spock`](acked_writes.spock) | `every_store[..=Mem]` (`9`), `every_store[..=Lossy]` (`9`), `lossy` (`9`) | `any Store<Key, Val>`, selective `use store::{..}`, one model per imported implementation, a pinned implementation, `match` on a returned `Ack` |
| [`acked_writes_liar.spock`](acked_writes_liar.spock) | `liar`: `expect = invariant(..)`, broken in `2` states | A bug implementation kept in its own file, reusing `acked_writes::State` |
| [`testing/pool.spock`](testing/pool.spock) (0.18) | `two_slots`: `3` distinct states; `spock test testing/pool.spock` passes its eight `test` blocks once the WASI guest is built (`mkdir -p build && rustc --edition 2024 --target wasm32-wasip1 -O wasm/pool.rs -o build/pool.wasm`, from `testing/`), or six with `--runtime python` | A two-slot pool with `test` blocks: a `mode = drive` Python driver, a Python `mode = dst` simulation with crashes and duplicated requests, a WASI guest, bug variants that `expect = diverges`, and a bug that passes until `disabled_every` probes it ([`testing-real-code.md`](../testing-real-code.md)) |
