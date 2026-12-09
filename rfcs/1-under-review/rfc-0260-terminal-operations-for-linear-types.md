---
id: rfc-0260
title: "Terminal Operations for Linear Types"
date: '2026-11-30'
status: under-review
updated: '2026-12-09'
tracking: 'https://github.com/metel-lang/metel-core/issues/2241'
bucket: extended
---

> **Status — under review (2026-11-30).** Review author-designated terminal operations and the checked Dismantle capability.

> **Status — draft (2026-12-04).** It waits. An RFC is under review only while it is being settled (PROCESS.md).

> **Status — under review (2026-12-08).** Settle designated terminal operations and Dismantle; Abandon (RFC-0089 section 2.5) is now one of the author's endings.

> **Decision (2026-12-08, language owner).** Section 1: opening a value is a representation-row operation (RFC-0243),
> legal where the value could be constructed. A guarded type (its own `Drop`, or linear with a non-public field) is
> opened only by its own `self` methods in the defining module, aspect impls for the type included, and opening it
> suppresses its `drop`. No designation keyword and no `dismantle` marker: RFC-0261 is merged here.

## Summary

RFC-0089 gives a linear value an obligation that follows ownership. This proposal reserves
operations that end an explicitly linear nominal value for the type author. An optional
`Dismantle` aspect gives generic callers a checked guarantee and names what they receive.

## 1. Authority to end a value (decided 2026-12-08)

**Ending is a representation-row operation.** An owning pattern, a record spread or an owning conversion that ends a
value moves all of its fields out, so it needs the type's representation row (RFC-0243): it is legal only where every
field is visible, exactly where the value could be constructed.

- A **guarded** type is one with its own `Drop` impl, or a declared linear type with a field that is not public. It is
  opened only on `self`, in a method that takes `self` by value and is declared in the module that defines `T`, either
  in an `extend T { … }` block or in an impl of an aspect for `T` (`extend<U> Parcel<U>: Dismantle`). These methods
  are the type's **terminal operations**. There is no keyword: a terminal operation is a `self` method that opens its
  receiver. Whether a type is guarded is decided by its declaration: a type with any `Drop` impl, conditional ones
  included, is guarded for every instance. "Not public" means not visible everywhere the type is; Metel has only `pub`
  and private today, and a later intermediate visibility keeps that meaning.
- **Opening suppresses the type's own `drop`.** Bound fields move; fields skipped with `..` or `_` end with their own
  implicit endings when the pattern commits, on a normal path, so they must be `Discard`. Nested fields keep their
  own `drop`.
- Every other type, including a **transparent** linear type whose interface row is its representation row (every
  field public, as for every enum, whose payloads are public rows), is opened anywhere its representation is visible.
  Its linear fields keep their own obligations.

Protecting the ending of a value that anyone can construct would protect nothing, so for linear types the two go
together, and a type protects its protocol by keeping a field non-public. A `Drop` type is guarded even when
transparent, because opening it skips its author's cleanup.

This section also covers RFC-0261 (merged 2026-12-08): a wrapper such as `OwnedFd` hands out its descriptor through
`pub fun into_raw_fd(self) -> i64 { let OwnedFd { fd } := self; fd }`, with no `dismantle` marker. The pattern on
`self` in the type's own method is the visible suppression point. Outside its terminal operations, a `Drop` type is partially moved only as RFC-0147's narrowed
receivers allow (rejected until that stage lands), and is never used in a record spread.

```metel
// module shop
pub linear struct Receipt { pub id: i64, amount: i64 }

extend Receipt {
    pub fun redeem(self) -> i64 { let Receipt { id, amount } := self; amount }    // terminal
    fun into_amount(self) -> i64 { let Receipt { id, amount } := self; amount }    // private, terminal
    pub fun merge(self, other: Receipt) -> Receipt {
        let a := self.into_amount();
        let b := other.into_amount();          // `other` ends through its own method
        Receipt(id = new_id(), amount = a + b)
    }
}

fun settle(r: Receipt) -> i64 {                // same module, but not a method of Receipt
    let Receipt { id, amount } := r;           // error: a `Receipt` is ended only by its own `self` methods
    amount
}
```

The rules below apply to a protected type.

- **Only the receiver.** Inside a terminal operation, other values of `T` are ended by calling their methods, as `merge`
  does with `other`. Otherwise any method taking `self` could end every `T` it is given.
- **The pattern is in the method body.** A closure defined in the body does not gain the authority.
- **Aspect impls for the type** qualify in the defining module. A blanket impl (`extend<U: X> U: Y`) does not, because
  it is not an impl for `T`.
- **Everything else follows ordinary ownership.** Reading a public `Copy` field, borrowing, storing, passing and
  returning the intact value need no authority. A client reads `receipt.id` but cannot write
  `let Receipt { id, amount } := receipt`, which also needs the private `amount`.
- **Enums are transparent.** An owning `match` on a declared linear enum moves its payload out anywhere:
  `match (step) { Step::Done { tx } => tx.commit(), … }`. If enum payloads can later be made non-public (RFC-0210),
  such an enum is protected by the same rule.
