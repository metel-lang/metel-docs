---
id: rfc-0258
title: "Function Composition"
date: '2026-11-27'
status: under-review
updated: '2026-12-03'
tracking: 'https://github.com/metel-lang/metel-core/issues/2269'
---

> **Status — under review (2026-12-02).** Scheduled for v0.17.0 design settlement.
>
> **Updated (2026-12-03).** Restated over the callable aspects of RFC-0161 and RFC-0232, with the results of probing
> each home for `then` against the interpreter (develop `946a89731`). Where `then` lives is still open.

## Summary

Compose two functions into a reusable callable using `f.then(g)`. A companion
`try_then` would compose fallible functions through the `Try` contract. Symbolic
operators remain deferred. This proposal was split from RFC-0204 so that the
pipeline operator can be accepted independently.

## Motivation

A pipeline evaluates a chain for one input. A composition builds a function that
can be stored, passed, or applied to multiple inputs:

```metel
let normalize := trim.then(to_lower).then(collapse_spaces);
```

An explicit closure already expresses this behavior. Composition gives the
ordered pair of calls a standard vocabulary.

## Plain composition: `f.then(g)`

```metel
let normalize := trim.then(to_lower).then(collapse_spaces);
// normalize: fun(String): String
```

`f.then(g)` is `|x| g(f(x))`: left to right, "f then g".

**Typing.** If `f : fun(A): B` and `g : fun(B): C`, then `f.then(g) : fun(A): C`. Any other
operand types are a type error naming which side failed to match.

**Capability.** The composition calls `f` once and then `g` once for each call of the result. The intent is that the
result is as capable as its weaker operand: `Call` only if both are, otherwise `CallMut` if both are, otherwise
`CallOnce` (RFC-0161). It is `Copy` when what it holds is. Question 2 covers linear operands.

