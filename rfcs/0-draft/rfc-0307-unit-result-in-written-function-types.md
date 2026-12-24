---
id: rfc-0307
title: "Unit Result in Written Function Types"
date: '2026-12-24'
status: draft
bucket: core
---

> **Draft (2026-12-24, language owner).**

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

## Design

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
fun(Guard<'d>) effects .{ Mutate<'d> }
let f: fun(i64) := |x: i64| println(x);
struct Bus { on_event: Box<fun(Event)> }
```

**No new ambiguity.** After a parameter list the parser sees `:`, which begins a result type, or something else, which
ends the function type. Every token that can follow a type in Metel is unaffected:

- `:=` is its own token, so `let f: fun(i64) := g;` and a parameter default `f: fun(i64) := noop` read as before;
- `,` `)` `>` `;` `{` and `+` end a type in a field, an argument list, a generic argument, a bound or a block;
- `effects` and `where` follow a type as before.

A nested result reads right to left as today: in `fun(A): fun(B)`, the inner `fun(B)` has no result, so it is
`fun(B): ()`.

---

## Alternatives considered

- **Keep the result required** (RFC-0240). The colon gives a boundary in nested signatures, but a Unit result has
  nothing after it to separate, and every other construct already omits it.
- **Infer it, as a closure does.** A written type has no body to infer from.

---

## Integration

- **`functions/callable-types.md`:** the production, and one sentence: an omitted result type is `()`.
- **RFC-0240's table** keeps `fun(i64): ()` as a valid spelling; the spec examples that write `: ()` may drop it.
- **`grammar.md`** is generated from the parser; a "Pending" note until the parser changes, as in RFC-0306.

Implementation is a separate step, tracked in metel-core.

---

## Decision

**Outcome:** *(pending)*