- **Open late.** Opening suppresses the type's own `drop`, which is also its failure ending. A panic after the
  opening ends the fields with their own endings, but not with the type's: in `commit`, `let Tx { conn } := self;`
  followed by a `conn.commit_now()` that panics runs `Conn`'s `drop` and not `Tx`'s rollback. A terminal operation
  does its fallible work through `&var self` and opens last. A lint flags a call that may panic after the opening
  (metel-core#2413).
- **Open option: openings bind lazily (proposed 2026-12-09, not decided).** The rule above relies on the author.
  Instead, inside a terminal operation, `let Tx { conn } := self` would not move `conn` out of `self` yet: it binds
  `conn` as a path into `self`, and the move happens at `conn`'s first by-value use. Until then `self` is whole, so a
  panic ends it with its own `drop` by the ordinary rule. After the move it is a residual, and narrowed dispatch
  (RFC-0137 section 5, RFC-0147) with the residual rule (RFC-0089 section 2.5) decides what runs.

  ```metel
  extend Tx {
      pub fun commit(self) -> Result<(), DbError> {
          let Tx { conn } := self;    // binds lazily: `self` is still whole
          conn.validate();            // panics: Tx's drop (the rollback) runs on the whole Tx
          conn.commit_now()           // `conn` moves here: from now on Conn's own ending covers it
      }
  }
  ```

  - The failure ending then stays in force exactly while its inputs are in the frame, with no annotation and no
    dependence on `NoPanic`; "open late" and its lint become unnecessary.
  - A borrow or a mutation of a bound field does not move it; a nested opening of a field counts as its move. On a
    normal return the opening suppresses `drop` as today, and fields still bound end by the ordinary rules.
  - It reuses drop flags, residuals and narrowed dispatch, so it adds a rule rather than a mechanism. The cost is that
    pattern bindings in a terminal operation behave differently from elsewhere, which is invisible on normal paths.
  - Alternatives considered: reassembling the value at a panic (the same behaviour, with a new runtime step); a
    failure clause per operation (`} on unwind { conn => … }`), which could later be added as an optional override; a
    static rule that, once `NoPanic` exists, rejects a call that may panic after the opening unless it is covered
    (heavy annotation); requiring terminal operations of `Drop` types to be `!Panic` (too strong); aborting (rejected
    on 2026-12-08: no type may make other code's panic fatal).
- **Generic code** sees at most a type's interface row (RFC-0243, RFC-0255), so it never ends a `T` by a pattern. It
  ends one through `Dismantle` or a method.
- **A linear field stays protected.** In `let Session { tx, log } := self;`, `tx` is a live `Tx`, ended through
  `Tx`'s own methods, even when both types share a module.
- **Structural and generic types are not covered.** `Pair<Receipt>` and tuples are destructured freely, and their
  linear components keep their own obligations. Construction is governed by field visibility, as before.

The author can expose `redeem` and `cancel` as distinct operations. A retryable operation can open the receiver on
success and return the original receiver on failure.

[Prior art and worked cases](https://github.com/metel-lang/metel-docs/blob/main/architecture/reports/linear-terminal-operations-prior-art.md)

## 2. Checked generic decomposition

On every normal return from `Dismantle::dismantle`, the original outer receiver has ended.
Moving it through a local preserves its identity. A total owning pattern on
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

- RFC-0089 section 2.5 (decided 2026-12-08): every type has one implicit ending, and a linear type's `Drop` is its
  failure ending, run only by unwinding. It is not a terminal operation and cannot open a value on a normal path.
- RFC-0089 owns the generic class, transfer and `Discard` rules. This proposal amends its
  owning-pattern rule for explicitly linear nominal declarations.
- RFC-0089 section 3 rules out partial consumption of a linear aggregate.
  An owning conversion that ends the original instance requires the same authority as
  a pattern. A conversion that preserves its obligation must account for that obligation.
- RFC-0255 and RFC-0256 preserve ownership restrictions during row extraction, assembly
  and argument expansion. Those operations gain no terminal authority here.
- RFC-0261 is merged into section 1 (2026-12-08). A checked terminal contract conveys no permission to open a
  value by itself. RFC-0147 and RFC-0146 section 7 own proposed residual destructor dispatch.

## Alternatives considered

- **Designated operations** (the earlier text): a marker on each method allowed to end the value. It needs syntax and a
  rule for aspect impls, and protects nothing the `self`-method rule leaves open.
- **Module-wide authority**: any function in the defining module may end the value. It needs nothing written, but a
  helper can bypass the type's API, and the endings are not discoverable from the type.
- A public `Linear requires Dismantle` relationship gives every generic caller with
  `T: Linear` access to the canonical operation. A transaction must then offer a default
  outcome, expose its parts, or publish a phase transition such as the settlement continuation.
- One required private opening operation per declared type gives a single checked implementation
  point. Giving outside generic code access would require separate public conformance. Several
  terminal operations support several bodies, including retryable endpoints.

## Open questions

1. *Resolved 2026-12-08 (section 1):* no designation; a `self` method of the type in the defining module, an
   aspect impl for the type included.
2. Should `Dismantle` remain opt-in and independent of `Linear`? The working design permits
   several named endings without requiring a canonical public one.
3. How should checked contracts compose through helper calls and express a retry result
   that contains the original receiver?

## Decision

**Outcome:** Pending. Split from RFC-0089 section 2.4.
