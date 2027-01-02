---
id: rfc-0229
title: "Single-Field Projection Shorthand"
date: '2026-11-14'
status: draft
updated: '2026-12-09'
bucket: undecided
---

## Summary

Write the projection of one field, `Type.{ .field }`, as `Type.field`, in type position.

```metel
fun describe(h: &Handle.fd) -> i64 { h.fd }       // &Handle.{ .fd }, RFC-0137
let r: Handle.fd := handle.{ .fd };               // the value projection keeps its brace form (section 2)
describe(&handle)                                 // a borrow narrows at the call (RFC-0109 section 2.1)
```

The shorthand has exactly one field. A projection of several fields keeps its braces: `Handle.{ .fd, .name }`. The shorthand
adds no meaning of its own: `Type.field` is read as `Type.{ .field }` and everything RFC-0137, RFC-0116 and RFC-0211 say about
the residual applies unchanged.

**Narrowed 2026-12-09 to type position.** The earlier text also gave the shorthand a meaning in expressions where a type is
named (`Handle.fd::describe`), and asked whether values should have one. Neither is adopted; section 2 records why, and where
the cases it was meant for are handled instead.

This is a design draft. Nothing here is accepted.

---

## Motivation

A residual with one field is the common case of the projection cluster. A function that needs only a handle's descriptor, a
`Drop` receiver that names the one field its destructor reads (RFC-0147, `fun drop(&var self: Self.{ .fd })`), a parameter that
takes a token without its payload:

```metel
fun describe(h: Self.{ .fd }) -> i64 { h.fd }
fun peek(t: Ticket) -> Ticket.{ .secret }
```

Each writes a brace, a dot and a space around a single name. The braces exist so the form can list several fields; for one
field they carry no information. Dotted labels (RFC-0221) already made the label form `.name`; `Type.name` is the same name
with the brace and the second dot dropped.

The brace form stays the general one. The shorthand is for the case where it is noise.

---

## Proposal

### 1. Type position

In a type, `Type.name` where `Type` resolves to a nominal type or to `Self` and `name` is a label of its row is the type
`Type.{ .name }`:

| Written | Means |
|---|---|
| `Handle.fd` | `Handle.{ .fd }` |
| `Self.fd` | `Self.{ .fd }` |
| `Outer.inner` | `Outer.{ .inner }` |
| `Handle.fd: i64` as a parameter's type | `Handle.{ .fd }` with `fd: i64` known from the declaration |

The result is the residual type of the same brand (RFC-0137), with the same subtyping, `Copy`/`Clone` rules (RFC-0211) and
`Drop` dispatch (RFC-0147). It is not a new type and has no new name in diagnostics: a diagnostic that prints the type prints
the brace form, as it does today (section 5).

`Type.name` is not ambiguous with the other dotted forms in type position, because none exists: associated types and modules
use `::` (`T::Item`, `lib::Type`), and a dotted type reaches the brace form only. A name that is not a label of the row is an
error that names the labels, as `Type.{ .name }` is today.

### 2. Expression position: no shorthand

**A value receiver.** `v.field` is field access and yields the field's value, and it stays that way: it is the most common
expression in the language and a place (`v.field = x`, `&var v.field`, `v.a.b`). So `v.{ .field }` keeps its braces. The
alternatives considered on 2026-12-09:

- **`v.field` as the projection where the expected type is the residual** (`describe(h.fd)` for a `Handle.fd` parameter).
  Rejected. The same expression would yield an `i64` in one place and a value of brand `Handle` in another, and the two differ
  in ownership: the residual keeps `Handle`'s aspects (RFC-0211) and, with a narrowed destructor (RFC-0147), runs `Handle`'s
  destructor when it ends. Which one a program gets would also depend on inference order (through `fun f<T>(x: T)` it is the
  field). A projection creates a branded value and moves fields, so it stays visible.
- **A one-character marker, `v.#field`.** `#` is free, but it adds a sigil for one field only, a second spelling of one
  operation, and reads as a different `.` operator.
- **`Handle.fd(v)`**, naming the residual type as a conversion: longer than the brace form.
- **`v.{field}`**, dropping the label dot inside the braces: depends on metel-core#2021 (RFC-0230) and applies to every row
  form, not only projections; it is decided there.
- **Narrowing at the call by value** (`describe(h)` for a `Handle.fd` parameter): RFC-0137 section 4 (integrated) rules out
  implicit truncation at a call boundary. Not adopted here.
- **Narrowing at the call by reference** (`describe(&h)` for a `&Handle.fd` parameter): nothing moves or is discarded, so
  RFC-0137 section 4's reason does not apply. **Adopted in RFC-0109 section 2.1**, with the in-place borrowed projection
  `&h.{ .fd }`. This covers the common reason to write a one-field projection at a call: passing a function the part of a
  value it reads.

**A type receiver.** `Handle.fd::describe(..)` is not given a meaning. It would need a resolution rule (`A.b` is field access
when a value `A` is in scope, the shorthand otherwise), with the hazard that a local shadowing the type silently turns the
shorthand into field access, for a rare use. `Handle.{ .fd }::describe(..)` keeps the brace form; in a type argument or an
ascription the shorthand applies, because that is type position (section 1).

