# A counterexample under partial-order reduction

Found on 2026-12-11 with spock 0.16.0, built from upstream `main` at `fb6b99b`, while the
`spock` skill was updated for 0.16.0, and still there in 0.17.0 (re-checked 2026-12-12).
Reported as [leostera/spock#58](https://github.com/leostera/spock/issues/58), with a fix on
[`dashed/spock` `fix/por-counterexample-traces`](https://github.com/dashed/spock/commits/fix/por-counterexample-traces).

[`por_trace.spock`](por_trace.spock) has two counters, raised by independent actions
`inc_a` and `inc_b`, and an invariant that breaks when `a` reaches 2. The shortest behavior
that breaks it raises `a` twice. By default, `spock check` prints a 6-state behavior that
also raises `b` three times, and names every step `inc_a`, three of them steps that changed
only `b`. The `--json` report names them the same way. The header still says "a shortest
behavior":

```console
$ spock check --no-cache notes/spock/reductions/por_trace.spock
a shortest behavior to a state that violates it, 6 states:
  1  State::init
       a = 0
       b = 0
  2  State::inc_a
       b = 1
  3  State::inc_a
       b = 2
  4  State::inc_a
       b = 3
  5  State::inc_a
       a = 1
  6  State::inc_a
       a = 2
```

With `--exact` or `--no-por`, it prints the 3-state behavior, `init`, `inc_a`, `inc_a`.
`--no-coi` alone doesn't change it, so the partial-order reduction is the cause. The verdict
is right either way, and the model passes its `expect`.

`lost_update.spock` from the language guide and a map-indexed variant (`inc(L)`, `inc(R)`)
were not affected: the trace was shortest and named correctly. The case that fails has
actions without arguments, each writing its own field.

Until it's fixed, the `spock` skill says to check a counterexample again with `--exact`
before reading, rendering or reporting it.
