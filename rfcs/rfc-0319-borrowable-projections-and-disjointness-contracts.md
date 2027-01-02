---
id: rfc-0319
title: "Borrowable projections and disjointness contracts"
date: '2027-01-02'
status: draft
bucket: extended
---

> **Split 2027-01-02 from RFC-0252** (language owner). These sections were RFC-0252 sections 2, 3 and 5, with its
> alternative 1 and open questions 3, 4, 5, 9 and 10. RFC-0252 keeps opaque types, which this RFC builds on. The text is
> carried over unchanged except for its numbering and references.

## Summary

A borrowable projection relates an owner place to an opaque type (RFC-0252) and specifies the origin and access footprint
of the result. Checked disjointness contracts let clients use independent projections together. Syntax throughout this
RFC is illustrative. Nothing here is accepted or implemented.

```metel
pub struct Store<T> { entries: List<T>, audit: Log, pub label: String }
pub opaque type Entries<T> for Store<T> := Store<T>.{ .entries };
pub opaque type Audit<T> for Store<T> := Store<T>.{ .audit };
pub disjoint Entries<T>, Audit<T>;
```

Transparent residual names may instead use type aliases once generic residual targets are supported. This is a candidate
alternative to a dedicated view declaration, not a decision to remove RFC-0109.

## Motivation

A public method can expose a narrow borrowing contract without publishing private field names. A client needs an
identity for the hidden part and a checked relationship to the particular owner's storage. Opaque type abstraction and
existential packages both hide representation and expose stated bounds, but neither an abstract type name nor a hidden
witness alone proves a projection, a loan origin or disjointness.

## 1. Borrowable projections

The `for Store<T>` part of the example proposes a checked public relationship: for each
valid owner place, a borrow of `Entries<T>` projects into that same owner instance. A
shared projection requires compatible shared access; an exclusive projection requires
exclusive access to its footprint. The projected borrow cannot outlive its owner borrow;
reborrows suspend or restrict parent access under the ordinary reference rules. A public
method taking a narrowed receiver may use the projection to borrow the owner at a call.

```metel
extend<T> Store<T> {
    pub fun count(&self: Entries<T>) -> i32 { self.entries.len() }
    pub fun add(&var self: Entries<T>, item: T) { self.entries.push(item); }
}
// Outside the module
store.add(item);                  // illustrative automatic projection
let part := &var store.Entries;   // illustrative explicit projection
```

Inside the module the checker may use the actual fields of each projection. The module may change a projection's hidden
fields only while every published access and disjointness contract stays true, so such a change can break a contract
although the names remain private. Callers can hold and pass projected references. They cannot name, list, destructure
or rebuild the hidden fields.

The module must prove the hidden representation denotes a valid part of the owner and
that every exposed projection and method respects its declared footprint. The abstract
projection is a place/access contract, not an owned partial value, a raw pointer cast, or
a license to move out hidden fields. Layout and reference representation are left to
RFC-0241 and RFC-0242. Returned references must preserve the projected origin and all
validity dependencies through generic calls, aggregates and existential packaging.

## 2. Disjointness contracts

Externally, two distinct opaque projections of the same owner are conservatively treated
as overlapping unless a checked public contract proves otherwise. A declaration such as
`pub disjoint Entries<T>, Audit<T>;` is illustrative. The defining module checks it for
all permitted generic instantiations. A whole-owner borrow overlaps each projection. Loans
from different owners are handled by ordinary place and alias reasoning; type inequality
or distinct names alone do not prove different storage.

```metel
let entries := &var store.Entries;
let audit := &var store.Audit; // allowed while both live only if disjointness is proven
use_entries(entries);
use_audit(audit);
```

The contract is part of the public interface: a representation change that invalidates
it is rejected unless the contract is changed. A private-fields-only restriction could
make every opaque projection disjoint from public fields by construction; whether to
adopt that restriction is open. Nested projections, empty footprints, generic row
constraints and composition of disjointness facts need formal rules. Other ways to establish
disjointness are weaker: exporting every pair that the private fields happen to make disjoint would let a hidden change
silently remove a public capability, treating all projections as overlapping closes the use case, and a fixed partition
of the owner makes overlapping projections hard to combine. `R # S` is a
possible notation for row disjointness, not an established operator in this RFC.

## 3. Worked boundaries

```metel
// External caller
let label := &store.label;
let entries := &var store.Entries; // permitted only if public contract proves disjoint
// entries.entries  // error: hidden field
```

A field-wise row loop or a public structural bound on the opaque `Entries` cannot reveal
its hidden row. If a public API promises `Entries<T>: Countable`, generic code may use
that bound, but cannot infer additional aspects from the representation. A partial move
producing `Store<T>.{ .entries }` must not accidentally acquire an opaque abstraction's
behavior merely by naming the same hidden fields. The choice between hidden equality and
distinct identities, including its consequences for RFC-0214, is RFC-0252 open question 1.

## 4. Alternatives

1. **Opaque views** (RFC-0251, merged on 2026-12-04). A declaration of its own names a hidden part of one owner type and
   is both the type and the projection:

   ```metel
   pub opaque view Entries for Store { entries }
   pub opaque view Audit for Store { audit }
   pub disjoint Entries, Audit;
   ```

   The syntax is more focused, and it repeats part of what abstract types do. Its rules on access and disjointness are
   the candidates of sections 1 and 2. The spelling is question 3.
2. **Only existential packages.** Packages hide per-value witnesses but need additional origin and projection facts to
   represent a borrow of a known owner part.
3. **Opaque types plus ordinary functions.** A function returning a reference can hide details, but callers need a
   public footprint and disjointness contract to hold another borrow of the owner at the same time.

## 5. Interactions and staging

- **RFC-0252:** opaque types, which give a projection its identity.
- **RFC-0109 and RFC-0160:** transparent named residuals could use aliases rather than a dedicated view syntax. Generic
  residual targets need grammar and typechecking work; narrowed receivers are a separate feature. This RFC does not
  decide RFC-0109's surface.
- **RFC-0243:** public structural bounds see only public fields. Projection does not publish a hidden row.
- **RFC-0146 and RFC-0144:** row-polymorphic receivers and the splitting of references, for hidden parts.
- **RFC-0122, RFC-0241, RFC-0242, RFC-0067 and RFC-0159:** borrow checking, Core places, general access, origins and
  validity dependencies need a common soundness argument.
- **RFC-0274:** a borrowed existential that contains a borrow of a projection must keep that loan's owner origin, access
  mode, duration and validity dependencies.
- **RFC-0089 and RFC-0071:** linearity, destruction and partial moves must be preserved, including across projections
  and abnormal exits.

This work is deferred from the row-visibility settlement. It cannot claim safe simultaneous borrowing until the required
loan and origin rules are available and tested.

## Open questions

1. Are projections private-field-only? How do public fields, nested parts, empty parts and generic owners affect overlap
   and evolution?
2. How are disjointness facts stated, checked, composed and exported without leaking rows?
3. How should a projection be spelled and named, and should it be declared separately from the opaque type? How do
   automatic method receiver narrowing and direct borrows work?
4. Can extended aliases replace RFC-0109's transparent view declarations? May a caller split, combine or narrow a
   projection without seeing its fields?
5. How do references, returned origins, lifetimes and dependencies survive projection, generic calls, aggregates and
   existential packaging?

## Decision

**Outcome:** *(pending)*
