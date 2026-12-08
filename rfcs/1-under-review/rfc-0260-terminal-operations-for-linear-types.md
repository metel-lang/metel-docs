---
id: rfc-0260
title: "Terminal Operations for Linear Types"
date: '2026-11-30'
status: under-review
updated: '2026-12-08'
tracking: 'https://github.com/metel-lang/metel-core/issues/2241'
bucket: extended
---

> **Status — under review (2026-11-30).** Review author-designated terminal operations and the checked Dismantle capability.

> **Status — draft (2026-12-04).** It waits. An RFC is under review only while it is being settled (PROCESS.md).

> **Status — under review (2026-12-08).** Settle designated terminal operations and Dismantle; Abandon (RFC-0089 section 2.5) is now one of the author's endings.

## Summary

RFC-0089 gives a linear value an obligation that follows ownership. This proposal reserves
operations that end an explicitly linear nominal value for the type author. An optional
`Dismantle` aspect gives generic callers a checked guarantee and names what they receive.

## 1. Authority to end a value

Only an operation designated in the defining module may end an explicitly linear nominal
value by an owning pattern. The restriction applies inside that module too. Reading a
public Copy field, borrowing a field, storing the intact value and returning it follow
ordinary ownership rules. An ordinary `Pair<T>` remains destructurable when its linearity
comes from its contents. Swapping `Pair<Receipt>` preserves both live receipts.

For `linear struct Receipt { pub id: i64 }`, a client can read `receipt.id`. An owning
`let Receipt { id } := receipt` requires designation. The author can expose `redeem`
and `cancel` as distinct operations. A retryable operation can open the receiver on success
and return the original receiver on failure.

[Prior art and worked cases](https://github.com/metel-lang/metel-docs/blob/main/architecture/reports/linear-terminal-operations-prior-art.md)

## 2. Checked generic decomposition

On every normal return from `Dismantle::dismantle`, the original outer receiver has ended.
Moving it through a local preserves its identity. An authorized total owning pattern on
the receiver can establish the guarantee. Delegation can establish it through a checked
contract. Enqueuing the intact receiver and returning unit fails the check. A named
operation's authority to open a value on a path is separate from a checked guarantee
about every return.

**Canonical parts.** RFC-0082 supplies the associated type, projection and equality constraint.
An author can expose a decomposition that preserves the obligations of the returned fields:

```metel
aspect Dismantle {
    type Parts;
    fun dismantle(self) -> Parts;
}

linear struct Parcel<T> { contents: T }

extend<T> Parcel<T>: Dismantle {
    type Parts := T;
    fun dismantle(self) -> T {
        let Parcel { contents } := self;
        contents
    }
}

pub fun open<T: Dismantle>(x: T) -> T::Parts { x.dismantle() }

pub fun retire<T: Dismantle<Parts = ()>>(x: T) { x.dismantle(); }
```

Opening a `Parcel<Tx>` ends the parcel and returns a live transaction. The caller can move
that transaction to a recovery queue. `retire(parcel)` fails because its parts are `Tx`.
A third helper that calls `drop(x.dismantle())` needs `where T::Parts: Discard`. It accepts
`Parcel<i64>` and rejects `Parcel<Tx>`. No bound on the contents is needed to *open* either
parcel. Implicit drops still require `Discard`, with the public contract and private inference
rules of section 2.2. A `Dismantle` bound licenses an explicit call and by itself cannot
satisfy an implicit drop.

A transaction can expose separate `commit` and `rollback` operations. It can also opt into
`Dismantle` by opening the editing-phase receiver and returning a linear settlement
continuation that owns the remaining obligation (RFC-0194). Capturing the intact receiver
leaves the original receiver live and fails the checked contract. A retryable endpoint
that returns the original live receiver needs a conditional contract if callers need proof
of what happened.

## 3. Interactions

- RFC-0089 section 2.5 (decided 2026-12-08) adds the panic-path ending `abandon`. A written `Abandon` impl is one of
  the endings reserved to the author, and the provided one is chosen by declaring the type `linear`. Programs cannot
  call it, so it does not end a value on a normal path.
- RFC-0089 owns the generic class, transfer and `Discard` rules. This proposal amends its
  owning-pattern rule for explicitly linear nominal declarations.
- RFC-0089 section 3 rules out partial consumption of a linear aggregate.
  An owning conversion that ends the original instance requires the same authority as
  a pattern. A conversion that preserves its obligation must account for that obligation.
- RFC-0255 and RFC-0256 preserve ownership restrictions during row extraction, assembly
  and argument expansion. Those operations gain no terminal authority here.
- RFC-0261 owns suppression of an outer destructor. A checked terminal contract conveys
  no such permission by itself. RFC-0147 and RFC-0146 section 7 own proposed residual destructor dispatch.

## Alternatives considered

- A public `Linear requires Dismantle` relationship gives every generic caller with
  `T: Linear` access to the canonical operation. A transaction must then offer a default
  outcome, expose its parts, or publish a phase transition such as the settlement continuation.
- Module-wide authority lets any helper in the defining module open the value. This protects
  clients from bypassing the protocol and puts internal review of terminal paths on the author.
- One required private opening operation per declared type gives a single checked implementation
  point. Giving outside generic code access would require separate public conformance. Individual
  designation can instead support several bodies, including retryable endpoints.

## Open questions

1. How does a type designate individual operations, and should a checked aspect impl
   receive authority directly in the defining module?
2. Should `Dismantle` remain opt-in and independent of `Linear`? The working design permits
   several named endings without requiring a canonical public one.
3. How should checked contracts compose through helper calls and express a retry result
   that contains the original receiver?

## Decision

**Outcome:** Pending. Split from RFC-0089 section 2.4.