**No new grammar.** `then` is an ordinary identifier after a `.`. It is not a keyword and
nothing is reserved. (At the time of writing it appears neither in `grammar.pest` nor in the
spec's lexical keyword list.)

## Where `then` lives

A generic composition that keeps the capability of its operands returns a wrapper over their types:

```metel
struct Composed<F, G, Mid> { first: F, second: G }
```

`Composed` implements `CallOnce`, `CallMut` and `Call` by three conditional impls, each requiring the same level of
both operands (GAP-FUNCTIONS-008). `Mid`, the intermediate type, is a parameter of the wrapper so that the impls are
determined by the type. With RFC-0232 the wrapper can be stored where a written function type is expected.

Four homes for the operation:

| Home | Keeps capability | Takes user callables | Obstacles |
|---|---|---|---|
| A. Compiler-provided `then` on written function types | by a compiler rule | only after coercion to a written type | a special case in the compiler |
| B. Default method on `CallOnce` | yes | yes | **ruled out**, see below |
| C. Free functions over written function types | one function per qualifier | by coercion, once RFC-0232 is implemented | no method syntax; no single signature |
| D. A separate aspect with `then`, implemented for every `F: CallOnce` | yes | yes | direct calls to blanket methods are not supported (metel-core#2185) |

**B is ruled out.** `then` has its own type parameters, so it is excluded from an object's vtable. An object then does
not supply the full interface of the aspect and does not satisfy a bound on it
([dyn-aspect, legality-3](../../reference/spec/declarations/aspects/dyn-aspect.md#spec.declarations.aspects.dyn-aspect.legality-3)).
RFC-0232 makes every written function type an object over a callable aspect, so adding `then` to `CallOnce` would stop
every function value from satisfying a `CallOnce` bound. The same applies to any generic method on a callable aspect.

**C works today** for `fun` and `once fun` operands:

```metel
fun compose<A, B, C>(f: fun(A): B, g: fun(B): C) -> fun(A): C { [f, g] |x: A| -> C { g(f(x)) } }
```

**D** leaves the callable aspects unchanged and needs no compiler rule for composition:

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
aspect Then<..Args, Ret> {
    fun then<C, G: CallOnce<.{ .0: Ret }, C>>(self, g: G) -> Composed<Self, G, Ret>;
}

extend<..Args, Ret, F> F: Then<Args, Ret> where F: CallOnce<Args, Ret> {
    fun then<C, G: CallOnce<.{ .0: Ret }, C>>(self, g: G) -> Composed<F, G, Ret> { Composed(first = self, second = g) }
}
```

Probes of reduced, one-argument versions of D and of the wrapper found:

| Behaviour | Result | Tracked |
|---|---|---|
| Calling `then` through the blanket impl directly | "no method", for any blanket method | metel-core#2185 |
| Calling a composed value directly | `T0001` on an impl parameter | metel-core#2286 |
| The wrapper under `--move-check`, with `then` written per type | `I0011` | metel-core#2283 |
| `then` written per type, chained, result passed to a bounded function | works without `--move-check` | |

metel-core#2185 reports the failure of such a call through a bound and leaves direct calls as a separate question, so D
may need a language decision as well as fixes.

A default method whose bound mentions an aspect parameter also fails (metel-core#2285); D as written does not depend
on it. A type with two callable signatures has two `Then` instances, so `then` on it would be ambiguous
(GAP-FUNCTIONS-009).

---

## Candidate operators

A dedicated operator is a deferred extension. If this proposal later includes one, it must
satisfy these constraints:

1. **Do not take `<<` or `>>`** (or `>>=`, `>>>`). Shifts and bitwise operators are not
   specified today, but RFC-0154 and ADR-0017 both anticipate bitwise operators, and taking
   the shift tokens would be hard to undo.
2. **Keep `->` meaning "a type follows"**, so parsers, highlighters and readers can rely on
   it.
3. **Be visibly distinct from the pipeline `|>`**, whose loosest precedence is the opposite
   of what a function-composition operator needs (tighter than comparison, looser than
   arithmetic).
4. **Stay a pure sugar for `then`**, so the typing rule for plain composition is unchanged.
5. **Leave room for a fallible sibling.** `>=>` is reserved for composing fallible functions
   under the `Try` aspect (RFC-0190); a plain-composition spelling should form a recognisable
   pair with it.

Candidates considered. The first row is the preferred direction (see the next subsection);
the rest are in rough order of preference:

| Spelling | Clashes with future shifts | Main cost |
|---|---|---|
| `>->` (**preferred**) | No | Starts with `>`, so it can be skimmed as a comparison. Distinct from `->`, which it does not overload. Forms a pair with `>=>`. |
| `-\|>` | No | One character from `\|>`; needs a `"-" ~ !"\|>"` lookahead against binary minus; UML association with inheritance. |
| `\|>>` | No | Longest-match ordering against `\|>`, `\|\|`, `\|`; extra bar clutter next to closures; looks like a sibling of `\|>` but binds tighter. |
| `->` | No | Overloads the closure return arrow: `\|x: i64\| -> i64 { x } -> double` has two meanings of `->` on one line. |
| `then` (infix keyword) | No | A new contextual keyword, which is the hardest of these to retract once code uses it. |
| `>>` | **Yes** | The conflict above. Parses fine otherwise: the PEG closes generics with a literal `>`, so `List<List<T>>` is unaffected. |
| `>>` plus `>>>` for shifts | Moved | Taxes shifts, which low-level and hashing code uses constantly (RFC-0176), and `>>>` is *unsigned* shift in Java, JavaScript and C#, a silent trap when porting code. |
| `\|>` for both uses | No | `x \|> f()` applies and `f \|> g` composes, distinguished by one pair of parentheses; a missing `()` silently changes meaning. |
| `.>`, `>>>`, `∘` | Varies | Rejected: field-access lookalike, unsigned-shift lookalike, and hard-to-type Unicode respectively. |

### Preferred direction: `>->` and `>=>` as a pair

If a composition operator is added, the preferred design is two operators that read as a
family, the way `->` and `=>` already read as related arrows:

| Operator | Meaning | Method form | Lowering |
|---|---|---|---|
| `f >-> g` | plain composition | `f.then(g)` | `\|x\| g(f(x))` |
| `f >=> g` | composition of fallible functions | `f.try_then(g)` | `\|x\| g(f(x)?)` |

```metel
let normalize := trim >-> to_lower >-> collapse_spaces;       // String -> String
let validate  := parse_age >=> check_adult >=> to_group;      // String -> Result<String, E>
```

**`>=>` is sugar over `?` and a closure.** In the lowering, `?` exits the synthesized closure,
not any enclosing function, and RFC-0190's `Try` and `FromResidual` aspects decide what that
means for the operand and result types. No new type-system concept is needed, but the operator
cannot be specified before RFC-0190 is accepted. The [error-propagation spec](../../reference/spec/functions/error-propagation.md) already specifies that
`?` returns from its enclosing function or closure.

**Why a pair rather than one operator.** Haskell has both (`>>>` or `.` flipped, and `>=>`)
because plain composition cannot chain `fun(A): M<B>` with `fun(B): M<C>`. The same holds here:
`parse_age.then(check_adult)` is a type error when `check_adult` takes an `i64` and `parse_age`
returns `Result<i64, E>`.

**Lexical safety.** Both are distinct tokens, ordered before `>=` and `>` at a tier tighter
than comparison. `>=>` appears only between two expressions, so it cannot be read as `>=`
followed by `>`; a type followed directly by `=>` in a pattern is parsed in type context, where
composition is not attempted. A formatter should still insert spaces around both.

**Known hazards of the pair.**
1. `f >-> g` and `f >=> g` differ by one character. A mix-up is normally a type error. The
   exception is when `g` takes the wrapped type (`f >-> handle_result` where
   `handle_result: fun(Result<T, E>): R`): that is valid and means something different, so the
   compiler cannot catch it.
2. `Result::and_then` already exists with different semantics, so the method form cannot be
   `and_then`; `try_then` is proposed.
3. The benefit is smaller than in Haskell: `?` already makes the closure form short
   (`|x| g(f(x)?)`), so the operators mainly help point-free chains. Two operators to learn is a
   real cost against that.
4. Reverse variants (`<=<`, `<-<`) are not proposed; `<=` is a comparison operator and the
   lexical cost is not worth it.


## Interactions

- **RFC-0161:** the three callable aspects give the capability of a composition. D and C need its Phase A or less.
- **RFC-0232:** storing a composition as a written function type, and applying `then` to function values as objects,
  need the callable objects (metel-core#2287).
- **RFC-0228:** a type argument that appears only in a bound and in a result stays unresolved even with one impl. In D
  the intermediate type comes from the receiver; `C` appears only in the bound on `G`.
- **RFC-0134, RFC-0153, RFC-0157, and RFC-0194:** composition holds its operands. The design must account for
  ownership, mutation, and calling a linear operand exactly once, including any early exit that could skip the second.
- **RFC-0238 and RFC-0094:** generating the wrapper's three impls instead of writing them (GAP-FUNCTIONS-008).
- **RFC-0197:** retaining a generic operand's polymorphism needs generic closures.
- **RFC-0190:** `try_then` depends on `Try` and `FromResidual`. Closure-local propagation is already specified.
- **RFC-0204 and RFC-0205:** pipelines and hole sections are independent. A section can be passed as an operand if
  it satisfies the callable contract.

## Alternatives considered

- A free function `compose(f, g)` is home C above.
- An infix `then` keyword adds grammar for the same operation.
- Ordinary closures already express both plain and fallible composition.

## Open questions

1. Where does `then` live: A, C or D above, or C first and D once direct blanket calls are supported and metel-core#2185, #2286 and #2283 are fixed? Is `then`
   the right name?
2. How do `copy` and linear operands compose? Specify evaluation and captures, and check whether a fallible
   composition can skip a linear operand.
3. Should `try_then` live here or with RFC-0190? Is that the right name?
4. Which fallible result families may compose? Start from what `Try` and
   `FromResidual` admit under RFC-0190.
5. Revisit symbolic operators after shifts and bitwise tokens are settled.
   Decide whether the plain and fallible operators should be proposed together.

## Review notes (2026-12-03)

Not accepted. A narrow first version was considered and not taken forward for now:

- free functions over written function types in the standard library (home C), one name per qualifier, such as
  `compose`, `compose_var` and `compose_once`;
- `f.then(g)` deferred until home D can be built (metel-core#2185, #2286, #2283);
- linear operands deferred to RFC-0194, `try_then` to RFC-0190, and the operators to a later design.

One name per qualifier is needed because generic functions cannot be overloaded: two generic `compose` functions
differing in `fun` and `once fun` are rejected with `T0002`, "overloaded function `compose` cannot be generic". The
`fun` and `once fun` forms each work on their own, and `inc |> compose(inc)` works with the `fun` form. A `var` form
was not tried.

---

## Decision

**Outcome:** *(pending)*
