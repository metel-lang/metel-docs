---
id: rfc-0286
title: "Copy on Callable Objects"
date: '2026-12-10'
status: draft
bucket: core
---

## Summary

RFC-0232 rule 9 lets a callable object add `+ Copy`. This RFC states what that means wherever such an object can
appear, over a written row and over a row parameter:

```metel
fun twice<..Args, Ret>(f: dyn Call<Args, Ret> + Copy, a: .{ Args }, b: .{ Args }) -> .{ .0: Ret, .1: Ret } {
    let g := f;                                   // a copy
    .{ .0 = g.call(a), .1 = f.call(b) }
}
```

The marker is part of the object's type. Only a `Copy` value is erased to it, by value or behind `&`. It makes the
object `Copy` and `Clone`, and an object without it is neither. An owned or shared object forgets it to widen, and an
exclusive one keeps it. Under existential types (RFC-0274) the marker is one more bound on the hidden type.

This amends RFC-0232 section 4. It adds no aspect other than `Copy`; general markers stay with RFC-0266 and RFC-0274.

---

## Motivation

Implementing metel-core#2370, which carries the marker into the move checker, found these gaps in the integrated text:

1. **The spec contradicts rule 9 over a row parameter.** `spec.functions.callable-types.legality-3` says a callable object
   over a row parameter "is an aspect object and never `Copy`, so it cannot add `+ Copy`", and the compiler rejects it
   (`T0025`). Rule 9 says any callable object type may add it. Over a written row the object is the written function
   type (rule 1), whose `copy` qualifier carries the marker, so only the row-parameter form is affected.
2. **Identity is unstated.** `spec.declarations.aspects.dyn-aspect.legality-1` identifies an object type by its aspect
   and type arguments. Whether `dyn Call<Args, Ret> + Copy` and `dyn Call<Args, Ret>` are one type is said nowhere,
   although widening (rule 6) only makes sense if they are two.
3. **`&` is ambiguous.** Rule 9 says "only a `Copy` value coerces to it". The compiler today requires `Copy` of a closure
   stored as `&copy fun(T): U`, and not of a user type that implements `Call` stored the same way. Both cannot be what
   the rule means.
4. **Parsing is unstated.** The grammar (`DynType → "dyn" NamedType ("+" NamedType)*`) makes `&dyn A + Copy` a reference
   to `dyn A + Copy`. No prose says so.
5. **Ownership in generic bodies.** The move checker answered every `Copy` question about an object as undecided
   (`T0047`), because nothing said that an object is `Copy` exactly when it adds the marker.
6. **No mapping to existential types.** RFC-0274 states `dyn A + M` as one more bound and the conversions as dropping a
   bound, but rule 9 was written before it and does not say whether it agrees.

---

## Proposal

### 1. Syntax

`dyn C<A, R> + Copy`, where `C` is `CallOnce`, `CallMut` or `Call`. A `+` after a `dyn` type continues that type:
`&dyn C<A, R> + Copy` is a shared reference to `dyn C<A, R> + Copy`, and `&(dyn C<A, R> + Copy)` is the same type.
Repeating the marker adds nothing. Any other aspect after `+`, and `+ Copy` on an object whose aspect is not a callable
aspect, is an error (`T0025`), as today.

### 2. Identity

A callable object type is identified by its aspect, its type arguments, and whether it adds `Copy`. Over a written row
the object with the marker is the written type `copy fun(P…): R` with the matching qualifiers (rule 1), and the one
without it is the bare form. Over a row parameter it stays an object type, and the marker distinguishes two types.

### 3. Coercion

A value is erased to `dyn C<A, R> + Copy` only when its type implements `C<A, R>` and is `Copy`. The same holds behind
`&`: `&T` coerces to `&dyn C<A, R> + Copy` only when `T` is `Copy`. The marker is a fact about the hidden value, the
evidence design resolution 1 of RFC-0232 requires; it is not a fact about the pointer. A function value whose type
says `copy` meets the condition; a closure is `Copy` when its captures are (RFC-0219).

### 4. `Copy`, `Clone` and ownership

