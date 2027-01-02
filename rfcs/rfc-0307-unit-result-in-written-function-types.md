---
id: rfc-0307
title: "Unit Result in Written Function Types"
date: '2026-12-24'
coverage:
  "1": { spec: "spec.functions.first-class-functions.legality-1" }
status: integrated
bucket: core
updated: '2026-12-24'
tracking: 'https://github.com/metel-lang/metel-core/issues/2587'
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2588'
impl_status: not-started
---

> **Draft (2026-12-24, language owner).**

> **Status — under review (2026-12-24).** Design choice made by the language owner, 2026-12-24; three adversarial review rounds applied

> **Status — accepted (2026-12-24).** Accepted by the language owner, 2026-12-24

> **Status — integrated (2026-12-24).** Spec text landed in the first-class functions and callable types chapters; the parser work is metel-core#2588

## Summary

A written function type may leave out its result type, which then means `()`: `fun(i64)` is `fun(i64): ()`. This
amends RFC-0240, which requires the result type.

---

## Motivation

Every other place already lets a Unit result go unwritten:

| Construct | Omitted result | Source |
|---|---|---|
| a named `fun` declaration | `()` | RFC-0193 |
| a closure | inferred from its body, so `()` for a Unit body | `functions/closures/index.md` |
| a native function | `()` | `functions/native-functions.md` |
| **a written function type** | **an error** | RFC-0240: "a required result type" |

So a callback parameter repeats what the declaration it describes does not write:

```metel
fun on_line(cb: fun(&String): ()) { .. }        // today
fun on_line(cb: fun(&String)) { .. }            // with this RFC
fun handler() { .. }                             // the function it accepts, already without `-> ()`
```

Probed on the current interpreter (2026-12-24): `fun call(f: fun(i64))` is a parse error.

---

## 1. Design

```
FunType → FunTypeQualifier* "fun" "(" TypeList? ")" ( ":" Type )?
```

An omitted result type is `()`. Writing `: ()` stays valid, since the result slot accepts any type; the formatter
leaves it out, as declarations leave out `-> ()`.

```metel
fun(i64)                          // fun(i64): ()
fun()                             // fun(): ()
once fun(String)                  // qualifiers unchanged
fun(i64): fun(i64)                // returns a fun(i64): ()
fun(fun(i64)): i64                // takes one
let f: fun(i64) := |x: i64| println(x);
struct Bus { on_event: Box<fun(Event)> }
```

**No new ambiguity.** After a parameter list the parser sees `:`, which begins a result type, or something else, which
ends the function type. Every token that can follow a type in Metel is unaffected:

- `:=` is its own token, so `let f: fun(i64) := g;` and a parameter default `f: fun(i64) := noop` read as before;
- `,` `)` `>` `;` `{` and `+` end a type in a field, an argument list, a generic argument, a bound or a block;
- `effects` and `where` follow a type as before.

**The colon goes to the result** (adversarial review, 2026-12-24). After a function type's parameter list, a `:` always
begins its result. That matters in one place where a `:` can also follow a type, an `extend` header: in
`extend fun(i64): Tag { }`, `Tag` is the result. An extension of a Unit-returning callable that implements `Tag` groups
the target, `extend (fun(i64)): Tag { }`, if callable targets are ever allowed there (RFC-0232 section 1 leaves them
out). The formatter keeps those parentheses when it drops `: ()`.

**The retired arrow stays diagnosed.** `fun(i64) -> ()` is RFC-0240's retired form. With an optional result,
`fun(i64)` would parse and leave `->` stranded, so the retired-form check runs first: a function type followed by `->`
is reported as the retired spelling, with `fun(i64): ()` or `fun(i64)` as the fix.

**An omitted result elaborates to `()`** before anything else reads the type, so RFC-0232's mapping to the callable
aspects and RFC-0166's lowering of written slots see an explicit `()`, as if it had been written.

**With effect rows and anchor parameters** (depends on RFC-0245 and RFC-0303; one rule with RFC-0306, confirming
review 2026-12-24). A row follows the result of its `fun`, as RFC-0245 section 3 writes it, and with the result left out
it follows the parameter list:

```metel
fun(i64) effects .{ .Log }                  // fun(i64): () effects .{ .Log }
fun(): fun() effects .{ .Log }              // the row is the inner callable's
fun(): (fun()) effects .{ .Log }            // the outer callable's: the inner result is grouped
```

In a declaration's return annotation, an ungrouped trailing row belongs to the declaration, and a returned function
type with its own row is grouped whole (RFC-0306 section 3). RFC-0245 sections 2 and 3 own the combined production.
RFC-0245 rule 4b's omitted *row* and this RFC's omitted *result* are separate. A function-typed *parameter* such as
`cb: fun(i64)` has a Unit result and the fresh row rule 4b gives it; a field such as `struct Bus { on_event: fun(i64) }`
has a Unit result and no fresh row, as rule 4b covers parameters only. If RFC-0303 lands, the production is
`FunTypeQualifier* "fun" AnchorParams? "(" TypeList? ")" ( ":" Type )?`, so `once fun<'s>(&('s) i64)` is a Unit-result
callable; `for<'s> Call<Args, Ret>` keeps its explicit aspect arguments.

A nested result reads right to left as today: in `fun(A): fun(B)`, the inner `fun(B)` has no result, so it is
`fun(B): ()`.

---

## Alternatives considered

- **Keep the result required** (RFC-0240). The colon gives a boundary in nested signatures, but a Unit result has
  nothing after it to separate, and every other construct already omits it.
- **Infer it, as a closure does.** A written type has no body to infer from.

---

## Integration

- **`functions/callable-types.md`, `legality-1`:** the production, and one sentence: an omitted result type is `()`.
- **`functions/first-class-functions.md`, `legality-1`,** which says "the colon and a result type are required,
  including `()` for a unit result": it becomes optional.
- **The parser's order:** the retired-arrow check before the optional result.
- **RFC-0240's table** keeps `fun(i64): ()` as a valid spelling; the spec examples that write `: ()` may drop it.
- **`grammar.md`** is generated from the parser; a "Pending" note until the parser changes, as in RFC-0306.

Implementation is a separate step, tracked in metel-core.

---

## Decision

**Outcome:** *(pending)*
