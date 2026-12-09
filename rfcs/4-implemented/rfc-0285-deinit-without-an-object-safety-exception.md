---
id: rfc-0285
title: "Deinit Without an Object-Safety Exception"
date: '2026-12-09'
status: implemented
bucket: core
coverage:
  "1": { spec: "spec.declarations.aspects.dyn-aspect.legality-2" }
  "2": { spec: "spec.declarations.aspects.dyn-aspect.legality-7" }
  "3": { spec: "spec.declarations.aspects.dyn-aspect.legality-3" }
  "4": { spec: "spec.ownership.drop.legality-3" }
  "5": { kind: untestable, reason: "States what this RFC leaves to RFC-0089: linear values behind owned objects are not part of it." }
  "6": { kind: untestable, reason: "The integration plan: which spec text and RFCs change, not a rule of the language." }
updated: '2026-12-09'
tracking: 'https://github.com/metel-lang/metel-core/issues/2417'
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2418'
impl_status: implemented
---

> **Status — under review (2026-12-09).** Substantiated proposal: the general by-value receiver rule; needed by the v0.17.0 Drop stage, whose object-safety text it changes

> **Status — accepted (2026-12-09).** Design settled 2026-12-09: by-value receivers are object-safe, callable on an owned object, which they consume; a call through a reference is T0019; Copy objects copy; RFC-0268 superseded

> **Status — integrated (2026-12-09).** Receiver rule and consuming call integrated; interpreter follows in metel-core#2418

> **Status — implemented (2026-12-09).** Implemented in metel-core#2419 (metel-core#2418)

## Summary

A method may take `self` by value and still belong to an object-safe aspect. On an owned aspect object such a method
may be called, and the call consumes the object. Through `&dyn A` or `&var dyn A` it may not be called.

```metel
aspect Consumer { fun consume(self) -> i64; }

fun finish(c: dyn Consumer) -> i64 { c.consume() }    // c is moved
fun peek(c: &dyn Consumer) -> i64 { c.consume() }     // error: consume needs an owned object
```

The receiver rule of aspect objects then needs no exceptions. Today it has two: the consuming method of a callable
object (`call_once`), and, since RFC-0284, the destructor `deinit(self)`. Both become ordinary cases, and ending an
aspect object becomes the same operation as a consuming call: the hidden value is handed by value to its
implementation.

This is the rule RFC-0268 proposed, developed here with the destructor, bounds, linear values and integration.

---

## Motivation

### The receiver rule has collected exceptions

As integrated by RFC-0284, `spec.declarations.aspects.dyn-aspect.legality-2` reads:

> A method's first parameter must be `self: &Self` or `self: &var Self` to be object-safe; a by-move receiver, no
> receiver at all, or `Self` in any other signature position, is not. The consuming method of a callable object is an
> exception, and so is the method of `Deinit`, which is never called by name.

