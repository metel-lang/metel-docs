---
title: "Explicit Destructor Suppression in Other Languages"
date: '2026-11-30'
status: report
relates: rfc-0261
---

# Explicit destructor suppression in other languages

An affine file descriptor wrapper normally closes its descriptor in `Drop`. An
`into_raw_fd` operation hands the still-open descriptor to a new owner. RFC 261
gives an inherent method in the defining module a `dismantle self` receiver.
Committing a total owning pattern ends the wrapper, suppresses its outer
destructor, moves the bound fields, and drops the skipped fields. A whole-value
move carries ordinary destructor behavior to the new owner. [RFC 261](../../rfcs/1-under-review/rfc-0261-explicit-destructor-suppression.md)

## Prior art

**Swift uses an explicit operation on the receiver.** SE-0390 uses a consuming
file descriptor method that reads the descriptor and executes `discard self`
before returning it. The proposal restricts that operation to the type's
implementation and initially limits it to trivial contents. Its path rule makes
the choice of ordinary destruction explicit when another path uses suppression.
The proposal illustrates the risk with an explicit close that can report an
error after invalidating the descriptor. Propagating that error before suppression
can cause the deinitializer to close it again. [SE-0390, deinitializers](https://github.com/swiftlang/swift-evolution/blob/main/proposals/0390-noncopyable-structs-and-enums.md#deinitializers) · [Acceptance decision](https://forums.swift.org/t/accepted-se-0390-noncopyable-structs-and-enums/65157)

Swift SE-0429 treats suppression combined with partial field consumption as
future work. A later pitch explores ending the receiver immediately, skipping
its deinitializer, and destroying fields that still belong to it. These are
design precedents for RFC 261's treatment of remaining fields. RFC 261 gives
the type author one owning pattern at which to decide which fields move and
which drop. [SE-0429, future directions](https://github.com/swiftlang/swift-evolution/blob/main/proposals/0429-partial-consumption.md#discard) · [Pitch on nontrivial fields](https://forums.swift.org/t/discard-self-for-types-with-non-bitwisecopyable-members/82216)

**Rust uses a library wrapper.** Moving a field out of a value that implements
`Drop` is rejected. The standard library's safe `OwnedFd::into_raw_fd(self)`
puts the owned receiver in `ManuallyDrop` and reads its descriptor. With a more
complex wrapper, the implementation must account for the remaining fields
itself. Rust's `mem::forget` documentation explains why the order matters:
a failure between transferring ownership and disabling automatic cleanup can
leave two owners poised to release the same resource. [Rust E0509](https://doc.rust-lang.org/stable/error_codes/E0509.html) · [Rust standard library implementation](https://doc.rust-lang.org/stable/src/std/os/fd/owned.rs.html#171-177) · [Rust documentation on suppression and ordering](https://doc.rust-lang.org/core/mem/fn.forget.html)

**C++ uses an empty wrapper state.** `unique_ptr::release()` returns the old
pointer and stores null. The destructor still runs, with the deleter invoked
only for a non-null pointer. Rust's `Option::take()` can support a similar
representation for a wrapper with an optional payload. This approach suits a
wrapper with a valid empty state and useful ordinary cleanup after release.
The type's representation and destructor have to accommodate that state.
[C++ release rule](https://eel.is/c%2B%2Bdraft/unique.ptr.single.modifiers) · [C++ destructor rule](https://eel.is/c%2B%2Bdraft/unique.ptr.single.dtor) · [Rust `Option::take`](https://doc.rust-lang.org/stable/std/option/enum.Option.html#method.take)

## Worked cases for RFC 261

| Case | Consequence under the proposed rule |
|---|---|
| `let OwnedFd { fd } := self` followed by a return or handoff | The wrapper's close is suppressed at the pattern. The recipient gets an open descriptor and takes responsibility for it. |
| `let Logged { value, .. } := self` with an owned buffer among the skipped fields | The caller can receive `value`. The buffer receives ordinary field cleanup. The outer log action is skipped. |
| Validation fails before the pattern | The wrapper remains whole. An ordinary scope exit runs its destructor, or a return can move it intact to the caller. |
| A foreign call takes ownership of a copied descriptor before the pattern, then error propagation exits the method | The wrapper is still armed and may close a descriptor the foreign code now owns. The compiler sees the copied integer. It needs a separate contract to know what the foreign call did with it. |

Keep suppression tied to the committed owning pattern. This fixes the point
at which the receiver ends and preserves ordinary cleanup for skipped fields.
The review question is whether a marked method should also require an explicit
choice on each exit that still owns the whole receiver. Swift provides a
precedent for making ordinary cleanup visible on mixed paths. Even with that
check, a handoff that takes ownership must occur after the pattern unless the
API's result permits a different ownership protocol.
