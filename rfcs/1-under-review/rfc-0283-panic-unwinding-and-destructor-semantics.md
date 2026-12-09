---
id: rfc-0283
title: "Panic Unwinding and Destructor Semantics"
date: '2026-12-09'
status: under-review
bucket: core
updated: '2026-12-09'
tracking: 'https://github.com/metel-lang/metel-core/issues/2415'
---

> **Status — under review (2026-12-09).** Holds the panic-unwinding and destructor amendments to RFC-0071 decided in metel-docs#874, so they reach the spec through review

## Summary

A panic unwinds whether or not it is handled: every value still live in the frames it leaves ends through its implicit
ending, nested panics continue rather than abort, and the process then exits with a non-zero status. `Copy` and
`Drop` stay mutually exclusive. `Drop` is renamed `Deinit`, `drop(x)` becomes `discard(x)`, and the destructor takes
its value by value.

These rules amend RFC-0071 (Ownership and Move Semantics, integrated) sections 3, 4 and 5. They were decided by the
language owner on 2026-12-08 and 2026-12-09 in metel-docs#874 and are held here, rather than in the integrated RFC, so
that they reach the specification only through review (`rfcs/PROCESS.md`). They go together with RFC-0089 section 2.5
(one ending per value), which relies on them, RFC-0260 section 1 and RFC-0261 (destructor suppression).

---

## Motivation

