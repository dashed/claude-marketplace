# Drawing diagrams for spock specs

How should we draw a Mermaid statechart of a `.spock` spec, the way `statechart` draws one for
a TLA+ spec? Six proposals were prototyped and measured on the same five benchmarks, with the
same views and the same chart format, so their charts could be compared directly.

Run on 2026-12-03 with spock 0.11.0 (the graph export patch applies to spock `3f3ee09`) and
everystate 0.4.6. Timings are rough: the prototypes ran side by side on a 10-core Mac whose
load average often passed 50.

On 2026-12-08 the bench specs and `probe_chart.py` moved to spock `main` (`888a5fd`), which
rejects a Boolean `any`: they write `exists`, and `probe_chart.py` copies the files a spec uses
instead of linking them, as `main` refuses a `use` through a link that leads out of the
directory. P6 then gave the same charts in the same number of runs on B1–B5, in both modes, and
P2 the same chart on B1. In `probe_example.spock`, `probe_take` breaks its step property on
purpose (the break is the arrow), and spock rejects `three_workers`, which has symmetry over
`Worker` and names the atom `W1`; 0.11.0 rejects it too.

## Answer

1. **Full charts come from a state-graph export in spock (P3).** One run gives every state,
   every step with its action, and the rules each state breaks. Propose it upstream; the patch
   is in [`prototypes/graph-dump.patch`](prototypes/graph-dump.patch).
2. **Until spock has an export, probes give the same charts with stock spock (P6).** The cost
   follows the size of the chart, not of the model.
3. **Either way, `statechart --engine spock` needs a shared front end** that reads
   `spock check --json` and runs one check per rule for bug paths and liveness lassos (the
   reusable part of P2). Neither P3 nor P6 gives lassos on its own.
4. Keep `trace_to_mermaid.py` (P1) for single traces, and TLA+ twins (P4) only as an
   independent check where a twin already exists. Don't build a static translator (P5).

## The proposals

| Id | Proposal | Chart |
|---|---|---|
| P1 | `plugins/spock/skills/spock/scripts/trace_to_mermaid.py` (exists) | one counterexample or trace, raw field values |
| P2 | `statechart --engine spock`, paths mode: one generated model per rule, witnesses as `!pred` invariants, lassos from `back_to` | bug, witness and lasso paths, through a Python view |
| P3 | a graph export from spock (`spock check --dump-graph FILE`, local patch) plus a statechart reader | the full chart |
| P4 | statechart with everystate on a TLA+ twin of the spec | the full chart of the twin |
| P5 | a static translator that reads guards and updates from the `.spock` source | an unchecked chart |
| P6 | probes: each candidate chart state, arrow and mark is a generated spock invariant or step property, using `steps_to(self.a(..), next)` for arrows | the full chart |

## Benchmarks

