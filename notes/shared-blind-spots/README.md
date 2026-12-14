# Shared Blind Spots in a Model and a Test Generator

A worked example for [issue #9](https://github.com/dashed/claude-marketplace/issues/9). A
merge queue lost waiting requests although its formal models and its generated tests all
passed. The model and the test generator both changed several of the provider's fields in one
step, so neither had a state between those changes, and the adapter's bug was in those states.
A second gap let the scheduler leave a seat idle. The example is reduced, and needs no access
to the original application.

What this taught is now in two skills: "Facts, Decisions, and the Generator's Blind Spots" in
spock's [`references/effective-specs-and-proofs.md`](../../plugins/spock/skills/spock/references/effective-specs-and-proofs.md),
and "Independently Published Fields and the Adapter's View" in statechart's
[`references/effective-tla-specs.md`](../../plugins/statechart/skills/statechart/references/effective-tla-specs.md).

## Run It

```sh
python3 check.py
```

It needs spock 0.18 and everystate on `PATH` (checked with spock 0.18.0 and everystate 0.4.6
on 2026-12-14), runs every check below in about 2 seconds, and exits 1 if any result differs
from the expected one. It rewrites `traces/` with the traces of the hand-written runs, so each
can be checked by hand, for example
`spock trace check ticket.spock --model fixed traces/parent_merge-old.spock.jsonl`.

| File | What it is |
|---|---|
| [`ticket.spock`](ticket.spock), [`Ticket.tla`](Ticket.tla) + `Ticket*.cfg` | The same model twice: a child change waits for its parent, the provider publishes each fact on its own, and the adapter's polls are the decisions under test |
| [`seats.spock`](seats.spock) | Two seats and three requests: the scheduler's admit or idle is the decision under test |
| [`adapter.py`](adapter.py) | The code under test: a fake provider, and the adapter before (`OldAdapter`) and after the fix |
| [`scheduler.py`](scheduler.py) | The code under test: a classifier and a scheduler, corrected and in three defective variants |
| [`oracle.py`](oracle.py) | The facts behind `seats.spock`, found without the classifier: compose both orders of two changes and rebuild the generated index |
| [`harness.py`](harness.py) | Runs the code on a schedule, names each poll after the facts it saw, writes traces for both tools, and holds the old generator |
| [`driver.py`](driver.py) | The `spock test` driver: spock picks every step |
| [`sequences.json`](sequences.json), [`scenarios.json`](scenarios.json) | Hand-written runs: the two orders the provider was seen to publish in, and the scheduler's cases |
| [`witnesses.json`](witnesses.json) | statechart's shortest paths to the two in-between states the generator missed |

## The Model: Facts and Decisions

The model separates what the adapter is told from what it decides. The provider writes the
facts, one field per step: the parent's status, the branch the child targets, the child's head
commit and the tip it is built on, the commit a review covers, Main's tip, and whether the
author withdrew. A new head can come at any time after the parent merges: a rebase, or an
amend while the review is pending. Only the adapter's `poll` writes the decisions: the ticket and the commit the
wait is bound to.

Each poll is named after the situation that the facts put it in (`poll_mid_rebase`,
`poll_review_pending`, `poll_base_stale`, `poll_ready`, ..), never after what the adapter
decided. The harness names it from the snapshot it hands the adapter. So the actions a run
covers say which in-between states its polls saw, and a coverage gate can count them.

The rules: the queue never loses a live request (`live_request_kept`), admission needs a
review of the current head built on Main's current tip (`admits_reviewed_current`), and a live
request is eventually admitted or withdrawn (`decided`, under fairness). Each has a mutation
that breaks it: `drops_mid_rebase` and `ends_on_any_change` are the old adapter's two defects,
and `never_admits` refuses every request that is ready. spock and everystate agree on every
model: 1,721 distinct states for the fixed adapter, 655 for the progress model, and each
defect breaks `live_request_kept` in a 3-state behavior (the parent merges, then a poll).

## Results

### 1. The two sequences fail on the old adapter and pass on the fixed one, in both tools

| Sequence ([`sequences.json`](sequences.json)) | Old adapter | Fixed adapter |
|---|---|---|
| The parent merges, the child still reports its old base and head, then the provider publishes the rebased child | spock `14`, everystate `20`: the poll after the merge deletes the ticket | `0`, `0` |
| The child is rebased, its fresh review is pending, an unrelated commit moves Main, then the review arrives | `14`, `20`: the poll after Main moved ends the wait | `0`, `0`: the wait stays with the child, and the stale base is rebased before admission |

### 2. A generator that publishes the fields together conforms, and still misses two states

The old generator ([`harness.atomic_schedule`](harness.py)) publishes the parent's merge and
the rebased child at once, with no poll between, and the review always lands before anything
else moves Main. On the **old** adapter, all 20 of its traces match the model in
`spock trace` and conform in `everystate conform`. Pooled over the 20 traces, the coverage
says what that hides: `poll_mid_rebase` and `poll_base_stale` are never taken, and those are
the two states where the old adapter's defects are. One trace with `--require-all-actions`
exits `16`.

Three ways to reach the missing states:

- **Let the model pick the steps.** `spock test ticket.spock` runs the `test` blocks:
  `mode = drive` sends one field per step to the real adapter. The old adapter diverges,
  shrunk to 2 steps. The fixed one passes 100 runs of 30 steps
  with all 12 actions covered. 20 runs covered only 11, and the coverage gate failed.
- **Replay a witness of each missing state.** `statechart.py Ticket.tla --witness
  MidRebasePoll` (and `BaseStalePoll`) gives a shortest path to each. Replay it with a poll
  after **every** step: the adapter sees an in-between state only if it polls there. With
  one poll at the end, the old adapter passes the base-stale witness. With a poll after each
  step, it fails both.
- **Write down the orders the provider was seen to use** (the two sequences above), and keep
  them as tests that no generator wrote.

### 3. An over-conservative classifier and a refusing scheduler fail; the fixed one admits compatible work

In [`seats.spock`](seats.spock), which requests truly conflict is a fact from
[`oracle.py`](oracle.py), not the classifier's `blocked` flag. `idle` is a step only when no
request may take a free seat, so the progress rule `work_is_taken` turns into a check of every
tick that a finite trace can make. `spock trace` exits on each scenario:

| Scenario ([`scenarios.json`](scenarios.json)) | fixed | `file_level` | `refuse_all` | `ignore_review` |
|---|---|---|---|---|
| Request 1 truly conflicts with the running job; request 2 edits another entry of the same generated file | `0`: admits 2, and 1 after the job ends | `14` | `14` | `0` |
| Request 1 is cancelled and request 2 expires | `0` | `0` | `0` | `0` |
| Request 2's fresh review is pending, then arrives | `0`: waits, then admits 2 | `14` | `14` | `14`: admitted before the review |

On the model, `file_level` and `refuses_all` break `work_is_taken` from the first state, and
`ignores_review` breaks `admits_only_eligible` in one step.

### 4. Assumptions, and how each was checked

| Assumption | Checked how | Where |
|---|---|---|
| The provider changes one field per publish. A merge moves Main's tip in the same step, and a pushed commit carries the tip it is built on | Not checked. A provider that shows the parent merged before Main moves has one more in-between state | model only |
| A poll reads one consistent snapshot | Not checked. A provider read field by field can serve a snapshot that mixes two of its states; model each field read as its own step to check that | model only |
| Only the adapter writes the ticket | By construction: the author's cancellation and the deadline are facts the adapter reads | model and code |
| Fairness for the ticket: the parent merges, the child is retargeted, rebased and reviewed, and the adapter keeps polling; Main moves at most 3 times | `progress` (spock) and `TicketProgress.cfg` (everystate) hold, and `never_admits` breaks `decided`. Traces are finite, so this is a property of the model | model only |
| In the progress models only, a new head is pushed only when the head is behind Main (`PUSH_ONLY_WHEN_BEHIND`, `PushOnlyWhenBehind`). With a push allowed at any time, the pushes can use up the 3 heads before Main stops moving, and the request then waits forever, an effect of the bound | Assumed for progress. The safety models, the driven runs and the fake provider allow a push at any time, so an amend during review is checked | model (progress) |
| Fairness for the seats: the scheduler keeps ticking. A running job may never finish, and nothing makes anyone cancel, expire or review | `scheduler` holds `work_is_taken`, and `file_level` and `refuses_all` break it. On the code, each tick is checked (an idle tick beside eligible work is rejected); that the real loop keeps ticking is not | model; ticks on the code |
| Two changes conflict exactly when their two orders build different indexes | Assumed. A conflict that builds the same index, such as two changes that are each fine but wrong together, needs another oracle | oracle |
| Small bounds: Main moves 3 times, 3 heads, 3 requests, 2 seats | Assumed | model |

What the example verified on models, and what it demonstrated on the implementation:

| Verified on the models (every behavior within the bounds) | Demonstrated on the implementation (finite runs) |
|---|---|
| The rules hold for the fixed adapter and scheduler, and each mutation breaks its rule | The two sequences, 100 driven runs, and 3 scenarios match the model |
| Progress under the stated fairness | Each tick of the scheduler on the scenarios is one the model allows |
| | The old generator's 20 traces conform, and miss two states |
