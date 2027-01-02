---
id: rfc-0284
title: "Deinit: Renaming Drop and a By-Value Destructor"
date: '2026-12-09'
status: implemented
bucket: core
coverage:
  "1": { spec: "spec.ownership.drop.legality-1" }
  "2": { kind: elsewhere, reason: "What a deinit body may do with self is observable only once destructors run; transferred to RFC-0071 (metel-core#261). The signature and the not-callable rule are tested here (T0050).", ref: "rfc-0071" }
  "3": { kind: elsewhere, reason: "The by-value narrowed receiver needs RFC-0147's receiver; transferred to it (metel-core#2156).", ref: "rfc-0147" }
  "4": { kind: untestable, reason: "The integration plan: which text changes now and which with the code migration, not a rule of the language." }
  "5": { kind: untestable, reason: "Worked examples combining Deinit with other features; each behaviour they show is a rule anchored in sections 1 to 3." }
  "6": { kind: untestable, reason: "History and alternatives considered, not a rule of its own." }
updated: '2026-12-14'
tracking: 'https://github.com/metel-lang/metel-core/issues/2416'
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/261'
impl_status: implemented
---

> **Dependent parts transferred (2026-12-14, PROCESS.md "Dependent parts").** `discard` (section 1) and the rules
> for a `deinit` body (section 2) go to RFC-0071 (metel-core#261), which makes destructors run. The narrowed receiver
> (section 3) goes to RFC-0147 (metel-core#2156). The rest is implemented: the rename, `Copy` excluding `Deinit`, the
> by-value signature, and `deinit` not being callable (T0050).

> **Status — under review (2026-12-09).** Holds the Drop to Deinit rename and the by-value deinit receiver decided in metel-docs#874, so they reach the spec through review

> **Status — accepted (2026-12-09).** Design settled 2026-12-09: rename, by-value receiver, bounds and dyn Deinit unchanged, discard an ordinary function, deinit not callable, object safety stated, opening self in deinit

> **Status — integrated (2026-12-09).** Rule text integrated into the spec; examples keep the old spelling until metel-core#2414 migrates the code

> **Status — implemented (2026-12-14).** its own parts are implemented (metel-core#2420); discard and the deinit-body rules transferred to RFC-0071, the narrowed receiver to RFC-0147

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

- The aspect `Drop` is spelled `Deinit` (`std::core::Deinit`), and its method `drop` is spelled `deinit`.
- **Everything else about the aspect is unchanged.** Positive and negative bounds (`T: Deinit`, `T: !Deinit`),
  conditional impls, `dyn Deinit`, the exclusion from `Copy` (`aspect Copy requires derived Clone, !Deinit`, so every
  `Copy` type satisfies `!Deinit`), and the rule that function types and `[T]` have no `Deinit`. A user aspect named
  `Drop` or `Deinit` in its own module stays an ordinary aspect, as a user aspect named `Drop` is today.
- **`discard` is an ordinary standard-library function**, available without an import:
  `pub fun discard<T: Discard>(value: T) { }`. It takes `value` by value, so the value ends with its implicit ending
  when `discard` returns, and the binding passed to it is moved, as by any call. It is not a keyword or a built-in:
  a function named `discard` (or `drop`) declared in a program is an ordinary function, and a local one is found
  first, as for any name from the standard library. The `Discard` bound is what makes it the explicit early ending of
  a value that may end implicitly; a value that is not `Discard` is ended by one of its type's operations.
- "Drop" stays the verb in prose and in the names of mechanisms: drop order, drop flags, drop glue, drop dispatch.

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
- **Opening `self`.** Inside its own `deinit`, a type may take `self` apart with a total destructuring pattern: its
  `deinit` is already running, so there is nothing to suppress, and the fields it binds move to the body. As for any
  destructuring, every field must be visible at the impl. This is a second way to take apart a type with a destructor,
  beside the dismantling rule of its own methods (today the marked dismantling method; RFC-0261 under review).
- **`deinit` is not callable by name** (as Rust's E0040 forbids calling `Drop::drop`). `x.deinit()`, the
  aspect-qualified call `Deinit::deinit(x)` (RFC-0259) and `Deinit::deinit` used as a function value are errors. The
  runtime calls it at the value's implicit ending; `discard(x)` is the explicit early ending of a `Discard` value. A
  method named `deinit` in another aspect or an inherent impl is an ordinary method.
- **Object safety.** The object-safety rule on receivers (a method callable through `dyn A` takes `&self` or
  `&var self`) concerns methods that can be called through an object. `deinit` cannot be called at all, so it is
  outside that rule, and `dyn Deinit` stays object-safe: the object's ending slot runs `deinit`, as it runs `drop`
  today. The spec states this next to the rule rather than leaving it to be inferred.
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

This RFC changes spelling, so it integrates its **rule text** and not its examples (`rfcs/PROCESS.md`, "A
syntax-changing RFC integrates its rule text, not its examples"):

- **With the transition to `3-integrated`:** the spec's rules and prose name `Deinit`, `deinit(self)` and `discard`
  on every page that names the aspect, and gain the rules of sections 1 and 2 (the receiver, opening `self`, the ban
  on calling `deinit`, `discard` as a function, and object safety). Each touched page carries a
  `Pending metel-core#2414` marker saying that the interpreter, and so the page's ` ```metel ` examples, still spell
  `Drop`, `fun drop(&var self)` and `drop(x)`.
- **With metel-core#2414 (the v0.17.0 Drop stage):** the interpreter and std take the new spelling, the old one becomes
  an error whose diagnostic names the new one, and the examples, the fixtures, RFC-0071 section 3's declaration and
  examples, RFC-0137 section 5's narrowed receivers (section 3 above), the RFCs under review and in draft, and the
  architecture reports are respelled in one sweep. Implemented RFCs keep their text and gain a pointer note. The
  `Pending` markers leave with that issue.
- **Not in this integration:** what a panic does inside `deinit` (RFC-0283) and how a linear field is ended in it
  (RFC-0089 section 2.5). Section 2 states them because they follow from the receiver; they reach the spec with those
  RFCs. Until then the spec's rule stands that a panic ends the process and runs no destructor.

---

## 5. Worked examples with other features

Each combines `Deinit` with a feature already in the spec, in the new spelling.

```metel
// Conditional impls and bounds (super-aspects, negative bounds)
struct Pair<A, B> { a: A, b: B }
extend<A: Deinit, B: Deinit> Pair<A, B>: Deinit { fun deinit(self) { } }
fun move_out<T: !Deinit>(value: T) -> T { value }       // every Copy type is accepted

// dyn: the object's ending runs deinit; nothing else can call it
fun keep(x: dyn Deinit) { }                             // object-safe
fun call(h: Handle) { Deinit::deinit(h); }              // error: `deinit` is not callable by name

// discard is a function with a bound
fun scratch<T: Discard>(x: T) { discard(x); }           // ends x now
fun keep_name(xs: List<i64>) -> List<i64> { drop(xs, 2) }   // a program's own `drop` is unaffected

// opening self in deinit, with a field that has its own destructor
struct Conn { fd: i64 }
extend Conn: Deinit { fun deinit(self) { sys_close(self.fd); } }
struct Session { conn: Conn, id: i64 }
extend Session: Deinit {
    fun deinit(self) {
        let Session { conn, id } := self;   // no suppression needed: Session's deinit is the one running
        log_close(id);
    }                                        // `conn` ends here, so Conn's deinit runs
}
```

- **Partial moves and narrowed residuals** (spec drop dispatch): a narrowed receiver is `fun deinit(self: Self.{ .fd })`;
  the residual check and the dispatch rule are unchanged, only the receiver mode is.
- **Record spreads and partial moves** of a `Deinit` type outside its dismantling methods stay forbidden, with the same
  diagnostics; `deinit` adds one place where `self` may be taken apart and no other.
- **Aspect-qualified calls** (RFC-0259) reach every other aspect method as before; only `Deinit::deinit` is excluded.

---

## 6. History and alternatives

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

## Acceptance review (2026-12-09)

- **Open questions.** None remained in the text. The points an implementer would otherwise have to decide are settled
  in sections 1 and 2: the bounds and `dyn Deinit` unchanged, `discard` an ordinary function, the call ban covering
  methods, qualified calls and function values, object safety stated next to its rule, and opening `self` inside
  `deinit`.
- **Alternatives.** Section 6: keeping `&var self` and keeping the name `Drop`.
- **Integrated RFCs checked:** RFC-0071 (drop order, explicit drop: their rules hold with `discard` as a function, a
  consuming call), RFC-0137 (narrowed dispatch: receiver mode only), RFC-0206 and the `Copy` exclusion (unchanged),
  RFC-0243 (opening needs the representation row), RFC-0259 (qualified calls: one exclusion), the spec's dyn-aspect
  rules (stated exception scope).
- **Sibling RFCs in flight:** RFC-0283 (a panic inside `deinit` is ordinary unwinding of its frame; compatible, lands
  with RFC-0283), RFC-0089 section 2.5 (linear fields ended in `deinit`; lands with RFC-0089), RFC-0261 (opening
  `self` in `deinit` is separate from suppression by the type's methods, and holds with either the spec's marked
  dismantling method or RFC-0261's rule without a marker), RFC-0147 (narrowed receivers by value), RFC-0260
  (`Dismantle` impls are by-value methods; unaffected).
- **Separator invariant (RFC-0136):** no new name-and-initializer site.
- **Compatibility:** every program using `Drop`, `drop(&var self)` or `drop(x)` changes spelling with metel-core#2414;
  pre-1.0, with no period where both spellings are accepted, and a diagnostic naming the new spelling. No program
  changes meaning. A program that calls `x.drop()` on a type with a destructor today is rejected afterwards.

---

## Decision

**Outcome:** Sections 1 to 3 decided by the language owner on 2026-12-08 (rename) and 2026-12-09 (receiver), and
completed on 2026-12-09 for acceptance (bounds, `discard`, the call ban, object safety, opening `self`). Integrated as
section 4 describes; implementation metel-core#2414.