### 3. What does not change

- `v.{ .field }`, `v.{ .a, .b }`, `Type.{ .a, .b }` (RFC-0116, RFC-0137, RFC-0221): unchanged and still the general forms.
- Field access `v.field`, and `v.a.b` as two field accesses.
- A chained projection `Type.a.b` is **not** `Type.{ .a }.{ .b }`: chained projection is rejected today (RFC-0116 open
  question 2), and a dotted chain after a type is an error rather than a nested residual. The spelling is **reserved for
  RFC-0150** (nested row narrowing), whose `Outer.{ inner: Inner.{ .b } }` it would naturally abbreviate.
- Struct-literal and record-literal syntax. `Handle { fd = 1 }` and `.{ .fd = 1 }` are untouched.

### 4. Grammar

One production in the type grammar and one in the path grammar:

```
projected_type   = type_path "." label                // new: the shorthand
                 | type_path "." "{" label_list "}"   // existing
```

with `label` an identifier, in type position only. A type path followed by `.` and an identifier parses as a projection;
the existing production requires `{` after the dot, so the two never compete. Associated types and paths use `::`
(`T::Item`, `lib::Type`), so nothing else follows a type with `.`. The expression grammar is unchanged.

### 5. Printing

A diagnostic that shows a one-field residual shows the brace form: it is the general form, it is what a multi-field residual
prints, and one rendering per type keeps messages searchable. The shorthand is a spelling in the source, not a second name
for the type.

---

## Interaction with other work

- **RFC-0137** (branded rows): defines the residual `Handle.{ .fd }` this form names. No change to it.
- **RFC-0116 / RFC-0221 / RFC-0225**: the brace form, dotted labels and the `.{` introducer. The shorthand drops the brace and
  the second dot, so a reader must know `Handle.fd` is the type's projection, not a path into `Handle`. RFC-0225's rule that a
  whole-row form keeps its own contiguous introducer is not affected.
- **RFC-0147** (projection-receiver destructors) and **RFC-0211** (aspects on residuals): `fun drop(&var self: Self.fd)` would
  be the shorthand of the form RFC-0147 writes.
- **RFC-0109** (self-view narrowing): `&Self.fd` is the shorthand of its single-field receiver `&Self.{ .fd }`, and its
  section 2.1 (borrowed narrowing at any parameter) replaces the value-position shorthand this draft first asked about.
- **RFC-0150** (nested row narrowing): `Outer.inner.b` is the natural spelling of a nested residual and is excluded here
  (section 3) so this RFC does not decide it.
- **metel-core#2021** (negative label entry `!label`): if row-bound entries stop carrying the dot, whether projections follow is
  one decision, not two. The shorthand is written to survive either answer, since it names a label after the dot and `.fd` is
  the label's dotted spelling today.

---

## Alternatives considered

1. **Shorthand on values too (`v.field` as `v.{ .field }`), and its variants.** Rejected; section 2 lists them and why.
2. **A different token for the shorthand (`Type::field`, `Type#field`).** `::` is the namespace separator (modules, associated
   types, static members) and would collide with `Handle::describe`; a new sigil costs more than it saves.
3. **Shorthand only in type position.** Adopted 2026-12-09 (section 2): no resolution rule, and `Handle.fd::describe`
   keeps the brace form.
4. **Do nothing.** The brace form works everywhere; the cost is three characters of noise per one-field projection.

---

## Open questions

1. ~~**Shadowing.**~~ *Moot 2026-12-09:* the expression-position shorthand is not adopted (section 2), so no value can
   shadow it.
2. ~~**Is the type-receiver half of expression position wanted?**~~ *Resolved 2026-12-09: no* (section 2).
3. ~~**Printing.**~~ *Resolved 2026-12-09:* diagnostics print the brace form (section 5), one rendering per type.
4. **Declaration of a field-qualified type argument.** `Vec<Handle.fd>` reads as a path into `Handle`; does that confuse a
   reader who expects a nested type? The brace form never could be read that way. Since `.` after a type has no other
   meaning (section 4), the working answer is that it is acceptable.
5. ~~**Chained shorthand.**~~ *Resolved 2026-12-09:* `Type.a.b` stays an error, reserved for RFC-0150 (section 3).
6. **Spelling of a typed entry.** The brace form can state a field's type (`Handle.{ .fd: i64 }`); a shorthand has nowhere to
   write it. The proposal leaves the typed form to the braces.

---

## Implementation notes

- Grammar and parser: the type production above (`grammar.pest`, the type-expression parser).
- Spec: the record-types projection rule in the types chapter gains the shorthand; the ownership chapter's residual examples
  can use it.
- Fixtures: parameter, return, ascription and type-argument positions, `&Type.field`, the multi-field case staying braced,
  an unknown label, `Type.a.b` rejected, and `v.field` unchanged.
- No runtime change: the shorthand is expanded in parsing to the existing residual type.

---

## Decision

**Outcome:** *(pending)*
