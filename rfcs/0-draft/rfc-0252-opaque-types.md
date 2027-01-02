---
id: rfc-0252
title: "Opaque Types"
date: '2026-11-25'
updated: '2027-01-02'
status: draft
bucket: extended
tracking: 'https://github.com/metel-lang/metel-core/issues/2645'
---

> **Split 2027-01-02 (language owner, stage review of `[v0.18.0] Existential types`).** This RFC keeps opaque types.
> Borrowable projections and disjointness contracts (former sections 2, 3 and 5, and open questions 3, 4, 5, 9 and 10)
> move to RFC-0319, which depends on origin and loan rules not yet settled. Opaque types do not, and were held back by
> them. Added in the split: the cost guarantee (section 2), the relation to a result `extends A` (section 3) and to
> RFC-0275's aliases (section 4), and the relation to RFC-0200's newtypes (section 6).

## Summary

A public opaque type gives clients a stable abstract identity and explicitly stated aspect bounds while hiding its
representation. It is an existential type packed once, in its declaration, instead of once per value: every use names
the same hidden type, so it costs nothing at run time. It is the named form of a result `extends A`, and the zero-cost
counterpart of RFC-0274's `exists<T: A> ..`. Syntax throughout this RFC is illustrative. Nothing here is accepted or
implemented.

```metel
aspect Step { fun step(&var self) -> boolean; }

pub opaque type Machine: Step := Counter;   // outside this module: a type known only to implement Step

pub fun machine() -> Machine { Counter(n = 0) }

// In another module:
var ms: List<Machine> := List::new();       // a real type: fields, lists, lets
ms.push(machine());
ms.push(machine());                         // the same type both times
```

## Motivation

- **A zero-cost existential.** `exists<T: A> ..` hides a witness per value, and pays for it with evidence in the value
  or the pointer and calls through it. Whether the compiler can remove that cost depends on what it can see, which no
  program can rely on. Where a module has one representation to hide, the language should let the program say so and
  guarantee the cost.
- **A stable name.** A result `extends A` hides a type at no cost, but it has no name: it cannot be a field type, a list
  element or a `let` annotation, and a library cannot name it in its documentation or in two signatures.
- **Representation hiding.** A library can change the representation of a public type without breaking clients, as
  long as the stated bounds still hold.

## 1. Opaque types

A defining module gives a public opaque type a hidden representation and states which aspect bounds are available to
clients. Outside that module the type has stable identity: two occurrences of `Machine`, or of `Entries<String>` for a
generic opaque type, identify the same abstract type, while distinct instantiations are equal only under the language's
generic type equality rules. Clients cannot infer the representation, its field labels, field types or unstated aspect
implementations through alias expansion, structural bounds, row extraction, reflection, inference or diagnostics. The
compiler checks each published bound against its implementation.

Inside the defining module the representation is known. Whether the opaque type is identical to its representation there
or has distinct identity with explicit wrapping is open question 1, especially for coherence and partial moves. It must
not permit a private representation to escape into a public type or inferable row. An opaque type's ownership, size,
destruction, lifetime and validity properties must be sufficient for its permitted uses. The public interface must not
erase resource obligations or fabricate `Copy`, `Discard` or `Drop` guarantees: a `Copy` bound is published only when the
representation is `Copy`, and a linear representation (RFC-0089) makes the opaque type linear.

## 2. Cost

*(Added 2027-01-02.)* An opaque type has exactly the layout of its representation, and a call through one of its stated
bounds is a direct call to the representation's implementation. No evidence is stored, in the value or anywhere else,
and no table is built. Generic code instantiated with an opaque type is compiled as for its representation. This is a
guarantee, not an optimization: there is only one witness, fixed by the declaration, so there is nothing to dispatch on.

Hiding is a compile-time fact. Separate compilation (RFC-0276) may need the representation's layout to compile a client,
as a public struct with private fields does; the client still cannot observe it.

## 3. Existentials and `extends A`

*(Revised 2027-01-02.)* A named opaque type is a stable interface identity whose representation is chosen by its
defining module. An existential package may contain a different hidden witness in each value. Opening a package
introduces a fresh rigid witness and the explicitly retained bounds; independent openings do not establish witness
equality. Repeated uses of an opaque type at the same arguments instead refer to its stable identity. Both use common
checking of abstract types and evidence, but their equality, scope and cost differ:

