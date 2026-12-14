# Spock Language Reference

Verified against spock 0.18.0, built from the `v0.18.0` tag (`crates/spock_syntax/src/lexer.rs` and `parser.rs`, `crates/spock_types/src/lower.rs`, RFD0001, RFD0007, RFD0018, RFD0019, RFD0020, `docs/migration.md`, and the tests of traits, generics, closures, ghost fields, `Rational`, text, floats and views). The language changed little from 0.17.0: `test` blocks, `view`, and the errors marked 0.18 below. See [`language-guide.md`](language-guide.md) for RFD0001's end-to-end walkthrough (`lost_update.spock`) and Spock ↔ TLA+ translation table, and [`traits-and-composition.md`](traits-and-composition.md) for traits, generics and imports.

## Lexical Structure & Keywords

- Comments: `// line comments` and nested `/* block comments */`.
- Identifiers: `[A-Za-z][A-Za-z0-9_]*` or `_[A-Za-z0-9_]+`; bare `_` is a wildcard pattern/argument placeholder.
- Integer literals: decimal digits with optional `_` separators (`1_000_000`), and an optional fixed-width suffix (`255u8`, `-128i8`, `18446744073709551615u64`).
- Decimal literals: `1.5f32`, `0.5f16`, `1.0f8`; an unsuffixed `0.5` takes the type expected where it stands (`f8` … `f64` or `Rational`), else `f64`, so `let a = 0.1; a + a + a == 0.3` is false. `0.5f32` where a `Rational` is expected is an error (`` `0.5f32` is not a valid Rational literal ``). Strings `"hi🖖"` and chars `'a'`, `'\u{65E5}'`.
- Symbols: `#` starts a ghost field's name (`#sent`), and a postfix `?` returns early from a `Result` or `Option`.
- **Reserved keywords**: `action`, `all`, `any`, `as`, `choose`, `const`, `else`, `exists`, `false`, `fn`, `for`, `if`, `impl`, `in`, `let`, `match`, `model`, `require`, `self`, `Self`, `spec`, `struct`, `trait`, `true`, `type`, `use`. A spec that names something `exists` or `trait` must rename it.
- **Contextual keywords**: `via` (reserved only inside `refines = [spec via mapping];`), and `test` (0.18), which starts a `test` block only where an item may start, so a field or a function may still be called `test`.

## Grammar Summary

```ebnf
file        = { use | spec | const | type | struct | trait | impl | fn | action | model | test } ;
use         = "use" IDENT { "::" IDENT } [ "as" IDENT ] ( "{" { given } "}" | ";" )
            | "use" IDENT { "::" IDENT } "::" ( IDENT [ "as" IDENT ] | "*"
                  | "{" IDENT [ "as" IDENT ] { "," IDENT [ "as" IDENT ] } "}" ) ";" ;
generics    = "<" IDENT { "," IDENT } ">" ;
given       = "type" IDENT "=" type_expr ";" | "const" IDENT "=" expr ";" ;
spec        = "spec" IDENT "{" { "init" "=" path ";" | "next" "=" path ";" | "fairness" "=" expr ";" } "}" ;
const       = "const" IDENT ":" type_expr [ "=" expr ] ";" ;
type        = "type" IDENT ";"                                   (* abstract atoms *)
            | "type" IDENT [ generics ] "=" [ "|" ] ctor { "|" ctor } [ ";" ] (* variant *)
            | "type" IDENT [ generics ] "=" type_expr ";" ;      (* alias *)
ctor        = IDENT [ "{" fields "}" | "(" type_expr { "," type_expr } ")" ] ;
struct      = "struct" IDENT [ generics ] "{" fields "}" ;
trait       = "trait" IDENT [ generics ] "{" { [ "spec" ] "fn" sig ";" | "action" sig ";" } "}" ;
impl        = "impl" [ generics ] path [ "for" path ] "{" { [ "spec" ] fn | action } "}" ;
fn          = "fn" IDENT [ generics ] "(" params ")" "->" type_expr block ;  (* generics: top-level fns only *)
action      = "action" IDENT "(" params ")" "->" type_expr step_block ;
params      = [ "self" | "&self" ] { "," IDENT ":" type_expr } ;  (* `&self` borrows; `self` in a trait's action consumes *)
type_expr   = ... | "any" path [ "<" type_expr { "," type_expr } ">" ]   (* an implementation of a trait *)
            | "fn" "(" [ type_expr { "," type_expr } ] ")" "->" type_expr ;
field       = [ "#" ] IDENT ":" type_expr ;                    (* `#name`: a ghost field *)
closure     = "fn" "(" [ IDENT [ ":" type_expr ] { "," IDENT [ ":" type_expr ] } ] ")" block ;
arm         = pattern [ "if" expr ] "=>" ( expr | block ) ;      (* a match guard *)
pattern     = ... | path "{" IDENT { "," IDENT } [ "," ".." ] "}" ;  (* destructuring, `let S { x, .. } = e;` *)
statement   = "require" expr ";" | "require" "let" pattern "=" expr ";" | "let" pattern "=" expr ";" ;
step        = expr
            | "any" "{" step_or_block { "," step_or_block } [ "," ] "}"
            | "any" binders "{" step_or_block { "," step_or_block } [ "," ] "}"
            | "random" binder "{" expr "}"                     (* an arm of a random next *)
            | "if" expr step_block "else" ( step_block | if_step )
            | "match" expr "{" { pattern "=>" step_or_block "," } "}" ;
