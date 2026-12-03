# Spock Language Reference

Verified against `spock 0.11.0` (`crates/spock_syntax/src/lexer.rs` & RFD0001). See [`language-guide.md`](language-guide.md) for RFD0001's end-to-end walkthrough (`lost_update.spock`) and Spock ↔ TLA+ translation table.

## Lexical Structure & Keywords

- Comments: `// line comments` and nested `/* block comments */`.
- Identifiers: `[A-Za-z][A-Za-z0-9_]*` or `_[A-Za-z0-9_]+`; bare `_` is a wildcard pattern/argument placeholder.
- Integer literals: decimal digits with optional `_` separators (`1_000_000`).
- **Reserved keywords**: `action`, `all`, `any`, `as`, `choose`, `const`, `else`, `false`, `fn`, `for`, `if`, `impl`, `in`, `let`, `match`, `model`, `require`, `self`, `Self`, `spec`, `struct`, `true`, `type`, `use`.
- **Contextual keyword**: `via` (reserved only inside `refines = [spec via mapping];`).

## Grammar Summary

```ebnf
file        = { use | spec | const | type | struct | impl | fn | action | model } ;
use         = "use" IDENT [ "as" IDENT ] ( "{" { given } "}" | ";" ) ;
given       = "type" IDENT "=" type_expr ";" | "const" IDENT "=" expr ";" ;
spec        = "spec" IDENT "{" { "init" "=" path ";" | "next" "=" path ";" | "fairness" "=" expr ";" } "}" ;
const       = "const" IDENT ":" type_expr [ "=" expr ] ";" ;
type        = "type" IDENT ";"                                   (* abstract atoms *)
            | "type" IDENT "=" [ "|" ] ctor { "|" ctor } [ ";" ] (* variant *)
            | "type" IDENT "=" type_expr ";" ;                   (* alias *)
ctor        = IDENT [ "{" fields "}" | "(" type_expr { "," type_expr } ")" ] ;
struct      = "struct" IDENT "{" fields "}" ;
impl        = "impl" IDENT "{" { fn | action } "}" ;
fn          = "fn" IDENT "(" params ")" "->" type_expr block ;
action      = "action" IDENT "(" params ")" "->" type_expr step_block ;
statement   = "require" expr ";" | "require" "let" pattern "=" expr ";" | "let" pattern "=" expr ";" ;
step        = expr
            | "any" "{" step_or_block { "," step_or_block } [ "," ] "}"
            | "any" binders step_block
            | "if" expr step_block "else" ( step_block | if_step )
            | "match" expr "{" { pattern "=>" step_or_block "," } "}" ;
model       = "model" IDENT "{" [ ".." IDENT ";" ] { model_item } "}" ;
```

## Types & Range Invariants

| Type | Semantics |
|---|---|
| `Bool` | `true`, `false` |
| `Int` | 64-bit signed integer in `spock check` (overflow stops with error `exit 150`); mathematical unbounded integer in `--symbolic` and `spock prove` (does not wrap, saturate, or trap — model machine semantics explicitly) |
| `lo..hi`, `lo..=hi` | Integer subrange with constant bounds (`lo..hi` excludes `hi`, empty if `hi <= lo`; `lo..=hi` includes `hi`, empty if `hi < lo`) |
| `Set<T>` | Finite set of `T` |
| `Map<K, V>` | Finite partial function `K -> V` |
| `Seq<T>` | Finite sequence (0-indexed!) |
| `(A, B, ...)` | Tuple (`t.0`, `t.1`, ...) |
| `Option<T>` | `None` or `Some(v)` |
| `type T;` | Abstract atom set assigned per model (`type Worker = {w1, w2};`) |

- Every `const`, field, parameter, and return type must be explicitly typed.
- Empty `{}`, `[]`, and `None` require an expected type from context (field, parameter, return type, `let x: T = ...`, or sibling `if`/`match` branch).
- Any `State` field (or nested map/variant inside `State`) containing a range (`x: 0..=2`, `pc: Map<Proc, 0..N>`) is automatically checked on every reachable state before user `invariants` as `State.x: 0..=2`.
- An `Option<Int>` value can be stored where an `Option<lo..=hi>` is expected (`let v: Option<Int> = Some(x); Self { ..self, o: v }`); the range is still checked, so `Some(7)` in `o: Option<0..=2>` violates `State.o: Option<0..=2>`.

## Operator Precedence & Evaluation Rules