| | hidden type chosen | how many | run-time cost | where it is written |
|---|---|---|---|---|
| `exists<T: A> ..`, `Dyn<A>` (RFC-0274) | at each pack | one per value | evidence, calls through it | anywhere a type is |
| result `extends A` | by the function | one per function | none | a result |
| `opaque type X: A := C` | by the declaration | one per declaration | none | anywhere a type is |

A result `extends A` is an opaque type with no name, one per function: `fun one() -> extends Shape` behaves as a private
`opaque type One: Shape := ..` returned by `one`. Its rules (one concrete type on every path, independent opaque types for
different functions) are this RFC's with the declaration left implicit, and the two are specified together so they do not
drift. A value of an opaque type packs into an existential like any value, with the opaque type as the witness:
`let b: Box<Dyn<Step>> := Box::new(machine());`.

RFC-0274 owns existential types: how they are packed, opened, owned and borrowed.

## 4. Not an alias

*(Added 2027-01-02.)* An opaque type is a type, not an alias. RFC-0275 section 8 expands aliases before it reads a
written function type by its position, so `type Handler := fun(i64): i64; fun run(h: Handler)` is generic. An opaque type
is not expanded: `opaque type Handler: Call<.{ .0: i64 }, i64> := Inc;` names one closure type, and `fun run(h:
Handler)` takes exactly that type, with no generic and no table.

## 5. Declaration

The spelling is open (question 5). The sketch uses `opaque type Name: Bounds := Representation;`: the colon list states
the published bounds, as the colon list of a native opaque type does (`spec.functions.opaque-host-types.legality-3`), and
the representation is any type visible in the defining module. A generic opaque type binds its parameters as a type
alias does, `pub opaque type Entries<T>: Countable := List<T>;`.

## 6. Alternatives

1. **Only existential packages.** `exists<T: A> ..` hides the same facts, but per value, with a fresh type at every
   opening and evidence at run time (section 3).
2. **Only a result `extends A`.** No cost, but no name: it cannot be a field, an element or an annotation.
3. **A struct with private fields.** `pub struct Machine { state: Counter }` already hides a representation at no cost,
   but every aspect must be implemented again by forwarding, and the wrapper is visible to the module itself.
4. **Newtypes with aspect forwarding (RFC-0200).** A `newtype` is a distinct nominal type with one field and forwarded
   aspects. If open question 1 is answered "distinct type with explicit wrapping", an opaque type is close to a newtype
   that forwards exactly its published bounds and hides its field; the two drafts should then become one.
5. **Transparent aliases only.** Aliases expand to their representations and hide nothing.

## 7. Interactions and staging

- **RFC-0274:** existential types. An opaque type is the zero-cost, per-declaration counterpart (section 3).
- **RFC-0275 section 8:** the expansion of aliases does not reach an opaque type (section 4).
- **RFC-0200:** newtypes (section 6, alternative 4).
- **RFC-0319:** borrowable projections and disjointness contracts, split from this RFC. They build on opaque types.
- **RFC-0243:** public structural bounds see only public fields. Opacity does not publish a hidden row.
- **RFC-0214:** aspect implementations on residuals. Opaque identity must not silently settle them.
- **RFC-0237 and RFC-0238:** aspects as comptime values and derivation providers are distinct from opaque type identity.
- **RFC-0089 and RFC-0071:** linearity, destruction and partial moves must be preserved across hidden representations.
- **RFC-0276:** separate compilation and the layout a client needs (section 2).

## Open questions

1. Is an opaque declaration equal to its representation inside its module, or a distinct type? How do coherence,
   implementations on the representation and explicit wrapping work under each choice, and does the distinct answer
   merge this RFC with RFC-0200?
2. What exactly is public: the aspect bounds, size, ownership and validity facts? How are representation leaks prevented
   through inference, diagnostics and tools?
3. How are unsized opaque types passed (`opaque type Text: Show + ~Sized := str`), and what ABI and separate-compilation
   contracts are needed (section 2)?
4. Can users implement aspects on an opaque type, or on its hidden representation, and where? How are super-aspects,
   conditional bounds and ownership capabilities checked?
5. The spelling: `opaque type`, or a `type` declaration with a colon list, which would need a rule telling it apart from
   an alias (section 4).
6. Is a result `extends A` respecified as an anonymous opaque type in the spec, or only described as one (section 3)?

## Decision

**Outcome:** *(pending)*