An object with the marker is `Copy` and `Clone`, and copying or cloning it copies the hidden value (rule 9). An object
without it is neither (RFC-0008). Both answers are decided wherever the object appears, including a generic body and a
type argument whose ownership is derived (`derives Copy(T)`), so ownership of an object is never undecided (RFC-0224).

### 5. Widening

Rule 6 applies to the marker exactly as to the aspect level, and over a row parameter exactly as over a written row:

| From | To | |
|---|---|---|
| `dyn Call<A, R> + Copy` | `dyn Call<A, R>`, `dyn CallMut<A, R>`, `dyn CallOnce<A, R> + Copy`, … | allowed |
| `&dyn Call<A, R> + Copy` | `&dyn Call<A, R>`, `&dyn CallOnce<A, R>`, … | allowed |
| `&var dyn CallMut<A, R> + Copy` | `&var dyn CallMut<A, R>` | rejected |
| `dyn Call<A, R>` | `dyn Call<A, R> + Copy` | rejected |

An exclusive reference is invariant: a holder of `&var dyn CallMut<A, R>` could store a value that is not `Copy` where
the owner still reads the marker. Under a type constructor the existing rule of
`spec.functions.callable-types.legality-6` applies unchanged. Nothing adds the marker implicitly, and no conversion
adds it.

### 6. Existential types

With RFC-0274, `dyn C<A, R> + Copy` is `exists<T: C<A, R> + Copy> T` and `&dyn C<A, R> + Copy` is
`exists<T: C<A, R> + Copy> &T`. Section 3 is packing with that bound, section 4 is RFC-0274 section 4, and section 5 is
its section 6: owned values and shared references drop a bound, an exclusive reference to the slot does not. This RFC
therefore makes no rule that RFC-0274 would have to undo. A library `Dynamic<A>` (RFC-0274, RFC-0237) can express the
marker only if an aspect argument can be a conjunction such as `Call<A, R> + Copy`; that is left to those RFCs.

---

## Specification changes

- `functions/callable-types.md` legality-3: replace the last sentence with a reference to legality-7.
- `functions/callable-types.md` legality-7: sections 1 to 4 (syntax, identity, coercion including behind `&`, `Copy`
  and ownership).
- `functions/callable-types.md` legality-6: the widening table of section 5, stated for objects over a row parameter
  too.
- `declarations/aspects/dyn-aspect.md` legality-1: a callable object's identity includes its marker (section 2).

---

## Interactions

- **RFC-0232** (integrated). Amends section 4: rule 9 gains sections 1 to 4, and rule 6 is restated for the marker in
  section 5.
- **RFC-0008** (implemented). An object is still never `Copy` unless it is a callable object with the marker.
- **RFC-0266** (set aside). Its sections 1, 4 and 6 are applied here to `Copy` alone; no other marker is admitted.
- **RFC-0274** (draft). Section 6.
- **RFC-0224, RFC-0206.** Section 4 removes objects from the undecided cases.
- **RFC-0219.** When a closure is `Copy`.

---

## Alternatives considered

1. **Exempt values behind `&` from the `Copy` requirement.** Copying `&dyn C + Copy` copies only the reference, so the
   hidden value need not be `Copy` for that copy. Rejected: the type then states something false about the hidden
   value, a later conversion of the referent to an owned object could not rely on it, and it disagrees with
   RFC-0274's `exists<T: C + Copy> &T`.
2. **Keep the marker invariant everywhere.** Simpler to check, but contradicts rule 6 and makes the two forms of the
   same object (written row and row parameter) convert differently.
3. **Reject `+ Copy` over a row parameter.** What the spec says today. It leaves a generic `dup<..Args, Ret>` with no
   way to state that its callable may be copied, while a written row can.

---

## Open questions

1. **`&` (section 3).** Requiring `Copy` behind `&` rejects programs that store a non-`Copy` user callable as
   `&copy fun(T): U` today. Is that change wanted, or should alternative 1 be the rule for both forms?
2. **Upcasting over a row parameter.** Rule 6 already allows `dyn Call<Args, Ret>` to `dyn CallOnce<Args, Ret>`, and the
   compiler rejects it. Is that only an implementation gap, to be fixed with section 5?

---

## Decision

**Outcome:** *(pending)*