| Precedence (loosest → tightest) | Operators | Notes |
|---|---|---|
| 1 | `==>` | Right-associative; short-circuits |
| 2 | `\|\|` | Left-associative; short-circuits |
| 3 | `&&` | Left-associative; short-circuits |
| 4 | `==`, `!=`, `<`, `<=`, `>`, `>=`, `in` | Non-associative |
| 5 | `\|` (set union) | Left-associative |
| 6 | `&` (set intersection) | Left-associative |
| 7 | `..`, `..=` | Non-associative |
| 8 | `+`, `-`, `++` (seq concat) | Left-associative |
| 9 | `*`, `/`, `%` | Truncating toward zero (write `(p + N - 1) % N` for non-negative wraparound!) |
| 10 | `!`, `-` (unary) | Prefix |
| 11 | `.f`, `.0`, `.m(...)`, `[i]`, `(...)` | Postfix |

- **Division/modulo trap**: Rust-style truncating division/remainder differs from TLA+ `\div`/`%` on negative numbers; keep dividends non-negative (e.g., `(p + N - 1) % N`) or write a `modulo` helper.
- **Match arm blocks**: braces immediately after `=>` start a statement block, so wrap set/map literals in parentheses (`None => ({})`).
- **Match/if subjects**: wrap struct literals in parentheses when used as an `if` condition or `match` scrutinee.
- **`match` exhaustiveness**: the compiler rejects non-exhaustive matches and prints an uncovered pattern (`this match doesn't cover (Some(_), false)`).

## Built-in Container & Spec Operations

- **Sets**: `{a, b}`, `{}`, `{ f(x) for x in s if p(x) }`, `s | t`, `s & t`, `s - t`, `s <= t` (subset), `x in s`, `s.len()`, `s.subsets()`, `s.min()`, `s.max()`.
- **Maps**: `{ k -> v for k in s }`, `{ (a, b) -> 0 for a: A, b: B }`, `{a -> 1}`, `m[k]` (errors if key absent!), `m.keys()`, `m.update(k, v)`, `m.remove(k)` (no-op if absent), `maps(s, t)` (all total functions `s -> t`).
- **Sequences (0-indexed!)**: `[a, b]`, `s ++ t`, `s.push(x)`, `s[i]`, `s.update(i, v)`, `s.slice(i, j)` (`0 <= i <= j <= s.len()`), `s.head()`, `s.tail()`, `s.len()`.
- **Quantifiers & choice**: `all x in s { p }`, `any x: T { p }`, `choose x in s { p }` (deterministic least `x` in spock's canonical value order).
- **Action inspection**: `enabled(self.act(x))`, `steps_to(self.act(x), next)`.

## Canonical Value Order & Runtime Errors

Deterministic value order (`choose`, set display, tied shortest traces):
`false < true` < integers < declaration order of atoms/constructors (then fields left-to-right) < struct/tuple fields left-to-right < collections shorter-first then lexicographically (`Map` as sorted `(key, value)` pairs).

Execution stops with an error (exit `150` in `spock check`) on: signed 64-bit integer overflow, division/modulo by zero, missing map key (`m[k]`), out-of-range sequence index/slice, `head`/`tail`/`choose` on an empty collection, duplicate key in a map literal, or recursion deeper than `100,000` calls.

## Complete `model` Settings

| Setting | Purpose |
|---|---|
| `..base;` | Inherit all types, constants, and settings from `base` in the same file (must appear first) |
| `type T = {a, b};` | Bind atoms of an abstract `type T;` |
| `const N = 3;` | Bind value of an unassigned `const N: Int;` |
| `spec = main;` | Reuse `init`, `next`, `fairness` from a `spec` block |
| `init = ...;`, `next = ...;` | Initial states action and next-state transition action |
| `assumptions = [f];` | `fn() -> Bool` over constants only (checked before state exploration; models with `assumptions` only may omit `init`/`next`) |
| `invariants = [State::safe];` | State safety predicates (`fn(self) -> Bool`) |
| `inductive = [State::inv];` | Inductive invariants stronger than `invariants` (used by `spock prove`) |
| `step_properties = [State::p];` | Transition predicates (`fn(self, next: State) -> Bool`) |
| `constraints = [State::c];` | State bounds (states failing `c` are still checked for invariants/ranges, then dropped from exploration) |
| `step_constraints = [State::sc];` | Action constraints (post-states failing `sc` are checked, then dropped) |
| `properties = [State::liveness];` | Temporal properties (`-> Temporal` or `-> Fairness`) |
| `fairness = [...];` | `weakly_fair(...)` / `strongly_fair(...)` constraints |
| `symmetry = [Proc];` | Permute atom types to collapse symmetric states (safety only; error if constants break symmetry) |
| `deadlock = false;` | Disable deadlock detection (`true` by default) |
| `terminal = State::done;` | Valid halting states under `deadlock = true` (cannot combine with `deadlock = false;`) |
| `hidden = [State::lose];` | Unlogged internal actions permitted between trace lines |
| `refines = [abs::main via State::as_abs];` | Check typed refinement mapping |
| `expect = ...;` | Expected outcome for `spock test`: `ok` (default), `deadlock`, `assumption[(name)]`, `invariant[(name)]`, `step_property[(name)]`, `property[(name)]` |
