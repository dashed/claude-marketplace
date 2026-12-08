# Runnable `.spock` Reference Examples

Curated, locally verified `.spock` specifications adapted from [leostera/spock](https://github.com/leostera/spock/tree/main/specs) (`MIT` license; `tcommit_unbounded.spock` adapted from `crates/spock/tests/prove.rs`, `MIT`).

Run the entire suite from this directory or repo root:

```sh
spock test --no-cache plugins/spock/skills/spock/references/examples
spock prove --no-cache plugins/spock/skills/spock/references/examples/tcommit_unbounded.spock
```

`tcommit_unbounded.spock` is a `spock prove` model, so it needs `z3` on `PATH` (`brew install z3`); without it, `spock test` reports that model as an error.

The specs use `exists` for "there is", so they need spock built from `main`; the 0.13.0 release rejects `exists`. On `main`, name the directory: bare `spock test` looks in `./spec`.

## Verified Inventory (`18/18` models pass with spock `main` at `888a5fd`, the same counts as `0.11.0`)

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