The exceptions have different reasons. `call_once` is callable, and its call consumes an owned object
(`spec.functions.callable-types.legality-9`). `deinit` is never called by name (`spec.ownership.drop.legality-3`). A list
of named exceptions does not say what a third method would need, and the stated reason for the rule ("moving a value
needs information `dyn Aspect`'s erasure has already discarded") is false for an owned object: the object holds its
value, and its vtable already knows how to end that value, which is a move into the destructor.

### One-shot values cannot be erased

```metel
aspect Transaction { fun commit(self) -> Result<(), DbError>; fun rollback(self); }
fun run(tx: dyn Transaction) { .. }                    // T0025 today
```

Tokens, builders, transactions and sessions end by being consumed. To erase one today, the author writes `&var self`
methods and a run-time "already used" flag, and the type system no longer says that the value is used once.

### Linear values behind objects need a consuming method

RFC-0089 defers "a form of owned aspect object that retains a linear obligation and exposes a way to discharge it". A
linear value cannot be discarded, so an object holding one must offer a method that consumes it. Without by-value
methods there is no such method to offer. This RFC supplies the method; the linear object itself stays RFC-0089's
(section 5).

---

## 1. Object safety

An aspect is object-safe when each of its methods satisfies:

1. **Receiver.** The receiver is `self`, `&self` or `&var self` (`self: Self`, `self: &Self`, `self: &var Self`).
   `var self` (RFC-0169) is `self`. A method with no receiver is not object-safe.
2. **`Self` only as the receiver.** `Self` in a parameter other than the receiver, or in the return type, is not
   object-safe. `fun into_inner(self) -> Self` is excluded, `fun finish(self) -> i64` is not.
3. **Generic methods and associated types** as today (legality-3 and legality-4).

The rules apply to the methods of super-aspects transitively, as today. Nothing names a particular aspect.

---

## 2. Calling a by-value method through an object

- **On an owned object.** `obj.m(..)` with `obj: dyn A` and `m` taking `self` moves `obj`, by the ordinary rules for a
  by-value receiver: the move checker treats it as a move of `obj`, conditional and partial cases included. The hidden
  value is passed to the implementation, which owns it as it would in a static call. The object is not ended
  separately: its value now belongs to the callee.
- **Through a reference.** `r.m(..)` with `r: &dyn A` or `r: &var dyn A` moves the object out of a reference, which is
  an error by the existing rule: T0019, as for a by-value call through `&T` on a type the program can name, and reported
  by the same check. The object case needs no rule or error of its own. The aspect's other methods remain callable
  through the reference, and erasing a borrowed value is legal for every object-safe aspect.
- **Aspect-qualified calls.** `A::m(obj)` follows the method call: legal with an owned `obj`, an error with a reference.
- **A `Copy` object.** A by-value call on a `Copy` value copies it, through an object as in a static call, and needs no
  explicit copy. Only callable objects may add `+ Copy` today, and `call_once` on one already behaves so; the rule holds
  unchanged if `+ Copy` is later allowed on other objects.

---

## 3. Bounds

An owned object `dyn A` satisfies the bound `A`, under the existing rule that an erased object satisfies a bound when it
supplies every method the bound requires. By-value methods are supplied by an owned object, so:

```metel
fun spend<T: Consumer>(t: T) -> i64 { t.consume() }

fun main() {
    let c: dyn Consumer := Token(n = 3);
    let n := spend(c);                                 // T = dyn Consumer; c is moved
}
```

`&dyn A` is not `dyn A` and satisfies nothing new. A generic body that calls a by-value method holds its `T` by value,
so it cannot reach an object through a reference.

---

## 4. Ending an object, and `Deinit`

Ending an owned object hands its hidden value, by value, to the value's own ending: its `deinit` when its type
implements `Deinit`, then its remaining fields. This is the step a consuming call takes, with the language as the
caller.

- `fun deinit(self)` stays a method of `Deinit` (RFC-0284 section 2). `dyn Deinit` is object-safe by section 1, with no
  mention of `Deinit` in the receiver rule.
- `deinit` stays uncallable by `spec.ownership.drop.legality-3`, which is unchanged and also covers objects:
  `obj.deinit()` on an owned `dyn Deinit` is an error, not a consuming call. Whether a method may appear on an object
  and whether it may be called are two separate rules.
- An object whose value was moved by a consuming call is not ended again (section 2).

---

## 5. Linear values behind objects

This RFC makes a consuming method object-safe, which RFC-0089 needs before a linear object can exist. It does not allow
a linear value to be erased into an owned object: RFC-0089 still requires `Discard` for that coercion. The deferred
form, an owned object that keeps the obligation, would:

- accept a linear source when its aspect has at least one by-value method;
- make the object itself linear, so that it must be ended by one of those methods;
- leave borrowed coercions as they are.

Those rules are RFC-0089's to state. The example they would allow:

```metel
aspect Session { fun close(self) -> Result<(), IoError>; fun send(&var self, msg: string); }

fun finish(s: dyn Session) -> Result<(), IoError> { s.close() }   // the only way to end s
```

---

## 6. Integration

### Spec

- `declarations/aspects/dyn-aspect.md`:
  - The receiver rule in the object-safety list and `legality-2` are restated by section 1. The sentence naming the two
    exceptions is removed, and so is the claim that erasure discards what a move needs.
  - A new legality rule states section 2: a by-value method is callable on an owned object and the call moves it. A
    call through a reference links to the rule against moving out of a reference (T0019).
  - The paragraph on `dyn Deinit` loses "rule 1 does not apply to it" and says that `dyn Deinit` is object-safe by the
    receiver rule and that ending an object runs `deinit`.
- `functions/callable-types.md`: `legality-9` becomes a consequence of the receiver rule. It keeps the statement that
  `call_once` is reachable only on an owned object, with a link instead of an exception.
- `ownership/drop.md`: no change. `legality-3` already forbids calling `deinit` through any receiver.

### RFCs amended

- **RFC-0008** (implemented): section 3, the receiver rule.
- **RFC-0232** (integrated): section 4, rule 7, which becomes a case of this rule.
- **RFC-0284** (integrated): section 2's object-safety paragraph, which names `deinit` as an exception.

### Implementation

- The receiver check in `check_object_safe` accepts `self`. The special path for callable aspects in
  `callable_object_type` keeps only what is particular to them (`+ Copy`, the written argument row).
- A by-value call through a reference to an object is rejected by the existing move-out-of-reference check (T0019);
  method resolution itself does not change.
- The interpreter already moves the hidden value into `call_once`'s implementation; the same dispatch serves every
  by-value method.
- A compiled backend moves an unsized value into the callee through a shim that takes the object's pointer and moves the
  value out by the size its vtable records. Ending an object needs the same shim, so no new machinery is added.

---

## Compatibility

No program accepted today changes meaning. Aspects with a by-value method become usable as objects, where they were
T0025. A by-value call through a reference to such an object is T0019, and can only occur in a program that was
rejected today. `std`
has no aspect with a by-value method besides `call_once`'s and `deinit`'s.

---

## Interactions

- **RFC-0008** (implemented). Its receiver rule is replaced (section 1).
- **RFC-0232** (integrated). Its consuming call is a case of section 2.
- **RFC-0284** (integrated, metel-docs#877). Its `deinit` exception is removed; its receiver and call rules are
  unchanged.
- **RFC-0268** (set aside 2026-12-03). This RFC carries its rule forward, and RFC-0268 is marked superseded by it when
  this RFC is accepted.
- **RFC-0274** (draft). Its section 4 calls a by-value method on the value that opening by value gives. For `dyn`,
  that is section 2 of this RFC, so this RFC is the case of RFC-0274 that `dyn` needs now. It does not settle RFC-0274's
  open questions, storage included: an owned object owns its value whatever its representation.

  **Existentials.** If `dyn A` becomes a short form of `exists<T: A> T` (a `Dynamic<A>`, RFC-0241 section 7.4), a call
  on an object is an implicit opening: `obj.m()` is `open obj as <T> v { v.m() }`. The rules of this RFC are then the
  rules of that opening, unchanged. The three receivers are the three ways to open: by value consumes the package, `&`
  gives `&T` and `&var` gives `&var T`. A by-value call through `&dyn A` opens to `v: &T`, and `v.consume()` moves out of
  a reference: T0019, from the same check, which is why no error of its own is given here. `Self` only as the receiver
  is the rule that `T` does not leave an implicit opening; an explicit `open` may return it packed again. Ending an
  object is not a call through evidence, as RFC-0274 section 4 says for any owning existential, and
  `spec.ownership.drop.legality-3` still forbids `v.deinit()` on an opened value. Packing itself needs no object safety,
  so at that switch object safety either stays a condition for writing `dyn A` or becomes a rule about which calls an
  implicit opening allows, with T0025 moving to the call. That choice is RFC-0274's. These rules are per method, so they
  fit either answer.
- **RFC-0089 and RFC-0194** (under review). Linear objects and linear closures behind objects build on section 2
  (section 5).
- **RFC-0071 and the move checker.** A consuming call is a move. Use-after-move errors are the move checker's, which is
  not yet on by default.
- **RFC-0169.** `var self` counts as `self`.
- **RFC-0147 and RFC-0283.** Narrowed destructor receivers and panics inside a destructor are unaffected.
- **GAP-DECLARATIONS-008.** Consuming calls stop being specific to callable objects. Upcasting and `Copy` on objects
  remain.

---

## Non-goals

- Methods with no receiver, and `Self` outside the receiver.
- Upcasting an object to a super-aspect object, and `Copy` on objects of other aspects.
- Moving a value out through `&var dyn A`. A whole-value swap is a library question.
- The linear owned object itself (section 5).

---

## Alternatives considered

1. **Keep the two named exceptions.** Each further consuming method would need its own exception, and the stated
   reason for the rule stays false.
2. **The destructor as a declaration, not a method.** `Deinit` would declare no methods and be written
   `extend File: Deinit { deinit(self) { .. } }`, so `dyn Deinit` is object-safe under the existing rule and `deinit`
   cannot be called because there is nothing to call. It removes only the `deinit` exception, adds a declaration kind
   for one aspect, changes RFC-0284's spelling, and does nothing for one-shot or linear objects. It remains compatible
   with this RFC if `deinit` should later stop being a method.
3. **Wait for RFC-0274.** Existential types would give this rule for every hidden type. They are a draft with seven
   open questions, and this rule is the part of them `dyn` needs for RFC-0284 and RFC-0089.

| Language | By-value method on an object |
|---|---|
| Rust | not callable on `dyn Trait` unless excluded by `where Self: Sized`; `Box<dyn FnOnce>` is a special case |
| Swift | `consuming` methods are callable on an owned `any P` |

---

## Open questions

None. The questions raised in review are answered below.

## Review (2026-12-09)

1. **The error for a by-value call through a reference.** It is moving out of a reference: T0019, the error a static
   call gives, from the same check (section 2). No error code is added.
2. **A consuming call on a `Copy` object.** It copies, as a by-value call on any `Copy` value does, with no explicit
   copy (section 2).
3. **RFC-0268.** Marked superseded by this RFC when this RFC is accepted, not before.

---

## Decision

**Outcome:** *(pending)*
