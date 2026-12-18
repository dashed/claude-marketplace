# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.70.0] - 2026-12-17

### Added
- statechart 1.8.0: `chart.md`, the chart and its Chart key in one Markdown file, for pull request descriptions and issues
- `notes/statechart/spock/marks.spock`: five models for the Chart key's claims (SC-4): the two wrong lines reproduced, and the new key's claims checked and proved unbounded

### Fixed
- statechart 1.8.0: the Chart key names a rule on a red line only when it breaks in every state that the red box stands for, and says of each other rule that it breaks in some of them

## [0.69.0] - 2026-12-15

### Added
- spock 1.7.1: each language's `mode = drive` helper and `mode = dst` kit at spock 0.18.0, with the Python one run here; how to read `spock lint` warnings that aren't gaps, from all 18 in `notes/`

### Changed
- spock 1.7.2: before a `spock lint` warning is set aside as harmless, make lint confirm its kind; the bug-model kind is tested on two real warnings

### Fixed
- spock 1.7.1: `scripts/trace_to_mermaid.py` refuses the reports of spock 0.18's `test`, `lint`, `migrate` and `trace gen --json`, which it drew as one box of fields, and reads a run's lines as `spock trace` does

## [0.68.0] - 2026-12-14

### Added
- spock 1.7.0: `references/testing-real-code.md` for spock 0.18's `test` blocks and `spock test` (`mode = drive` and `mode = dst`), with a runnable `references/examples/testing/` whose eight tests pass
- spock 1.7.0: `references/migrating.md`, upgrading specs and scripts from 0.13–0.17 to 0.18 (what 0.18 prints for each old form) and moving a TLA+ or Quint spec over with `spock migrate`
- spock 1.7.0, statechart 1.7.0: guidance for models and generated tests that skip the same in-between states (#9): facts apart from decisions, polls named after their situation, pooled coverage and witness replay, a run no generator wrote, progress with a refusing mutation
- `notes/shared-blind-spots`: the worked example for #9 (spock, everystate, a Python adapter and scheduler), with `check.py` and `tests/test_shared_blind_spots.py`, which runs it when spock 0.18 and everystate are on `PATH`

### Changed
- spock 1.7.0: recalibrated for spock 0.18.0 (released 2026-12-14, and checked with a build of its tag): the 0.18 commands (`test`, `trace gen`, `lint`, `migrate`, `daemon`, `mcp`, `x`), removed and hidden commands and flags, memory limits, exit codes, views, and the fixed counterexample and lasso issues (leostera/spock#58, #59)
- test-sloc-cut 1.3.1: the behavior oracle names `spock trace gen` and `spock lint` in place of the removed `spock generate`
- abstraction-discovery 1.0.4, implementation-simplification 1.0.4: example models re-checked with spock 0.18.0, same counts
- `notes/`: every spock suite re-checked with spock 0.18.0 (same outcomes, counts and depths as 0.17.0 for all 87 models in the repo, with and without `--exact`); the suites that were run with `spock test` say `spock check`, since 0.18's `spock test` checks no model

## [0.67.0] - 2026-12-12

### Changed
- statechart 1.6.0: the chart's Legend moves into `report.md` as a Chart key, one entry per marked state; `chart.mmd` styles every mark and group color, so any Mermaid viewer shows what the key names
- code-walkthrough 1.7.5: the statechart template follows statechart 1.6.0's styles and key

### Added
- `notes/statechart/spock/chart_key.spock`: a spock check that every look the Chart key names stays visible on a state with several marks

## [0.66.0] - 2026-12-12

### Added
- spock 1.6.0: spock 0.17.0's `Rational`, ghost fields, `Result` and `?`, generic `fn`s, combinators and relations in `SKILL.md` and the references; `trace_to_mermaid.py` prints a relation whose keys repeat as pairs

### Changed
- spock 1.6.0: recalibrated for spock 0.17.0 (the `v0.17.0` tag); closures are `fn(..) { .. }` everywhere; `--require-all-fields` and ghost fields
- abstraction-discovery 1.0.3, implementation-simplification 1.0.3: example specs use `fn(..) { .. }` closures, which spock 0.17.0 requires
- `notes/`: the spock specs use `fn(..) { .. }` closures and pass on spock 0.17.0 with the same counts; `notes/spock/reductions/` links leostera/spock#58 and the fix

## [0.65.0] - 2026-12-11

### Added
- spock 1.5.0: `references/traits-and-composition.md` and a `store` / `acked_writes` example for spock 0.16.0's traits, generics, `&self`/`self` linearity and selective imports; `trace_to_mermaid.py` draws `possibly` witnesses and reads merged stdout and stderr
- `notes/spock/reductions/`: a spock 0.16.0 counterexample that partial-order reduction makes longer than the shortest, with wrong step names, and the `--exact` workaround
- spock 1.4.0: `references/effective-specs-and-proofs.md` covers what to model when the code shows no state, and checking a rule for every input with a model that takes no steps; `references/trace-validation.md` covers recording and checking every run of a test suite: what to log, where spock places hidden steps, counting only logged steps, and a negative control
- test-sloc-cut 1.3.0: `references/behavior-oracle.md`, an optional third oracle for code with a state model, which compares the model's arrows each test drives, from `spock trace` of each test's runs
- statechart tests: the four failure paths of the command that no test ran (the temp folder or the worker can't be made, the report can't be read, `--out` fills while TLC runs), found by checking each test's runs against the command's lifecycle model with `spock trace`
- `notes/statechart/conformance/`: that pilot, a third oracle for cutting tests. A tracer logs each test's runs of the statechart command without changing its code, `notes/statechart/spock/traced.spock` is the lifecycle model with the steps no process logs made hidden, and `analyze.py` maps the matched runs onto the model's arrows per test; the README gives the results, a negative control, and the commands to re-run both

### Changed
- spock 1.5.0: recalibrated for spock 0.16.0 (`main` at `fb6b99b`): `spock check` replaces the removed `spock test`, `use lib::other` module paths, the default state-space reductions and `--exact`, JSON lines on stderr, `spock init`/`lsp`, `possibly_fair`, `spock_trace` `turmoil`, Tear bridges and the test-runner packages; `--json-out` (listed in the 0.16.0 release notes but not in the binary) isn't documented
- statechart 1.5.9, abstraction-discovery 1.0.2, implementation-simplification 1.0.2: `spock check` in place of `spock test`; their example suites pass on spock 0.16.0 with the same counts
- `notes/`: the spock suites run with `spock check`, re-checked on spock 0.16.0; READMEs that list exact state counts say so, since the default search now reports fewer

## [0.64.0] - 2026-12-08

### Changed
- spock 1.3.0: recalibrated for spock built from upstream `main` (`888a5fd`, past `v0.13.0`): `exists`, `Nat`, fixed-width integers, rooted `use`, `expect`-graded `check` and `prove` with JSON lines, `spock fmt`/`types`/`generate`, and branching, past and probability properties; `trace_to_mermaid.py` reads JSON lines (`--model`), the new trace kinds and fixed-width values, and says when spock stopped at the first broken rule; examples corpus re-verified `18/18`; the `notes/` specs and the P6 probe prototype in `notes/spock/diagrams/` moved to `exists` too, and give the same results
- implementation-simplification 1.0.1: `dispatch_simplify.spock` uses `exists`, which spock `main` requires
- code-walkthrough 1.7.4: Phase 0, step 4 counts deploys, re-runs of generators or migrations, startup-read files and queued work as state, so Phase 2b is no longer skipped for a pure function; Phase 2b names everystate, `everystate conform` and spock beside TLC; a page with no state model says why (#8)

### Fixed
- spock 1.2.4: `scripts/trace_to_mermaid.py` writes a colon in an arrow's label or a note as `#58;` (every deadlock, `differs` divergence and map argument gave a chart Mermaid can't parse), marks a liveness lasso's loop as repeating instead of coloring one state `breaks`, names the rules a report leaves `unchecked`, and prints only the changed entries of a map under `--diff-only`; real spock 0.11.0 reports in `tests/fixtures/spock/` and a spock model of the `--diff-only` rule in `notes/spock/trace_to_mermaid/`
- statechart 1.5.7: a colon in a state's text, an arrow's label or a Legend entry is written as `#58;`, because Mermaid 10.9.3 and 11 fail to parse it and the code-walkthrough page showed every statechart as an error graphic (#8)
- statechart 1.5.6: a chart that may not draw every state (paths mode, a stopped drawing run, the `--max-chart-states` fallback, or constraints with a merging view) no longer marks a state `breaks` from the drawn states alone; such charts give `mayBreak` at most and say in the Legend and `report.md` what they can't show. Full charts are unchanged. Modeled and proved in `notes/statechart/spock/marks.spock`

## [0.63.0] - 2026-12-03

### Added
- implementation-simplification 1.0.0: subtractive engineering skill uniting `statechart` (`Assume_*`, `--witness`) and `spock` (3-Part Redundancy Proof: reachability witness, guard-implication / `refines` / `--symbolic` proof, and Boundary & Fault Provenance Audit, plus negative controls), dogfooded in `notes/implementation-simplification/` (`5/5` models, `169/169` unbounded obligations proved) with runnable `redundant_guards` example (`7/7` Spock models + `BeforeDispatch.tla` `14` states) and cross-links from `abstraction-discovery` 1.0.1, `spock` 1.2.2, & `statechart` 1.5.4
- abstraction-discovery 1.0.0: orchestrator skill uniting `statechart` and `spock` for verification-guided redesign (trigger threshold + early local-fix exit, propose-and-verify default mode, 4-stage gated workflow dogfooded in `notes/abstraction-discovery/`, hazard-aware abstraction catalog + Rust Enforcement Appendix, Displacement & 3-Tier Guarantee Ledgers, and verified `permit_pool` before/after example)
- statechart 1.5.2, spock 1.2.1, & code-walkthrough 1.7.2: cross-links routing architectural simplification requests to `abstraction-discovery`

### Changed
- spock 1.2.3: updated for `spock 0.11.0`: `spock check --gpu` (GPU safety checking with CPU fallback), stricter trace input (`{}` for a struct that has fields), nested-field trace coverage (`p.a`), `Option<Int>` into `Option<lo..=hi>`, and `spock_trace = "0.11"`; examples corpus re-verified `18/18`

### Fixed
- statechart 1.5.5: `report.md` names the engine that checked (`everystate reached …` in place of `TLC reached …` when everystate ran), since the two engines can give different counterexamples for rules that must hold in the end
- statechart 1.5.3: formally verified in `notes/statechart/spock/` (`12/12` models) and fixed `check_assumptions()` so rules left unchecked (`not_checked`) in single-assumption runs never enter the combined `all` relaxation run or trigger false `"together"` reports
- code-walkthrough 1.7.3: formally verified in `notes/code-walkthrough/spock/` (`14/14` models) and fixed `references/template-shell.html` fallback listener detachment, `localStorage` throw/corrupt-value handling in theme switching, delete-only diff `.ln` SHA resolution, empty-step walker guards, and `splitLines()` EOF span closure

## [0.62.0] - 2026-12-02

### Added
- spock 1.2.0 & statechart 1.5.0: bundle locally verified runnable reference specs under `references/examples/` (`11` `.spock` specs / `18` models passing `spock test --no-cache` including `tcommit_unbounded.spock`, and `11` `tlaplus/Examples` TLA+ models passing both `everystate` and `statechart.py --engine everystate`)
- spock 1.1.2: adds `references/language-guide.md` (RFD0001 `#guide-level-explanation` walkthrough, `lost_update.spock`, and Spock ↔ TLA+ translation table)
- spock 1.1.0: adds six reference guides under `plugins/spock/skills/spock/references/` (`effective-specs-and-proofs.md`, `language-reference.md`, `cli-and-json.md`, `proofs-and-symbolic.md`, `trace-validation.md`, `refinement-and-liveness.md`) with `leostera/spock/specs` and `tlaplus/Examples` links, plus `scripts/trace_to_mermaid.py` (`make test-spock`) for single-trace Mermaid rendering
- spock 1.0.0: companion skill adapted from [leostera/spock](https://github.com/leostera/spock) (`crates/spock/SKILL.md`, MIT, commit `afda2d8`) for `.spock` specifications, explicit/symbolic model checking (`spock check`, `--symbolic`), unbounded inductive proofs (`spock prove`), `spock test`, and runtime trace validation (`spock trace`, `spock_trace`), cross-routed with `statechart` and `code-walkthrough`
- `scripts/install_antigravity_skills.py`: Antigravity skills symlink installer and interactive manager supporting global (`~/.gemini/config/skills`) and workspace (`<workspace>/.agents/skills`) installs, selective skill installation, `--dry-run`, `--force`, `--list`, `--enable`, `--disable`, `--uninstall`, and `--interactive` mode
- Makefile targets (`install-antigravity-skills`, `manage-antigravity-skills`, `test-antigravity-skills`, and lint/typecheck/format checks) plus the `Antigravity Quick Start` section in `README.md` (covering skills and optional `agy mcp add` setup)
- delete-comment skill: a repository-wide comment purge. It classifies every comment as a tautology, stale, an excuse, or a decision record; deletes it, files an issue for it, or moves its fact into code, a test, or an ADR; and measures the lines removed. Ships `scripts/comments.py`, a pygments-based scanner that keeps tool directives and license notices and deletes only behind a code-token check (and an AST check for Python), and a reference for ADRs recovered from comments
- `make test-delete-comment` (with lint, type-check, and format targets) checks the scanner and its tests
- statechart skill: checks a TLA+ model of a system that moves between states with TLC and draws it as a Mermaid statechart in the reader's words, marking each state that breaks a rule and giving the shortest path to it. Adapted from Lauren Tan's pstack plugin for Cursor (MIT) and maintained here: the command is Python (standard library, run with uv) with Python views, and a TLA+ model of its own lifecycle, checked with the skill, led to a startup that leaves no TLC running or folders behind when the command is killed (`notes/statechart/`). Model-invocable here (the original sets `disable-model-invocation: true`)
- `make test-statechart` (with lint, type-check, and format targets) replays the statechart corpus offline and replays the command's lifecycle paths: SIGKILL at startup and during a check, Ctrl-C, a janitor that is gone, and a reader of stdout that goes away

### Changed
- statechart 1.5.1: `--engine auto` (default) now prefers a working native `everystate` binary first (`EVERYSTATE` or `PATH`) before falling back to `TLA2TOOLS` or `mise` Java TLC (`--engine tlc` forces Java TLC)
- statechart 1.4.0: adds `references/` guides (`effective-tla-specs.md`, `large-models-and-views.md`, `everystate-and-conformance.md`), `## When to use spock instead`, and frontmatter routing for unbounded proofs, symbolic arithmetic, Rust `spock_trace`, and refinement
- statechart 1.3.0: adds optional native `everystate` engine support (`--engine auto|everystate|tlc`, `EVERYSTATE`), `--chart-budget N` + `--max-chart-states N` streaming two-pass `graph.dot` quotient projection for coarse views over large graphs, `--witness PRED` happy-path trace synthesis and reporting (`## Witness: PRED`), plus docs on the two-config pattern, `everystate -simulate`, `everystate conform -trace`, and `spock` cross-routing
- code-walkthrough 1.7.1: updates `references/state-models.md` with the two-config pattern, `--chart-budget`/`--max-chart-states`/`--witness`, and `everystate conform -trace`, and adds `spock` to Related skills
- code-walkthrough 1.7.0: adds the mechanism section template (guiding question, steps, worked example before code, paired identifiers, reading guides, and code trace), descriptive `<h2>` titles with short sidebar labels, a Versions key for pages naming more than two versions, one-axis comparison tables, plain prose/glossary conventions without tooling names, method-before-evidence with plain status chips, Phase 5 `img` (`< 0.85`) and Mermaid `svg` (`< 0.6`) legibility checks plus a fresh-agent cold read, advisory 25-word sentence checking when splitting breaks cause from effect, and `template-shell.html` updates (`figure`/`img` phone-width CSS, plain-term glossary styling and `<dfn>` matching, optional extra `refs` in `#walkthrough-source`)
- statechart 1.2.0: adds guard provenance, per-variable writer lists, refusal probes, and post-fix re-auditing to SKILL.md; automatically discovers first-order Assume_* operators and reruns TLC on base-holding rules under a 100,000-state bound to report dependencies under ## Assumptions; fixes a TOCTOU bug in statechart.py where report.md was read after publishing --out and devnull was unclosed; dogfoods both lifecycles in notes/statechart/
- code-walkthrough 1.6.2: updates references/state-models.md with guard provenance, per-variable writer lists, refusal probes for Assume_* guards, and post-fix variable re-audits
- statechart 1.1.0: labels are full clauses (who does what, or what is true) rather than one or two words; a step that many states share moves to a parent state instead of being shortened; the lifecycle notes chart uses full labels
- code-walkthrough 1.6.1: the template breaks long statechart labels into lines of at most 26 characters, so full labels make taller boxes rather than a wide chart that shrinks; other diagrams are unchanged
- code-walkthrough 1.6.0: an explainer of code that has states adds a flowchart and a statechart that TLC checks through the statechart skill, teaches the reader to read it, walks a normal run and each bug path, explains each broken rule with a story, its path, how likely it is, and fixes with alternatives that are each model-checked, and proposes simpler designs, each checked with the same rules. New template components: statecharts that follow the theme, a chart walker, rule cards, and status chips
- code-walkthrough 1.5.0: for a GitHub PR, every quoted block links to its line range at the pinned commit and in the PR's Files changed view, and the hero links to the PR. The links come from one source block and the line numbers, and Phase 5 checks each quoted line against its file at its commit
- code-walkthrough 1.4.0: line numbers on every quoted block (on by default, with diff numbering from the hunk header), file tours for added files with a line-keyed note list and a test table, and Phase 5 checks for numbering, tour coverage, quoted ranges and stale prose line numbers. Fixes four template layout bugs on phones and in long walkers, and a tab bug that let two groups under one parent switch each other's panes
- comment-slop 1.7.0: a failure mode for comments that excuse a defect, a rule for repositories that ban comments, and a hand-off to delete-comment for repository-wide purges

### Fixed
- spock 1.1.2 & statechart 1.4.1: require explicit modeling of checked/wrapping/saturating machine-integer semantics under SMT `--symbolic`/`prove`, teach the 4 CTI triage outcomes (separating bounded `--triage-depth` uncertainty and broken helper invariants from safety bugs and unreachable CTIs), fix first-line `init` trace docs, and update `scripts/trace_to_mermaid.py` to distinguish complete model states, reconstructed behaviors, and partial runtime observations (preventing false `(removed)` fields and preserving action-only observations)
- spock 1.1.1: hardens `scripts/trace_to_mermaid.py` against unhandled I/O/UTF-8/`BrokenPipeError` crashes, malformed report fields, boolean `back_to`/`line` coercion, `spock test --json` fallthrough, 1-line NDJSON key collisions, and `0`/`False` diff drops

## [0.61.0] - 2026-11-18

### Added
- code-walkthrough 1.3.0: code explainers of how existing code works, not only of a change, and a description that claims every request for an explainer HTML file. A related-skills table names `mermaid-cli` for diagram validation and the browser skills for Phase 5. Phase 5 now fails a diagram that mermaid drew as a syntax-error SVG, which the old SVG count passed
- show-me 1.2.0: sends requests for an explainer HTML file to code-walkthrough
- test-audit 1.1.0: three new low-value patterns, each with a retention exception. A tombstone asserts that removed code stays removed; a guard against bringing back something removed on purpose stays. A test that only exercises a dependency passes for any implementation of your code. An expected value that repeats the production formula moves with a wrong constant. Private state gets ruff `SLF001` as a fourth discovery pass, documented as a triage list with counts from six open-source suites and a large Django application

### Fixed
- test-sloc-cut 1.2.2: `coverage_map.py` lost the lines and branch arcs that coverage records on the continuation lines of multi-line statements, such as a multi-line `if`, so `--diff` could pass a cut that deleted their only test. It now translates them to the statement's first line before filtering, as coverage's own analysis does.
- CI and the Makefile now run the project environment on the Python in `.python-version` (3.10). `--no-config` also skips `.python-version`, so `uv` took the first interpreter it found. When `ubuntu-latest` moved to ubuntu-26.04, that interpreter changed from 3.12 to 3.14, and the doc-quality tests failed at import because `github-slugger` 0.0.3 does not load on Python 3.13+. `UV_RUN` and `UV_SYNC` now pass `--config-file /dev/null` instead of `--no-config`. That ignores every discovered uv config just as `--no-config` did, so a machine-wide index still cannot rewrite `uv.lock`, but uv reads `.python-version` itself. A Makefile variable for the pin would be overridden by `PYTHON_VERSION`, which the official Python and uv Docker images export. The workflow syncs with `make sync`.

## [0.60.0] - 2026-11-16

### Added
- code-walkthrough 1.2.0: prose rules for the generated document. Understanding over economy selects the content, bottom line up front (BLUF) sets the order at every level, and ASD-STE100 controls the words, with the rule that a style edit may not delete a fact. Phase 5 gains a read-through check, and the template's section example opens with its bottom line

## [0.59.0] - 2026-11-16

### Added
- code-walkthrough 1.1.0: syntax highlighting with highlight.js (`class="language-<name>"`), which keeps per-line diff colours and walker line numbers; dark mode now also covers code tokens and mermaid diagrams, which re-render in the page's palette when the theme changes

### Fixed
- code-walkthrough 1.1.0: template fixes for a slot comment that ended early at a mermaid `-->` arrow, a blank line rendered after every code line, broken diagrams inside hidden tabs or closed `<details>`, and buttons that fell back to Arial

## [0.58.1] - 2026-10-21

### Fixed
- show-me 1.1.0: asking for the skill in a message no longer fails with "cannot be used with Skill tool due to disable-model-invocation". The skill is model-invocable again on Claude Code and Codex, and a narrower description limits it to requests to see the topic

## [0.58.0] - 2026-10-21

### Added
- show-me skill: manual-only `/show-me` that explains the current topic with the smallest fitting view (pseudocode, call tree, component or file tree, Mermaid, a `diff` of the changing shape, or one focused HTML page). Ported from [HumanLayer](https://github.com/humanlayer/skills/tree/main/plugins/show-me) (MIT)

### Removed
- Jev consultations from comment-slop, doc-quality, and python-complexity: the skill-side adapters and helpers (`jev_comments.py`, `jev_review.py` including the paired before/after review, and doc-quality's Jev options), their rubrics and references, the Jev eval scripts, tests, frozen fixtures, recorded results under `notes/`, and the Makefile targets `test-comment-slop`, `eval-comment-slop`, `compare-comment-reviews`, `test-python-complexity`, `eval-python-complexity`, `eval-python-complexity-changes`, `eval-doc-quality`, and `eval-doc-profiles`. Jev-independent guidance added alongside it stays: comment-slop's consumer checks and reduce/needs_context verdicts, and python-complexity's refactor acceptance criteria. The standalone `jev` skill is unchanged (comment-slop v1.6.0, python-complexity v1.6.0, doc-quality v1.2.0)

### Changed
- doc-quality: `doc_quality.py` is static-only. `--kind`, `--context`, `--section`, `--max-sections`, `--paired-only`, `--dry-run`, `--jev-helper`, and the provider flags are removed; reports move to `schema_version` 2 with top-level `status: analyzed`, and exit 2 now means only invalid input or options (doc-quality v1.2.0)

## [0.57.0] - 2026-09-28

### Added
- test-audit 1.0.0: decide whether a test earns its place, adapted from the OpenClaw `test-audit` skill (MIT). An authoring gate for new and changed tests (what the test protects, which regression fails it, why coverage misses it, no test-only production seams, and a regression test proven red on the pre-fix code), low-value patterns grouped by what a test pins, a retention bar, an evidence ledger with `R`/`F`/`C`/`D` marks before any delete, test-only seam removal, and a campaign mode for a whole subsystem. Consolidations hand off to test-sloc-cut. Two stdlib scripts: `scan_smells.py` reports the patterns ruff cannot see (`no-assert`, `self-compare`, `repeat-call`, `dup-body`, `reads-source`) and names the ruff rules for the rest; `find_seams.py` lists production symbols only tests refer to, with reachability tags. Measured on six open-source suites and a 33,619-test Django application: every `dup-body` hit was a real duplicate, and several were copies that never got the input their name promises. The pattern examples run in CI against a working and a broken implementation.
- python-complexity 1.5.0: paired before/after Jev review (`jev_review.py --before --after`) with a directional change rubric adapted from Supercov, a frozen 15-pair suite written by a separate agent, and an eval runner with repeat, reformat, swap, no-context and static-separability controls. On one live run the paired preference matched 14 of 15 labels, against 10 for separate snapshot scores; the directional questions over-fire and fail the swap control, and are documented as pointers only.
- test-sloc-cut 1.2.0: `scripts/fact_matrix.py` seeds every assertion site with an exact anchor, checks a filled fact matrix (every site mapped, every fact asserted, and with the coverage map, every fact's production lines run by a test that asserts it), and compares the baseline and after-the-cut matrices, failing on any fact lost, weakened, or moved without a recorded mutant. Adapted from Supercov's assertion maps, keeping their checks and leaving out their review tokens and cross-run flow graphs.
- doc-quality 1.1.0: bounded local link/anchor validation, clearer editorial-gain criteria, frozen repository-excerpt challenges and all-profile evals, and a rereading control for agent comparisons; optional provider-configurable Jev remains advisory.
- doc-quality 1.0.0: section-aware engineering Markdown review with deterministic Markdown inventories and readability metrics, four document-specific Jev profiles, separate before/after and preservation requests, optional shared provider configuration, frozen semantic evals, and offline uv/Ruff/ty tests.
- comment-slop 1.5.2: prioritize verified documentation/tooling consumers, add deterministic consumer regressions and a frozen blind agent comparison; retain all semantic failures and document no observed incremental agent accuracy gain.
- comment-slop 1.5.1: distinguish review-only evidence from retained documentation and clarify mixed private docstrings; original semantic regression improves from 25/32 to 32/32 with unchanged expectations.
- comment-slop 1.5.0: optional Jev judgments for whole comments and partial docstring reductions, using the general configurable helper; preserves documentation/runtime/tooling consumers and skips without helper or credentials. Frozen semantic evals and offline uv/Ruff/ty tests retain failures.
- `jev` skill: general-purpose typed consultations for plans, evidence checks, priorities, and counterchecks; standalone provider-configurable helper with optional credentials, request preview, and offline uv/Ruff/ty tests.
- python-complexity 1.4.0: maintenance-focused Jev rubric and contextual guard-flattening/expression-expansion judgments, with frozen validation cases and retained before/after evidence.
- python-complexity skill: optional Jev semantic review through configurable providers (Vercel by default; skipped without the selected key), with a versioned rubric, a stdlib helper, and comparisons over the complete behavioral scope. Static measurements remain deterministic; semantic signals remain advisory.
- `make test-python-complexity`: offline Gateway contract tests plus Ruff lint/format and ty checks, all run through uv.
- `make eval-python-complexity`: reproducible behavior/static fixtures and live Jev expectations, with raw evidence and failed expectations retained; `EVAL_ARGS=--offline` runs without Jev.

### Changed
- test-sloc-cut 1.2.1: point to test-audit for facts that are worthless in themselves (an expected value computed by the code under test, a copied inventory, a mock that answers its own assertion), which a lossless cut would keep, and record baseline pass/fail so a failing test is reported as a possible product bug instead of cut.
- `make ci` now runs `check-codex-plugins`, so a version bump without a Codex manifest sync fails the pull request instead of shipping stale manifests.

### Fixed
- Codex manifest sync hashed every file on disk in a plugin directory, including ignored local lock files (`uv.lock`, `package-lock.json`) and caches, so six committed manifests matched only the machine that generated them and `check-codex-plugins` would fail on a clean checkout. It now hashes the files a commit would contain (tracked, plus untracked but not ignored); the six manifests are regenerated and a git-based test covers a clean clone.
- test-sloc-cut 1.1.0: fix `coverage_map.py` treating pytest-cov's setup, run and teardown contexts as separate tests, which listed a test as coverage-redundant when only its fixture reached some lines. Deleting that test lost the coverage.
- test-sloc-cut 1.1.0: the after-the-cut coverage check now compares covered lines and arcs by name with `coverage_map.py --diff`, because equal per-module counts can hide a lost arc behind a gained one.
- test-sloc-cut 1.1.0: document and list the outcomes branch coverage cannot see inside a line (zero-iteration loops, `and`/`or` operands, ternary arms, comprehension filters, lambdas, match guards), and the process-wide context trap for thread and subprocess work. Nine traps in total. Reference output blocks are now real runs on a committed fixture, pinned by `tests/test_test_sloc_cut.py`.
- doc-quality 1.1.1: fix `doc_quality.py` crashing on import when uv runs it on Python 3.13+, which is uv's choice outside this repository wherever 3.13 or 3.14 is installed. The pinned `github-slugger==0.0.3` has a docstring with lone surrogate escapes that CPython 3.13+ cannot compile; the script now requires Python `>=3.10,<3.13`. A new test runs the documented `uv run` command on the oldest and newest admitted CPython minor, since the repository's Python 3.10 test environment hid the failure.

## [0.56.0] - 2026-09-10

### Added
- test-sloc-cut skill: the fact-matrix method for shrinking a test suite without losing an asserted fact or a covered branch — one rule (a test may go only if every fact it asserts survives on the same production path and measured branch coverage is unchanged) and two oracles that are blind to different things (a fact matrix read from the code; per-test branch coverage run from the code), with the delete licensed only by their intersection. Developed on a real cut: 61 → 46 tests, 757 → 608 code lines, per-module branch coverage identical (test-sloc-cut v1.0.0)
- test-sloc-cut skill: the four-angle parallel investigation with one test runner, the synthesis table with its two overriding rules (a relocated fact is proven by a mutant; boundary pairs stay as two named tests), parametrization arithmetic (`N + 7`, break-even at seven, refuse line-neutral), stacked-branch execution, and two scripts verified end to end on a fixture — `count_code_lines.py` (tokenizer counts) and `coverage_map.py` (per-test unique lines and arcs with exception arcs tagged, plus a greedy covering set the reference shows how to verify) — with the six traps that produce a wrong coverage map (test-sloc-cut v1.0.0)
- python-complexity skill: the call-path census promoted to co-lead. SKILL.md opens with a "two censuses" table (per function / per call path — question, runs, signal, golf caught), "When to Use" splits into the two questions, the path census gets a runnable three-command quick start with expected numbers, and "Which layers stay" (the structure-or-safety test, the five structural costs as a table, the coincident-constants rule) moves up from the judgment reference. First marketplace use of the `when_to_use` frontmatter field, which the loader appends to the description under a combined 1,536-character cap — the pattern for any skill whose description is at the 1,024 cap and needs more triggers (python-complexity v1.2.0)
- python-complexity skill: measured basis for the change — five fresh-agent probes with layering-worded prompts all invoked the skill and reached the path census, so the material worked when found; the emphasis fixes target the surfaces a reader meets first (first layering concept at character 188 of the description, path section at 55 % of SKILL.md with no inline command, Codex short description truncating at "hops..."). Third-codebase run on the `coverage` source added to the reference: static hop counts on object-heavy code are floors and must be reported with their `unresolved`/`heuristic` buckets (python-complexity v1.2.0)

### Fixed
- python-complexity skill: `scripts/hops_dyn.py` crashed on any package containing a module named like a stdlib one (`html.py`, `types.py`, `parser.py`) because it put the package directory first on `sys.path`; packages are now imported through their parent (python-complexity v1.2.0)

## [0.55.0] - 2026-09-08

### Added
- Static validation check `scripts/validators/validate_mcp_tool_names.py` (wired into `make validate-strict` and runnable standalone via `make validate-mcp` / `make validate-mcp-strict`): computes every namespaced MCP tool id (`mcp__plugin_<plugin>_<server>__<tool>`) from each plugin's `.mcp.json` server keys plus the `@mcp.tool` definitions AST-parsed from the server scripts, and fails when one exceeds the 64-character tool-name limit. Catches the class of bug fixed in v0.54.1 at commit time instead of after install
- python-complexity skill: the path-level census — the per-function census read one level up. Establishes a pattern: a skill that teaches a measurement and then the level above it, backed by a measured fixture triple (one function 20 / 47 → 26 pass-through layers max 3 / 3 → 9 by-meaning functions 4 / 7; 600,000 differential comparisons, 0 mismatches) showing that the per-function reading ranks the pathological shape *best*. Adds Σ cognitive and decisions (Σcyclo − defs, McCabe's sum over components), callables entered static and dynamic, argument threading, and selector sites; four stdlib scripts; two references, `between-function-complexity.md` (measurement) and `layering-review.md` (judgment); verified on a real read path — 23 defs / Σcog 61 / 34 decisions against the 7 / 24 / 9 it replaced, every hand count reproduced by a script (python-complexity v1.1.0)
- python-complexity skill: ruff `PLR1702` / `PLR0913` / `PLR0915` as the rules that see the skill's own blind-spot fixtures in the same run as C901 (a 5-deep `with` or `try/finally` pyramid: complexipy 0, PLR1702 5), with their measured quirks and the preview-rule silent failure (stderr warning, `All checks passed!`, exit 0); measured silent failures of `python -m trace --trackcalls`, `code2flow` (`@overload` truncation to 6 nodes at exit 0, same-basename merging), `lizard -ENS` / `-Eduplicate`, `radon mi` / `hal`, and radon's shared nested-class blind spot (python-complexity v1.1.0)

### Changed
- python-complexity skill: workflow steps 5–6 count what a split adds and re-read the path; "Never gate CI" names splitting as the third golf; thresholds sourced first-hand from McCabe 1976 (the paper prescribes modularizing above 10 and proves in §IV that it does not reduce the total); cyclomatic-ruff.md's "do not aggregate" qualified; the description gains between-function triggers (over-layered, too indirect, every function scores low, comparing against the path it replaces, reduced rather than relocated) (python-complexity v1.1.0)

## [0.54.1] - 2026-09-03

### Fixed
- sequential-thinking plugin: shortened the `.mcp.json` server key from `sequential-thinking` to `think`. The namespaced tool id is 12 + len(plugin) + 1 + len(server-key) + 2 + len(tool) characters, and the old key produced `mcp__plugin_sequential-thinking_sequential-thinking__sequentialthinking` at 71 characters — over Claude Code's 64-character tool-name limit. The new id `mcp__plugin_sequential-thinking_think__sequentialthinking` is 57 characters (sequential-thinking v1.0.4)
- ultrathink skill: updated all three Sequential Thinking tool references to the new `mcp__plugin_sequential-thinking_think__sequentialthinking` id, including the direct-config form (`mcp__think__sequentialthinking`) (ultrathink v1.1.3)
- style-extractor skill: replaced the two stale bare-form `mcp__sequential-thinking__sequentialthinking` references with the plugin-namespaced `mcp__plugin_sequential-thinking_think__sequentialthinking` id, per the rule that skills must reference the `mcp__plugin_...` form (style-extractor v1.0.1)

### Changed
- CLAUDE.md "MCP Tool Naming" section: documented the 64-character tool-name limit with the length formula (`len(plugin) + len(server-key) + len(tool)` must stay at 49 or fewer) so future MCP plugins pick a short server key up front

## [0.54.0] - 2026-08-29

### Added
- python-complexity skill: per-function cyclomatic (`ruff check --select C901`) and cognitive (`complexipy`) complexity measurement as refactor triage, with nothing installed into the project. Verified against ruff 0.12.7/0.16.3/0.16.5 and complexipy 7.0.1. Teaches the two metrics as a pair on a measured triple — identical logic written flat, nested, and as ternaries scores cyclomatic 6/6/1 against cognitive 5/15/15, so cyclomatic cannot separate them and rates the worst version lowest (python-complexity v1.0.0)
- python-complexity skill: the corrected census command — `max-complexity=0`, not `1`, because C901 fires on `>` and a threshold of 1 silently omits every complexity-1 function, which is exactly where the worst blind spots live (a 203-line straight-line function scores 1). Plus `--isolated` against silent zeroing by a project's `per-file-ignores`, `--ignore-noqa` because `--isolated` does not override suppression comments, and complexipy's `--plain` against its box-drawn default output (python-complexity v1.0.0)
- python-complexity skill: the two non-overlapping silent failures that make a clean run a lie, which is the practical argument for running both tools — ruff exits `0` with `All checks passed!` on a mistyped path (guarded by `--show-files`, verified in both directions), and complexipy never reports methods inside a nested class, where such a method yields zero output and exit 0 while the identical de-nested body scores 21 and exits 1 (python-complexity v1.0.0)
- python-complexity skill: a measured blind-spot catalogue (203-line straight-line function, 15-parameter mutator, a `validate_user` that sets `is_admin = True`, and a five-level closure pyramid scoring cognitive **0**), a documented and independently re-reproduced complexipy 7.0.1 ternary-in-arithmetic scoring defect shipped with its control fixture, and sourced-only thresholds — with the correction that Campbell's white paper recommends no numeric threshold and 15 is complexipy's tool default, not a research finding (python-complexity v1.0.0)

## [0.53.0] - 2026-08-28

### Changed
- comment-slop skill: implemented the progressive-disclosure pattern with its first `references/` file — `references/docstring-conventions.md` holds the full docstring-rewrite convention (the deeper ASD-STE100 subset and the per-sentence body-scope test with its boundary cases), keeping SKILL.md lean (comment-slop v1.4.0)
- comment-slop skill: adds the generative direction the audit lacked — a "What a docstring must state" section (tuple-return meanings, boolean polarity, silent defaults and fallbacks, one word per concept across siblings), the precondition fix pattern and scope boundary in mode 1, historical claims in mode 5, the paraphrase-of-constant case, and the write-side verification bar (factual claims written only after reading or running the test that pins them) (comment-slop v1.4.0)

## [0.52.0] - 2026-08-24

### Added
- oxlint skill: the Rust JavaScript/TypeScript linter from the **oxc** project, verified against **oxlint 1.79.0**. Mental model is **plugins × categories × rules** — a rule fires only when its plugin *and* its category are enabled — with the resolved default quantified as 111 rules (the `correctness` rules of the default-on `eslint`/`typescript`/`unicorn`/`oxc`) out of 870 rules across 15 plugins and 7 categories (oxlint v1.0.0)
- oxlint skill: the `plugins` **overwrite** footgun as the headline, with captured 1.79.0 output. Writing a `plugins` array replaces the default set (`UNICORN | TYPESCRIPT | OXC`), and a rule from a dropped plugin is then **silently discarded even when named explicitly in `rules`** — no warning, no diagnostic, exit 0, so CI goes green while the rule never ran. Core `eslint` rules keep firing throughout (they are always on and cannot be removed even by `"plugins": []`), which is exactly why it slips past review (oxlint v1.0.0)
- oxlint skill: the three-tier fix-safety model (`--fix` safe fixes / `--fix-suggestions` may change behavior, e.g. deletes `debugger;` / `--fix-dangerously` may break code) as an additive bitmask, with the explicit warning that there is **no dry run** — no `--diff`, `--check`, `--stdin` or `--dry-run` — so version control is the only preview. Four references cover configuration, rules and categories, ESLint migration, and the CLI (oxlint v1.0.0)
- oxfmt skill: the Rust formatter from the **oxc** project, pinned to **oxfmt 0.64.0**, covering JS/TS/JSX plus JSON, CSS/SCSS/Less, YAML, TOML, GraphQL, Markdown, HTML and Vue, split into native-Rust and Prettier-delegated tiers (oxfmt v1.0.0)
- oxfmt skill: prominent up-front warning that **bare `oxfmt` rewrites files in place** — inverted from `prettier`, which prints to stdout — with the three verified non-destructive modes (`--check`, `--list-different`, `--stdin-filepath`). There is no `--diff`; `--stdin-filepath` is the only way to see the actual formatted content, and it pipes cleanly into `diff` for a true dry run (oxfmt v1.0.0)
- oxfmt skill: the Prettier differences that silently change output (`printWidth` defaults to 100, not 80; `sortPackageJson` defaults to `true`), the built-in `sortImports`/`sortPackageJson`/`sortTailwindcss`/`jsdoc` features that Prettier needs plugins for, `--migrate=prettier|biome`, a verified exit-code table, and the two-tier ignore model where `.gitignore` scopes discovery but `.prettierignore` excludes outright (oxfmt v1.0.0)

## [0.51.0] - 2026-08-17

### Added
- ruff skill: Astral's Rust-based Python linter **and** formatter in one binary, verified against **ruff 0.16.3**. Teaches the two-tools-one-binary split (`ruff check` vs `ruff format`), the `select` **replaces** / `extend-select` **adds** footgun, the fix-safety model (safe/unsafe/display, `--fix`/`--unsafe-fixes`/`--fix-only`/`--diff`), config discovery precedence, and the formatter↔linter conflicting-rules set (ruff v1.0.0)
- ruff skill: documents the **ruff 0.16.0 default rule set expansion (59 → 413 rules)** and the 18 opinionated `E`/`F` rules dropped from the default set, so the skill does not repeat the now-obsolete pre-0.16 `["E4","E7","E9","F"]` assumption that most ruff documentation still carries (ruff v1.0.0)
- ruff skill: keeps **two annotation axes separate** — version tags `(ruff 0.X+)` and explicit **preview gating** (139 of 969 rules at 0.16.3 need `preview = true`) — because "new in 0.16" and "requires preview" are different claims and conflating them misleads. Full suppression surface incl. `# ruff: ignore[...]` (0.16+) and `# ruff: disable[...]`/`enable[...]` (0.15+) (ruff v1.0.0)
- ruff skill: rule-prefix → upstream-tool table (59 prefixes) generated from `ruff linter`, plus a lookup-first workflow (`ruff rule`, `ruff rule --all --output-format json`, `ruff check --statistics`) instead of inlining the ~800-rule catalog. Five references cover rule selection, configuration, the formatter, the CLI, and version/preview history (ruff v1.0.0)
- ty skill: Astral's Rust Python type checker and language server, pinned to **ty 0.0.72** (beta). Covers the inference-first mental model (gradual guarantee, redeclarations, three-level rule severities, no `--strict`), rule levels and `[[tool.ty.overrides]]`, `# ty: ignore[rule]` suppression, diagnostic anatomy, an empirically verified exit-code matrix, and environment/module resolution — where type checkers actually fail (ty v1.0.0)
- ty skill: rule lookup via **`ty explain rule`** rather than an inlined catalog, `--add-ignore` baselining for existing codebases, and a `references/mypy-pyright-migration.md` covering the strictness inversion and which checks belong to Ruff rather than ty. Uses a single pinned-version statement plus a "Recently changed" stale-knowledge table instead of per-feature version tags, since ty's whole surface is 0.0.x (ty v1.0.0)

### Changed
- uv skill: re-verified against the **uv 0.12.x** line (0.12.5) — it was documented against 0.11.x with examples verified on 0.11.2. uv is `0.x`, so **0.12.0 shipped breaking changes in a minor bump**; this is a correctness pass over that delta, with structure, voice, and the "four surfaces over one binary" model unchanged (uv v1.1.0)
- uv skill: added **`uv check`** (preview, 0.11.18+), the ty-backed project type checker that was absent from the skill, plus `uv workspace dir`/`list`, per-feature preview opt-out (`--preview-features ...`), a "upgrading to 0.12? four things bite" troubleshooting entry, 12 new breaking-change rows and 21 new feature→minimum-version rows in `references/version-features.md` (uv v1.1.0)

### Fixed
- uv skill: **`uv init` was documented with the pre-0.12 flat layout.** uv 0.12.0 made projects **packaged by default** (`uv_build` `[build-system]` + `src/<name>/` + a `[project.scripts]` entry), so the `uv init demo` file list, the `uv run main.py` example, and `projects.md`'s `--app` row were all wrong; corrected and re-verified empirically, with `--no-package` documented as the way back (uv v1.1.0)
- uv skill: **`uv tool upgrade` was said to have no `--reinstall`** — verified present on 0.12.5 (`--reinstall`, `--reinstall-package`); the `--upgrade-package` half of the claim stands. Also corrected a stale `--prerelease` default (0.12.0 changed it from `if-necessary-or-explicit` to `if-necessary`, a resolution-affecting change), stale `--torch-backend` values (CUDA `cu130` → `cu132`, ROCm to `rocm7.2`), and `uv cache size`, which is still **preview** on 0.12.5 (uv v1.1.0)

## [0.50.0] - 2026-08-12

### Added
- jj-hunk skill: programmatic hunk selection for the jj (Jujutsu) VCS - select individual diff hunks with a query language instead of an interactive TUI, then split, commit, squash, diffedit, restore, or absorb them. Covers the eight subcommands, the per-verb semantics table (`diffedit` **keeps** what you name; `restore` **undoes** it), the list-preview-act-by-id workflow, the hunkset query language, and a message-to-cause troubleshooting table. Five references carry the detail: the full predicate language, per-verb flags, hunk-ID lifetime, JSON specs and raw `jj --tool` usage, and the multi-agent extraction workflow (jj-hunk v1.0.0)
- jj-hunk skill: the sharp edges an agent hits silently - `restore` reads its ids from a **reversed** `destination -> source` listing so a forward id never resolves; `absorb` exits **0** when it refuses; content-level predicates (`content`, `added`, `removed`, `lines`, `id`) can never reach a binary, symlink, mode-only flip, pure rename or empty add, so a `content()`-only split leaves all of them behind at exit 0 with nothing on stderr; `file()`/`glob()` match a renamed file under **both** paths; the commit message is positional, not `-m`. Every command, listing and error string was verified against a `jj-hunk 0.4.1-my-jj-hunk` semantic build on jj 0.44.0 (jj-hunk v1.0.0)
- jj-hunk skill: the install command is `cargo install --git https://github.com/dashed/jj-hunk`, with an explicit warning that the crates.io `jj-hunk` name is a **different project** (`laulauland/jj-hunk`, latest published 0.3.0) that has no `[features]` section and no hunkset query language - so `cargo install jj-hunk --features semantic`, the form the tool's own docs use, would fail or silently install a binary that cannot run most of what the skill documents (jj-hunk v1.0.0)
- jj skill: `references/jj-hunk.md` - conditional integration with the optional `jj-hunk` tool, with detection via `command -v jj-hunk`, a fallback table for when it is absent, a mapping from each interactive jj verb to its jj-hunk counterpart, and the traps that bite an automated caller. Pointers added at the three places where hunk-level selection is the natural next step: "No Staging Area", "Editing a Previous Commit", and "Inherently Interactive Commands" (jj v1.9.0)

### Changed
- jj skill: two code blocks whose commands are covered elsewhere in SKILL.md became prose, keeping the file inside the 500-line guideline while adding the jj-hunk pointers (499 to 491 lines) (jj v1.9.0)

## [0.49.0] - 2026-08-11

### Added
- comment-slop skill: encodes the why-not-what/how rule as the folk form of the three-clause test (names carry the what, the body is the how, comments are reserved for the why the code cannot state — with the caution that a why-shaped sentence can still fail), plus "The what belongs in the code" — the generative ordering and its audit inversion, where a what-comment that resists deletion indicts the code and the fix is rename/extract then delete (comment-slop v1.3.0)

### Changed
- comment-slop skill: the verdict default flips to delete — the burden of proof sits on the comment and doubt is not a pass; the keep-when-torn asymmetry survives only for comments asserting an unverifiable why (comment-slop v1.3.0)

### Fixed
- comment-slop skill: marketplace.json description brought back under the schema's 500-character cap — the v1.2.0 description was 591 characters, which made `make validate-strict` fail at HEAD (comment-slop v1.3.0)

## [0.48.0] - 2026-08-11

### Added
- comment-slop skill: "Abstracting is not the fix either" — names the second failed-repair pattern (swapping a comment's concrete anchors for a general-convention citation, which survives casual inspection while failing clause 3 wherever the convention has a documented home), adds mode 1's sibling paste-test heuristic (equally true on every sibling ⇒ architecture doc, not a code comment), requires re-running the three-clause test on every rewrite's output, and cautions that resemblance to a skill example is not a verdict (comment-slop v1.2.0)

## [0.47.0] - 2026-08-07

### Added
- comment-slop skill: "Style for what survives" — an ASD-STE100-derived second-pass wording standard for comments that pass content selection (short sentences, active voice with named actor, behavior in present tense / guards in the conditional, one-term-one-meaning, no filler), guarded by the override rule that a style edit may not delete a fact; the rewrite verdict now also covers *reducing* partially redundant comments by deleting the clauses that fail the three-clause test (comment-slop v1.1.0)
- comment-slop skill: find and remove AI-slop comments from a code change while protecting the ones that carry real reasoning. Encodes a three-clause test (the fact a comment states must be true at *this* layer, not already visible in the code, and not stated better nearby), a seven-mode taxonomy built from a production review with the real code and the reviewer's actual reactions (wrong layer, redundant with the adjacent line, undefined term at point of use, restates the signature, forward references and planning artifacts, prose that contradicts the code, narrating the code), a "what to keep" table with the asymmetry that a deleted rationale costs more than a bland comment, and a six-step diff-scoped workflow (scope to the diff → read the code the comment sits on → verify the claim before preserving it → keep/rewrite/delete per comment → rewrite rather than delete published-docs docstrings → commit the cleanup separately). Includes the second-order finding that mechanically shortening comments makes slop worse — a style pass constrains sentence structure but cannot do content selection, so it strips the *why* and leaves bland declaratives; the judgment it cannot make is that a comment left with only obvious statements should be deleted, not shortened

### Changed
- statusline skill: moved the `ctx N%` segment to sit after the model name (`model | ctx N% | dir [jj …] [git …]`), keeping context usage on the first line when a narrow terminal wraps (statusline v1.3.2)
- statusline skill: refreshed the Available JSON Fields table against the current statusline docs (adds `context_window.current_usage.*`, `fast_mode`, `rate_limits.*.resets_at`, `prompt_id`, `transcript_path`, `output_style.name`, `worktree.original_cwd/original_branch`) and added the session-start/resume and `refreshInterval` run triggers to the Overview (statusline v1.3.3)

### Removed
- statusline skill: the jj ⇄ git sync segment from the reference script — it relied on the `git_head()` revset, removed in jj 0.43, so on current jj the segment silently never rendered (verified on jj 0.44.0) (statusline v1.3.3)

### Fixed
- comment-slop skill: audit fixes — diff commands no longer hardcode `master` as the base branch, a garbled test in the "What to keep" table was repaired, and the added-comment inventory grep documents its blind spots (comment-slop v1.0.1)
- Resynced all 17 stale generated Codex plugin manifests (including first manifests for comment-slop, code-walkthrough, and model-routing); `make check-codex-plugins` passes again

## [0.46.0] - 2026-08-06

### Changed

- jj skill: updated from a jj 0.41.0 baseline to **jj 0.44.0**, covering the 0.42, 0.43, and 0.44 releases (jj skill v1.8.0). Every claim re-verified against the live 0.44.0 binary, the v0.44.0 config schema, and scratch repos with real bare-git remotes; upstream docs were read pinned at the `v0.44.0` tag rather than from the working tree, which is already past the release.
- jj skill: `jj rebase` examples now use `-o`/`--onto` and `jj restore` uses `-t`/`--into`, matching upstream's own documentation (jj's v0.44.0 docs use `-o` exclusively). The `-d`/`--destination` and `--to` aliases remain accepted and are noted once at each command's definition.

### Added

- jj skill: `jj run` (0.43) — previously absent from the skill entirely — as a reference section, an FAQ recipe, and a SKILL.md entry
- jj skill: tags as first-class refs (0.44) — fetch/push/track semantics plus the immutability consequence that fetching a tag can freeze commits you were editing
- jj skill: `jj absorb -i`, `jj git push --allow-conflicts`, `merge_point()`, `forks()`, `builtin_log()`, `try()`, and the 0.42–0.44 config surface (`/etc/jj`, `conf.d/`, `diff.stat.max-bar-width`, `edit-invocation-mode`, alias `.doc`)

### Fixed

- jj skill: removed flags and config keys that no longer exist and were being recommended as current — `jj git push --allow-new` (0.42), `git.auto-local-bookmark` and `git.push-new-bookmarks` (0.42), `git_head()`/`git_refs()` (0.43), `ui.revsets-use-glob-by-default` (0.43), and the `fetch-tags` `all|included|none` enum (0.44)
- jj skill: corrected `jj file search` (the `-p`/`--pattern` flag is required and positionals are filesets) and the colocated-repo guidance to use `jj git import`/`jj git export`, which became no-ops in 0.44
- jj skill: fixed errors predating the 0.42–0.44 window, surfaced by a mechanical audit that diffed all 510 documented `jj <subcommand> --flag` pairs against the binary — `jj show -p`, `jj bisect run -s/-e`, `jj revert -s`, and `jj bookmark advance -r` do not exist; the `all:` revset modifier was removed in 0.38 and is now a parse error; the `:x`/`x:` revset operators never existed; `trailers()` and the `[[--when]]` conditional-config form were hard parse errors; and `signing.sign-all`, `git.shallow-clone-depth`, and `snapshot.use-watchman` are not real config keys
- jj skill: fixed a semantic bug in the auto-rebase opt-out recipe, where `jj rebase -b C -d K` expands to `-s roots(K..C)` and drags the base commit onto the duplicate, defeating the recipe (now `--source`)

## [0.45.0] - 2026-07-29

### Added
- code-walkthrough skill: create self-contained interactive HTML documents that teach a code change (branch, PR, diff, or subsystem) to a reviewer with no prior knowledge — before/after code toggles, mermaid diagrams, step-through code walkers, playground widgets mirroring the logic under study, sidebar scrollspy, and light/dark themes. Encodes a 6-phase pipeline (extract via read-only agent fan-out → independently verify claims → spiral pedagogy structure → author in fragments → browser-verify with a headless browser → deliver) and ships a generic, domain-agnostic HTML shell template (`references/template-shell.html`) with the full CSS/JS component library and documented usage patterns

## [0.44.0] - 2026-07-03

### Changed
- model-routing skill (1.1.0): mandatory hard timeouts on every codex invocation, from a production incident (two `codex exec` chains hung 5+ hours at ~0.1 s CPU on dead network waits — a hung exec is indistinguishable from a quietly-working one, and a relay wrapper blocked on the Bash call can't even report status). Every example now ships wrapped in `timeout` (900 s implementation / 300 s read-only); new "Timeouts and hangs" reference section with the CPU-time-vs-process-age forensic and kill-the-whole-chain recovery; wrapper-agent pattern now requires the timeout rule verbatim in the wrapper prompt and one-codex-task-per-wrapper (or checkpoint reports). Also documents codex's built-in deadlines (`stream_idle_timeout_ms` 5 min, `stream_max_retries` 5, `request_max_retries` 4, MCP startup 30 s / tool 300 s — verified in the codex source) and why an external `timeout` is still required: the observed hangs happened with all built-ins at defaults

## [0.43.0] - 2026-07-01

### Added
- model-routing skill: install and maintain a "model routing" section in a project's CLAUDE.md that teaches the orchestrating Claude which model to use for which work — a per-model cost/intelligence/taste rankings table with defaults-not-limits escalation rules, plus the mechanics for reaching each model (Agent/Workflow `model` parameter for Claude models; `codex exec` for GPT models, including the thin sonnet-wrapper pattern for using Codex inside workflows and subagents). Ships a customizable CLAUDE.md section template (`references/claude-md-template.md`) and a `codex exec` flag reference verified against the Codex CLI source (`references/codex-cli.md`). Adapted from Theo's multi-model CLAUDE.md workflow (https://x.com/theo/status/2072481845363822914, https://x.com/theo/status/2072482460122964067)

## [0.42.1] - 2026-06-25

### Changed
- fuzzy-filter skill & fuzzy-search MCP: documented the escaped-space (`\ `) phrase idiom and the real code-navigation patterns it composes into. A bare space is fzf's AND separator, so a multi-word phrase (a function/class signature) must backslash-escape its spaces — `'def\ parse_config` matches the contiguous phrase, whereas `'def 'parse_config` matches two independent terms. Added an escaped-space row to both the fuzzy-filter `SKILL.md` and the fuzzy-search `README.md` syntax tables; added a "Code-navigation idioms" table to `SKILL.md` (jump-to-definition `'def\ name`, symbol-minus-tests `'Symbol !tests/`, symbol+area+skip-tests) distilling the shape "exact term(s) with `\ ` for phrases + `!path` exclusions"; and added two combined-operator examples to the `fuzzy_search_content` tool docstring (operators were previously shown only in isolation). Docs only — no behavior or tool-signature change; the backslash is a literal character passed straight to `fzf --filter`, so the idiom works identically on the CLI and through the MCP `fuzzy_filter` argument.
- statusline skill: folded the "Responsive Width-Aware Wrapping" packer directly into the dual-VCS reference script (it was previously documented only as a separate, opt-in section). The script now ends with a greedy segment packer using a *parallel* `seps[]` array — so a wide terminal reproduces the original `model | dir [jj …] [git …] | ctx N%` layout byte-for-byte while a narrow one wraps at segment boundaries — and the reference script now also includes the context-window `ctx N%` segment. Output examples gained the `ctx` suffix and a narrow-terminal wrapped example; Design Notes and the wrapping section were reconciled to describe the now-embedded packer. Mirrors the deployed `~/.claude/statusline-command.sh`

## [0.42.0] - 2026-06-19

### Added
- fuzzy-search skill: `extract_pdf_pages` page cap, configurable via `MCP_FUZZY_MAX_PDF_PAGES` (default 500; `0` disables). Guards against a pathological range (e.g. `pages="1-100000"`) buffering every page's extracted text/HTML at once; applied after deduplicating the requested indices and before extraction (so duplicates don't consume the budget). When the cap trips the result is trimmed and gains additive `truncated`/`truncation_note` keys (the note names the original requested count) via the shared `_with_truncation` helper. Tool signature and existing result keys are unchanged; the default leaves typical extractions byte-identical.

### Fixed
- fuzzy-search skill: `extract_pdf_pages` called `doc.get_page_labels()` (which rebuilds the whole-document label list each call) inside both the per-page range-mapping loop and the per-page extraction loop — O(pages × labels). It is now fetched once and cached right after `fitz.open` (a single O(1) call; on a 10-page label range, measured 20 calls → 1), with byte-identical extracted content and labels.

## [0.41.0] - 2026-06-19

### Fixed
- fuzzy-search skill: unbounded memory on large result sets. The default `fuzzy_search_content` (standard) path buffered the entire `rg --json` stream plus a full candidate list, mapping, and fzf-input copy at once — amplifying a corpus ~150× (a measured ~20 MB corpus drove ~3 GB Python-side peak), and `limit` only trimmed returned rows without bounding peak. Peak is now bounded by configurable caps and independent of corpus size.
- fuzzy-search skill: `fuzzy_search_files` multiline mode — added the missing `subprocess.check_output` timeout (the only subprocess call lacking one; could hang forever), replaced the O(n²) `bytes += record` accumulation with `b"".join(...)`, and added binary-file skipping, an fzf timeout, and fzf stderr capture.

### Added
- fuzzy-search skill: three env-configurable bounded-memory caps applied before fzf — `MCP_FUZZY_MAX_LINES` (default 100000), `MCP_FUZZY_MAX_BYTES` (default 50 MiB), `MCP_FUZZY_MAX_FILE_BYTES` (default 1 MiB); set any to `0` to disable. When a cap trips, results gain additive `truncated`/`truncation_note` keys (and log a warning) instead of silently dropping data; the `{"matches": [...]}` shape and tool signatures are unchanged. The three search tools' descriptions document these keys so callers can interpret a truncated result.

### Changed
- fuzzy-search skill: the `fuzzy_search_content` standard path reads `rg --json` incrementally from the subprocess pipe (instead of `communicate()` buffering all output) and stops at the cap; the `{file, line, content}` reconstruction mapping is retained (so the existing context/colon-path/encoding fixes are not regressed) but is now bounded by the line cap. `fuzzy_search_files` multiline was brought to parity with the hardened multiline content path, and `fuzzy_search_documents` gained the same candidate cap on its parse loop.

## [0.40.0] - 2026-06-19

### Added
- statusline skill (v1.3.0): "Responsive Width-Aware Wrapping" section — detect the terminal width via the `COLUMNS`/`LINES` env vars (set by Claude Code v2.1.153+, with a `${COLUMNS:-80}` fallback) and wrap a long statusline onto multiple lines with a greedy segment packer that breaks at logical segment boundaries. Documents why `tput cols`/`stty size`/`/dev/tty` cannot work (Claude Code captures stdout, JSON arrives on stdin), the ANSI/OSC 8 measurement caveat, and that the stdin JSON carries no width field

## [0.39.0] - 2026-06-19

### Added
- agent-skill-init skill (v1.0.0): lightweight scaffolder for creating **repo-local Agent Skills** following the open [agentskills.io](https://agentskills.io) specification — distinct from skill-creator and skill-reviewer. Scaffolds the skill directory, writes a spec-compliant `SKILL.md` with valid `name`/`description` frontmatter under `.agents/skills/` (or `.claude/skills/`), and validates the result with `skills-ref`
- agent-skill-init skill: vendored the official `skills-ref` validator verbatim (Apache-2.0, upstream commit `5d4c1fd`) under `plugins/agent-skill-init/skills/agent-skill-init/vendor/skills-ref/` so validation runs via `uv`/`uvx` with no external install; provenance and attribution in `vendor/VENDOR.md`

## [0.38.0] - 2026-06-15

### Added
- pytest skill (v1.0.0): new skill for the **pytest testing framework** and the Python idioms that set it apart from `unittest` — plain `assert` (rewritten for rich introspection), dependency-injected `@pytest.fixture`, `@pytest.mark.parametrize`, `skip`/`skipif`/`xfail` + custom markers, `pytest.raises`/`warns`/`approx`, builtin fixtures (`tmp_path`/`monkeypatch`/`capsys`/`caplog`), the CLI (`-k`/`-m`/`-x`/`--lf`/`--pdb`/node ids), config (`pyproject.toml`/`pytest.ini`/`pytest.toml`, `addopts`, `testpaths`, `--import-mode`), and plugins/hooks (`conftest.py`, `pytest_*`, xdist/cov). `SKILL.md` (321 lines) + 9 references (fixtures, builtin-fixtures, parametrize, markers-skip-xfail, assertions, cli-usage, configuration, plugins-hooks, version-features). Includes inline `(pytest N.M+)` version annotations — bedrock (stable since pytest 6.x) left untagged, taggable surface from 7.0 — every pin verified against the pytest changelog, plus a `version-features.md` feature→version lookup. Authored against the pytest source tree at 9.1.0/9.2.0.dev0. Built by an opus agent team (TeamCreate) with per-domain authors + a dedicated version-tag auditor.

## [0.37.0] - 2026-06-11

### Added
- handoff skill (v1.3.0): `--tracked` option — git-visible workspace handoffs (cleans up any leftover `handoff-*.md` exclude line, stages the file, offers commit + push as the cross-machine transfer path, `git pull`-aware next-session starter)

## [0.36.0] - 2026-06-11

### Added
- handoff skill (v1.1.0): `--workspace` option — save the handoff doc to the workspace root instead of the OS temp directory (left untracked/uncommitted unless asked)
- handoff skill (v1.2.0): predictable `handoff-<project>-<timestamp>.md` filenames with a closing path announcement + next-session starter; `references/handoff-template.md` section template (decisions-with-rationale and dead-ends-tried always captured); state anchors + verify-state commands for staleness detection; when-not-to-use guidance (`--resume`/`--continue`, memory vs handoff separation); `--workspace` docs auto-ignored via `.git/info/exclude`. Body no longer verbatim from upstream (core instructions retained)

## [0.35.0] - 2026-06-11

### Added
- handoff skill: new skill ported from [mattpocock/skills](https://github.com/mattpocock/skills/tree/main/skills/productivity/handoff) (MIT, body verbatim; handoff skill v1.0.0) — compacts the current conversation into a handoff document for a fresh agent (OS temp dir, "suggested skills" section, artifact references instead of duplication, secret/PII redaction, optional argument tailoring the doc to the next session's focus). Only marketplace divergence: frontmatter description extended with house-convention "Use when..." triggers

## [0.34.0] - 2026-06-11

### Added
- statusline skill (v1.2.0): jj ⇄ git out-of-sync segment for colocated repos (git HEAD vs jj's `git_head()`, directional `git +N`/`jj +N` counts) and a detached-HEAD fallback (`detached @ <short-hash>`) without which jj-colocated repos never showed the git segment; both live-verified

### Fixed
- statusline skill (v1.2.0): IFS tab field-collapse bug in the jj template parsing made every jj repo show a phantom `conflict` and silently disabled jj ahead/behind — empty template fields now use `-` placeholders

## [0.33.0] - 2026-06-11

### Added
- linear skill (v2.5.0): `create-project --team <team-key-or-name>` flag — resolves by team key then name, errors cleanly on no match, keeps the workspace-first-team default (now labeled as such with a hint). Closes the multi-team-workspace gap observed during the v2.4.0 live test; live-verified (key resolution, error path, cleanup) against the real workspace
- fuzzy-filter skill (v1.0.1): full fzf extended-search token table (exact-boundary `'wild'`, inverse anchors, batch-mode `--exact` note) and a "Clipboard & editor hand-off" recipe section — batch analogs of interactive fif/fiv-style zsh helpers over `file:line:content` rows (`ffq`/`fifq`/`fivq` functions, single-file field-shift recipes); verified against fzf 0.73.1
- fuzzy-search plugin (v1.1.2): README "Search query syntax (`fuzzy_filter`)" section with the full fzf extended-search token table
- fzf skill (v1.1.1): documented `-e`/`--exact` mode with the `'`-prefix "unquote" footnote; `(fzf 0.55+)` exact-boundary-match annotation and 0.55/0.60 (`--accept-nth`) rows in references/version-features.md

### Fixed
- fuzzy-filter skill (v1.0.1): `--with-nth` does not affect `fzf --filter` output (it only restyles the interactive UI) — the "hide `file:line:` from output" recipe and field-scoping table now use `--accept-nth` `(fzf 0.60+)` with a `cut -d: -f3-` pre-0.60 fallback

## [0.32.1] - 2026-06-11

### Fixed
- linear skill (v2.4.1): live end-to-end test of v2.4.0 against a real workspace (every mutating script exercised via marked, immediately-trashed test artifacts) surfaced one bug, now fixed — `project-status` resolved the target status by category type + position only, which picked a `started`-type "To Do" over "In Progress" in a workspace with multiple same-type statuses; `findProjectStatusByType` now prefers a same-type status matching the user's input by normalized name

## [0.32.0] - 2026-06-11

### Changed
- linear skill (v2.4.0): SDK-first overhaul authored by an agent team (2 researchers, 3 authors, 2 verifiers) and verified against the official `linear/linear` monorepo source plus live read-only API checks — `sdk.md` rewritten as a typecheck-verified `@linear/sdk` 86 reference (lazy-relation trap, filtering comparator cookbook, `paginate`/`fetchNext`, `LinearError` hierarchy + rate limits, `rawRequest` escape hatch, file upload, webhooks); tool routing recast as MCP-interactive / SDK-programmatic / raw-GraphQL-last-resort; all bundled scripts moved off raw GraphQL onto typed SDK calls (16 `rawRequest` + 5 hand-rolled `fetch` eliminated, `(client as any)` casts removed, `updateIssueBatch` bulk sync, modern `statusId` project updates, full pagination, typed error formatting via new `lib/errors.ts`); fixed the wrong-team `create-issue` bug, the nonexistent `linear-helpers.mjs` references, broken `sdk.md` examples, and `sync.md`'s fictional CLI. See `changelogs/linear.md` for the full breakdown

### Fixed
- linear skill (v2.3.2): replaced the deprecated MCP connection guidance (`npx mcp-remote https://mcp.linear.app/sse` + `LINEAR_API_KEY` env) with the current native HTTP transport (`claude mcp add --transport http linear-server https://mcp.linear.app/mcp`, OAuth) in `SKILL.md` and `troubleshooting.md` — the old `/sse` config now fails OAuth with a protected-resource mismatch, which is documented along with its fix; corrected dead tool references (`update_issue` → `save_issue`, community-server `linear_search_issues` → `list_issues`) verified against the live official server; removed the varlock step wiring `LINEAR_API_KEY` into the MCP env (the official server uses OAuth, not the key); added `mcp__linear-server` to `allowed-tools`; bumped `@linear/sdk` from `^68.1.0` to `^86.0.0` (latest in the official `linear/linear` monorepo — typecheck, all 66 unit tests, setup diagnostic, and a live read-only query pass on 86.0.0, and the only breaking schema removals in the 76→86 range are unused by the bundled scripts). Diverges the vendored skill from upstream `wrsmith108/linear-claude-skill`

## [0.31.0] - 2026-06-11

### Added
- uv skill: new skill for **uv** — Astral's fast Python package & project manager (one binary replacing pip/pipx/pyenv/poetry/virtualenv) — authored against the uv source (dev tree past **0.11.20**; the repo's meticulous `CHANGELOG.md` as the primary version source) with every flag and workflow empirically verified on the installed **uv 0.11.2** (uv skill v1.0.0). Ships a `SKILL.md` spine (the four-surface mental model — projects/scripts/tools/python, install + self-update, six verified core workflows, quick-reference, troubleshooting) and four references: `projects.md` (`uv init/add/sync/lock/run/tree/export`, dependency groups (PEP 735) vs extras, `[tool.uv.sources]`, workspaces, `uv version` + bump, `uv build`/`uv publish` incl. trusted publishing, the universal-lockfile model), `scripts-tools-python.md` (PEP 723 inline-metadata scripts + script lockfiles, `uvx`/`uv tool`, `uv python` toolchain management, `uv venv`), `pip-config.md` (the `uv pip` interface + deviations from pip, caching, config discovery (`[tool.uv]` vs `uv.toml`) + `UV_*` env vars, named indexes + auth (`uv auth`), resolution strategies/overrides/constraints/`--exclude-newer`, `--torch-backend` where it actually lives), and `version-features.md` (37 source-cited `feature → minimum uv version` rows (0.4.x→0.11.x, preview features labeled) plus a "Breaking/renamed across 0.x minors" subsection — `uv version` repurposed 0.7.0, `--index-url` deprecation 0.4.23, `uv_build` default 0.8.0, TLS overhaul 0.11.0). Inline `(uv 0.X+)` annotations throughout; bedrock (≤0.4.0, Aug 2024) left unannotated ("unlisted = long-standing"). Writer verification against the live binary corrected several details over the research dossier (e.g. `uv auth` subcommands are `login/logout/token/dir`; `uv sync`/`uv run` have only `--no-dev`/`--only-dev`, not `--dev`; `uv tool upgrade` has no `--upgrade-package`), and the hidden 0.11.20-only `uv upgrade` command was deliberately left undocumented

## [0.30.0] - 2026-06-11

### Added
- kubernetes skill: new skill for **Kubernetes** — the `kubectl` CLI + core resource/manifest authoring layer — authored against the Kubernetes source (dev tree ~1.37; per-minor `CHANGELOG/CHANGELOG-1.x.md` + the feature-gate stage metadata in `pkg/features/kube_features.go`) with CLI items empirically verified on the installed kubectl **v1.28.2** (client-side; no cluster) (kubernetes skill v1.0.0). Ships a `SKILL.md` spine (declarative desired-state mental model, kubeconfig/contexts, six core workflows — deploy+expose, inspect a failing pod, apply/diff/rollout, exec/logs/port-forward, offline manifest generation with `--dry-run=client`, RBAC checks with `auth can-i` — plus quick-reference and a Pod-status troubleshooting table) and four references: `kubectl.md` (verbs, output formats/jsonpath, client vs server-side apply, rollout, debug with ephemeral containers, drain/taint, explain/api-resources, kustomize, scripting patterns — every flag verified against kubectl 1.28.2 `--help`; documents which `kubectl create` generators work offline and that `run`/`expose`/`autoscale`/`create role` contact the API server even under `--dry-run=client`), `workloads.md` (Pod spec essentials incl. native sidecars, Deployment/StatefulSet/DaemonSet, Job/CronJob incl. podFailurePolicy & successPolicy, HPA v2, PDB, scheduling/affinity/topology spread — field shapes verified against `staging/src/k8s.io/api/`), `cluster-resources.md` (Service/Ingress/NetworkPolicy, ConfigMap/Secret incl. update-propagation caveats, PV/PVC/StorageClass, RBAC, ServiceAccount bound tokens, DNS, downward API, kubeconfig structure), and `version-features.md` (41 source-cited `feature → minimum Kubernetes version` rows annotated by GA version with beta-on noted, plus explicitly-flagged not-yet-GA items). Inline `(k8s 1.X+)` annotations throughout; bedrock (GA ≤ ~1.20) left unannotated ("unlisted = long-standing"). Cross-linked with the k3s skill (k3s = the distribution/cluster layer; kubernetes = everything you run against it)

### Changed
- k3s skill: disambiguation note now points to the new sibling kubernetes skill for `kubectl`/resource usage instead of deferring to "Kubernetes documentation" (k3s skill v1.0.1)

## [0.29.1] - 2026-06-10

### Fixed
- sequential-thinking plugin (v1.0.3): audit fixes — corrected the README's advertised tool id to the plugin-namespaced `mcp__plugin_sequential-thinking_sequential-thinking__sequentialthinking` form (the README still showed the directly-configured form) and re-synced the README `.mcp.json` snippet with the real file (`--no-config`, added in 1.0.2); added `--no-config` to the script shebang so direct execution gets the same index isolation as the plugin launch path; bounded the `mcp` dependency to `>=1.9.4,<2` (was an unbounded `mcp>=0.1.0` silently floating to 1.27.x while code comments claimed "pinned mcp==1.9.4" — comments corrected, runtime behavior verified unchanged on the current SDK: all 58 tests pass and the stdio handshake succeeds); removed the nonstandard `[project.optional-dependencies]` table from the PEP 723 block. The server script now intentionally diverges from the verbatim `mcp-personal` copy — port upstream to re-converge
- ultrathink skill (v1.1.2): documented the interplay with Claude Code's native `ultrathink` extended-thinking keyword (both can trigger on the same prompt; the skill externalizes reasoning as visible tool calls), made the `DISABLE_THOUGHT_LOGGING` guidance actionable for plugin installs, and noted the server's `≥ 1` numeric parameter constraints
- Synced `.claude-plugin/plugin.json` versions with marketplace.json across all four MCP plugins (file-search → 1.0.1, fuzzy-search → 1.1.1, sqlite → 1.0.1, sequential-thinking → 1.0.3) — all were stuck at their initial 1.0.0

## [0.29.0] - 2026-06-09

### Added
- **PostgreSQL skill suite** — five focused, non-overlapping skills covering PostgreSQL, authored in parallel by an agent team against the PostgreSQL source tree (dev tree at **19beta1**, so the stable line is **PG 18** and **PG 19** is beta). Every skill mirrors the duckdb gold-standard pattern (a `SKILL.md` spine under 500 lines + a `references/` directory with a source-cited `version-features.md`), carries inline `(pgNN+)` version annotations, and leaves **bedrock** (features stable since the 9.x era) unannotated ("unlisted = long-standing"). All version pins were verified against the in-tree SGML docs (`doc/src/sgml/ref/`, topic SGML, and `release-19.sgml`) cross-checked with postgresql.org release notes — nothing guessed; unsourced features were treated as bedrock.
- psql skill: new skill for **psql**, PostgreSQL's interactive terminal client and SQL script runner (psql skill v1.0.0). `SKILL.md` (325 lines) + 5 references — `meta-commands.md` (the `\d`/`\copy`/`\watch`/`\gexec`/`\if` backslash catalog), `connection.md` (conninfo/URIs, `PG*` env, `~/.pgpass`, service files, SSL/multi-host, precedence), `scripting.md` (agent/CI patterns, `ON_ERROR_STOP`, exit codes, transactions, `FETCH_COUNT`, `.psqlrc`), `pipeline.md` (extended-protocol/pipeline family), and `version-features.md` (33 sourced rows, pg14→pg19). Corrected three commonly-mis-pinned facts via the versioned manuals: the pipeline family + `\parse`/`\bind_named`/`\close_prepared` are **pg18+** (not pg17; there is no `\close` — it is `\close_prepared`), `\getenv` is **pg15+** (pg14 added only `\dX`), and `\watch` sub-features split across pg16/pg17/pg18. Documents `\restrict`/`\unrestrict` as a CVE-2025-8714 security-minor backport (13.22/14.x/15.x/16.10/17.6/18+) rather than a clean major-version feature.
- postgres-sql skill: new skill for the **PostgreSQL SQL dialect & data types** (postgres-sql skill v1.0.0). `SKILL.md` (401 lines) + 6 references — `dml-returning.md`, `queries.md`, `json.md`, `data-types.md`, `partitioning.md`, `version-features.md` (32 sourced rows, pg10→pg19beta). Resolves the SQL/JSON **pg16-vs-pg17** split precisely: pg16 = `IS JSON` + the `JSON_ARRAY`/`JSON_ARRAYAGG`/`JSON_OBJECT`/`JSON_OBJECTAGG` constructors + `ANY_VALUE()`; pg17 = the `JSON_TABLE`/`JSON_QUERY`/`JSON_VALUE`/`JSON_EXISTS` query functions **and** `JSON()`/`JSON_SCALAR()`/`JSON_SERIALIZE()`. Other verified pins: `MERGE` base pg15 with `RETURNING`/`merge_action()`/`WHEN NOT MATCHED BY SOURCE` pg17; `RETURNING OLD/NEW` pg18; **VIRTUAL generated columns pg18 and now the default** (flagged to write `STORED` explicitly); multiranges + `DETACH … CONCURRENTLY` pg14; recursive-CTE `SEARCH`/`CYCLE` pg14; hash/`DEFAULT` partitions pg11; CTE `MATERIALIZED` + jsonpath pg12.
- postgres-performance skill: new skill for **PostgreSQL query & performance tuning** (postgres-performance skill v1.0.0). `SKILL.md` (362 lines) + 6 references — `explain.md`, `reading-plans.md`, `indexes.md`, `statistics-and-planner.md`, `vacuum-and-bloat.md`, `version-features.md` (~60 sourced rows). Verified EXPLAIN-options matrix: `SETTINGS` pg12, `WAL` pg13, `GENERIC_PLAN` pg16, `SERIALIZE`+`MEMORY` pg17, `BUFFERS` auto-on-with-`ANALYZE` pg18, and a new `IO` option (AIO stats) in **pg19 beta**. Corrects the parallel-query timeline (parallel aggregate + nested-loop/hash joins debuted in 9.6; only Parallel Hash + Parallel Append are pg11) and documents the **pg19 `REPACK`** command deprecating `VACUUM FULL` (with the pg18-and-earlier fallback). Covers the six index types (btree/GIN/GiST/SP-GiST/BRIN/hash), covering `INCLUDE` (pg11), `REINDEX CONCURRENTLY` (pg12), and extended statistics (`CREATE STATISTICS` pg10; MCV pg12).
- postgres-admin skill: new skill for **PostgreSQL server administration & operations** (postgres-admin skill v1.0.0). `SKILL.md` (372 lines) + 6 references — `config.md`, `auth-roles.md`, `backup-recovery.md`, `replication.md`, `monitoring.md`, `version-features.md` (84 sourced rows, pg10→pg19). Precisely pinned: incremental backup + `pg_combinebackup` + failover-slot sync (`sync_replication_slots`) pg17; `pg_stat_io` pg16; logical-replication row filters + column lists + `FOR TABLES IN SCHEMA` pg15; `scram-sha-256` available pg10 / default pg14; the predefined-roles timeline (`pg_read/write_all_data` pg14 → `pg_maintain` pg17 → `pg_signal_autovacuum_worker` pg18); `pg_stat_checkpointer` split pg17; `recovery.conf` removal pg12. Mines pg19-beta additions (`effective_wal_level`, `pg_hosts.conf`, `CHECKPOINT` options, non-text `pg_dumpall`, new stat views) from `release-19.sgml`.
- postgres-extensions skill: new skill for **PostgreSQL extension management + the bundled `contrib` catalog** (postgres-extensions skill v1.0.0). `SKILL.md` (319 lines) + 3 references — `contrib-catalog.md` (559 lines cataloging all ~44 `CREATE EXTENSION` modules plus the LOAD-only/preload modules and client programs), `management.md` (`CREATE`/`ALTER`/`DROP`, the file/`.control` model, catalogs, trusted mechanics, the preload matrix, dump/restore), and `version-features.md` (34 sourced rows, pg10→pg19beta). Key verified facts: `gen_random_uuid()` graduated to **core in pg13** (pgcrypto's copy is now a wrapper); `uuidv7()`/`uuidv4()` core in pg18; **trusted extensions (pg13)** with the 20-module default list taken verbatim from in-tree `contrib.sgml`; `auto_explain`/`pg_overexplain`/`pg_plan_advice` are LOAD-only (no `CREATE EXTENSION`); `adminpack` removed in **pg17**; `pg_surgery` pg14, `pg_walinspect` pg15, `pg_overexplain`/`pg_logicalinspect` pg18, `pg_plan_advice`/`pg_stash_advice` pg19-beta. Notes that a `.control` `default_version` is **not** the PostgreSQL version.

## [0.28.0] - 2026-06-08

### Added
- jq skill: new skill for **jq** — the command-line JSON processor and its filter language — scoped to the CLI + filter language + builtin library, authored against the jq source (jqlang/jq, dev tree past jq-1.8.2rc1) with every example verified on the installed CLI **jq-1.7.1** (jq skill v1.0.0). Ships a `SKILL.md` spine (the filter/stream mental model, install, invocation, seven runnable core workflows — extract with `-r`, `select`/`map`, reshape objects, `@csv`/`@tsv`, slurp+aggregate/`group_by`, `--arg`/`$ENV`, `-f` program file — plus agent usage, quick-reference, and troubleshooting) and four references: `cli.md` (every flag verified against `jq --help`, I/O & slurp modes, the full exit-code set, `$ARGS`/`$ENV`, modules, agent patterns), `language.md` (path expressions, pipe/comma, construction, operators, `//`, `if`/`try`/`?`, `reduce`/`foreach`, variables & destructuring + `?//`, `def`/recursion, `label`/`break`, string interpolation, assignment + path-expression semantics, modules), `builtins.md` (the function library grouped: types, arrays/objects, regex, format strings, math, dates, streaming, SQL-style, debug), and `version-features.md` (35 source-cited `feature → minimum jq version` rows for 1.7/1.7.1/1.8 + a labeled "Removed" subsection). Inline `(jq 1.X+)` version annotations throughout, sourced from the repo's `NEWS.md` cross-checked with the versioned manuals (`docs/content/manual/v1.6`→`v1.8`), git blame on `src/builtin.jq`, and empirical CLI boundary tests; bedrock (≤1.6, 2018) left unannotated ("unlisted = long-standing"). Documents three commonly-assumed features that do **not** exist in jq (`@base32`/`@base32d`, `toarray`, `dateadd`) and the 1.7 removals (`--argfile`, `leaf_paths`, `recurse_down`)

## [0.27.0] - 2026-06-05

### Added
- duckdb skill: new skill for **DuckDB** — the in-process, columnar, vectorized OLAP SQL engine shipped as a single zero-dependency binary ("SQLite for analytics") — scoped to the CLI + SQL authoring surface and authored against the DuckDB source (dev tree past v1.5.3) with every example verified on the installed CLI **v1.3.2** (duckdb skill v1.0.0). Ships a `SKILL.md` spine (mental model, when-to-use vs SQLite/Postgres, install, the `duckdb` CLI at a glance, six runnable core workflows — direct file query, persistent vs `:memory:`, CSV→Parquet via `COPY`, friendly-SQL exploration, httpfs/S3, `ATTACH` Postgres/SQLite — plus agent-usage, quick-reference, and troubleshooting) and four references: `cli.md` (every flag + dot-command verified against `duckdb -help`/`.help`, output modes, non-interactive/agent patterns), `sql-dialect.md` (friendly-SQL differentiators: FROM-first, `SELECT * EXCLUDE/REPLACE`, `COLUMNS()`, `GROUP BY/ORDER BY ALL`, `QUALIFY`, `PIVOT`/`UNPIVOT`, ASOF/positional joins, nested types + lambdas + comprehensions, `SUMMARIZE`, `USING SAMPLE`, `PREPARE`), `data-io.md` (replacement scans, `read_csv`/`read_parquet`/`read_json`, `COPY … TO` with partitioning, `EXPORT`/`IMPORT DATABASE`, `ATTACH` for duckdb/sqlite/postgres/mysql, the extension system + httpfs/S3 `CREATE SECRET`, and EXPLAIN/PRAGMA/SET ops), and `version-features.md` (47 source-cited `feature → minimum DuckDB version` rows, 1.1.0→1.5.0). Inline `(duckdb vX.Y+)` version annotations throughout, sourced from duckdb.org release blogs cross-checked with git tags and empirical CLI boundary tests (no in-repo CHANGELOG exists); bedrock (≤1.0 GA, June 2024) left unannotated ("unlisted = long-standing"). Documents the verified nuance that database encryption's `ENCRYPTION_KEY` option already works in 1.3.x though documented as a 1.4.0 feature, and the `-readonly`-needs-a-file-DB gotcha

## [0.26.0] - 2026-06-05

### Changed
- jj skill: expanded coverage of the "already-pushed / colocated-repo" reality that greenfield examples never exercised (jj skill v1.7.0) — every claim re-verified against live `jj` 0.41.0 before shipping:
  - **SKILL.md**: new "Colocated repos: Git sees `@` as uncommitted" pitfall (Git's `HEAD` tracks `@`'s parent, so `@`'s changes look uncommitted to Git; `git checkout`/`git switch` and git-based tooling can abort — *only* when the target branch touches the same files — fixed by parking `@` with `jj new <bookmark>`); a one-line "reorder a pushed/stacked branch" pointer in Pushing Changes; broadened the "Immutable commit error" note to include untracked remote bookmarks and to show `--ignore-immutable` in both global and subcommand position; refined the merge-commit pitfall to note empty/description-less `@` auto-abandons.
  - **references/github-workflow.md**: new "Reordering an Already-Pushed / Stacked Branch" recipe (`jj rebase --ignore-immutable -s … -d …` → `jj git push --bookmark …`, which is force-with-lease-safe by default; plain-git `git push --force-with-lease` alternative).
  - **references/commands.md**: documented that `jj squash --from <child> --into <parent>` relocates the child's bookmark onto the parent (with the `-m`/`--use-destination-message` non-interactive caveat), and that `--ignore-immutable` works in subcommand position.

### Fixed
- jj skill: corrected the immutable-commits default in `references/configuration.md` (two sites). The real default is `builtin_immutable_heads()` = `trunk() | tags() | untracked_remote_bookmarks()` — trunk, tags, and **untracked** remote bookmarks — not `trunk() | tags()` as previously labeled "the default". Branches pushed with `jj git push` are tracked (mutable); branches managed by external git tooling (git/gh/git-chain) arrive untracked (immutable). This aligns `configuration.md` with the already-correct `references/revsets.md`. (Note: the source improvement proposal's own wording — "any commit a remote bookmark points to" — was itself inaccurate; verification against jj 0.41.0 established the untracked-only rule, and the invalid `jj git push --force-with-lease` it suggested was dropped since `jj git push` is lease-safe by default.)

## [0.25.1] - 2026-06-05

### Added
- obsidian-bases skill: folded in four stable items from the current official Bases docs that the upstream port omitted (obsidian-bases skill v1.0.1) — each verified against help.obsidian.md before adding:
  - `random()` global function (`random(): number`, refreshes on each view load) in `references/FUNCTIONS_REFERENCE.md`. Source: https://help.obsidian.md/bases/functions
  - `file.file` property (the file object itself, only usable in specific functions) in the `SKILL.md` file-properties table. Source: https://help.obsidian.md/bases/syntax
  - an Arithmetic Operators table (`+` `-` `*` `/` `%` `( )`) under Formula Syntax in `SKILL.md`. Source: https://help.obsidian.md/bases/syntax
  - the inline `base` code-block embed method (define a base in a note via a fenced ` ```base ` block) in `SKILL.md`. Source: https://help.obsidian.md/bases/syntax
  - `SKILL.md` `## Credits` now notes these local additions.
- Deliberately NOT added (could not be confirmed against the official docs): a view-level `sort:` YAML key (docs show only `order`/`groupBy`; sorting is UI-only on the Views page) and Duration `.years`/`.months`/`.weeks` fields (the official functions page has no Duration field table at all). Left out to avoid shipping unverified syntax.

## [0.25.0] - 2026-06-05

### Added
- obsidian-bases skill: new skill for authoring **Obsidian Bases** (`.base` files) — the YAML format that turns notes into database-like table/cards/list/map views with filters, computed formulas, and summary aggregations — ported **verbatim** from the upstream [obsidian-bases](https://github.com/kepano/obsidian-skills/tree/main/skills/obsidian-bases) skill by Steph Ango (@kepano), MIT (obsidian-bases skill v1.0.0). Ships a `SKILL.md` spine (creation workflow; the `.base` schema; filter syntax + operators and recursive and/or/not; the three property types and the `file.*` properties table; the `this` keyword; formula syntax; key functions + the Duration `.days` caveat and date arithmetic; the four view types; default summary formulas; three complete worked examples — task tracker, reading list, daily-notes index; base embedding; YAML quoting rules; troubleshooting) plus `references/FUNCTIONS_REFERENCE.md` (the complete per-type function reference: global, Any, Date, Duration, String, Number, List, File, Link, Object, RegExp). The reference file is byte-identical to upstream; `SKILL.md` adds only a `## Credits` attribution block

## [0.24.1] - 2026-06-05

### Fixed
- obsidian-markdown skill: corrected three details to match the current official Obsidian docs (obsidian-markdown skill v1.0.1) — a first marketplace-local divergence from the verbatim upstream port:
  - **Tag rules**: removed the inaccurate "numbers (not first character)" restriction (in `SKILL.md` and `references/PROPERTIES.md`). The real rule is that a tag must contain at least one non-numeric character (`#1984` is invalid, `#y1984` is valid); also note that most Unicode characters, including emoji, are allowed. Source: https://help.obsidian.md/tags
  - **Property types** (`references/PROPERTIES.md`): removed "Links" from the property-type table — the core set is six types (Text, List, Number, Checkbox, Date, Date & time). Wikilinks are not a distinct type; they are stored inside a quoted Text or List value (the `related: "[[Other Note]]"` example is preserved as a note). Source: https://help.obsidian.md/properties
  - **Embeds** (`references/EMBEDS.md`): added the previously-omitted canvas embed (`![[My canvas.canvas]]`, which renders shapes but not card text). Source: https://help.obsidian.md/embeds
  - `SKILL.md` `## Credits` now notes these local corrections.

## [0.24.0] - 2026-06-05

### Added
- obsidian-markdown skill: new skill for authoring **Obsidian Flavored Markdown** — the Obsidian-specific extensions on top of CommonMark/GFM (wikilinks `[[Note]]`, block IDs `^id`, embeds `![[...]]`, callouts `> [!type]`, frontmatter properties, tags, `%%comments%%`, `==highlights==`, LaTeX math, Mermaid, footnotes) — ported **verbatim** from the upstream [obsidian-markdown](https://github.com/kepano/obsidian-skills/tree/main/skills/obsidian-markdown) skill by Steph Ango (@kepano), MIT (obsidian-markdown skill v1.0.0). Ships a `SKILL.md` spine (creating-a-note workflow, per-feature syntax sections, complete worked example) plus three `references/` files (`CALLOUTS.md` — the 13 callout types + aliases, foldable/nested/custom-CSS; `EMBEDS.md` — note/image/audio/PDF/list/search embeds; `PROPERTIES.md` — property types, default props, tag rules). Reference files are byte-identical to upstream; `SKILL.md` adds only a `## Credits` attribution block

### Changed
- README.md: added a prominent `> [!WARNING]` admonition clarifying that this is Alberto Leal's personal marketplace built solely for his own workflow — he is the only intended/supported user, the skills and MCP servers encode personal conventions and may change or break without notice, and anyone else uses it entirely at their own risk with no support, stability, or backward-compatibility guarantees

## [0.23.0] - 2026-06-04

### Added
- ansible skill: new skill for **ansible-core** (the agentless automation engine), authored against the ansible-core **2.22.0.dev0** source (latest released 2.21; ansible skill v1.0.0). Covers the ten `ansible*` CLIs (`ansible` ad-hoc, `ansible-playbook`, `ansible-galaxy`, `ansible-vault`, `ansible-inventory`, `ansible-doc`, `ansible-config`, `ansible-console`, `ansible-pull`, plus an `ansible-test` scope note) and the authoring surface. Ships a `SKILL.md` spine (overview, CLI map, mental model, seven core workflows, ansible.cfg essentials, troubleshooting), `references/cli.md` (shared option groups + per-binary flag reference), `references/playbooks.md` (inventory, playbook anatomy, the source-verified variable-precedence backbone, loops/conditionals/templating, roles, collections/FQCN, delegation, strategies, handlers, tags, check/diff/idempotency), `references/config-vault.md` (ansible.cfg precedence + per-section settings with `ANSIBLE_*` env vars, and the Ansible Vault deep dive), and `references/version-features.md` (37 source-verified `feature → minimum ansible-core version` rows, 2.15→2.21). Inline `(ansible-core X.Y+)` version annotations sourced from maintainer-declared `version_added:` metadata (bedrock left unannotated); documents FQCN (`ansible.builtin.*`), become methods (sudo/su/runas), strategies (linear/free/host_pinned/debug), and that ansible-core ships only `ansible.builtin` (everything else is collections)

## [0.22.0] - 2026-06-04

### Added
- teach skill: new skill that runs a Socratic teaching loop, quizzing you on a coding session until you have confirmed mastery of every concept (teach skill v1.0.0). Sources sessions from `~/.claude/projects/`, tracks a per-concept checklist (Problem / Solution / Broader Context), and never wraps up until every item is confirmed. Ported from the upstream `teach` skill by [alexknowshtml](https://github.com/alexknowshtml/claude-skills/tree/main/teach), itself based on a gist by ThariqS and a teaching concept by Suzanne. Ships a `SKILL.md` spine plus three `references/` files

## [0.21.0] - 2026-06-04

### Added
- k3s skill: new skill for the `k3s` lightweight CNCF-certified Kubernetes distribution, authored against the k3s **v1.35.0+k3s1** source (k3s skill v1.0.0). Covers the `k3s` multicall binary — `server` (~85 flags), `agent` (~45 flags), and the `token`/`etcd-snapshot`/`secrets-encrypt`/`certificate`/`check-config`/`completion` subcommands plus the `kubectl`/`crictl`/`ctr` passthroughs. Includes a `SKILL.md` spine (install, subcommand map, six core workflows: single-server, HA embedded etcd, external datastore, agent join, component disables, day-2 ops), `references/options.md` (exhaustive flag reference grouped by area, with K3S_* env equivalents and Hidden/Exp/Dep markers), `references/recipes.md` (HA bootstrap, airgap, private registries, CNI swap, secrets-encryption rotation, etcd snapshot + `cluster-reset` restore, cert rotation, remote kubeconfig, uninstall, upgrades), and `references/version-features.md` (21 source-verified `feature → minimum k3s version` rows, mirroring the git/fzf/fd/ripgrep skills). Inline `(k3s vX.Y+)` version annotations throughout (bedrock flags left unannotated); documents the `--disable` component set (coredns IS disable-able), token vs agent-token semantics, embedded-etcd odd-quorum, the config-file `.d` drop-ins + `+`-append semantics, and the disabled slice-flag comma-split quirk

## [0.20.1] - 2026-06-04

### Fixed
- file-search, fuzzy-search, sequential-thinking, and sqlite plugins (MCP): added `--no-config` to the `uv run` invocation in each plugin's `.mcp.json` so the server always resolves its pinned dependencies from the default PyPI index, independent of the *consuming* repo's uv configuration. Previously, launching Claude Code from a directory whose `pyproject.toml`/`uv.toml` declares a non-PyPI `[[tool.uv.index]]` with `default = true` (e.g. a private mirror) made `uv run --script` adopt that index; resolving `mcp>=0.1.0` (and PyMuPDF) then failed with "not found in the package registry" and every server reported `✘ failed` in `/mcp`. `--no-config` makes uv skip ambient project/user config and use PyPI (file-search 1.0.1, fuzzy-search 1.1.1, sequential-thinking 1.0.2, sqlite 1.0.1)

## [0.20.0] - 2026-06-04

### Added
- fuzzy-filter skill: new skill documenting the non-interactive `rg`/`fd`/`rga` → `fzf --filter` pipeline (the CLI technique behind the fuzzy-search MCP) — SKILL.md + references/pipelines.md (with the exact CLI equivalent of each fuzzy-search MCP tool) + references/pdf.md (fuzzy-search skill v1.0.0). Explicitly disambiguated from the interactive `fzf` skill and the `fuzzy-search` MCP; cross-linked from the fzf/ripgrep/fd skills

### Changed
- fuzzy-search plugin (MCP): hardened the rg→fzf pipeline (fuzzy-search MCP v1.1.0) — `fuzzy_search_content` now parses `rg --json` (fixes advertised-but-broken `-A`/`-B`/`-C` context, colons-in-paths, and encoding), `rg_flags` tokenized via `shlex.split` (quoted globs now work), subprocess timeouts on rg/rga/fzf, multiline skips binaries + avoids O(n²) buffering, PyMuPDF handles closed on error paths, and the stale fzf-ranking `xfail` test was fixed to pass for real. The bundled script now carries documented local patches (no longer byte-verbatim from `mcp-personal`)

## [0.19.0] - 2026-06-04

### Added
- ripgrep skill: new skill for the `ripgrep` (`rg`) command-line tool (a fast, gitignore-aware recursive `grep`), authored against ripgrep 15.x (ripgrep skill v1.0.0). Includes a `SKILL.md` spine, `references/options.md` (all 104 flags grouped by category), `references/recipes.md` (multiline/replace/custom-types/preprocessing/config/integration), and `references/version-features.md` (feature → minimum ripgrep version lookup, mirroring the git/fzf/fd skills). Inline `(rg X.Y+)` version annotations throughout (long-standing basics unannotated); documents that there is no bare `--hyperlink` flag (only `--hyperlink-format`), `--generate` replaced `--man`, and `--engine` replaced `--auto-hybrid-regex`

## [0.18.0] - 2026-06-04

### Added
- fd skill: new skill for the `fd` command-line tool (a fast `find` replacement), authored against fd v10.4.2 (fd skill v1.0.0). Includes a `SKILL.md` spine, `references/options.md` (exhaustive flag reference), `references/recipes.md` (command execution + tool integration), and `references/version-features.md` (feature → minimum fd version lookup, mirroring the git/fzf skills). Inline `(fd X.Y+)` version annotations throughout, with long-standing basics left unannotated; documents that fd has no `{n}`/positional placeholders and excludes master-only flags not in v10.4.2

## [0.17.0] - 2026-06-04

### Added
- fzf skill: `references/version-features.md` — a "feature → minimum fzf version" lookup (mirrors the git skill's version-features pattern), and inline `(fzf X.Y+)` version annotations across SKILL.md and all reference files. Versions verified against the fzf v0.73.1 CHANGELOG section headers (fzf skill v1.1.0)

### Changed
- fzf skill: full accuracy/currency refresh against fzf v0.73.1 — documented `--popup` (Zellij support) as primary with `--tmux` as alias, added `dashed` border, `--nushell`, `--preview-window=next`, `--id-nth`, `every(N)` event, footer actions, and the `toggle-wrap-word` default rebind; corrected the `ALT-R`/`toggle-raw` description; documented the smart-case default; hardened the git integration recipes and added a `transform` example; softened the actions.md "complete reference" claim

## [0.16.0] - 2026-06-04

### Added
- file-search plugin: new MCP-server plugin wrapping the upstream fd+fzf server (`mcp_fd_server.py`, ported verbatim from mcp-personal). Exposes `search_files` (fd regex/glob) and `filter_files` (fzf fuzzy) tools. Bundles the upstream test suite verbatim (`test_fd_server.py`, `test_simple.py`, `test_cli.py`, 49 cases, all passing against real fd/fzf) with a `pyproject.toml` dev extra and a `make test-file-search` target. Requires uv, fd, and fzf
- fuzzy-search plugin: new MCP-server plugin wrapping the upstream ripgrep+fzf server (`mcp_fuzzy_search.py`, ported verbatim). Exposes fuzzy content/file/document search (`fuzzy_search_files`, `fuzzy_search_content`, `fuzzy_search_documents`) plus PyMuPDF-backed PDF tools (`extract_pdf_pages`, `get_pdf_outline`, `get_pdf_page_count`, `get_pdf_page_labels`). Bundles the upstream test suite verbatim (`test_fuzzy_search.py`) with a `make test-fuzzy-search` target. Requires uv, ripgrep, and fzf (ripgrep-all for documents)
- sqlite plugin: new MCP-server plugin wrapping the upstream SQLite server (`mcp_sqlite_server.py`, ported verbatim). Exposes `query`, `execute`, `list_tables`, `describe_table`, `create_table`; read-only by default, writes opt-in via `--allow-writes` / `MCP_SQLITE_ALLOW_WRITES`. Bundles the upstream test suite verbatim (`test_sqlite_server.py`) with a `make test-sqlite` target. Requires only uv (sqlite3 is stdlib)
- Each new MCP plugin follows the established pattern (verbatim server under `scripts/`, `.mcp.json`, metadata-only `plugin.json`, `pyproject.toml` with `pythonpath=["scripts"]`, bundled tests via a `tests/conftest.py` path shim that keeps the upstream test modules verbatim)

## [0.15.2] - 2026-05-30

### Added
- sequential-thinking plugin: bundled the upstream test suite (`tests/test_sequential_thinking.py`, 58 cases) verbatim from `mcp-personal`, a `pyproject.toml` dev extra, and a `make test-sequential-thinking` target. All tests pass against the verbatim server copy, confirming the port is faithful. Establishes the per-plugin test pattern for MCP-server plugins (mirrors `chrome-cdp` / `react-best-practices`)

## [0.15.1] - 2026-05-30

### Fixed
- ultrathink skill: Corrected the Sequential Thinking tool reference to the plugin-namespaced id `mcp__plugin_sequential-thinking_sequential-thinking__sequentialthinking` (the form Claude Code registers when the server ships as a marketplace plugin). The previous `mcp__sequential-thinking__sequentialthinking` only applies to a directly-configured MCP server. Documented both forms and the `mcp__plugin_<plugin>_<server>__<tool>` naming pattern. Verified against the live installed plugin.

## [0.15.0] - 2026-05-30

### Added
- sequential-thinking plugin: the marketplace's first MCP-server plugin, bundling a Python port of the official `sequential-thinking` MCP server (`scripts/mcp_sequential_thinking.py`, a PEP 723 `uv run --script` script) that exposes one `sequentialthinking` tool (`mcp__sequential-thinking__sequentialthinking`) for dynamic, reflective, step-by-step problem-solving
- Establishes the MCP-server plugin pattern: server bundled under `scripts/`, registered via `.mcp.json`, referenced from the marketplace entry with `"mcpServers": "./.mcp.json"` instead of `"skills"`

### Changed
- ultrathink skill: Corrected the Sequential Thinking tool reference from underscores to hyphens (`mcp__sequential-thinking__sequentialthinking`), matching the live MCP server key `sequential-thinking`
- ultrathink skill: Documented the companion `sequential-thinking` MCP plugin as a prerequisite and noted the optional `DISABLE_THOUGHT_LOGGING` env var

## [0.14.0] - 2026-05-29

### Added
- git skill: references/version-features.md — consolidated "feature → minimum git version" lookup (git skill v1.1.0)

### Changed
- git skill: Add inline git-version-availability annotations ("(git X.Y+)") across SKILL.md and all reference files, with introduced/default-changed/removed notes

## [0.13.0] - 2026-05-29

### Added
- git skill: Advanced Git CLI mastery + recovery skill targeting git 2.54+ (v1.0.0)
- git skill: SKILL.md spine with object model, HEAD/index/worktree, three reset modes table, refspecs, an "Oh No" recovery quick-reference, safety/footgun rules, and a reference map
- git skill: 10 progressive-disclosure reference files (recovery, history-rewriting, branching-merging, inspection, refspecs-remotes, worktrees-stash, internals-plumbing, config-attributes-hooks, advanced-features, troubleshooting)
- git skill: Explicitly defers to conventional-commits, git-chain, git-absorb, and jj skills to avoid overlap
- hledger skill: Plain-text double-entry accounting with hledger (v1.0.0)
- hledger skill: Comprehensive SKILL.md with journal basics, commands, workflows, querying, multi-currency
- hledger skill: 6 reference files (commands, journal-format, queries, csv-import, reports, budgeting)
- style-extractor skill: Narrative construction layer for fiction with 10 structural dimensions
- style-extractor skill: references/narrative-dimensions.md with analysis guide and AI defaults table
- style-writer skill: Narrative authenticity guide with AI debiasing checklists and Claude-specific fingerprints
- style-writer skill: references/narrative-authenticity.md with 30 core features from StoryScope research
- style-writer skill: Narrative construction evaluation framework (5 dimensions, 1-5 scoring)

### Changed
- style-extractor skill: SKILL.md distinguishes surface style from narrative construction for fiction sources
- style-writer skill: SKILL.md adds fiction-specific workflow with narrative authenticity pre/post checks
- style-writer skill: evaluation-guide.md extended with narrative construction scoring and pitfalls

## [0.12.0] - 2026-05-25

### Added
- statusline skill: Configure Claude Code status line with VCS-aware scripts (v1.0.0)
- statusline skill: Reference script with git + jj support, complete JSON field documentation
- statusline skill: Dual VCS mode showing both jj and git status independently for colocated repos (v1.1.0)
- statusline skill: Ahead/behind remote tracking for jj bookmarks via commit_id
- jj skill: Add references/github-workflow.md for GitHub/GitLab PR workflows and fork patterns
- jj skill: Add references/faq-patterns.md with 14 common patterns (private commits, lost commits, megamerge, etc.)
- jj skill: Add references/conflicts.md with conflict resolution deep dive (marker styles, workflows, multi-sided)
- jj skill: Add missing commands (absorb, evolog, commit, parallelize, revert, simplify-parents, interdiff, fix, bisect, next/prev, sparse, sign, metaedit)
- jj skill: Add CLI revision options guide (-r/-s/-b/-f, -o/-A/-B/-t patterns)
- jj skill: Add megamerge pattern for parallel integration with jj absorb routing
- jj skill: Add `all:` prefix pattern and WIP batch rebase recipe to revsets
- jj skill: Add auto-rebase opt-out pattern to conflicts reference
- jj skill: Add `squash --from` with revset ranges and `describe -r` with revsets to commands
- jj skill: Add `active()`/`wip` custom alias examples and per-repo config isolation to revsets

### Changed
- jj skill: Bump to v1.6.0
- jj skill: Enhance commands.md with missing flags for squash, split, log, show, resolve, duplicate
- jj skill: Add conflict marker styles and multiple remotes to configuration reference
- statusline skill: Change from jj-priority if/elif to independent dual-VCS if/if blocks
- statusline skill: Fix comma-join bug in status formatting (IFS trick to printf)
- statusline skill: Fix git ahead/behind labels (were swapped)
- Update version bump checklist in CLAUDE.md with current examples

## [0.11.0] - 2026-05-23

### Changed
- jj skill: Update to cover jj 0.37.0-0.41.0 (new commands, revsets, config options, breaking changes)
- jj skill: Add `jj arrange`, `jj bookmark advance`, `jj file search`, `jj util snapshot` commands
- jj skill: Add new revset functions (`divergent()`, `remote_tags()`, `diff_lines()`, `diff_lines_added/removed()`)
- jj skill: Document `xyz/n` versioned change ID syntax, `--no-integrate-operation` flag
- jj skill: Update bookmark track/untrack syntax, push behavior, and configuration reference
- jj skill: Add references/templates.md - comprehensive template language reference
- jj skill: Add references/filesets.md - fileset language reference
- jj skill: Enhance references/revsets.md with 20+ missing functions, string/date patterns
- jj skill: Add minimum version requirements table and template/fileset sections to SKILL.md

### Added
- anki-flashcards skill: Create and manage Anki flashcards via the AnkiConnect API (v1.0.0)
- anki-flashcards skill: Comprehensive API reference covering all 100+ AnkiConnect actions
- anki-flashcards skill: Flashcard design best practices guide with effective card patterns
- style-writer skill: Write content using stored writing styles with smart context loading and self-evaluation (v1.0.0)
- style-writer skill: Reference documentation for self-scoring with common pitfalls and improvement strategies
- style-extractor skill: Extract and document writing styles from source texts into reusable style guides (v1.0.0)
- style-extractor skill: Four-phase workflow with 17 style dimensions for comprehensive voice analysis
- style-extractor skill: Reference documentation for style dimensions and deliverable templates
- pup skill: Datadog CLI (pup) for observability, monitoring, logs, APM, security, and infrastructure
- pup skill: Reference documentation for commands, workflows, query syntax, and advanced features

## [0.10.0] - 2026-04-16

### Added
- gogcli skill: Google Workspace CLI wrapper around the `gog` binary (gogcli v0.12.0, by Peter Steinberger) for Gmail, Calendar, Drive, Docs, Slides, Sheets, Chat, Tasks, Contacts, Classroom, Forms, Keep, Admin, and Cloud Identity Groups (v1.0.0)
- gogcli skill: Agent-mode documentation covering JSON output, `--select` projection, `--dry-run`/`--force`/`--no-input` safety rails, stable exit codes, `gog schema`, and the `--enable-commands` sandbox
- gogcli skill: Progressive disclosure with 7 references/ guides (auth, gmail, calendar, drive, sheets, docs-slides, other-surfaces)
- react-best-practices skill: React and Next.js performance optimization guidelines from Vercel Engineering (v1.0.0)
- react-best-practices skill: 62 rules across 8 categories (waterfalls, bundle size, server-side, client-side, re-renders, rendering, JS performance, advanced patterns)
- react-best-practices skill: Python build scripts for compiling, validating, and extracting test cases from rules
- react-best-practices skill: references/rule-authoring.md for rule creation and maintenance
- chrome-cdp skill: Lightweight Chrome DevTools Protocol CLI for interacting with live Chrome sessions (v1.0.0)
- chrome-cdp skill: 13 commands (list, snap, eval, shot, html, nav, net, click, clickxy, type, loadall, evalraw, stop)
- chrome-cdp skill: Per-tab persistent daemon architecture with Unix socket NDJSON protocol
- chrome-cdp skill: Python implementation adapted from original Node.js version by Petr Baudis
- chrome-cdp skill: references/coordinate-system.md with DPR detection and CSS pixel mapping
- chrome-cdp skill: references/daemon-ipc.md with socket protocol and request/response schema
- ai-friendly-cli skill: Build and refactor CLIs for AI agent compatibility (v1.0.0)
- ai-friendly-cli skill: 8 core principles with implementation priority checklist
- ai-friendly-cli skill: Reference documentation for output patterns, input hardening, safety patterns, and architecture
- linear skill: Linear issue, project, and team management (v2.3.1)
- linear skill: TypeScript SDK scripts, label taxonomy, reference documentation
- linear skill: Unit tests, ESLint linting, TypeScript type checking, Prettier formatting
- Makefile targets for TypeScript quality gates (lint-typescript, typecheck-typescript, format-typescript, test-linear)
- mermaid-cli skill: Generate diagrams and visualizations from Mermaid markup using mmdc command-line tool
- mermaid-cli skill: Comprehensive SKILL.md with prerequisites, basic workflow, common patterns, and troubleshooting
- mermaid-cli skill: Progressive disclosure structure with references/ directory
- mermaid-cli skill: references/cli-reference.md - Complete CLI flag reference with all options and examples
- mermaid-cli skill: references/configuration.md - Mermaid config, puppeteer config, themes, and CSS styling
- mermaid-cli skill: Diagram validation and fix patterns for verifying and correcting Mermaid syntax
- walkthrough-to-obsidian skill: Convert game walkthroughs and guides into structured, interlinked Obsidian markdown pages
- walkthrough-to-obsidian skill: 7-phase conversion workflow (Analyze, Plan, Stub+Index, Convert, Audit, Navigation, Cross-links)
- walkthrough-to-obsidian skill: references/formatting-guide.md for Obsidian markdown formatting rules
- walkthrough-to-obsidian skill: references/cross-linking-guide.md for wiki-link taxonomy and patterns
- walkthrough-to-obsidian skill: Agent team parallelization support for large documents
- long-form-math skill: Long-form, understanding-focused mathematical writing style inspired by Cummings and Chartrand
- long-form-math skill: Three-phase proof workflow (Pre-Proof Strategy, Proof, Post-Proof Analysis)
- long-form-math skill: references/proof-writing-guide.md - Proof templates for 8 techniques, worked examples, technique selection flowchart
- long-form-math skill: references/exposition-patterns.md - Definition introduction workflows, motivation-first patterns, historical storytelling, writing rules

### Changed
- linear skill: Bump @linear/sdk from ^68.1.0 to ^76.0.0 (align with official Linear SDK repo)
- skill-creator skill: Update to v2.0.0 matching upstream anthropic-skills repository
- skill-creator skill: Complete rewrite with eval framework, benchmarking, and description optimization
- skill-creator skill: Add agents/ directory for evaluation (grader, comparator, analyzer)
- skill-creator skill: Add eval-viewer/ for reviewing evaluation results
- skill-creator skill: Replace old references with comprehensive schemas documentation

## [0.9.0] - 2026-01-15

### Added
- design-principles skill: Guide AI-assisted UI generation toward enterprise-grade, intentional design
- design-principles skill: Based on [claude-design-skill](https://github.com/Dammyjay93/claude-design-skill) by Dammyjay93
- design-principles skill: 6 design directions (Precision & Density, Warmth & Approachability, Sophistication & Trust, etc.)
- design-principles skill: Core craft principles (4px grid, symmetrical padding, consistent depth strategies, typography hierarchy)
- jj skill: Editor Settings section in references/configuration.md (priority order, terminal/GUI editors, quick config commands)
- jj skill: Working copy snapshot trigger explanation (when snapshots occur, how to force them)
- jj skill: Binary file conflict resolution using `jj restore --from`
- jj skill: Multi-parent (merge) conflict resolution workflow
- jj skill: Colocated Mode Deep Dive section (git status interpretation, index sync issues)
- jj skill: Bookmark gotchas (--allow-backwards, * suffix meaning, create vs set)
- jj skill: Non-Interactive Workflows section (avoid editors with -m/-u flags, --tool for resolve)
- jj skill: Common Pitfalls section (push flag combinations, working copy on merges)
- jj skill: Advanced Revset Recipes in revsets.md (roots pattern for branch rebasing)
- jj skill: Push flag compatibility table in commands.md
- zellij skill: Terminal workspace and multiplexer for interactive CLI sessions
- zellij skill: Comprehensive SKILL.md with session management, programmatic control, common workflows
- zellij skill: references/actions.md - Complete action reference (50+ actions)
- zellij skill: references/layouts.md - KDL layout syntax and examples
- fzf skill: Command-line fuzzy finder for interactive filtering of any list
- tmux skill: Interactive git recipe for `git add -p`, `git stash -p`, `git checkout -p`, `git reset -p` workflows
- fzf skill: Comprehensive SKILL.md covering shell integration, search syntax, preview windows, event bindings
- fzf skill: references/actions.md - Complete list of bindable actions and events
- fzf skill: references/options.md - Full command-line options reference
- fzf skill: references/integrations.md - ripgrep, fd, bat, git, docker, kubernetes integration recipes
- jj skill: Jujutsu (jj) version control system - Git-compatible VCS with novel features
- jj skill: Comprehensive SKILL.md with key concepts, essential commands, workflows, troubleshooting
- jj skill: references/revsets.md - Complete revset language reference
- jj skill: references/commands.md - Full command reference organized by category
- jj skill: references/git-comparison.md - Git to jj command mapping and workflow comparisons
- jj skill: references/configuration.md - Configuration, templates, filesets, aliases reference
- git-chain skill: Manage and rebase chains of dependent Git branches (stacked branches)
- git-chain skill: Progressive disclosure structure with references/ directory
- git-chain skill: references/rebase-options.md with all rebase flags, conflict handling, recovery
- git-chain skill: references/merge-options.md with all merge flags, strategies, reporting
- git-chain skill: references/chain-management.md with setup, navigation, organization
- playwright skill: Browser automation with Playwright for Python using uv inline scripts
- playwright skill: Scripts for common operations (check_setup.py, screenshot.py, navigate.py, fill_form.py, evaluate.py)
- playwright skill: Comprehensive reference documentation (api-reference.md, selectors.md, custom-scripts.md, troubleshooting.md)
- playwright skill: Modern locator API patterns (get_by_role, get_by_label, etc.)
- playwright skill: PEP 723 inline script metadata for self-contained scripts

## [0.8.0] - 2025-11-23

### Added
- tmux skill: kill-session.sh tool for atomically killing tmux sessions and removing from registry
- tmux skill: Three operation modes for kill-session.sh: registry lookup (-s), explicit socket/target (-S/-t), auto-detect
- tmux skill: Comprehensive test suite for kill-session.sh (24 plugin-level tests, 17 marketplace-level tests)
- tmux skill: Dry-run mode (--dry-run) and verbose mode (-v) for kill-session.sh

### Fixed
- tmux skill: time_ago() function now properly handles empty/missing timestamps (returns "unknown" instead of incorrect negative values)

### Changed
- tmux skill: Version bumped to 1.4.0

## [0.7.1] - 2025-11-23

### Added
- tmux skill: Session lifecycle guide with practical day-to-day workflows (references/session-lifecycle.md)
- tmux skill: Common Workflows section in SKILL.md with decision trees and troubleshooting quick reference

### Changed
- tmux skill: Version bumped to 1.3.1

## [0.7.0] - 2025-11-23

### Added
- tmux skill: Multiline support for safe-send.sh (~10x speedup for code blocks)
- tmux skill: 8 new tests for multiline functionality (tests 30-37)

### Changed
- tmux skill: Enhanced safe-send.sh with --multiline flag for efficient code block sending via paste-buffer
- tmux skill: Updated SKILL.md with multiline mode documentation and examples
- tmux skill: Version bumped to 1.3.0

## [0.6.2] - 2025-11-23

### Changed
- tmux skill: Enhanced documentation to require session name conflict checking before creation
- tmux skill: Added IMPORTANT notes to check list-sessions.sh before creating new sessions
- tmux skill: Version bumped to 1.2.3

## [0.6.1] - 2025-11-23

### Added
- tmux skill: lib/time_utils.sh library for time utility functions (time_ago() for ISO 8601 to human-readable conversion)
- tmux skill: Comprehensive test suite for time_ago() function with 10 new tests covering UTC parsing, time intervals, and edge cases

### Fixed
- tmux skill: UTC timezone bug in time_ago() where 'Z' suffix was interpreted as local time instead of UTC on macOS
- tmux skill: Empty array bug in list-sessions.sh when using set -u with no registered sessions

### Changed
- tmux skill: Extracted time_ago() to lib/time_utils.sh for better testability and reusability
- tmux skill: Version bumped to 1.2.2

## [0.6.0] - 2025-11-23

### Changed
- tmux skill: Moved "Alternative" section to references/direct-socket-control.md (progressive disclosure pattern)
- tmux skill: Renamed "Alternative: Manual Socket Management" to "Advanced: Direct Socket Control" (mental model strengthening)
- tmux skill: Reduced SKILL.md by 8% for improved conciseness and focus
- tmux skill: Version bumped to 1.2.1
- skill-reviewer skill: Relaxed Ownership criterion from required to optional
- skill-reviewer skill: Updated quality standards to make SKILL.md version sections optional while marketplace changelogs remain required
- skill-reviewer skill: Enhanced quality-checklist.md with guidance on when to include/skip version metadata
- skill-reviewer skill: Version bumped to 1.1.0

## [0.5.0] - 2025-11-23

### Added
- skill-reviewer skill: Systematic quality review framework with 10-point checklist
- skill-reviewer skill: Review workflow for new skills, updates, and audits
- skill-reviewer skill: Ownership metadata pattern with Version section (version, date, maintainer, changelog link)
- skill-reviewer skill: Testing/verification guidance pattern with Quick Verification section
- skill-reviewer skill: Comprehensive references/examples.md with 4 sample reviews (1,460 words)
- skill-reviewer skill: Sample reviews demonstrating simple, complex, quick audit, and before/after improvement patterns
- skill-reviewer skill: Progressive disclosure structure with 5 reference documents (7,459 words total)

### Changed
- skill-reviewer skill: Enhanced SKILL.md with ownership and testing sections (718 → 888 words, 59% of budget)
- skill-reviewer skill: Restructured Examples section to reference both examples.md and quality-checklist.md
- skill-reviewer skill: Detailed Guidance section now includes Review Examples link

## [0.4.0] - 2025-11-23

### Added
- tmux skill: Session registry system for automatic session tracking (~80% boilerplate reduction)
- tmux skill: tools/lib/registry.sh library for session management (415 lines, 28/28 tests passing)
- tmux skill: Portable file locking (flock on Linux, mkdir-based on macOS)
- tmux skill: create-session.sh tool for creating and registering sessions (229 lines, 20/20 tests passing)
- tmux skill: list-sessions.sh tool for listing sessions with health status (297 lines, 20/20 tests passing)
- tmux skill: cleanup-sessions.sh tool for removing dead/stale sessions (233 lines, 15/15 tests passing)
- tmux skill: Session name lookup via `-s` flag (auto-detection when single session exists)
- tmux skill: Integration test suite (test-session-integration.sh, 12/12 tests passing)
- tmux skill: Comprehensive session registry reference documentation (references/session-registry.md, 530+ lines)
- tmux skill: Session registry architecture documentation in notes/tmux/README.md
- tmux skill: Makefile test targets for session registry (test-session-registry, test-create-session, test-list-sessions, test-cleanup-sessions, test-session-integration)
- tmux skill: Docker-based test infrastructure for all tmux tests (9 test suites total)
- tmux skill: Test grouping in Makefile with helper macros for consistent execution

### Changed
- tmux skill: safe-send.sh now supports `-s` flag for session name lookup
- tmux skill: wait-for-text.sh now supports `-s` flag for session name lookup
- tmux skill: pane-health.sh now supports `-s` flag for session name lookup
- tmux skill: All core tools now support 3-tier session resolution (explicit flags > session name > auto-detect)
- tmux skill: SKILL.md restructured to make session registry the default approach (553 lines)
- tmux skill: Removed "RECOMMENDED" and "NEW" terminology from SKILL.md (mental model shift to "this is the way")
- tmux skill: Added Quickstart section showing session registry as primary usage
- tmux skill: Moved manual socket management to "Alternative: Manual Socket Management" section
- tmux skill: Added Best Practices and Troubleshooting sections to SKILL.md
- tmux skill: Updated notes/tmux/README.md with session registry documentation (v1.2.0)
- tmux skill: Updated helper tools count from 4 to 7 in documentation
- tmux skill: Updated Related Documentation section with all new tools and library
- tmux skill: Removed create-session.sh and cleanup-sessions.sh from Future Enhancements (now implemented)
- tmux skill: Enhanced test-safe-send.sh with 8 unit tests for session registry features (29 total tests, all passing)
- tmux skill: Enhanced test-wait-for-text.sh with 8 unit tests for session registry features (21 total tests, all passing)
- tmux skill: Enhanced test-pane-health.sh with 8 unit tests for session registry features (26 total tests, all passing)
- tmux skill: Test coverage now includes -s flag validation, auto-detection, and priority resolution (24 new tests)
- tmux skill: Version bumped to 1.2.0

### Fixed
- tmux skill: Fixed bash syntax errors in test cleanup functions (replaced invalid glob pattern redirection with shopt -s nullglob)
- tmux skill: Fixed test logic in cleanup-sessions test for --older-than flag validation

## [0.3.0] - 2025-11-23

### Added
- tmux skill: safe-send.sh tool for reliable command sending with automatic retries and prompt waiting (367 lines, 21/21 tests passing)
- tmux skill: Automatic retry mechanism with exponential backoff (0.5s → 1s → 2s) for transient failures
- tmux skill: Integration with pane-health.sh for pre-flight readiness checks and wait-for-text.sh for prompt synchronization
- tmux skill: Dual-mode operation (normal mode executes commands, literal mode types text without Enter)
- tmux skill: Comprehensive test suite for safe-send.sh covering error handling, retries, modes, and control sequences
- tmux skill: pane-health.sh tool for comprehensive health checking (360 lines, 18/18 tests passing)
- tmux skill: Health checking with 5 exit codes (healthy, dead, missing, zombie, server not running)
- tmux skill: JSON and text output formats for pane-health.sh
- tmux skill: Comprehensive notes/tmux/README.md documentation (52 → 642 lines, 12x expansion)
- tmux skill: Detailed architecture documentation (socket isolation, session management, input/output handling)
- tmux skill: Interactive tool support recipes (Python REPL, gdb debugger, and others)
- tmux skill: Common usage patterns section with 4 real-world examples
- tmux skill: Limitations & gotchas documentation with security considerations

### Fixed
- tmux skill: wait-for-text.sh now supports custom sockets via -S/--socket parameter

### Changed
- git-absorb skill: Implemented progressive disclosure pattern with references/ directory
- git-absorb skill: Added comprehensive reference documentation (advanced-usage.md, configuration.md)
- git-absorb skill: Reduced SKILL.md size by 14% (269 → 232 lines) while improving discoverability
- tmux skill: Enhanced documentation emphasizing PYTHON_BASIC_REPL=1 as critical requirement
- tmux skill: Updated all Python REPL examples to include PYTHON_BASIC_REPL=1
- tmux skill: Enhanced SKILL.md with safe-send.sh and pane-health.sh documentation (+111 lines total)
- tmux skill: Updated "Sending input safely" section to recommend safe-send.sh as primary method
- tmux skill: Enhanced notes/tmux/README.md with safe-send.sh documentation and updated helper tools count to 4
- tmux skill: Updated "Input Handling" section to recommend safe-send.sh for production use
- tmux skill: Removed safe-send.sh from "Future Enhancements" section (now implemented)
- tmux skill: Version bumped to 1.1.0

## [0.2.0] - 2025-11-23

### Added
- Static validation system with comprehensive checks for marketplace integrity
- JSON schemas for validation: plugin-schema.json, marketplace-schema.json, skill-frontmatter-schema.json
- Python validation scripts: validate_yaml.py, validate_json.py, validate_structure.py, validate_all.py
- Makefile with targets for validation, testing, linting, and formatting
- uv-based Python environment management with pyproject.toml
- Automated validation for YAML frontmatter in SKILL.md files
- Automated validation for JSON manifests (plugin.json, marketplace.json)
- File structure and naming convention validation
- git-absorb skill for automatically folding uncommitted changes into appropriate commits
- Comprehensive documentation analysis (ANALYSIS.md) for git-absorb skill comparing against official documentation
- tmux skill for remote controlling tmux sessions for interactive CLIs (python, gdb, etc.) from [mitsuhiko/agent-commands](https://github.com/mitsuhiko/agent-commands/tree/main/skills/tmux)
- tmux skill helper tools: find-sessions.sh and wait-for-text.sh for session management and synchronization
- Version metadata (v1.0.0) for both plugins
- Author information for plugin attribution
- License information (Apache-2.0 for skill-creator, MIT for git-absorb, Vibecoded for tmux)
- Keywords for better plugin discovery and categorization
- Python/uv/testing artifacts to .gitignore

### Changed
- Modernized validation workflow to use `uv run` pattern for all Python scripts
- Removed unnecessary shebang lines from validator scripts (scripts/validators/*.py)
- Cleaned up dependencies: removed yamllint, markdown-it-py, linkchecker, mypy, and types-pyyaml (27% reduction)
- git-absorb skill: Removed automatic installation attempts (now recommends manual installation only)
- git-absorb skill: Added important default behaviors section explaining author filtering and stack size limits
- git-absorb skill: Added configuration section with critical maxStack setting and other useful options
- git-absorb skill: Enhanced troubleshooting with stack limit warning solutions
- tmux skill: Enhanced description with "Use when..." clause and trigger terms for improved skill discovery

## [0.1.0] - 2025-11-22

### Added
- Initial marketplace structure with `.claude-plugin/marketplace.json`
- skill-creator skill from [Anthropic's skills repository](https://github.com/anthropics/skills/tree/main/skill-creator)
- README with instructions for adding marketplace locally
- Marketplace metadata and owner information
- Plugin entry with `skills` field for proper skill loading

[Unreleased]: https://github.com/dashed/claude-marketplace/compare/v0.70.0...HEAD
[0.70.0]: https://github.com/dashed/claude-marketplace/compare/v0.69.0...v0.70.0
[0.69.0]: https://github.com/dashed/claude-marketplace/compare/v0.68.0...v0.69.0
[0.68.0]: https://github.com/dashed/claude-marketplace/compare/v0.67.0...v0.68.0
[0.67.0]: https://github.com/dashed/claude-marketplace/compare/v0.66.0...v0.67.0
[0.66.0]: https://github.com/dashed/claude-marketplace/compare/v0.65.0...v0.66.0
[0.65.0]: https://github.com/dashed/claude-marketplace/compare/v0.64.0...v0.65.0
[0.64.0]: https://github.com/dashed/claude-marketplace/compare/v0.63.0...v0.64.0
[0.63.0]: https://github.com/dashed/claude-marketplace/compare/v0.62.0...v0.63.0
[0.62.0]: https://github.com/dashed/claude-marketplace/compare/v0.61.0...v0.62.0
[0.61.0]: https://github.com/dashed/claude-marketplace/compare/v0.60.0...v0.61.0
[0.60.0]: https://github.com/dashed/claude-marketplace/compare/v0.59.0...v0.60.0
[0.59.0]: https://github.com/dashed/claude-marketplace/compare/v0.58.1...v0.59.0
[0.58.1]: https://github.com/dashed/claude-marketplace/compare/v0.58.0...v0.58.1
[0.58.0]: https://github.com/dashed/claude-marketplace/compare/v0.57.0...v0.58.0
[0.57.0]: https://github.com/dashed/claude-marketplace/compare/v0.56.0...v0.57.0
[0.56.0]: https://github.com/dashed/claude-marketplace/compare/v0.55.0...v0.56.0
[0.55.0]: https://github.com/dashed/claude-marketplace/compare/v0.54.1...v0.55.0
[0.54.1]: https://github.com/dashed/claude-marketplace/compare/v0.54.0...v0.54.1
[0.54.0]: https://github.com/dashed/claude-marketplace/compare/v0.53.0...v0.54.0
[0.53.0]: https://github.com/dashed/claude-marketplace/compare/v0.52.0...v0.53.0
[0.52.0]: https://github.com/dashed/claude-marketplace/compare/v0.51.0...v0.52.0
[0.51.0]: https://github.com/dashed/claude-marketplace/compare/v0.50.0...v0.51.0
[0.50.0]: https://github.com/dashed/claude-marketplace/compare/v0.49.0...v0.50.0
[0.49.0]: https://github.com/dashed/claude-marketplace/compare/v0.48.0...v0.49.0
[0.48.0]: https://github.com/dashed/claude-marketplace/compare/v0.47.0...v0.48.0
[0.47.0]: https://github.com/dashed/claude-marketplace/compare/v0.46.0...v0.47.0
[0.46.0]: https://github.com/dashed/claude-marketplace/compare/v0.45.0...v0.46.0
[0.45.0]: https://github.com/dashed/claude-marketplace/compare/v0.44.0...v0.45.0
[0.44.0]: https://github.com/dashed/claude-marketplace/compare/v0.43.0...v0.44.0
[0.43.0]: https://github.com/dashed/claude-marketplace/compare/v0.42.1...v0.43.0
[0.42.1]: https://github.com/dashed/claude-marketplace/compare/v0.42.0...v0.42.1
[0.42.0]: https://github.com/dashed/claude-marketplace/compare/v0.41.0...v0.42.0
[0.41.0]: https://github.com/dashed/claude-marketplace/compare/v0.40.0...v0.41.0
[0.40.0]: https://github.com/dashed/claude-marketplace/compare/v0.39.0...v0.40.0
[0.39.0]: https://github.com/dashed/claude-marketplace/compare/v0.38.0...v0.39.0
[0.38.0]: https://github.com/dashed/claude-marketplace/compare/v0.37.0...v0.38.0
[0.37.0]: https://github.com/dashed/claude-marketplace/compare/v0.36.0...v0.37.0
[0.36.0]: https://github.com/dashed/claude-marketplace/compare/v0.35.0...v0.36.0
[0.35.0]: https://github.com/dashed/claude-marketplace/compare/v0.34.0...v0.35.0
[0.34.0]: https://github.com/dashed/claude-marketplace/compare/v0.33.0...v0.34.0
[0.33.0]: https://github.com/dashed/claude-marketplace/compare/v0.32.1...v0.33.0
[0.32.1]: https://github.com/dashed/claude-marketplace/compare/v0.32.0...v0.32.1
[0.32.0]: https://github.com/dashed/claude-marketplace/compare/v0.31.0...v0.32.0
[0.31.0]: https://github.com/dashed/claude-marketplace/compare/v0.30.0...v0.31.0
[0.30.0]: https://github.com/dashed/claude-marketplace/compare/v0.29.1...v0.30.0
[0.29.1]: https://github.com/dashed/claude-marketplace/compare/v0.29.0...v0.29.1
[0.29.0]: https://github.com/dashed/claude-marketplace/compare/v0.28.0...v0.29.0
[0.28.0]: https://github.com/dashed/claude-marketplace/compare/v0.27.0...v0.28.0
[0.27.0]: https://github.com/dashed/claude-marketplace/compare/v0.26.0...v0.27.0
[0.26.0]: https://github.com/dashed/claude-marketplace/compare/v0.25.1...v0.26.0
[0.25.1]: https://github.com/dashed/claude-marketplace/compare/v0.25.0...v0.25.1
[0.25.0]: https://github.com/dashed/claude-marketplace/compare/v0.24.1...v0.25.0
[0.24.1]: https://github.com/dashed/claude-marketplace/compare/v0.24.0...v0.24.1
[0.24.0]: https://github.com/dashed/claude-marketplace/compare/v0.23.0...v0.24.0
[0.23.0]: https://github.com/dashed/claude-marketplace/compare/v0.22.0...v0.23.0
[0.22.0]: https://github.com/dashed/claude-marketplace/compare/v0.21.0...v0.22.0
[0.21.0]: https://github.com/dashed/claude-marketplace/compare/v0.20.1...v0.21.0
[0.20.1]: https://github.com/dashed/claude-marketplace/compare/v0.20.0...v0.20.1
[0.20.0]: https://github.com/dashed/claude-marketplace/compare/v0.19.0...v0.20.0
[0.19.0]: https://github.com/dashed/claude-marketplace/compare/v0.18.0...v0.19.0
[0.18.0]: https://github.com/dashed/claude-marketplace/compare/v0.17.0...v0.18.0
[0.17.0]: https://github.com/dashed/claude-marketplace/compare/v0.16.0...v0.17.0
[0.16.0]: https://github.com/dashed/claude-marketplace/compare/v0.15.2...v0.16.0
[0.15.2]: https://github.com/dashed/claude-marketplace/compare/v0.15.1...v0.15.2
[0.15.1]: https://github.com/dashed/claude-marketplace/compare/v0.15.0...v0.15.1
[0.15.0]: https://github.com/dashed/claude-marketplace/compare/v0.14.0...v0.15.0
[0.14.0]: https://github.com/dashed/claude-marketplace/compare/v0.13.0...v0.14.0
[0.13.0]: https://github.com/dashed/claude-marketplace/compare/v0.12.0...v0.13.0
[0.12.0]: https://github.com/dashed/claude-marketplace/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/dashed/claude-marketplace/compare/v0.10.0...v0.11.0
[0.10.0]: https://github.com/dashed/claude-marketplace/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/dashed/claude-marketplace/compare/v0.8.0...v0.9.0
[0.8.0]: https://github.com/dashed/claude-marketplace/compare/v0.7.1...v0.8.0
[0.7.1]: https://github.com/dashed/claude-marketplace/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/dashed/claude-marketplace/compare/v0.6.2...v0.7.0
[0.6.2]: https://github.com/dashed/claude-marketplace/compare/v0.6.1...v0.6.2
[0.6.1]: https://github.com/dashed/claude-marketplace/compare/v0.6.0...v0.6.1
[0.6.0]: https://github.com/dashed/claude-marketplace/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/dashed/claude-marketplace/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/dashed/claude-marketplace/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/dashed/claude-marketplace/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/dashed/claude-marketplace/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/dashed/claude-marketplace/releases/tag/v0.1.0
