---
id: rfc-0165
title: "Structural Union Types"
date: '2026-09-02'
status: under-review
updated: '2026-12-04'
tracking: 'https://github.com/metel-lang/metel-core/issues/937'
bucket: core
---

> **Status — under review (2026-09-02).** Opened from RFC-0154's adversarial review to settle the spelling `A | B`.
>
> **Rewritten (2026-12-04).** The language owner wants unions mainly for errors and for JSON-like data, with generic
> members such as `T | NotFound`. Accepting that a call is rejected when `T` already contains `NotFound`, and leaving
> recursive unions open, are also owner decisions. The other rules below are proposals that follow from them. Nothing
> here has been prototyped. Not scheduled.

## Summary

`A | B` is the type of a value that is exactly one of `A` or `B`. It needs no declaration and no variant names. Members
are identified by their types, so no two members may be the same type, for any type arguments. A value converts to a
union at the places where Metel already converts values, and `match` takes it apart.

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
fun load(path: String) -> Result<Config, IoError | ParseError> {
    let text := read(path)?;        // Result<String, IoError>
    let config := parse(text)?;     // Result<Config, ParseError>
    Ok(value = config)
}

fun lookup<T>(m: Map<String, T>, key: String) -> T | NotFound { /* .. */ }
```

## Motivation

Metel has named sums (`enum`) and unnamed products (records and tuples), but no unnamed sum.

- **Errors.** A function that can fail in two ways needs an enum with one variant per error type and one `From`
  implementation per variant. Each function with a different combination needs another enum.
- **Messages.** Data from JSON or a wire protocol is often one of several record shapes. RFC-0170 tells the shapes apart
  by a field with a literal type; this RFC supplies the type that holds them.

An enum remains the right tool when the cases need names, methods, recursion or a payload type that occurs twice.

---

## 1. Spelling

```
union_type = { type_no_union ~ ("|" ~ type_no_union)+ }
```

`|` is infix only, with no leading or trailing bar. It binds looser than every other type operator, so `&A | B` is
`(&A) | B`. RFC-0240 gives a function type a full type as its result, so `fun(A): B | C` returns `B | C`. A function type
that is a member is parenthesized: `(fun(A): B) | C`.

RFC-0154's pipe-delimited function types, which this spelling had to be reconciled with, were replaced by RFC-0240.

## 2. Identity

A union is the set of its members, after aliases are expanded:

- Order does not matter: `A | B` is `B | A`.
- A union member is replaced by its own members: `(A | B) | C` is `A | B | C`.
- `!` is removed: `A | !` is `A`.

**Members must be apart.** Two types are apart when they are different and neither converts implicitly to the other. A
union with two members that are not apart is an error. This rejects:

- `A | A`, and two types that differ only in origins;
- `Interval::Closed | Interval`, where a variant widens to its enum (RFC-0210);
- `"ok" | String`, where a literal type converts to its base (RFC-0170);
- `Circle | dyn Shape` when `Circle` implements `Shape`.

A value therefore has at most one member it can belong to, and a `match` never depends on the order of its arms.

## 3. Generic members

A union may mention type parameters. Some unions are apart for every type argument: `List<T> | NotFound`, or two records
with different literal fields. Others depend on the argument: `T | NotFound` is valid only where `T` is apart from
`NotFound`.

**A signature implies the condition.** A union in the parameters, result or bounds of a declaration adds the condition
that it is valid. The body is checked once, with the condition assumed. Each use checks it for the actual arguments:

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
lookup(ages, "ann")       // T = i64: accepted
lookup(results, "ann")    // T = NotFound: error at this call
```

The condition holds for a declared type that stores such a union in the same way, wherever that type is named. A generic
caller needs the condition too. It has it when its own signature mentions the union, and otherwise states it in a `where`
clause (open question 1).

**A union as the argument.** With `T = A | B`, `T | NotFound` is `A | B | NotFound`. In the body, an arm for `T` matches a
value of either member and binds it as `T`. If `T` already contains `NotFound`, the members are not apart and the use is
rejected. Merging them would make a stored `NotFound` look like a missing key. A function that has to nest returns
`Option<T>`.

While a type argument is unknown, the compiler never guesses that two members are apart. Expressions computed at comptime
(RFC-0272) are compared after evaluation; one that cannot be evaluated yet is not known to be apart from anything it could
equal.

## 4. Conversion to a union

A value converts to a union where its type is, or converts to, exactly one member. A smaller union converts to a larger one
that has all its members. The places are those of `spec.declarations.aspects.dyn-aspect.legality-6`: bindings, assignments,
arguments, returns, `break` values, ascriptions, fields and array elements.

- **Only values convert.** A conversion can add or change a tag, so `&A` does not convert to `&(A | B)`.
- **Containers do not convert.** `List<A>` is not a `List<A | B>`.
- **Literals** use the type they would have without an expected type if it is a member. Otherwise exactly one member must
  accept the literal.