| Id | Spec | Model | Distinct states | View (the chart state) |
|---|---|---|---|---|
| B1 | [`bench/jobs.spock`](bench/jobs.spock) (the spock skill's example) | `finishes` | 44 | w1's status: `Idle` or `Busy` |
| B2 | `plugins/spock/skills/spock/references/examples/tcommit.spock` | `three_rms` | 34 | `rm_state[r1]` |
| B3 | `.../examples/two_phase.spock` | `three_rms` | 288 | `TM:<Init/Committed/Aborted>/r1:<RMState>` |
| B4 | `.../examples/disruptor_spmc.spock` | `spmc` | 8,496 | `writer_pc[w]` |
| B5 | `.../examples/paxos.spock` | `three_ballots` | 185,369 | `phase1a.len()` |

Each approach wrote `charts/<approach>/<Bn>.chart.json`: the chart states, the initial
ones, the distinct `[from, action, to]` arrows over steps that change the state, the marks
where it can compute them, and the number of runs.

## Results

**The full-chart approaches agree exactly.** On B1–B5, the export (P3), the probes (P6, both
modes) and the TLA+ twins (P4, with TLA+ action names mapped to spock's) give the same chart
states and the same arrows. For B2 and B3 the export's raw graph also equals everystate's
`-dump dot,actionlabels` of the twin, state for state and step for step. Random walks through
every dump pass the unpatched `spock trace`.

| | B1 | B2 | B3 | B4 | B5 |
|---|---|---|---|---|---|
| Chart (states / arrows) | 2 / 6 | 4 / 11 | 8 / 31 | 2 / 6 | 4 / 12 |
| P3 export | same, 1 run | same, 1 run | same, 1 run | same, 1 run | same, 1 run |
| P6 probes, default / cover runs | same, 14 / 8 | same, 27 / 13 | same, 64 / 33 | same, 15 / 8 | same, 26 / 14 |
| P4 twin | same | same | same | same | same |
| P5 static, arrows that can't happen | 0 | 1 | 53, and 4 unreachable states | 0 | 2 |
| P2 paths, arrows shown (one witness) | 2 of 6 | 4 of 11 | 6 of 31 | 4 of 6 | 4 of 12 |

| Criterion | P3 export | P6 probes | P4 twin | P2 paths | P5 static |
|---|---|---|---|---|---|
| Faithful | exact | exact, marks included | exact while the twin is current | no false behavior; at most a third of the arrows; wrong marks | misses nothing; 37–100% of its arrows real |
| Marks | every rule from one run | yes | yes | wrong | none |
| Liveness lassos | one extra check per property | none | yes | yes | none |
| B5 cost | 2.4 s, 233 MB of JSON lines | 14 runs, 2.2 s (cover) | 3 runs, 376 s | 2 runs, about 0.5 s | 0 runs |
| Build | patch +591/−39 (done); 350–550 lines in statechart | about 600 lines in statechart | none for an existing twin | about 470 lines | 3,000–4,000 lines |
| View | Python only | spock, plus a Python twin in cover mode | Python over TLA+ names | Python | spock |
| Upstream change | yes | no | no | no | no |
| Main risk | upstream may decline; no symmetry or GPU | source-reading heuristics; turns symmetry off for a view that names an atom | silent drift | marks claim too much | language churn |

## Findings per proposal

**P3, graph export** ([`prototypes/graph-dump.patch`](prototypes/graph-dump.patch),
[`prototypes/graph.py`](prototypes/graph.py) streams and projects a dump).
- The patch adds `spock check --dump-graph FILE`: JSON lines with one line per state
  (number, initial, fields in `--json` encoding, rules it breaks) and one per step (from, to,
  action, args, step properties it breaks). It keeps exploring past violations, keeps states
  past a constraint (flagged `outside`), and refuses `--gpu` and symmetry.
- It touches `spock_engine`, `spock_report` and the CLI, adds no dependency and changes no
  answer of plain `spock check`: 216 models give identical `--json`, and 256 tests pass.
- B1–B4 dump in about a check's time. B5 takes 2.4 s against 0.39 s, because the pass that
  names each step's action runs on one thread. Readers must stream: loading B5 whole in Python
  took 4.9 GB.
- The engine's existing step recording keeps only from/to pairs. On B3 two actions make the
  same step, so naming steps afterwards would drop 1 of 31 arrows; the patch reads the action
  where the step is emitted.

**P6, probes** ([`prototypes/probe_chart.py`](prototypes/probe_chart.py), views in
[`views/probes/`](views/probes/)).
- Each run confirms one candidate, because spock stops at the first violation, and gives its
  shortest witness. A run that finds nothing explores the whole model and rules out every
  candidate left.
- Cover mode carries one "already known" probe per kind of fact, so each run adds a fact and
  only the last run explores everything. It needs the view twice, in spock and in Python; if
  the two disagree, a fact repeats and the script stops.
- Cost follows the chart: with a fixed chart, 44 states took 0.72 s and 261,536 took 1.54 s.
  Each run costs 25–50 ms to start and compile. A non-recursive view is copied into every probe
  (448 B3 probes in one model took 197 s), so the view is written as a recursive function and
  probes go in batches.
- `steps_to` on a dispatcher matches steps that spock names after an inner action, so probes
  subtract the steps of the actions they tail-call. Arguments are bound as `next` binds them,
  which avoids infinite parameter types and arguments `next` never passes.
- A view that names an atom forces `symmetry = []` (three_workers grows from 80 to 304 states).
  Liveness and `refines` are dropped from probes, because they make each run 4–5 times slower.

**P4, TLA+ twin** ([`twin/`](twin/)).
- 61 of spock's 180 ported pairs fit the 500-state chart budget, and statechart drew 55 of
  them; 83 more fit with a coarse view and `--chart-budget`. A spec written in spock first has
  no twin, and the hand-written B1 twin is 50 lines against about 55 of spock.
- Drift is silent ([`twin/drift-results.json`](twin/drift-results.json)). Removing one guard
  from jobs.spock left the stale twin at 44 states with the rule holding, against 92 states and
  a broken rule. Adding one action kept the distinct states, depth and verdict, so spock's
  oracle parity rule passes the pair while the twin's chart lacks 2 of 8 arrows.
- A spock-to-TLA+ translator would be 1,500–3,000 lines against a Rust Debug-text IR that
  changed 17 times in five days.

**P5, static translator** (charts only; the prototype isn't kept).
- On 37 views from 31 corpus specs it found every real arrow, but only 67.5% of its arrows
  were real, and 57 of 126 specs had no view it could read. B3 reads its two fields
  independently, so 4 of its 12 product states can't be reached.
- A loop of counterexamples beats it as a source of candidates for P6: one step property per
  action says "every step lies on an arrow of the chart", and each violation adds one real
  arrow. From an empty chart it finds the exact chart in arrows + 1 runs (7, 12, 32, 7, 13 on
  B1–B5). P6's cover mode is that loop plus chart states and marks.

**P2, paths mode** ([`prototypes/path_chart.py`](prototypes/path_chart.py), views in
[`views/paths/`](views/paths/)).
- One run reports one broken rule, and `unchecked` lists only skipped temporal properties, so
  the prototype reruns without each reported rule. That found 2 broken rules where one run
  showed 1, and 3 in a paxos bug variant.
- No path chart drew false behavior, but bug paths alone show none of B3's 8 chart states, and
  one witness per chart state still shows only 10 of 31 arrows. Its marks were wrong in every
  bug case, the same flaw statechart's TLC paths mode had (fixed in statechart 1.5.6).
- About 380 of its estimated 470 lines (the CLI, the JSON reader, the model generator, the
  per-rule loop, witnesses and wording) are what P3 or P6 would reuse.

## Side findings

- **A range-type violation hides every other rule.** spock always checks declared ranges
  first, no model setting turns that off, and `unchecked` stays empty for the rules it hid.
- **A refinement failure is reported as a step property** named `refines A via F`.
- **statechart overclaimed `breaks`** in charts that don't draw every state: paths mode, a
  stopped drawing run, and a full chart under a CONSTRAINT with a merging view. Fixed in
  statechart 1.5.6; the model is `notes/statechart/spock/marks.spock`.

## Files

| Path | What |
|---|---|
| [`bench/`](bench/) | `jobs.spock` (B1) and `probe_example.spock` (the arrow probe pattern) |
| [`prototypes/graph-dump.patch`](prototypes/graph-dump.patch) | P3 patch against spock `3f3ee09` |
| [`prototypes/graph.py`](prototypes/graph.py) | validates a dump and projects it through a view, streaming |
| [`prototypes/probe_chart.py`](prototypes/probe_chart.py) | P6 prototype (standard library only) |
| [`prototypes/path_chart.py`](prototypes/path_chart.py) | P2 prototype (standard library only) |
| [`views/`](views/) | the canonical views: spock expressions and words for P6, Python for P2 |
| [`twin/`](twin/) | the hand-written B1 twin and the drift results |
| [`charts/`](charts/) | every approach's chart for B1–B5 |

Re-run P6 on B2 from the repository root:

```sh
python3 notes/spock/diagrams/prototypes/probe_chart.py \
  plugins/spock/skills/spock/references/examples/tcommit.spock --model three_rms \
  --view "$(cat notes/spock/diagrams/views/probes/B2.view)" --view-type RMState \
  --words "$(cat notes/spock/diagrams/views/probes/B2.words.json)" \
  --cover --view-py notes/spock/diagrams/views/probes/B2.py --out /tmp/B2.chart.json
```
