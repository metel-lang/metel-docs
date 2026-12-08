---
sidebar_position: 6
---

# Call multiplicity and the mutation axis

A closure has one call capability, one of three: *reusable* (the bare spelling, called *many* elsewhere on this page),
`var` and `once`. It is [inferred from the body of the literal](capture-semantics.md#spec.functions.closures.legality-8),
and a written `once` or `var` is a floor that only raises it:

- **`once`** — invoking the closure consumes one of its captures. The literal is `once` when the body moves a capture
  out (returns it, or passes it by value to something that takes ownership), without writing it. Writing it where the slot
  asks for less is [an error](capture-semantics.md#spec.functions.closures.legality-8).
- **`var`** — invoking the closure mutates a capture. A literal that captures `[&var x]`, or calls a `var` callable that it
  holds, [is `var`](capture-semantics.md#spec.functions.closures.legality-25), regardless of what the body does through it.
  A write to a by-value capture needs `var` or `once` written, or a `var` or `once` slot.

`once var` is `once`. The two qualifiers are [order-insensitive as a *type* spelling](capture-semantics.md#spec.functions.closures.legality-24);
in a closure *literal* the [fixed order is `[captures] once? var? (params)`](capture-semantics.md#spec.functions.closures.legality-23).
[A literal's capability is solved against the slots it flows into](capture-semantics.md#spec.functions.closures.legality-18)
and the [verification runs in a fixed stage order](capture-semantics.md#spec.functions.closures.legality-19).

[A function value may be used where a *less permissive* multiplicity is
expected](capture-semantics.md#spec.functions.closures.legality-9) — a reusable value satisfies a `var` or a `once` slot, a
`var` value satisfies a `once` slot, a `Copy` value satisfies a non-`Copy` slot — at
first-order argument, ascription, field-init, and return positions. The reverse is
rejected. [A conditional's capability is the strongest of its arms](capture-semantics.md#spec.functions.closures.legality-32),
each arm widening to it. [Widening changes only the static type](capture-semantics.md#spec.functions.closures.dynamics-12): a
widened `reading` value keeps its plain call behaviour, and a `var`-typed field that holds
one is [thereafter observed `var`, with no re-narrowing](capture-semantics.md#spec.functions.closures.dynamics-14).

Whether a closure value is [`Copy` is exactly whether every capture is
`Copy`](capture-semantics.md#spec.functions.closures.legality-20); `Copy` is independent of the capability.

[A `mutating` call needs exclusive access to the closure value for the call's
duration](capture-semantics.md#spec.functions.closures.legality-10): the callee must be an owned binding, an
owned temporary, an exclusive projection off one, or a `&var` parameter — not a
shared-`&` callee. [Overlapping and reentrant `mutating` calls on the same closure value
are rejected](capture-semantics.md#spec.functions.closures.dynamics-9). If a `var` call exits early via `?` or
`return`, [its partial mutations persist and the closure stays
callable](capture-semantics.md#spec.functions.closures.dynamics-13); a `panic` is uncatchable and ends the
process after unwinding, so no call observes the closure afterwards.
