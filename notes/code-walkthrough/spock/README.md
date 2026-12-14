# Formal Verification of `code-walkthrough` in Spock

Spock specifications extracted directly from [SKILL.md](../../../plugins/code-walkthrough/skills/code-walkthrough/SKILL.md), [references/state-models.md](../../../plugins/code-walkthrough/skills/code-walkthrough/references/state-models.md), and [references/template-shell.html](../../../plugins/code-walkthrough/skills/code-walkthrough/references/template-shell.html) covering client-side JS state machines (Mermaid queue, theme persistence, source-link SHA resolution, `splitLines` highlighter chunking) and the Phases 0–6 authoring pipeline.

All specs run cleanly via `spock check --no-cache notes/code-walkthrough/spock` (**`14/14` models passed, `0` failed**; re-checked with spock 0.16.0, `fb6b99b`, on 2026-12-11, with 0.17.0 on 2026-12-12, and with 0.18.0 on 2026-12-14, with the same counts). State counts below are exact: since 0.16.0 the default search reports fewer (`fixed_source_links` 5 instead of 41) unless you pass `--exact`.

## Modules & Verified Properties

| Spec | Models | Verified Verdict | Source Extracted From |
|---|---|---|---|
| [`mermaid_queue.spock`](mermaid_queue.spock) | `bug_render_after_fallback`, `fixed_safety`, `fixed_liveness` | **CW-1 reproduced** (`5` states); fixed `58` distinct (safety), `40` distinct (`every_render_finishes`, `initial_render_completes`) | `template-shell.html` lines 469–487, 896–940 |
| [`theme_prefs.spock`](theme_prefs.spock) | `bug_storage_throw_clobber`, `bug_corrupt_saved_stops_os`, `fixed_theme_prefs` | **CW-2a** (`4` states) & **CW-2b** (`2` states) reproduced; fixed `36` distinct | `template-shell.html` lines 9–16, 461–487 |
| [`source_links.spock`](source_links.spock) | `bug_delete_only_ln_mismatch`, `fixed_source_links` | **CW-3 reproduced** (`2` states); fixed `41` distinct | `template-shell.html` lines 563–629 |
| [`split_lines.spock`](split_lines.spock) | `unbounded_balanced_input`, `unbounded_close_at_eof`, `bug_unclosed_eof` | **`27/27` unbounded obligations proved** (balanced) & **`27/27`** (close at EOF); EOF mutant caught | `template-shell.html` lines 780–796 |
| [`pipeline.spock`](pipeline.spock) | `bounded_check`, `unbounded_proof`, `bug_stale_cold_read_after_fix` | `632` distinct; **`37/37` unbounded obligations proved**; stale cold-read mutant caught (`9` states) | `SKILL.md` lines 96–252, `references/state-models.md` |

## Real Bugs & Edge Cases Identified & Fixed

*(All items below are fixed in [`template-shell.html`](../../../plugins/code-walkthrough/skills/code-walkthrough/references/template-shell.html): `renderDiagrams`/`fallback` guard & listener removal, `userPickedTheme` + valid theme check in `savedTheme()`, `shownLines(host)` for `.ln` links, empty-step guards in `[data-walker]`/`[data-chartwalk]`, and `splitLines` EOF `"</span>"` closure.)*

1. **CW-1 (`mermaid_queue.spock`, `5`-state counterexample)** — `renderDiagrams()` / `fallback()`: the `walkthrough:theme` event listener was registered before `await queue` rejected. If `renderDiagrams()` failed and called `fallback()` (replacing `.mermaid` nodes with `<pre>`), any pending or later theme toggle still executed `renderDiagrams()` against detached closed-over DOM nodes.
2. **CW-2a (`theme_prefs.spock`, `4`-state counterexample)** — `themeBtn` click / `matchMedia`: if `localStorage.setItem` threw (private browsing / restricted context), `savedTheme()` still returned `null`, so a subsequent OS `matchMedia` `change` event overwrote the reader's explicit button click.
3. **CW-2b (`theme_prefs.spock`, `2`-state counterexample)** — inline `<head>` theme init vs `savedTheme()`: the inline `<head>` script treated only `"light"`/`"dark"` as valid saved preferences, whereas `matchMedia` checked `if (!savedTheme())` — any non-empty corrupt string in `localStorage` disabled OS theme tracking despite following OS initially.
4. **CW-3 (`source_links.spock`, `2`-state counterexample)** — `shownLines()` vs `.ln` linking: on delete-only unified diffs (`diff && !picked.length`), `shownLines` linked the block header to `source.base` (or suppressed links when `source.base` was absent), whereas `.ln` notes under the block called `shaOf(host)` directly and linked old line numbers against `source.head`.
5. **Empty-step walker dereference (by inspection)** — `[data-walker]` and `[data-chartwalk]`: `show(0)` indexed `steps[idx].getAttribute(...)` without guarding `if (!steps.length)`.
6. **`splitLines` EOF span closure (`split_lines.spock`, `unbounded_close_at_eof`)** — `splitLines(html)`: `lines.push(cur)` at EOF omitted `"</span>".repeat(open.length)` on truncated/unclosed highlighter spans.

## Re-run Commands

```sh
spock check --no-cache notes/code-walkthrough/spock
spock prove --no-cache notes/code-walkthrough/spock/split_lines.spock --model unbounded_balanced_input
spock prove --no-cache notes/code-walkthrough/spock/split_lines.spock --model unbounded_close_at_eof
spock prove --no-cache notes/code-walkthrough/spock/pipeline.spock --model unbounded_proof
```