model       = "model" IDENT "{" [ ".." IDENT ";" ] { model_item } "}" ;
test        = "test" IDENT "{" [ ".." IDENT ";" ] { IDENT "=" test_value ";" } "}" ;  (* 0.18 *)
test_value  = STRING | INT | "true" | "false" | path | IDENT "(" path ")"
            | "[" [ test_value { "," test_value } ] "]"
            | "{" [ IDENT ":" test_value { "," IDENT ":" test_value } ] "}" ;
```

A `test` block binds a model to real code that `spock test` runs (`model = name; mode = dst;`
or `mode = drive; runtime = ..; entry = "..";`, `expect = diverges;` and more). `spock check`
ignores it. Its settings and the two modes are in
[`testing-real-code.md`](testing-real-code.md).

## Types & Range Invariants

| Type | Semantics |
|---|---|
| `Bool` | `true`, `false` |
| `Int` | 64-bit signed integer in `spock check` (overflow stops with error `exit 150`); mathematical unbounded integer in `--symbolic` and `spock prove` (does not wrap, saturate, or trap — model machine semantics explicitly) |
| `Nat` | Integer `>= 0`: an `i64` in `spock check`, an unbounded natural in SMT. Never clamped or wrapped |
| `lo..hi`, `lo..=hi` | Integer subrange with constant bounds (`lo..hi` excludes `hi`, empty if `hi <= lo`; `lo..=hi` includes `hi`, empty if `hi < lo`) |
| `u8`, `u16`, `u32`, `u64`, `i8`, `i16`, `i32`, `i64` | Fixed-width integers, a type of their own (not ranges); `spock check` only |
| `Set<T>` | Finite set of `T` |
| `Map<K, V>` | Finite partial function `K -> V` |
| `Seq<T>` | Finite sequence (0-indexed!) |
| `(A, B, ...)` | Tuple (`t.0`, `t.1`, ...) |
| `Option<T>` | `None` or `Some(v)` |
| `type T;` | Abstract atom set assigned per model (`type Worker = {w1, w2};`) |
| `any Trait<A, ..>` | An implementation of a trait, chosen per model; opaque except through the trait's methods ([`traits-and-composition.md`](traits-and-composition.md)) |
| `Rational` | Exact fraction, always reduced (`1/3`); linear arithmetic in SMT |
| `String`, `Char` | UTF-8 text and a Unicode scalar; ordered, usable as set members and map keys |
| `f8`, `f16`, `f32`, `f64` | IEEE 754 floats (`f8` is FP8 E4M3FN). `==` is IEEE (`NaN != NaN`, `-0.0 == 0.0`); `total_eq` compares bits |
| `Result<T, E>` | `Ok(v)` or `Err(e)`, built in; a spec's own `Ok`/`Err` constructors still work where the expected type is the spec's |
| `fn(A, ..) -> R` | A named function or a closure, which may be stored in state and compared; it can't be enumerated |

- Every `const`, field, parameter, and return type must be explicitly typed.
- Empty `{}`, `[]`, and `None` require an expected type from context (field, parameter, return type, `let x: T = ...`, or sibling `if`/`match` branch). `{}` is an empty set or map, and `[]` an empty sequence: since 0.18, `let s: Seq<Int> = {};` is refused (``expected `Seq<Int>`, found an empty set``), which 0.17 accepted.
- Any `State` field (or nested map/variant inside `State`) containing a range (`x: 0..=2`, `pc: Map<Proc, 0..N>`) is automatically checked on every reachable state before user `invariants` as `State.x: 0..=2`.
- **`Nat`**: `Nat + Nat`, `*`, `/` and `%` give `Nat`; `-` and unary `-` give `Int`. An `Int` that goes where a `Nat` is expected, or through `.to_nat()`, is checked: a negative value stops the check (`-1 is not a Nat: a Nat is never negative`). `len()` stays `Int`; `min()`/`max()` of a `Set<Nat>` give `Nat`. A binder over all of `Nat` (`all n: Nat { .. }`) is rejected: bind a range or a set. Rename a user type called `Nat`. `--gpu` checks a model with `Nat` on the CPU.
- **Fixed-width integers**: both operands of arithmetic or a comparison have the same type, with no implicit widening. `+`, `-` and `*` stop on overflow (`fixed-width integer overflow`); `.wrapping_add(..)` (and the other `wrapping_*`) wraps modulo 2ⁿ, and `.saturating_add(..)` clamps. `/` and `%` truncate and stop on zero or `MIN / -1`. `!` flips bits; `&`, `|`, `^`, `<<` and `>>` keep the width; shifts check the count (`.wrapping_shl`, `.wrapping_shr` don't). Convert with `.to_u8()` … `.to_i64()`, `.to_int()`, each checked. Enumerate an explicit set, never the whole type. `spock prove` and `--symbolic` refuse them (`SMT does not support fixed-width integers`), `--gpu` checks them on the CPU, and JSON writes them as `{"type": "u8", "value": "255"}`.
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

- **Generics**: `type`, `struct`, `trait`, `impl` and a top-level `fn` take type parameters; each use is made concrete before checking. A generic `fn`'s are inferred from its arguments (`first(q, 0)`, or `first::<Int>(q, 0)`); a constructor's from the type expected (`Res::Ok(1)` for a `Res<Int, E>` field); a trait's action needs them written or expected: `Store::<K, V>::init()`, or `let s: any Store<K, V> = Store::init();`. A method or an action with type parameters of its own parses but fails to check (``there's no type T``).
- **Ghost fields**: a state field named `#total` is proof-only. Invariants, properties and other ghost fields read it (`self.#total`, `let State { held, #total, .. } = self;`); an action guard or `if` condition (``action guard or `if` condition cannot depend on a ghost `#field` ``), an action's argument (``action call argument cannot depend on a ghost `#field` ``) or a real field (``non-ghost field `n` cannot depend on a ghost `#field` ``) that reads one is refused. JSON names it `"#total"`; a trace line may leave it out, and `spock trace` computes it.
- **`Result` and `?`**: `f(x)?` inside a `fn` returning `Result` or `Option` returns its `Err` or `None` early; elsewhere it is an error (`` `?` can only be used inside a function returning `Result` or `Option` ``). In an action, take the value with `require let Ok(v) = f(x);`.
- **`Rational`**: `Rational::new(n, d)`, `Rational::from_int(n)`, `n.to_rational()`, decimal literals; `+ - * /`, comparisons, `.num()`, `.den()`, `.abs()`, `.floor()`, `.ceil()`, `.trunc()`, `.round()` (the last four give `Int`), `.is_int()`. Division by zero stops the check. `spock prove` refuses `r * r` (``nonlinear Rational multiplication is not supported in SMT``); multiply by a constant instead.
- **Text**: `s ++ t`, `s.concat(t)`, `s.len()` (characters), `s.byte_len()`, `s[i]` (a `Char`), `s.slice(i, j)`, `s.contains(t)`, `s.starts_with(t)`, `s.ends_with(t)`, `s.chars()`, `s.bytes()`, `String::from_chars(cs)`; `c.to_string()`, `c.code()`, `c.len_utf8()`, `c.is_ascii()`.
- **Floats**: an `f16` or `f8` decimal literal rounds once, to the nearest value (0.18; 0.17 rounded through `f64` first, so `1.0004882812500000001f16` was `1.0f16`). `+ - * /`, comparisons, `abs`, `floor`, `ceil`, `round` (half to even), `trunc`, `sqrt`, `is_nan`, `is_finite`, `is_infinite`, `to_bits`/`f32::from_bits`, `f32::nan()`, `f32::inf()`, `f32::from_int(7)`, `.to_int()`, `.to_f32()` and the other widths.
- **Closures**: `fn(x: Int) { x + 1 }`, or `fn(x) { x + k }` where the expected `fn` type gives the parameter's type; a closure may capture values and return a closure. The `|x| x + 1` of 0.16 is refused (`` `|...|` closure syntax was replaced by `fn(...) { ... }`; run `spock fmt` to migrate automatically ``). `all f: fn(Int) -> Int { .. }` is refused (`cannot be enumerated`).
- **Combinators**, each taking a closure or a named `fn`:
  - `Seq`: `.map`, `.filter`, `.fold(init, f)`, `.flat_map`, `.find` (an `Option`), `.any`, `.all`, `.count`.
  - `Set`: `.map`, `.filter`, `.flat_map`, `.any`, `.all`, `.count`, and the relation methods below; no `.fold` or `.find`.
  - `Map`: `.map_values`, `.filter`, `.any`, `.all`.
  - `Option`: `.map`, `.and_then`, `.filter`, `.unwrap_or`, `.is_some`, `.is_none`.
  - `Result`: `.map`, `.map_err`, `.and_then`, `.unwrap_or`, `.is_ok`, `.is_err`.
  - `Ok(..)` and `Err(..)` need an expected `Result` type, which a closure's body and the right side of `==` don't give (``Ok needs a `Result<T, E>` type here``): use a typed `let` or a named `fn`.
