---
id: rfc-0261
title: "Explicit Destructor Suppression"
date: '2026-11-30'
status: superseded
updated: '2026-12-08'
tracking: 'https://github.com/metel-lang/metel-core/issues/2242'
bucket: core
---

> **Status — under review (2026-11-30).** Reopen D13 for review as a standalone destructor-suppression RFC.

> **Status — draft (2026-12-04).** It waits. An RFC is under review only while it is being settled (PROCESS.md).

> **Status — superseded (2026-12-08).** Merged into RFC-0260 section 1 (2026-12-08): a type with its own Drop is opened only by its own self methods, with no dismantle marker.

## Summary

A wrapper with a destructor can expose an operation that transfers its contents while
suppressing its own cleanup. For example, `into_raw_fd()` hands the caller an open descriptor
that would otherwise be closed by the wrapper's destructor.

## 1. Destructor suppression

**A type with a `Drop` impl is dismantled through `dismantle self`** (D13). This receiver form
takes ownership of `self` and permits a total destructuring of the receiver in an inherent method in
the type's defining module. Every field is bound or skipped. Skipped fields must be `Discard`, and
each bound field must be moved on or legally dropped. Total destructuring of the marked receiver
suppresses its outer destructor. Nested field destructors still run for fields that are dropped.
An intact receiver passed to an ordinary consuming function retains its usual destructor behavior.
The marker is illegal on borrowed receivers, aspect default and impl methods, and methods outside
the defining module. A type with a `Drop` impl cannot be destructured, partially moved, or used in a
record spread outside a dismantling method. This restriction also applies to a type with a conditional
`Drop` impl. An instance for which the impl does not apply has no outer destructor to suppress.
Callers use ordinary method syntax. For example, let `Logged<T>` have one field `value: T` and
implement `Drop` only when `T: Discard`. Its `into_inner` is available for either class of `T`.

```metel
extend<T> Logged<T> {
    pub fun into_inner(dismantle self) -> T {
        let Logged { value } := self;
        value
    }
}
```

The [ownership classes rule](../../reference/spec/ownership/classes.md#spec.ownership.ownership-classes.legality-6)
and the [partial-move rule](../../reference/spec/ownership/partial-moves/index.md#spec.ownership.partial-moves.legality-2)
record this exception.

## 2. Interactions

RFC-0071 owns ordinary scope-exit destruction and field cleanup. RFC-0089 owns the requirement
that a `Drop` target satisfy `Discard`. RFC-0137 and RFC-0211 distinguish this explicit suppression
from dispatch on residuals. RFC-0147 and RFC-0146 section 7 consider which residuals can dispatch a
destructor. The marked owning pattern suppresses the outer destructor, while an intact
receiver remains subject to ordinary dispatch.

[Prior-art survey and exit-path examples](https://github.com/metel-lang/metel-docs/blob/main/architecture/reports/explicit-destructor-suppression-prior-art.md)

## Decision

**Outcome:** Pending standalone review. Section 1 carries forward D13 as previously accepted in RFC-0089 on 2026-11-07.