- **The conversion moves or copies** under the ordinary rules.
- There is no implicit conversion from a union to a member.

**Inference never creates a union.** Branches of types `i64` and `String` are an error unless a union is expected. A union is
inferred only from a value that already has one. Where a parameter has type `T | NotFound` and the argument is a union
containing `NotFound`, `T` is what remains. For any other argument, `T` must be known from elsewhere; otherwise the error
is `T0002`.

## 5. Taking a union apart

`match` takes one arm per member, written as a binding with a type:

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
match (lookup(ages, "ann")) {
    age: i64 => println(age),
    _: NotFound => println("missing"),
}
```

- An arm may name several members, `e: IoError | ParseError`, and binds that smaller union.
- The arms must cover every member. `_` covers the rest.
- Matching through a reference binds references to the member, under the rules for enums.
- A record member can be matched by its literal field (RFC-0170).

## 6. Aspects

**No implementations on unions.** An `extend` target may not be a union, because no module owns it.

**By member.** A union implements an aspect when every member implements the same aspect, with the same associated types,
and every method has a receiver (`self`, `&self` or `&var self`) and mentions `Self` nowhere else. A call runs the
implementation of the member that is present. `IoError | ParseError` can thus be displayed. Equality cannot be derived this
way, because it would compare two different members.

If a blanket implementation applies to the union itself, that implementation is used and the rule above is not.

**Ownership.** A union is `Copy`, `Clone` or has another ownership marker when every member does. It must be consumed when any
member must be (RFC-0089). Dropping it drops the member that is present.

**`From`.** The compiler provides `From<S>` for a union `U` when `S` is a member of `U`, or a smaller union of its members.
RFC-0190 converts errors through `From`, so `?` needs no rule of its own. The compiler does not look for a user `From`
implementation that leads to a member, since several members could have one. Convert explicitly in that case.

A closure with no written return type does not collect the error types of its `?` expressions into a union. The same holds for a
chain of `>->` (RFC-0258).

## 7. Representation

The language does not say how a union is stored. The compiler may add a tag, or use a literal field or another distinction that
is already in the members. Type identity decides which member a value has, so programs cannot tell the difference.

This replaces the earlier choice between tagged and untagged unions. Untagged unions as in TypeScript need to test types at
run time. Here the member is known when the value is converted, and matching recovers it. Data from outside the
program has no Metel type until it is parsed, so it gives no reason to fix a layout.

---

## Interactions

- **RFC-0170** (draft): literal types, and matching a record member by its literal field.
- **RFC-0210** (under review): variant types. Both RFCs use conversions at fixed places instead of general subtyping. A
  variant can widen behind a shared reference, because it keeps its enum's layout. A union member cannot.
- **RFC-0160** (implemented): an alias can name a union. Recursive aliases are rejected today; see open question 2.
- **RFC-0190** (under review): `From` and the reflexive implementation used by `?`.
- **RFC-0272** (proposed, metel-docs#834): types computed at comptime; see section 3.
- **`Option` and `Result`** stay enums. `T | None` could not replace `Option<T>`, because it does not nest.

## Costs

- A new kind of condition for the aspect solver: two types are apart. It has to be assumed, proved and reported like a bound.
- Type equality has to flatten and order members, also after substitution.
- A signature can carry a condition that is not written as a bound. Diagnostics must point at the union that causes it.

## Alternatives considered

- **Reject a bare type parameter as a member.** Simplest, but it excludes `T | NotFound`, which the language owner wants.
- **Collapse equal members**, so that `T | NotFound` with `T = NotFound` is `NotFound`. A stored value is then taken for a
  missing one, and a body checked once would have arms that overlap.
- **Keep equal members apart by position.** A union is then an anonymous enum. `A | B` and `B | A` differ, and a smaller union
  does not convert to a larger one.
- **Always write the condition.** It repeats what the signature shows. It is still needed where a union occurs only in a body.
- **Untagged unions with type tests.** See section 7.
- **A keyword form**, `union<A, B>`. Longer, and `|` has no other meaning in a type.
- **Enums only.** Every combination of errors keeps its own enum and `From` implementations.

## Open questions

1. **How is the condition written** when only a body needs it? Candidate: name the union itself, `where T | NotFound`, meaning
   that it must be valid. A negative bound `T: !NotFound` would give `!` a second meaning beside `T: !Aspect`.
2. **Recursive unions.** Left open by the language owner (2026-12-04). `type Json := i64 | String | List<Json>` is a cycle,
   which RFC-0160 rejects. Either recursion goes through a declared type, as it does today, or a recursive alias is given a
   meaning. The second needs a rule for equality of infinite types, or an alias that is a type of its own.
3. **Pattern spelling.** `name: Type` follows parameters and bindings. Check it against the pattern grammar and RFC-0201.
4. **`is` and `as`.** Is there a narrowing form outside `match` (RFC-0109)? Not needed for a first version.

## Decision

**Outcome:** *(pending)*
