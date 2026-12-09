---
id: rfc-0284
title: "Deinit: Renaming Drop and a By-Value Destructor"
date: '2026-12-09'
status: under-review
bucket: core
updated: '2026-12-09'
tracking: 'https://github.com/metel-lang/metel-core/issues/2416'
---

> **Status — under review (2026-12-09).** Holds the Drop to Deinit rename and the by-value deinit receiver decided in metel-docs#874, so they reach the spec through review

## Summary

The `Drop` aspect is renamed `Deinit` and its method `deinit`; the explicit early ending `drop(x)` is renamed
`discard(x)`, matching the `Discard` capability. `deinit` takes `self` by value: the destructor owns the value it ends,
may open it, and is not callable by name.

Decided by the language owner on 2026-12-08 (the rename) and 2026-12-09 (the receiver) in metel-docs#874.
Implementation, including the respelling of the spec, the RFCs, std and the fixtures: metel-core#2414, the first task
of the v0.17.0 Drop and partial moves stage.

---

## Motivation

- **The name.** A type's ending code runs at every ending of a value, including when a panic ends a linear value that
  is never dropped on a normal path (RFC-0089 section 2.5, one ending per value). For a linear type the code is its
  failure ending, and "drop" read as a contradiction. `Deinit` names what the code does, the inverse of construction,
  whichever path ends the value (the name follows Mojo's `deinit self`); `discard(x)` names what the
  explicit early ending requires, `Discard`.
- **The receiver.** With `&var self`, a destructor could not move a field out, so a type shared its failure work
  through `&var` helpers (`rollback_in_place`) and a linear field could only end through its own failure ending, not
  through one of its normal endings.

---

## 1. The rename

- The aspect `Drop` is spelled `Deinit`, and its method `drop` is spelled `deinit`.
- The explicit early ending `drop(x)` is spelled `discard(x)`. It requires `x: Discard`, as before.
- "Drop" stays the verb in prose and in the names of mechanisms: drop order, drop flags, drop glue.
- The spec, the RFCs and the interpreter keep the old spelling until the rename lands in the compiler (metel-core#2414),
  when they are respelled together.

---

## 2. `deinit` takes `self` by value

`deinit` owns the value it ends: it may open it and end each field through one of its normal endings.

```metel
extend Session: Deinit {
    fun deinit(self) {
        let Session { tx, log } := self;   // deinit is the type's own method, so it may open self
        tx.rollback().yolo();              // a linear field ended by its normal ending
    }                                      // `log` ends with its own implicit ending
}
```

- **The receiver is a mutable binding.** The body may borrow `self` and its fields mutably, as a `&var self` body
  could.
- **Its own `deinit` is suppressed.** The fields it does not take end after the body, with their implicit endings and
  in the field order of RFC-0071 section 3, linear ones included, because `deinit` runs only where an implicit
  ending is allowed. A generic `Parcel<T>` keeps working. A field it takes is an ordinary value: a linear one must be
  ended in the body.
- **`self` is only opened or borrowed, never moved whole.** Passing it by value (to a consuming method of its own type
  included), returning it, storing it or capturing it by value would let the value escape its own ending. Mojo's
  `deinit self` has the same restriction; Rust avoids it with `&mut self`.
- **`deinit` is not callable by name** (as Rust's E0040 forbids calling `Drop::drop`). The runtime calls it at the
  value's implicit ending; `discard(x)` is the explicit early ending of a `Discard` value.
- **Object safety needs no exception.** Because it is never called as a method, `deinit` is not part of a `dyn`
  object's callable interface; the vtable's ending slot (the spec's dyn-aspect sections 2 and 5) runs it, as it does
  today.
- **Panics.** The fields not yet taken and the values moved out of them belong to `deinit`'s frame, so a panic in
  `deinit` ends them by ordinary unwinding, which is the rule that a value's fields end even when its `deinit`
  panics (RFC-0283 section 1).

---

## 3. Narrowed receivers

A narrowed destructor receiver (RFC-0137 section 5, RFC-0147, RFC-0148) is a by-value residual holding the required
fields: `fun deinit(self: Self.{ .fd })` and `fun deinit<row R>(self: Self.R) where R: { fd, .. }`. The
required-field rule, the residual check and the dispatch are unchanged.

---

## 4. Integration

When this RFC is integrated, with metel-core#2414:

- The spec's ownership and aspect pages take the `Deinit`/`discard` spelling and `deinit(self)` by value
  (`ownership/drop.md`, `ownership/partial-moves/drop-dispatch.md`, `declarations/aspects/dyn-aspect.md`,
  `declarations/aspects/super-aspects.md`, and every other page that spells `Drop`).
- RFC-0071 (integrated) section 3's declaration and examples take the `Deinit`/`deinit(self)` form.
- RFC-0137 (integrated) section 5's narrowed receivers take the forms of section 3.
- The RFCs under review and in draft are respelled; implemented RFCs keep their text and gain a pointer note.

---

## 5. History and alternatives

- **This reverses the 2026-08-27 revision** (metel-docs#50), which changed `fun drop(self)` to `fun drop(&var self)`
  because no rationale for the by-value receiver had been recorded, because the by-value receiver needed an
  object-safety exception, and because a destructor "never needs ownership". The rationale is now recorded above,
  the exception is avoided because `deinit` is not callable by name, and a failure ending that ends linear fields
  does need ownership.
- **Cost.** The signature departs from Rust's, and every `drop` impl changes, which the rename sweep does anyway.
- **Keep `&var self` (Rust).** No object-safety question, but a failure ending could not end a linear field through
  a normal ending, and the `&var` helper pattern returns.
- **Keep the name `Drop`.** Familiar from Rust, but it misnames a linear type's failure ending, which runs only when a
  panic ends the value.

---

## Decision

**Outcome:** Sections 1 to 3 decided by the language owner on 2026-12-08 (rename) and 2026-12-09 (receiver); held here
so that they reach the specification only through review.