- **Relations** (`Set<(A, B)>`): `r.domain()`, `r.range()`, `r.transpose()`, `r.join(s)` (composition), `r.closure()` (transitive), `r.rclosure(nodes)` (reflexive-transitive over the set `nodes`), `r.reachable(a)` (every node reachable from `a`, `a` included).

## Built-in Container & Spec Operations

- **Sets**: `{a, b}`, `{}`, `{ f(x) for x in s if p(x) }`, `s | t`, `s & t`, `s - t`, `s <= t` (subset), `x in s`, `s.len()`, `s.subsets()`, `s.min()`, `s.max()`.
- **Maps**: `{ k -> v for k in s }`, `{ (a, b) -> 0 for a: A, b: B }`, `{a -> 1}`, `m[k]` (errors if key absent!), `m.keys()`, `m.update(k, v)`, `m.remove(k)` (no-op if absent), `maps(s, t)` (all total functions `s -> t`).
- **Sequences (0-indexed!)**: `[a, b]`, `s ++ t`, `s.push(x)`, `s[i]`, `s.update(i, v)`, `s.slice(i, j)` (`0 <= i <= j <= s.len()`), `s.head()`, `s.tail()`, `s.len()`.
- **Quantifiers & choice**: `all x in s { p }`, `exists x: T { p }`, `choose x in s { p }` (deterministic least `x` in spock's canonical value order). `s` is a set or a type, never a sequence: for a `Seq`, bind an index, `all i in 0..q.len() { q[i] > 0 }` (the error says so since 0.18). `any` is only for steps; a Boolean `any` is an error (`any` chooses steps, in an action; for a Boolean quantifier write `exists x: T { .. }`).
- **Action inspection**: `enabled(self.act(x))`, `steps_to(self.act(x), next)`.

## Canonical Value Order & Runtime Errors

Deterministic value order (`choose`, set display, tied shortest traces):
`false < true` < integers < declaration order of atoms/constructors (then fields left-to-right) < struct/tuple fields left-to-right < collections shorter-first then lexicographically (`Map` as sorted `(key, value)` pairs).

Execution stops with an error (exit `150` in `spock check`) on: signed 64-bit integer overflow, fixed-width overflow, a negative `Nat`, division/modulo by zero, missing map key (`m[k]`), out-of-range sequence index/slice, `head`/`tail`/`choose` on an empty collection, duplicate key in a map literal, or recursion deeper than `100,000` calls.

## Complete `model` Settings

| Setting | Purpose |
|---|---|
| `..base;` | Inherit all types, constants, and settings from `base` in the same file (must appear first) |
| `type T = {a, b};` | Bind atoms of an abstract `type T;` (only the file's own abstract types) |
| `type Store<K, V> = Mem;` | Pin the implementation of a trait; without it, one model per implementation the file imports, named `model[Store<K, V>=Mem]` |
| `const N = 3;` | Bind value of an unassigned `const N: Int;` (or `Nat`) |
| `spec = main;` | Reuse `init`, `next`, `fairness` from a `spec` block |
| `init = ...;`, `next = ...;` | Initial states action and next-state transition action |
| `assumptions = [f];` | `fn() -> Bool` over constants only (checked before state exploration; models with `assumptions` only may omit `init`/`next`) |
| `invariants = [State::safe];` | State safety predicates (`fn(self) -> Bool`) |
| `inductive = [State::inv];` | Inductive invariants stronger than `invariants` (used by `spock prove`) |
| `step_properties = [State::p];` | Transition predicates (`fn(self, next: State) -> Bool`) |
| `constraints = [State::c];` | State bounds (states failing `c` are still checked for invariants/ranges, then dropped from exploration) |
| `step_constraints = [State::sc];` | Action constraints (post-states failing `sc` are checked, then dropped) |
| `properties = [State::liveness];` | Temporal properties (`-> Temporal` or `-> Fairness`); such a function is one formula, with no `let` before it (0.18: `live returns a formula, so it cannot have statements before its body`) |
| `fairness = [...];` | `weakly_fair(...)` / `strongly_fair(...)` constraints |
| `symmetry = [Proc];` | Permute atom types to collapse symmetric states (safety only; error if constants break symmetry) |
| `view = State::v;` | `fn(self) -> T`: states with the same `v` count as one (0.18, RFD0007); no branching or past properties, CPU only, and a view that drops a field a rule reads can hide a violation ([`refinement-and-liveness.md`](refinement-and-liveness.md)) |
| `deadlock = false;` | Disable deadlock detection (`true` by default) |
| `terminal = State::done;` | Valid halting states under `deadlock = true` (cannot combine with `deadlock = false;`) |
| `hidden = [State::lose];` | Unlogged internal actions permitted between trace lines |
| `refines = [abs::main via State::as_abs];` | Check typed refinement mapping |
| `expect = ...;` | Expected outcome that `spock check` and `prove` grade against: `ok` (default), `deadlock`, `assumption[(name)]`, `invariant[(name)]`, `step_property[(name)]`, `property[(name)]` |
