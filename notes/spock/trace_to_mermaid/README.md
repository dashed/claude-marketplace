# trace_to_mermaid.py

`plugins/spock/skills/spock/scripts/trace_to_mermaid.py` draws one spock counterexample, CTI
or trace as a Mermaid `stateDiagram-v2`. The diagrams study
([`../diagrams/README.md`](../diagrams/README.md), proposal P1) found three flaws in it, and
a check of its output with Mermaid found a fourth. Fixed in spock skill 1.2.4.

| Flaw | Fix |
|---|---|
| A liveness lasso colored its last state `breaks`, as if that state broke the rule. The rule breaks because the loop repeats forever. | Every state in the loop gets the `repeats` class (statechart's dashed border), and the note says `goes back to Init and repeats forever, so it breaks property …`, or `repeats here forever, …` for a state that stutters. |
| The script never read `unchecked`, so a rule the run skipped went unsaid. | The last state's note adds `this run did not check all of …`, spock's own words. |
| `--diff-only` printed a whole map when one entry changed. | Only the entries that changed: `status[w1] = Busy(0)`, as spock's text output writes them, and `m[k] = (removed)`. |
| A colon in an arrow's label or a note stops Mermaid 10 and 11 from parsing the chart. Every deadlock (`deadlock: no enabled action`), every `differs` divergence and every action with a map or struct argument gave a chart that failed. | The colon is written as `#58;`, as statechart does since 1.5.7. |

## The `--diff-only` rule

spock's JSON writes a map as a list of `[key, value]` pairs, and a sequence or set of pairs the
same way, so the script can't tell them apart. It prints entries only when replaying them on the
value before gives the new value exactly: a changed entry in its place, a removed one dropped,
a new one at the end. Otherwise it prints the whole value. That covers a reordered sequence of
pairs, which changes no entry, and a new map key that sorts ahead of old ones.

[`diff_only.spock`](diff_only.spock) checks the rule over every list of up to three pairs. Its
invariant is that a reader who replays each box's lines has the real value, order included:

```console
$ spock test --no-cache notes/spock/trace_to_mermaid
ok    notes/spock/trace_to_mermaid/diff_only.spock fixed (596 distinct, 0.09 s)
ok    notes/spock/trace_to_mermaid/diff_only.spock bug_no_replay_guard (invariant(State::reader_rebuilds_value), 0.02 s)
ok    notes/spock/trace_to_mermaid/diff_only.spock bug_no_removed_lines (invariant(State::reader_rebuilds_value), 0.03 s)
ok    notes/spock/trace_to_mermaid/diff_only.spock witness_entries (invariant(State::never_entries), 0.02 s)
```

`bug_no_replay_guard` is the first draft of the fix, which printed entries for any two lists of
pairs. spock's shortest behavior is `[(0, 0)]`, then `[(1, 0), (0, 0)]`: the box prints
`q[1] = 0`, and the reader puts it at the end. `test_diff_only_lines_rebuild_every_value`
replays the script's own lines on the same values, and fails on both bug variants with the same
shortest pairs.

## Real reports

`tests/fixtures/spock/` holds seven reports from spock 0.11.0 and the spec that makes them
(`queue.spock`, whose header has the commands): a lasso, an invariant break with a rule left
unchecked, a deadlock, a map argument, a reordered sequence of pairs, and a matching and a
diverging trace. Before the fix, 3 of them gave charts that Mermaid 11.12 can't parse. Reports
from `--symbolic` and from a failing `spock prove` need `z3`, which wasn't installed, so the
tests use hand-written ones for those. Since spock 1.3.0, `tests/fixtures/spock/main/` adds
reports from spock `main` (`888a5fd`), with real `prove` and `--symbolic` ones made with `z3`.
