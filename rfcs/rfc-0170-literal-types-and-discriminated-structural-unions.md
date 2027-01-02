---
id: rfc-0170
title: "Literal Types and Discriminated Structural Unions"
date: '2026-09-27'
status: draft
updated: '2026-12-04'
bucket: extended
---

> **Amended (2026-12-04).** RFC-0165 was rewritten and leaves the representation of unions to the compiler, so this RFC
> no longer asks for untagged unions. Literal types convert to their base type at fixed places instead of being
> subtypes. These changes are proposals.

## Summary

Introduce finite singleton literal types — `"ok"`, `404`, and `true` are types with
exactly one inhabitant — and discriminator-based narrowing. Together with RFC-0165
structural unions, they express value-discriminated sums without a nominal enum or a
compiler-invented runtime tag:

```metel
type Reply<T, E> :=
    .{ .kind: "ok", .value: T }
  | .{ .kind: "error", .error: E };
```

`reply.kind == "ok"` narrows `reply` to the first member; matching both literal values
is exhaustive. Literal types widen to their primitive base types, so `"ok"` is usable
where `String` is expected.

This RFC owns the literal and narrowing half of TypeScript-style discriminated unions.
RFC-0165 owns the union type itself.

---

## Motivation

RFC-0165 tells union members apart by their types. In a common protocol shape a field's
**value** identifies the case:

```metel
type Message :=
    .{ .op: "ping", .id: i64 }
  | .{ .op: "publish", .topic: String, .body: String };
```

Without singleton types, both `op` fields are `String`. The checker cannot infer that
`message.op` permits `.id` but not `.topic`. This matters for JSON, wire protocols, and configuration where
the producer already emits the literal field.

Nominal enums remain for declaration-owned names, methods, recursion, or a deliberately
closed API. This feature is for structurally described data whose existing fields define
its protocol.

## Goals

- Let a finite literal denote the type inhabited by exactly that value.
- Retain ordinary primitive-literal inference unless a literal type is expected.
- Narrow structural unions from a distinct literal-valued record field.
- Support literal record patterns and direct equality-based narrowing.
- Need no run-time type information and no tag that programs can observe.

## Non-goals

- General dependent types, arbitrary value expressions in types, or value parameters.
- Floating-point singleton types, ranges, or interval analysis.
- Record width subtyping or changes to nominal enum representation.
- General runtime type tests; RFC-0165 owns broader union elimination.

## 1. Literal types

In type position, existing non-interpolated string, character, boolean, and integer
literals denote singleton types:

```metel
"ok"       // base type String
'x'        // base type Char
true       // base type boolean
404        // base type i64
404u16     // base type u16
```

The grammar adds `literal_type` as a type atom. `()` already has one inhabitant. Floats
are excluded: NaN is non-reflexive and signed zero has identity/representation edge cases,
so they belong with RFC-0168's equality design. An unsuffixed integer type literal uses
`i64`, matching RFC-0007's unconstrained-literal default; a suffix is part of identity,
so `1i8` and `1i64` differ. Interpolated strings are expressions, never literal types.

The compiler conceptually represents a literal type as `Literal<Base, value>`. Equality
uses both base and normalized value. A value of a literal type converts to its base type at
the places listed in `spec.declarations.aspects.dyn-aspect.legality-6`. It is a conversion of
values, not subtyping: `List<"ok">` is not a `List<String>`, and `&"ok"` does not convert to
`&String`.

The reverse conversion is not implicit. Expression literals retain current inference:
`"ok"` normally infers `String` and unconstrained `404` infers `i64`. Precision is
retained only when expected:

```metel
let label: "ok" := "ok";             // accepted
let label: "ok" := "error";          // rejected
let r: .{ .kind: "ok", .value: i64 } := .{ .kind = "ok", .value = 7 };
```

This deliberately omits a TypeScript `const`/`as const` inference mode. Ascription and
RFC-0160 aliases request precision visibly, leaving ordinary locals freely assignable.

## 2. Discriminated structural unions

A union is discriminated when each record member contains a common label with a distinct
literal type:

```metel
type Reply<T, E> :=
    .{ .kind: "ok", .value: T }
  | .{ .kind: "error", .error: E };
```

After RFC-0165 normalization, `kind` maps each literal to exactly one final member. The
compiler may choose any qualifying label; that choice is unobservable. A union with no
such label remains an RFC-0165 union but gains none of this RFC's field-equality narrowing
or discriminator-pattern exhaustiveness.

When checking a record literal against an expected union, literal fields are checked
before widening. Exactly one member must accept it: zero is a type error and more than
one is ambiguity. A record literal never acquires a hidden case identity.

## 3. Elimination and narrowing

Record-pattern fields accept a subpattern; a bare field remains a binding:

```metel
match reply {
    .{ .kind: "ok", .value } => use(value),
    .{ .kind: "error", .error } => recover(error),
}
```

The grammar is `field_pattern = ident ~ (":" ~ pattern)?`. `:` labels a field pattern,
not a binding/initializer separator, so RFC-0136's `:=` rule does not apply. A literal
discriminator selects its member; covering every discriminator literal is exhaustive,
while `_` covers the remaining members.

Direct equality narrows a base path:

```metel
if (reply.kind == "ok") {
    use(reply.value);       // reply: .{ .kind: "ok", .value: T }
} else {
    recover(reply.error);   // reply: .{ .kind: "error", .error: E }
}
```

`!=` narrows by exclusion in its true branch. The first version recognizes only a direct
field projection compared with a literal, not aliases, calls, arbitrary boolean algebra,
or mutable references. Reassigning the base ends its refinement; a different discriminator
assignment is independently rejected by the singleton field type.

## 4. Representation and RFC-0165

RFC-0165 section 7 leaves the storage of a union to the compiler. A literal field that
distinguishes every member can serve as the tag, so a discriminated union needs no other. This
cannot be observed, and no rule here depends on it.

Members with different literal types under the same label are apart (RFC-0165 section 2) for
every type argument. `Reply<T, E>` therefore puts no condition on `T` or `E`. A literal type and
its base are not apart, so `"ok" | String` is an error.

## 5. Interactions

- **RFC-0165:** direct dependency; literal members compare by full singleton identity.
- **RFC-0116:** records remain exact; `.{ .kind: "ok" }` and `.{ .kind: String }` differ.
- **RFC-0160:** transparent aliases name public discriminated-union contracts.
- **RFC-0109:** this is flow narrowing of an anonymous union, not branded self-view
  narrowing.
- **RFC-0168:** the float exclusion avoids deciding NaN equality here.
- **RFC-0007:** supplies integer contextual typing and the `i64` default.
- **Ownership:** narrowing changes only static view; it never moves, copies, or borrows.

## Alternatives considered

### Nominal enum variants

Enums remain better when a declaration owns behaviour or encapsulation. They require a
conversion for externally specified record protocols and use a variant name, not a value
field, as their tag.

### Literal types with hidden union tags

A tag that programs can observe would give a value two case identities, the tag and the
literal field. RFC-0165 makes the storage unobservable, so the field is the only one.

### General value-dependent types

Arbitrary expressions require const evaluation, normalization, and equality machinery.
RFC-0132 owns the comptime/const-generic foundation; this RFC admits only finite literals.

## Open questions

1. ~~**Joint RFC-0165 resolution:** untagged representation.~~ No longer needed: RFC-0165 leaves the
   representation unspecified (2026-12-04).
2. **Recursive message types** depend on RFC-0165 open question 2.

---

## Decision

**Outcome:** *(pending — `0-draft`. Depends on RFC-0165.)*
