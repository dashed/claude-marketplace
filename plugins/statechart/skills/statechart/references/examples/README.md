# Verified `tlaplus/Examples` TLA+ Reference Models

Curated, locally verified TLA+ specifications and configs from [tlaplus/Examples](https://github.com/tlaplus/Examples) (`MIT` License; Copyright (c) 2016: The TLA+ project and other contributors).

Every spec listed below was checked live with both `everystate` (`v0.4.6`) and `statechart.py --engine everystate` (`exit 0`, zero rule violations) inside an external scratch output directory so this folder stays clean. Run any model in a scratch folder or pass `--out /tmp/...`:

```sh
everystate -cleanup -config TwoPhase.cfg TwoPhase.tla
uv run --no-config --quiet --script ../../../scripts/statechart.py TwoPhase.tla --config TwoPhase.cfg --engine everystate --out /tmp/twophase-out
```

## Verified Inventory (`11/11` models pass with `everystate` & `statechart.py --engine everystate`)

| Spec / Config | Distinct States | Diagram (`<= 500` budget) | Companion `.spock` | Patterns demonstrated |
|---|---|---|---|---|
| [`transaction_commit/TCommit.tla`](transaction_commit/TCommit.tla) ([`.cfg`](transaction_commit/TCommit.cfg)) | `34` | `34` states, `93` arrows | `tcommit.spock` | Minimal abstract transaction commit, `CHECK_DEADLOCK FALSE` |
| [`transaction_commit/TwoPhase.tla`](transaction_commit/TwoPhase.tla) ([`.cfg`](transaction_commit/TwoPhase.cfg)) | `288` | `288` states, `653` arrows | `two_phase.spock` | Resource managers + TM refinement (`TC == INSTANCE TCommit`), payload messages |
| [`allocator/SimpleAllocator.tla`](allocator/SimpleAllocator.tla) ([`.cfg`](allocator/SimpleAllocator.cfg)) | `400` | `400` states, `1,632` arrows | `simple_allocator.spock` | Finite sets, strong/weak fairness, 3 temporal liveness `PROPERTY`s |
| [`allocator/SchedulingAllocator.tla`](allocator/SchedulingAllocator.tla) ([`.cfg`](allocator/SchedulingAllocator.cfg)) | `1,690` | Over budget (`report.md` only; raise `--chart-budget` with a view) | `scheduling_allocator.spock` | Fair queue scheduling prevents client starvation (`AllocatorInvariant`) |
| [`allocator/AllocatorRefinement.tla`](allocator/AllocatorRefinement.tla) ([`.cfg`](allocator/AllocatorRefinement.cfg)) | `1,690` | Over budget (`report.md` only) | `scheduling_allocator.spock` | Refinement mapping verifying `SchedulingAllocator` implements `SimpleAllocator` |
| [`ewd840/SyncTerminationDetection.tla`](ewd840/SyncTerminationDetection.tla) ([`.cfg`](ewd840/SyncTerminationDetection.cfg)) | `129` | `129` states, `897` arrows | `sync_termination_detection.spock` | Abstract termination detection with `Quiescence` + `Liveness` properties |
| [`ewd840/EWD840.tla`](ewd840/EWD840.tla) ([`.cfg`](ewd840/EWD840.cfg)) | `302` | `302` states, `1,200` arrows | `ewd840.spock` | Ring token protocol refines `SyncTerminationDetection` (`TDSpec`) |
| [`TeachingConcurrency/Simple.tla`](TeachingConcurrency/Simple.tla) ([`.cfg`](TeachingConcurrency/Simple.cfg)) | `723` | Over budget (`report.md` only) | — | PlusCal translation splitting non-atomic steps with `pc` (`N = 5`) |
| [`Paxos/MCConsensus.tla`](Paxos/MCConsensus.tla) ([`.cfg`](Paxos/MCConsensus.cfg)) | `4` | `4` states, `3` arrows | `consensus.spock` | Abstract consensus (`Consensus.tla`) |
| [`Paxos/MCVoting.tla`](Paxos/MCVoting.tla) ([`.cfg`](Paxos/MCVoting.cfg)) | `77` | `77` states, `213` arrows | `voting.spock` | Quorum voting with `SYMMETRY MCSymmetry`, refines `Consensus` (`Voting.tla`) |
| [`Paxos/MCPaxos.tla`](Paxos/MCPaxos.tla) ([`.cfg`](Paxos/MCPaxos.cfg)) | `25` | `25` states, `34` arrows | `paxos.spock` | Ballot/Prepare/Phase2b messages + `SYMMETRY MCSymmetry`, refines `Voting` (`Paxos.tla`) |