RFC-0071 and the specification say that a panic ends the process and that destructors do not run (metel-core#1835).
Linear types (RFC-0089) need a defined end for a live linear value when a panic leaves its frame, and recovery from
panics (RFC-0014, metel-core#2122) needs cleanup that does not depend on whether a handler exists. The Copy/Drop
exclusion (metel-core#1782) needed a decision that does not depend on destructors running, and the name `Drop` read
as a contradiction once a linear value's destructor became its failure ending.

---

## 1. A panic unwinds (amends RFC-0071 section 5)

**Decided 2026-12-08 (metel-core#1835): a panic unwinds, whether or not it is handled.**

- A panic prints its message, then unwinds: every value still live in the frames it leaves is ended as at a scope exit,
  innermost frame first and in reverse declaration order within each frame. Every value ends with its implicit
  ending: `drop` if its type has one, then its fields. A linear value is no exception; its `Drop`, if any, is its
  failure ending (RFC-0089 section 2.5). After the outermost frame the process exits with a non-zero status.
- **Temporaries and values under construction.** A temporary whose evaluation has completed, and the fields already
  evaluated of a value being constructed (a struct or enum literal, a tuple, an array, a derived `clone`), are live.
  At a panic they end first, in reverse evaluation order, then the frame's bindings. In `f(make_a(), make_b())` a panic
  in `make_b` ends the result of `make_a`; in `S(a = x(), b = boom())` it ends the value of `x()`.
- **A move happens where the operand is evaluated.** In `f(a, make_b())` and `S(a = a, b = boom())`, `a` moves into
  its argument slot or field when that operand is evaluated: it becomes a completed temporary, and the binding `a` no
  longer owns it. A panic in `make_b` or `boom` ends it once, as a temporary.
- **Each value ends at most once.** A value is marked ended before its `drop` runs.
- **The fields end even if `drop` panics.** A value's implicit ending is its `drop` and then its fields. If `drop`
  panics, at a scope exit or during unwinding, the value's fields still end, as part of the unwinding that the panic
  starts or continues. A linear field therefore ends exactly once even when its owner's `drop` fails. With `drop`
  taking `self` by value (RFC-0089 section 2.5) this is ordinary unwinding of `drop`'s frame, which owns the fields.
- A panic is a non-resumable effect (RFC-0014, metel-core#2122). When it can be handled, the handler receives control
  after the frames it abandons have been unwound in the same way. A panic that nothing handles is the default handler at
  the top, so both cases run the same destructors.
- **A panic while unwinding does not abort (decided 2026-12-08).** A panic raised by a `drop` during
  unwinding unwinds that call's own frames, which own the value's remaining fields, so they end (above), and the
  outer unwinding then
  continues with the next value. The handler, or the default handler, receives the original panic, with the later
  panics attached and printed (`panic while unwinding (in <Tx as Drop>::drop): …`). So no type can make another code's panic
  fatal, and a handler always receives control.
- **Unwinding releases what the frames held.** The in-call flag of a mutating closure call (RFC-0153) and, once
  borrows are checked, the loans of the frames it leaves are released, so a handler that recovers sees no false
  reentrancy or borrow conflict.
- **Abandoning a continuation is explicit.** A one-shot continuation is a linear value (RFC-0194), so a handler that
  does not resume it must end it with an explicit operation (RFC-0140's design, for example `discontinue(k)`); that
  operation unwinds the continuation's frames as above. Not resuming it without that operation is the ordinary error
  for an unconsumed linear value.
- **A native frame.** A panic never crosses a native boundary (RFC-0014): a panic that reaches a native frame, as in a
  Metel callback called from native code, ends the process there, after the Metel frames below it have been unwound.
- Ending the process without a scope exit (an explicit abort, a native boundary, the operating system) is not a path
  of the program, and a linear value left at that point is not an error. **Stack overflow** and allocation failure in
  the runtime itself end the process this way, as in Rust: unwinding needs stack and memory to run endings, and
  neither is left.
- **Assignment evaluates first (decided 2026-12-09).** In `x = make()` and `p.f = make()`, the right-hand side is
  evaluated completely before the old value ends, so a panic in `make` leaves `x` holding its old value, which the
  frame's unwinding ends once. If the old value's ending panics, the new value is still stored, and unwinding ends it
  as `x`. So a place is never empty while user code runs, which is the language's own instance of the rule below.
- **No empty place across user code.** Safe std offers only atomic `replace` and `swap` on a `&var` place. A native
  that leaves a place moved-out while it calls user code (an `update(&var x, f)`) must restore it before any panic
  can leave, or end the process if one does, as Rust's `take_mut` does; otherwise unwinding would end the moved-out
  value twice or not at all.
- **A panic's payload is `Discard`** (RFC-0089 section 2.5): a handler never receives an obligation from an unwound
  frame.
- **A derived `clone` that panics.** If a field's `clone` panics inside a derived `clone` (RFC-0206 section 2), the
  fields already cloned are live values of that `clone` call: they end in reverse clone order as the panic unwinds,
  and no partially built value is observable. A linear field already cloned ends with its implicit ending (RFC-0089
  section 2.5). This replaces RFC-0206's "a panic ends the process: no cleanup runs".
- **Unsafe code** (RFC-0026, when it exists) must leave its memory valid at every point where a panic can occur,
  including inside the `drop` calls it makes during unwinding. A container that drops its elements must
  still release the rest when one of them panics. If a compiled backend cannot unwind while another unwinding is in
  progress, its RFC must revisit this decision explicitly.
- **Making that obligation checkable (decided 2026-12-09).** It cannot be removed while panics unwind, so the language
  makes it local, checked and testable:
  - **A linear guard is the idiom.** Std provides `OnUnwind`, a linear type whose `Deinit` runs a repair and whose
    `disarm` ends it on the normal path. Unlike a Rust scope guard, it cannot be forgotten or left armed: the checker
    requires `disarm` on every normal path, and unwinding runs the repair on every panic path. The guard holds the
    state the repair needs, and the code updates it as it goes: a repair that captured the progress by copy when the
    guard was made would repair with a stale value.

    ```metel
    pub linear struct OnUnwind<S, F> { state: S, repair: F }
    extend<S, F: fun(&var S)> OnUnwind<S, F>: Deinit {
        fun deinit(self) { (self.repair)(&var self.state); }   // then `state` and `repair` end
    }
    extend<S: Discard, F: Discard> OnUnwind<S, F> {
        pub fun disarm(self) { let OnUnwind { state, repair } := self; }
    }

    unsafe {
        var guard := OnUnwind(state = 0, repair = [ptr] |done: &var i64| { set_len(ptr, *done); });
        for (i in 0..n) {
            f(read(ptr, i));                       // f panics: the guard sets the length to the elements done
            guard.state += 1;
        }
        guard.disarm();                            // required on every normal path
    }
    ```
  - **`!Panic` bounds.** Once `NoPanic` exists (metel-core#2163), unsafe generic code can require a callback that cannot
    panic (`less: fun(&T, &T) -> bool / !Panic`) instead of guarding it. Each API chooses: guard, or reject in the
    type.
  - **Panic injection.** The interpreter's test mode can force a panic at each panic point in turn and check
    invariants (a value ended twice or never, an invalid length). The points it enumerates are explicit panics,
    arithmetic and bounds checks, and calls whose effect row includes `Panic`; stack overflow and allocation failure
    end the process instead (below).
  - **Poisoning.** Std's locks and other shared-state types mark their data poisoned when a panic leaves while it is
    held, so later users see the failure instead of torn state.
  - **`abort_on_unwind { … }`, only inside `unsafe`.** A block whose state cannot be repaired ends the process if a
    panic leaves it. This is not the abort rejected for linear types: that made every panic meeting a *type* fatal;
    this is one block of unsafe code, chosen by its author, visible in review and lintable. It must not make a
    caller's panic fatal either: std never wraps code it does not control in it, and a lint flags a block that calls a
    generic or erased callable without a `!Panic` bound. Such an API guards the callback or requires `!Panic`.

*Why unwind.* Cleanup does not depend on whether a handler exists, which a library cannot know, and recovery later
needs the same mechanism. *Why continue after a nested panic.* An abort would let any `drop` on the stack
make every panic unrecoverable and skip all other cleanup, a non-local decision taken by a type the panicking code
does not know. Rust and C++ abort largely because of how their unwinders work; Java and Python keep the first exception
and attach the later ones. A program that needs a specific action at a failure uses `Result` and `?` (RFC-0182), or a
type whose `drop` performs it.

---

## 2. `Copy` and `Deinit` stay exclusive (amends RFC-0071 section 4)

**Decision (2026-12-08, metel-core#1782): the exclusion holds, and it does not depend on destructors running.**

- A `Copy` value is duplicated at any use, and each duplicate is a value of its own that goes out of scope on its own. A
  destructor runs once per owner at the end of its scope, so a `Copy` type with `Drop` would release one resource once per
  duplicate. Eliding the copy at the last use removes one duplicate, not the others.
- It is part of what `Copy` means. RFC-0206 grants `Copy` only to a type whose fields are all `Copy` and that is neither `Drop` nor
  `Linear`, so a `Copy` type cannot be given a destructor without ceasing to be `Copy`.
- Inert `Drop` does not weaken it. The rule is about types, it is implemented, and the corpus fixtures that exercise it declare
  `Drop` with an empty body for that reason. When destructors run, it is what keeps the number of runs at one.
- Keeping it is the compatible choice: relaxing it later breaks no program, and tightening it later would.
- RFC-0162 (superseded) raised relaxing it if a soundness argument held. None is known, and RFC-0206, which delivered that RFC's
  direction, kept the exclusion.

---

## 3. `Deinit`, `discard`, and a by-value receiver (amends RFC-0071 section 3)

**Amendment (2026-12-08, language owner, metel-core#2414): `Drop` is renamed `Deinit`.** The aspect is spelled
`Deinit` and its method `deinit(self)` (by value, decided 2026-12-09, RFC-0089 section 2.5); the explicit early ending
`drop(x)` is spelled `discard(x)`, matching the
`Discard` capability. A type's ending code runs at every ending of a value, including when a panic ends a linear
value that is never dropped on a normal path (RFC-0089 section 2.5), so the old name read as a contradiction.
"Drop" stays the verb in prose (drop order, drop flags). The text keeps the old spelling until the rename lands
in the compiler at the start of the Drop and partial moves stage, when the spec and the current RFCs are respelled
together.

**Revised again 2026-12-09 (metel-docs#874): `deinit` takes `self` by value.** The
destructor owns the value it ends, may open it, and is not callable by name; the
reasons and the reversal of the revision above are in RFC-0089 section 2.5. It lands
with the rename (metel-core#2414); the examples in this RFC keep `drop(&var self)`
until then.

The receiver rules are in RFC-0089 section 2.5 ("`deinit` takes `self` by value").

---

## 4. Integration

When this RFC is integrated:

- RFC-0071 section 5 gains section 1 above as a part on panics, section 4 gains the decision in section 2, and
  section 3's declaration and examples take the `Deinit`/`deinit(self)` form with metel-core#2414.
- The specification changes listed in RFC-0089 section 2.5 ("Specification changes on integration") for
  `ownership/drop.md` and the closure pages are made, with fixture coverage blocked on metel-core#261 until
  destructors run.
- RFC-0206 (implemented) section 2: the sentence on a panicking field `clone` takes the rule of section 1 above
  ("A derived `clone` that panics"); fixture coverage is blocked on metel-core#261 with the rest of unwinding.
- RFC-0137 (integrated) section 5: with metel-core#2414 the narrowed destructor receivers become by-value,
  `fun deinit(self: Self.{ .fd })` and `fun deinit<row R>(self: Self.R) where R: { fd, .. }` (section 3 above;
  RFC-0147, RFC-0148).

---
## Decision

**Outcome:** *(pending)*
