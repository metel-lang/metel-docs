---
id: rfc-0274
title: "Existential Types"
date: '2026-12-04'
coverage:
  "1": { spec: "spec.types.existentials.the-type.legality-1" }
  "2": { spec: "spec.types.existentials.packing.legality-1" }
  "3": { spec: "spec.types.existentials.opening.legality-1" }
  "4": { spec: "spec.types.existentials.ownership.legality-1" }
  "5": { spec: "spec.types.existentials.conversions.legality-1" }
  "6": { spec: "spec.types.existentials.conversions.legality-2" }
  "6a": { spec: "spec.types.existentials.conversions.legality-3" }
  "7": { kind: untestable, reason: "A table of the forms that become cases of the existential; no rule of its own." }
  "8": { spec: "spec.declarations.aspects.dyn-aspect.legality-1" }
  "9": { kind: untestable, reason: "Moved to RFC-0275 section 8, which states the rules." }
  "9a": { spec: "spec.types.existentials.sized-and-unsized-existentials.legality-1" }
  "10": { kind: untestable, reason: "Says which readers need which rules; no rule of its own." }
status: integrated
bucket: core
updated: '2027-01-02'
tracking: 'https://github.com/metel-lang/metel-core/issues/2453'
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2554'
impl_status: not-started
---

> **Revised 2027-01-02 (language owner, stage review of `[v0.18.0] Existential types`): packing is a conversion.**
> A value converts to a sized existential where one is expected, at the unsizing conversion's positions, when its type
> gives the witness, as it already converted to an unsized one by unsizing. `pack<C> e` is written only when the value
> does not give every witness, takes its target from the expected type or an ascription (`pack<Red> 7 : exists<T: Tag>
> i64`), and is an error when it is redundant; `as E` is dropped, since `as` is the cast operator. Section 2's example,
> whose body held `T` by value and so was unsized (section 8 rule 1), is corrected. The same holds for brands: the
> escape judgment checks every pack, written or not.
>
> **Status — under review (2026-12-15).** scheduled into v0.18.0 (gap analysis, language owner 2026-12-15)
>
> **Decided 2026-12-29 (language owner, v0.18.0 gap analysis of `[v0.18.0] Existential types`, metel-core#2453).**
> Open questions 2, 3, 5, 6, 8, 9 and 10 are answered (see Open questions). Brands stay in this RFC, so its integration
> also brings RFC-0067 section 3 into the spec. Section 9's lowering of written function types moves to RFC-0275, the
> owner of closure types, because all of it rests there; parts resting on RFC-0301 (`&own`), RFC-0245 (effect rows),
> RFC-0194 (`linear`) and RFC-0305 (destruction rows) move to those RFCs, as RFC-0172 split (metel-docs#959).
>
> **Decided 2026-12-30 (language owner, batch confirmation).** A method that returns `Self` is still callable through an
> object, but its result is an **unsized initializer** that the caller places, `Box::new(s.scaled(2.0))`, not a box
> made silently (section 8 rule 5a, option C of the confirmation). The allocation and its allocator are then visible
> where they happen, as option B of rule 8 makes them for owned objects, and `Box<Dyn<A>>: Clone` is ordinary std code
> (rule 6a). RFC-0172 rule 1b gains the one exception this needs. Open question 11 moves to metel-core#2633, with the
> other uses of `Self` beyond the receiver.
>
> **Decided 2026-12-30 (language owner): opening is a pattern.** The `open x as <T> v { .. }` block is replaced by a
> type-binder pattern `<T> p` (section 3), written wherever a pattern is: `let <T> v := x;`, a `match` arm, `for`. No
> keyword is added, and RFC-0291's opening `let` is this pattern with the binder left out for a brand. Implicit opening
> at a call of a generic function is metel-core#2636.
>
> **Decided 2026-12-30 (language owner, batch confirmation, option N1): one aspect per hidden parameter in this
> release.** An existential's hidden parameter has at most one aspect bound, so `Dyn<A>` names exactly one aspect, and
> a combination is named as an aspect: `aspect AuditedRun requires Run + Audited {}` satisfies a bound on each (section
> 1). Aspects without methods ("markers"), several aspects with methods, and upcasting a principal to a super-aspect
> move to metel-core#2634, which starts from RFC-0286; RFC-0286 leaves v0.18.0.
>
> **Decided 2026-12-29 (language owner, after the usability audit).**
> - **`-> Self` through an object:** a method that returns `Self` by value is callable through an object and returns
>   `Box<Dyn<A>>`, defined as `Box::new(C::m(..))` packed (section 8 rule 5a). Cloning a boxed object is then `clone`
>   through the table when `A` requires `Clone`, and `Box<Dyn<A>>` is `Clone` (rule 6a). This replaces the `+ Copy`
>   addition on objects and `Box::copy_of`, which needed compiler-built table entries of their own. *(Changed
>   2026-12-30: the call's result is an initializer the caller places, above.)*
> - **RFC-0275 joins the stage,** so section 9's lowering lands in v0.18.0 through it, and written function types and
>   callable objects share one model.
> - **Audience tiers** are in section 10.
> - **`Dyn`'s argument** is an aspect value of RFC-0237, a sum of aspects among them, bounded by the compiler-provided
>   meta-aspect `Object` (section 8 rule 4, RFC-0237 sections 1 and 3a): writing `Dyn<X>` checks `X: Object` as
>   writing `Box<T>` checks `T`'s bounds, and code generic over the aspect states the bound.
>
> **Review round (2026-12-29): 4 high, 6 medium, 1 low; all addressed.** With RFC-0286 and RFC-0067 section 3.
> - **High:**
>   - an exclusive opening now keeps its loan live while anything from it is (section 3, rule 5);
>   - a pack that hides a brand cannot target a type that can duplicate it (section 4);
>   - weakening follows inferred variance through every type constructor (section 6a; owner's choice);
>   - consuming a boxed object is defined (section 3, rule 6; section 8 rule 5).
> - **Medium:**
>   - one escape judgment for every pack and opening (section 2);
>   - sizedness and evidence for general bodies, and naming a witness (section 8 rule 1, section 2);
>   - calls through an object versus satisfying a bound (section 8 rules 5 and 6);
>   - coherence of the generated forwarding implementation (section 8 rule 6);
>   - one principal per object in this release (section 1; owner's choice);
>   - the section 9 split (owner's choice).
> - **Low:** the 2026-12-29 decisions written into the operative rules.
>
> **Revised 2026-12-21 (language owner): `Dyn<A>` as an unsized existential.** An existential that holds its hidden type
> by value is unsized, and a pointer to it carries the evidence (section 8). `Dyn<A>` is the std name for
> `exists<T: A> T` and replaces the `dyn` keyword; a written function type is `Dyn` of a callable aspect, generic in
> parameter position (section 9). Answers open questions 1, 4 and 7, and the weakening finding on metel-core#2453.

> **Status — accepted (2026-12-30).** Accepted 2026-12-30 by the language owner in the RFC-0274 batch confirmation (metel-docs#987)

> **Revised 2026-12-31 (language owner, after integration): by-value calls through an object.** Calling a `self`
> method on an owned object is no longer a rule of its own for `Box`. It is derived: the call opens the receiver by
> value (section 3, rule 6) and moves the hidden value out through `*b`, as `spec.types.box.moving-out.legality-1`
> allows for any pointer that implements `OwnsTarget`. So `b.m(x)` is `{ let <T> o := b; (*o).m(x) }`. Rule 6 is
> stated for every `P: OwnsTarget`, not only `Box`. The derivation agrees by construction with the placing rule for
> `-> Self` results and with `implementing-an-aspect.legality-19` (no by-value methods on an unsized type), and it
> reaches `&own` (RFC-0301) if that type implements `OwnsTarget`. `Rc` and `Arc` stay excluded because they do not.

> **Status — integrated (2026-12-30).** Integrated into types/existentials.md (new), declarations/aspects/dyn-aspect.md, types/anchors.md (Opened anchors, with RFC-0067 section 3), types/sized.md (unsizing to an existential; RFC-0172's rule 1b exception), borrow-checking (outlives over opened anchors), 2026-12-30

## Summary

An existential type describes a value together with a type that only its creator knows. The creator chooses the hidden
type and proves some facts about it. A user opens the value, gets a fresh name for the hidden type, and can use exactly
those facts.

```metel
exists<T: Shape> T                                   // some shape
exists<T: Send> .{ .state: T, .step: fun(&var T) }   // a state, and a function that fits it
```

Aspect objects (`dyn Shape`, written `Dyn<Shape>`) are a special case: one hidden type, one aspect. This RFC gives the
general rules, so that they need none of their own; written function types become one with RFC-0275 (section 9). All syntax is illustrative. Nothing here is accepted or
implemented.

## Motivation

1. **Three features hide a type, each with its own rules.** `dyn Aspect` (RFC-0008), marker aspects on an object
   (RFC-0266) and written function types (RFC-0232 section 4) differ in consuming calls, in conversions and in `Copy`.
   GAP-DECLARATIONS-008 records that user aspects have none of the rules the callable aspects have.
2. **Facts about the same hidden value cannot be combined.** A callback that can be called and also traced by a
   collector needs two aspects with methods. `dyn` allows one.
3. **Several fields cannot share one hidden type.** A state and the function that updates it have to be packed as one
   object with a purpose-made aspect.
4. **The kernel needs it.** RFC-0241 describes `dyn` as an existential package. Aspect evidence, `dyn` and closures can
   then be checked by one set of rules.

---

## 1. The type

`exists<T: B1 + B2> Body` binds a type parameter `T` in `Body`. The bounds are ordinary bounds: aspects and their
super-aspects. A negative bound on a hidden type (`exists<T: !A> ..`) is not admitted; whether it means what it means
elsewhere when a package compiled later can add implementations is RFC-0276's (open question 6). `Body` is any type, and
`T` may occur several times in it. A hidden parameter is a type or a brand; rows, labels and aspects are not hidden
(open question 3).

Two existential types are equal when they are equal up to the names of their parameters. The order of the bounds does
not matter, naming one bound twice adds nothing, and the aspect arguments of each bound are compared as types are.

**One aspect in this release** *(2026-12-30; before, one principal and any number of markers)*. A hidden parameter has
at most one aspect bound, its **principal**; outlives bounds and the `~Sized` binder (section 9a) are not aspect bounds.
`exists<T: Run + Trace> T` and `exists<T: Run + Audited> T` are errors (`T0025`) that suggest naming the combination,
`aspect AuditedRun requires Run + Audited {}`: a principal's super-aspects are among the facts it gives (section 3), so
such an existential satisfies a bound on `Run` and on `Audited`. A sized existential that must be copied names an aspect
that requires `Copy`. The type form admits more, and metel-core#2634 may lift the restriction once the layout of
evidence for several aspects is specified (motivation item 2), starting from RFC-0286; every type admitted now keeps
its meaning then. A conversion (section 6) must produce a type that is admitted.

**A hidden parameter can be a brand.** `exists<'b> Arena<'b>` hides a brand: an identity that has no values, no size and
no evidence (RFC-0291, RFC-0076). Opening it gives a fresh brand by the rules of section 3, with the type-binder pattern,
`let <'b> a := arena;`, the one opening form (open question 2). A brand is RFC-0067's opened anchor, written
`'name`; code that is generic over one is compiled once, since it carries nothing to compile against. Minting a brand,
and opening one at a `let` or `with`, are RFC-0291's and RFC-0290's; until those RFCs are integrated, a brand
existential is produced only by repacking a brand opened by value. Packing may hide an anchor only by RFC-0067 section 3,
rule 4: it was opened in the packing body, and no other value that mentions it is live after the pack.

## 2. Packing

Packing chooses the hidden type, checks every bound for it and stores the evidence: the implementations that were
selected at that place. A later opening uses these implementations and selects nothing again. Every anchor the hidden type
mentions and the existential's type does not is hidden by the pack, and RFC-0067 section 3, rule 4 governs it, whatever
the existential's spelling (`exists<F: ..> F`, `Dyn<A>`, a function type).

```metel
let shape: Box<Dyn<Shape>> := Box::new(circle);            // packing by unsizing (section 8 rule 3)
let pair: exists<T: Shape> .{ .state: &T, .area: i64 } := .{ .state = &circle, .area = 3 };   // witness: Circle
let tag := pack<Red> 7 : exists<T: Tag> i64;               // the body never mentions T: the witness is written
```

*(Revised 2027-01-02.)* **Packing is a conversion.** A value of type `S` converts to a sized existential
`exists<T: B> Body` where one is expected, at the positions of RFC-0172's unsizing conversion (section 6), when
matching `S` against `Body` gives one witness for each hidden parameter; it converts to an unsized existential behind
a pointer by unsizing (section 8 rule 3) under the same condition. The conversion never guesses: a hidden parameter
that `Body` mentions only through a projection, or not at all (`exists<T: A> i64`), is not given by `S`, and the pack
is then written, `pack<C1, .., Cn> e`, with one witness per hidden parameter. A written pack takes the existential
type expected at its position, which an ascription gives where nothing else does, and is an error when the value's type
already gives every witness, so a written `pack` always marks a witness the reader cannot see. The two branches of an
`if` with different witnesses each convert to the expected type, as closures do (RFC-0275 section 4a). The hidden
type can be an existential itself, or a type parameter of the function that packs.

*Formerly (to 2027-01-02):* `pack<C> value as E`, written for every pack that was not an unsizing, with the
existential type restated after `as`. The example `pack<Circle> .{ .state = circle, .area = 3 } as exists<T: Shape>
.{ .state: T, .area: i64 }` was also unsized, since its body held `T` by value (section 8 rule 1), and could not be a
`let`'s value.

**One escape judgment.** Every pack, implicit or written, whether by unsizing or by repacking an opened value, checks
the elaborated hidden type, including the captures of a closure and the evidence it selects:

1. Every loan the hidden type holds is held by the existential's own anchors or outlives bounds (section 5), so
   `fun store<T: Show>(x: T) -> Box<Dyn<Show>>` is rejected unless a bound on `T` states that it holds no loan, since the
   result's type names none.
2. An opened anchor the hidden type mentions and the existential's type does not is hidden, and RFC-0067 section 3,
   rule 4 must allow it: an anchor the function received from a caller, or opened through a borrow, cannot be hidden.
3. An outlives bound is checked against origins that hold both loans and opened anchors (RFC-0067 section 8), and the
   spec's outlives rule is extended to opened anchors with this RFC.

## 3. Opening

*(Changed 2026-12-30, language owner: opening is a pattern form, which replaces the `open x as <T> v { .. }` block.)* A
**type-binder pattern** `<T> p` matches a value of an existential type and binds the hidden parameter to a fresh name,
then matches `p` against the body with that name in place of the parameter:

```metel
let <T> value := shape;
print(value.area().to_string());    // `T: Shape` is known here, and nothing else about T
```

It is a pattern, so it is written wherever the grammar takes one (`let`, `var`, a `match` arm, `if let`, `for`), at the
top or at any sub-pattern whose value has an existential type:

```metel
for (<T> s in shapes) { s.draw(); }              // a fresh T for each element
match pkg { <T> .{ .state, .guard } => .. }      // opens and destructures
```

Grammar: `Pattern → "<" ( Ident | Lifetime | "_" ) ">" Pattern`. The binder names one hidden parameter, a type `<T>` or a
brand `<'b>`; `<_>` opens without naming it. The pattern is irrefutable. The name's **scope** is that of `p`'s bindings:
the rest of the block for `let` and `var`, the arm for `match`, one iteration for `for`. A `let` without a binder does
not open: `let v := shape;` moves the package, so a local can hold an existential. The one shorthand is RFC-0291's: a
`let` or `var` with a single-name pattern whose initializer has a brand existential type opens it, as
`let <'arena> arena := ..`. `<` does not start a pattern otherwise, so the form is unambiguous. A block
`{ let <T> v := x; .. }` gives what the former `open` block gave.

1. **`T` is fresh.** It is equal only to itself, and it is not an inference variable.
2. **`T` cannot leave its scope**, neither in a result nor through an assignment: for a `let`, the enclosing block's
   result does not mention it. A result that mentions it can be packed again.
3. **Opening twice gives two types,** even for the same value. Uses that rely on the same type belong in one scope. Two
   anchors opened from the same value through shared access are two names that may reach one owner, so they are not
   counted as distinct (RFC-0290 section 3); anchors opened with exclusive access to the owner are. Access is judged
   at the owner: opening by value a package that holds a shared reference to its owner is a shared opening.
4. **Nothing more can be learned.** There is no downcast and no run-time test of the hidden type.
5. **An exclusive opening keeps its loan.** Opening through `&var p` takes an exclusive loan of `p` that stays live
   while any value whose type mentions the opened type or brand is live, and while any evidence from the opening is
   live, not only while the opened binding is used. So after `let <'a> a := &var p;`, a loan-free `Key<'a>` kept
   after the last use of `a` keeps `p` exclusively borrowed, and opening `&var p` again while the key lives is a borrow
   conflict. A shared opening keeps a shared loan by the same rule.
6. **Opening an owning pointer by value.** `let <T> v := b;` for `b: P<exists<T: B> Body>`, where `P` implements
   `OwnsTarget` (a `Box`; revised 2026-12-31 from `Box` alone), consumes `b` and binds `v: P<Body>` for the fresh `T`:
   the pointer keeps owning the payload, and dropping `v` or moving its payload out follows `P`'s rules. A by-value
   method call through an object opens its receiver this way. Opening an unsized existential that is not behind an owning pointer by value is an error, since its
   value cannot be moved as a whole.
7. **Escape.** A result, a stored value or an assignment whose type mentions the opened type or brand is an error
   unless it is packed again by section 2's judgment; a borrowed opening keeps the original loan in the origin of
   everything it yields.

Opening follows the way the matched value is accessed, by the pattern's usual binding rules: `let <T> v := x` takes `x`
by value, and `let <T> v := &x` matches `&(exists<T: B> Body)`, which is `exists<T: B> &Body` (section 8):

| Access | Result |
|---|---|
| by value | `Body` with `T` in it, for a sized existential; `Box<Body>` for a `Box` of an unsized one (rule 6). The existential is consumed, and the block owns the parts |
| `&` | a shared reference to `Body` |
| `&var` | an exclusive reference to `Body`. The hidden type can be changed in place, and not replaced by another type |

The last row relies on the reference being exclusive. If another path could store a value with another hidden type while
the scope lasts, `T` would describe the wrong value. So an existential that can be changed through shared access (RFC-0290)
must not be opened in place. It is taken out first, or replaced as a whole.

## 4. Ownership

- **Destruction.** An owning existential always knows how to destroy its parts. That needs no bound.
- **Obligations.** An existential may be discarded only when its bounds say `T: Discard`, or when it owns nothing of
  type `T`, as the `Discard` rules say for any type. Linear existentials, and moving a linear obligation into one, are
  RFC-0194's.
- **`Copy` and `Clone`.** The existential has them when the retained facts give them for the whole `Body`, not only for
  `T`: `exists<T: Copy> .{ .state: T, .guard: Guard }` is `Copy` only when `Guard` is. An existential that hides an
  anchor has neither (RFC-0067 section 3, rule 4): a copy would give two owned openings, two distinct names, for one
  owner. For the same reason a pack that hides an opened anchor is rejected when its target offers a way to duplicate
  the payload: a sized existential with `Copy` or `Clone` among its facts, or `Dyn<A>` with `A` requiring `Clone`
  (section 8 rule 5a), even though the hidden handle is `Copy`. A caller that sees only the target's type could
  duplicate it. A shared reference stays `Copy` whatever it points to. Copying copies the hidden value; it never copies
  only the pointer to it. An unsized existential is never `Copy` or `Clone`; a boxed object is cloned by rule 6a.
- **Consuming calls.** A method that takes `self` is called on the value that opening by value gives (section 3, rule
  6; section 8 rule 5). The rule of RFC-0232 for `call_once` follows from this.

## 5. Two kinds of borrowed existential

These are different types:

```metel
&var Box<exists<T: Shape> T>  // a reference to a slot that can hold any shape
exists<T: Shape> &var T       // a reference to a value of one hidden type
```

Through the first, a holder may store another shape. So only a slot of that type can be lent as one. The second can be made
from a borrow of any concrete shape, without allocation, and a holder cannot put a different type there. Today
`&var dyn Shape` has to serve as both, which is the reason for rule 10 of RFC-0232 and for GAP-FUNCTIONS-013.

`&var (exists<T: Shape> T)` is the second form, not the first: `exists<T: Shape> T` is unsized (section 8), an unsized
value cannot be assigned through a reference, and so no holder can store another shape there. A slot is always a sized
container written as one, such as `Box`.

The existential keeps the origin and the access of the borrow it contains. Packing never makes a loan longer. Its
anchors, written as outlives bounds on the hidden type (`where F: '(s)`, RFC-0067 section 5), are that origin, and no
conversion removes them (section 6).

## 6. Conversions

An existential converts to one with fewer facts: it drops an aspect bound, or replaces a bound by a super-aspect. An
outlives bound is not dropped, because it carries the hidden value's origin; it may only be replaced by one whose origin
contains it, loans and opened anchors both (RFC-0067 section 8), also for an existential inside `Box` or `List`. The hidden
value does not change. Evidence is never added, and the result must be an admitted type (section 1).

Where the existential sits inside other types, the conversion follows their variance (section 6a): it applies only
through positions that are covariant all the way down. Behind a pointer (section 8) every access converts, `&var`
included: `&var Dyn<A + B>` to `&var Dyn<A>` is an exclusive reborrow of the same hidden value, and changes no slot,
since there is none. `&var Box<Dyn<A + B>>` does not convert to `&var Box<Dyn<A>>`, because `&var`'s target is
invariant: the holder could store a box without the dropped fact. A container written through shared access, RFC-0290's
cell, is invariant in its parameter, so `&Cell<Box<Dyn<A + B>>>` does not convert to `&Cell<Box<Dyn<A>>>`, and neither
does `&Wrap<Box<Dyn<A + B>>>` for `struct Wrap<T> { cell: Cell<T> }`.

*(2026-12-30.)* With one aspect bound per hidden parameter (section 1), the conversions of this release are replacing
an outlives bound by a larger one and upcasting a callable's principal; dropping an aspect bound, as in the examples
with `Dyn<A + B>` above and below, arises once metel-core#2634 admits more than one, and the rules are kept for it.

*(Amended 2026-12-25, RFC-0172 review.)* Inside a container, an existential converts only where the representation is
kept: forgetting a marker (RFC-0286 section 8) and replacing an outlives bound by a larger one, as described
above. Dropping an aspect with methods, or replacing one by a super-aspect, builds a table for the smaller bound, so it
converts the pointer value and is one pointer deep, as RFC-0172 section 5c's unsizing is: `Box<Dyn<A + B>>` converts to
`Box<Dyn<A>>`, and `List<Box<Dyn<A + B>>>` does not convert to `List<Box<Dyn<A>>>`; a program maps the elements.
Upcasting a callable's principal from `Call` to `CallMut` to `CallOnce` keeps the table (section 9a item 10), so it
converts inside covariant containers too: `List<Box<Dyn<Call<Args, R>>>>` converts to
`List<Box<Dyn<CallOnce<Args, R>>>>`. A change of a callable's parameter or result types never converts implicitly; a
program writes an adapter closure.

Packing is implicit at the coercion sites of RFC-0172's unsizing conversion (`spec.types.sized.unsizing.legality-1`):
a binding, a `var` reassignment, an argument, a return value, a `break` value, an ascription, a struct-literal field
and an array-literal element. Elsewhere it is written.

## 6a. Variance

Section 6's conversions inside a type constructor follow the variance of each of its type parameters, inferred from
its declaration, as Rust infers it:

1. **Positions.** A parameter used by value in a field, behind `&`, in `Box`, or in a covariant parameter of another
   type is in a covariant position. Behind `&var`, in a shared-writable position, in a function type's parameter or
   result, in an aspect argument or a projection, or in an invariant parameter of another type, it is in an invariant
   position. A shared-writable position is the content of a type that carries RFC-0290's shared-mutation lang key; until
   RFC-0290 is integrated, no declared type has one.
2. **The parameter.** A type parameter is covariant when every use is in a covariant position, and invariant
   otherwise. A parameter used nowhere is covariant. Recursive declarations are solved together, starting from
   covariant. A native or opaque host type is invariant in each parameter unless its declaration says otherwise.
3. **Conversions.** `W<E1>` converts to `W<E2>` by section 6 only when each parameter that differs is covariant and
   the conversion keeps the representation (section 6, amended 2026-12-25). Anchors keep RFC-0067's variance: an opened
   anchor is invariant (RFC-0067 section 3, rule 5).

This replaces RFC-0286 section 7's test for a type argument, a parameter held by value and not used as a function
parameter, which a wrapper around a shared-writable field passes. Variance is otherwise not visible: nothing else in the
language depends on it.

## 7. What becomes a special case

| Today | As an existential | Written |
|---|---|---|
| `dyn A` by value | `exists<T: A> T`, unsized, so owned behind a `Box` (RFC-0289 section 6) | `Box<Dyn<A>>` |
| `&dyn A` | `&(exists<T: A> T)`, which is `exists<T: A> &T` (section 8) | `&Dyn<A>` |
| `&var dyn A` | `exists<T: A> &var T` | `&var Dyn<A>` |
| `&var dyn C`, `C` a callable aspect, as a slot (RFC-0232 rule 10) | a slot written as one | `&var Box<Dyn<C>>` |
| `dyn A + M` (RFC-0286) | one more bound | an aspect that names the combination, `Dyn<AM>`, until metel-core#2634 |
| `fun(X): Y` (RFC-0232) | unchanged in this RFC; as an existential with RFC-0275 (section 9) | `fun(X): Y` |

The `dyn` keyword does not stay: `Dyn<A>` is its one spelling (section 8).

## 8. Unsized existentials and `Dyn<A>`

**1. An existential is sized only when its body's layout is the same for every witness.** `exists<T: B> Body` is
sized when `Body` has one size and alignment for every type that satisfies `B`: when it holds `T` only behind
references (`exists<T: A> &T`, `exists<T> .{ .state: &var T, .step: &fun(&var T) }`), or not at all
(`exists<T: A> i64`). It is unsized when `Body` holds `T` by value, directly or in a field, or holds a projection of
`T` whose size depends on the witness (`exists<T: Source> T::Item`), unless a bound fixes that projection to one type.
An unsized existential has no stated size, as `[T]` has none (RFC-0172), and it is used behind a pointer. A sized
existential stores its evidence beside its body, in the value; an unsized one in the pointer's metadata (rule 2). In
both, the metadata describes the whole instantiated body: its size, alignment and destructor with the witness for `T`.

*(Added 2027-01-02.)* **An existential with no evidence.** When its bounds name no aspect (only outlives bounds and
`~Sized`) and its body's size, alignment and destructor are the same for every witness (each hidden parameter is a
brand, or occurs only behind a reference), an existential has no evidence and exactly the representation of its body:
packing and opening it have no run-time effect, and `exists<'b> Arena<'b>` is laid out as an `Arena`. A body that owns
its hidden type, `exists<T> .{ .state: Box<T> }`, needs `T`'s destructor and has evidence although it is sized.

**2. The pointer carries the evidence.** A pointer to an unsized existential is the address of the hidden value and a
table: the evidence for each bound, taken from the hidden type, and the size, alignment and drop glue of the whole packed
body (section 9a, item 5). This is the metadata of
RFC-0172 section 3b, as a slice pointer's metadata is its length. For every pointer type `P` whose pointee may be unsized, a type
that implements `CoerceUnsized` (RFC-0172 section 3a for `Ref` and `RefVar`, RFC-0289 section 6 for `Box`, and other
pointers when their RFCs add them):

```text
P<exists<T: B> Body>   is   exists<T: B> P<Body>
```

with the same representation, for a sized hidden type `T` (section 9a, item 3: an existential over `T: ~Sized` behind
a pointer is packed as a value instead). `&(exists<T: A> T)` is `exists<T: A> &T` (section 5), `Box<exists<T: A> T>` is an owned
object, and no pointer type needs a rule of its own.

**3. Packing is the unsizing coercion.** `W<S>` converts to `W<exists<T: B> Body>` when `S` is `Body` with a sized `C`
for `T` and `C` satisfies `B`, by RFC-0172 section 5b's unsizing conversion
in the case section 9a item 5 adds, at that conversion's coercion sites (section 6). `let s: &Dyn<Shape> := &circle;`
borrows `circle` in place; nothing is moved or allocated. `Box<C>` converts to `Box<Dyn<A>>` the same way, through
`Box`'s `CoerceUnsized` (RFC-0289 section 6): the payload stays where it is, and the box gains the table.

**4. `Dyn<A>`.** std declares

```metel
@lang::dyn pub type Dyn<A: Aspect> := exists<T: A> T where A: Object;
```

`A` is an aspect value, RFC-0237 section 1. The bound `A: Object` (RFC-0237 section 3a) is `Dyn`'s well-formedness:
in this release, one object-safe aspect (section 1). It is checked wherever `Dyn<X>` is written, as any bound of a
type's parameter is, so `Dyn<Shape + Audited>` is an error that suggests naming the combination as an aspect
(metel-core#2634 widens it). Code generic over the aspect states it, and is checked at
its definition:

```metel
fun show_all<comptime A: Aspect>(xs: &List<Box<Dyn<A>>>) where A: Object { .. }
```

Until RFC-0237 is integrated, the lang key `dyn` gives the parameter its kind and checks the bound, with the same
errors. The bound covers checking only: the table, the unsizing and the metadata of `Dyn<A>` stay with the lang key. `Dyn<A>` replaces the `dyn` keyword, which is removed: `&dyn Shape` is
written `&Dyn<Shape>`, `Box<dyn Shape>` is `Box<Dyn<Shape>>`. A keyword that only abbreviated a library type would be a
second spelling of it. There is no release that accepts both spellings and no rewriting tool (open question 9): no
release precedes B1, and programs follow the spec.

**5. Methods are called through the evidence.** `s.area()` on a `&Dyn<Shape>` opens the existential for the one call and
dispatches through the table, as `dyn` does today. A method is callable this way when its signature mentions the hidden
type only as its receiver (today's object safety, `spec.declarations.aspects.dyn-aspect.legality-2` to `legality-4`),
inherited methods included, and its receiver and associated-type checks are those of the aspect. A method with generic
parameters of its own, rows included, is not callable this way, and not on an opened value either, since the table
holds no entry for it (open question 5): for `Dyn<Mixer>` with `weight(&self)` and `mix<..R>(&self, ..)`, `d.weight()`
is accepted and `d.mix(..)` is an error naming the generic method. Its quantified anchors are instantiated at the call,
as for any call. A method that takes `self` by value is called through an owning pointer: `b.finish()` for
`b: Box<Dyn<Finish>>` moves `b` under the ordinary loan checks, passes the payload by value to the implementation
through the table, once, and releases the box's storage once, after the call returns or as it unwinds. Pointer
receivers such as `self: Box<Self>` are not part of this RFC (open question 10).

**5a. A method that returns `Self` is callable through an object, and the caller places its result** *(2026-12-30;
before, the call returned a box it made itself)*. A method of `A` or of one of its super-aspects whose signature
mentions `Self` as its receiver and as its whole result, `fun m(&self, ..) -> Self`, is callable through the evidence.
Called on a `&Dyn<A>`, an `&var Dyn<A>` or a `Box<Dyn<A>>`, its result is an **unsized initializer** of the receiver's
object type, `Dyn<A>` with the same bounds, markers included:

- **It is not a value.** It may appear only as the argument of a **placing constructor**: a function of an owning
  pointer that std marks as able to hold an unsized value it allocates (RFC-0172 rule 1b, as amended; the marking is a
  std aspect, as RFC-0172 decision 4 makes the pointers that may point to an unsized value). `Box::new`, `Rc::new` and
  `Arc::new` are placing constructors, and so are their forms that take an allocator (RFC-0143). It cannot be bound by
  `let`, returned, stored or passed to anything else: `let big := s.scaled(2.0);` is an error that suggests
  `Box::new(..)`.
- **Its meaning.** The constructor reads the size and alignment from the table the initializer carries, allocates as it
  would for a sized value, and calls the table entry, which runs `C::m(..)` for the hidden `C` and writes the result into
  that storage. The new pointer carries the receiver's table (section 8 rule 3). If the entry unwinds, the constructor
  releases the storage; if the allocation fails, the entry is not called and the arguments are dropped.
- **What it costs.** The call allocates exactly as the written constructor does, and inherits what it comes to mean:
  its allocator under RFC-0143 and RFC-0113, and an allocation effect if one is introduced (metel-core#2622). The
  program chooses the pointer, so a shared object is `Rc::new(s.scaled(2.0))` with no box in between.

`Self` elsewhere in the signature, as a parameter (`eq(&self, other: &Self)`) or nested in the result (`Option<Self>`),
still excludes the method (metel-core#2633). A function that returns an initializer it received, so that wrappers could
pass one on, is not part of this RFC.

```metel
aspect Shape requires Clone { fun area(&self) -> f64; fun scaled(&self, k: f64) -> Self; }

fun copies(shapes: &List<Box<Dyn<Shape>>>) -> List<Box<Dyn<Shape>>> {
    let big := Box::new(shapes[0].scaled(2.0));    // Box<Dyn<Shape>>, allocated where the text says so
    let shared := Rc::new(shapes[1].scaled(0.5));   // Rc<Dyn<Shape>>: the caller chooses the pointer
    shapes.clone()                                  // List<T> derives Clone(T); Box<Dyn<Shape>> is Clone by rule 6a
}
```

**6. `Dyn<A>` implements `A`.** `extend<A: Aspect> Dyn<A>: A where A: Object` for every aspect all of whose methods are callable
through the evidence (rule 5) and that an unsized type can implement, so not for a default aspect such as `Sized`, nor
for an aspect that requires one (RFC-0172 section 2b), so `fun area_of<S: Shape + ~Sized>(s: &S)` accepts a
`&Dyn<Shape>`. An aspect with a method that rule 5 excludes is not implemented: `Dyn<Mixer>` offers `weight` and does
not satisfy `T: Mixer`. This answers open question 4. std writes it once RFC-0237 exists; until then the compiler
provides it. An aspect with a method that rule 5a admits is not implemented by `Dyn<A>` either, since that method's result is an
initializer, not a `Self` value; it is still callable through the object.

*Note (2026-12-29).* This reaches the aspects that rule 6a is for. With `aspect Shape requires Clone`, `clone` returns
`Self`, so `Dyn<Shape>` does not implement `Clone`, and therefore not `Shape`: a `Box<Dyn<Shape>>` is `Clone` (rule
6a) and every method of `Shape` is callable through it, but `fun area_of<S: Shape + ~Sized>(s: &S)` does not accept a
`&Dyn<Shape>`. `Clone` does not require `Sized` (`spec.attributes.lang-items`), and an aspect's `Self` starts without
it (RFC-0172 section 2d), so nothing else excludes it. A program that wants both splits the aspect:
`aspect Shape { .. }` for the methods, and `aspect CloneShape requires Shape + Clone {}` as the principal of the boxed
objects that are cloned, so that `Dyn<Shape>` implements `Shape`. Whether the provided implementation should instead
cover an aspect whose only excluded methods are rule 5a's is metel-core#2633 (open question 11).

The implementation counts for coherence as a
written one would
(`spec.declarations.aspects.coherence.legality-6`): `extend<T: ~Sized> T: LocalAspect` covers `Dyn<LocalAspect>` too,
so it overlaps the provided implementation and is an error; a blanket implementation that requires `Sized`, as
`extend<T: Shape> T: Area` does, does not reach `Dyn<A>`.

**6a. A boxed object is `Clone` when its aspect requires `Clone`.** `extend<A: Aspect> Box<Dyn<A>>: Clone where A: Object` for every
`A` that has `Clone` among its super-aspects. Its body is rule 5a's call, placed by `Box::new`, so the allocation is in
the text of std's implementation:

```metel
fun clone(&self) -> Box<Dyn<A>> { Box::new((**self).clone()) }
```

std writes it once RFC-0237 exists; until then the compiler provides it, as for rule 6. `Box<Dyn<A>>` is never `Copy`. Where only some implementors are `Clone`, an aspect that requires both names the
cloneable ones: `aspect CloneShape requires Shape + Clone {}`.

**7. Explicit opening stays.** `let <T> v := s;` (section 3) is for code that needs two uses to agree on one hidden
type. A call through the evidence is the short form of an opening around one call.

Where the hidden type is not known when the program is compiled, calling a generic function with an opened type uses
a version of it that receives the evidence as an argument, and inside it rule 5's restriction holds for that type.
*(Revised 2027-01-02.)* Where the compiler can tell the witness, as when the pack is in the same function or after
inlining, it may use the version compiled for the witness instead, and call through the evidence directly: no program
can observe the difference, since nothing can learn the hidden type (section 3, rule 4). This is a cost model, not a
rule a program can rely on; a program that needs one hidden type at no cost names it with an opaque type (RFC-0252).
*Formerly (to 2027-01-02):* "A generic function cannot be compiled separately for a hidden type, so calling one with an
opened type compiles a version that receives the evidence as an argument", which read as forbidding that
specialization. Whether two aspects
share one table is not visible to a program.

**8. Owned objects: the options (moved from RFC-0289 section 6, 2026-12-26).** Before this section, the spec lets a concrete value become an owned `dyn A` by value (`dyn-aspect` legality-6), which
means an allocation that no program text shows.

| Option | Owned aspect object | For | Against |
|---|---|---|---|
| **A. Keep it** | `dyn A` by value, as now; `Box<dyn A>` is also allowed | No change to programs | Two types for one thing; an allocation that the text does not show |
| **B. Through a box** | `dyn A` is unsized; an owned one is `Box<dyn A>` | One rule for every unsized type; allocation visible; answers RFC-0274 question 7 | Every program that holds an owned `dyn A` changes, mechanically |
| **C. `dyn A` means `Box<dyn A>`** | `dyn A` by value is written short for `Box<dyn A>` | No change to programs; one type | A type name that hides a pointer, unlike any other |
| **D. Inline when small** | `dyn A` by value is a fixed-size container: a value of up to a few words is stored in it, a larger one on the heap (Swift's `any P`) | No change to programs; small values need no allocation | The container's size becomes a language promise; whether a value allocates depends on its size, which the text does not show |

Chosen: B (this section). The change to existing programs is mechanical (wrap the value in `Box::new`). D is the strongest alternative where allocation matters more than visibility, and a library type can provide it
later (an `InlineDyn<A, N>` beside `Box<dyn A>`) without changing B.

Dropping a `Box<Dyn<A>>` runs the destructor in the table (rule 2) and then releases the box's storage by RFC-0289
section 4; the owning-pointer contract it relies on is RFC-0289 section 6.

## 9. Function types

*(Moved 2026-12-29, language owner: the lowering below goes to RFC-0275, which owns closure types.)* Treating a
written function type as `Dyn` of a callable aspect needs each closure to have a sized type of its own to pack from,
which is RFC-0275's; without it, `twice(|| 1)` and `Box::new(|| 1)` would have no sized source. So in this RFC written
function types keep their current rules (`spec.functions.callable-types`), including the slot meaning of an `&var` of
a function type (`legality-10`) and the widening of `legality-6`. A callable object written `Dyn<Call<..>>`,
`Dyn<CallMut<..>>` or `Dyn<CallOnce<..>>` is an existential by this RFC like any other: an `&var` of one is an
exclusive view of one value (section 9a item 8), and the upcasting of section 6 applies to it (RFC-0286's additions wait for metel-core#2634). That two
models remain for written function types and callable objects is metel-core#2442's.

RFC-0275 took from this section, and states it in its section 8 (2026-12-30), with `copy` outside a parameter's type
an error under section 1's one aspect per object:

- the lowering `fun(X): Y` = `Dyn<Call<.{ .0: X }, Y>>`, with `var fun`, `once fun` and `copy`;
- the parameter rule: a parameter whose type is a function type written directly is generic over the closure. The
  2026-12-29 decision on open question 8 goes with it: only a function type written directly as a parameter's type is
  generic, not a `Dyn<A>` parameter and not one reached through an alias;
- the table of positions (`&fun(A): B`, `Box<fun(A): B>`, the closure's own type in a `let`), and with it the change of
  `legality-10` from slot to view for written function types.

The rows `&own once fun(A): B` (RFC-0301), the effect row of a function type (RFC-0245) and `linear fun` (RFC-0194) go
to those RFCs.

## 9a. Sizedness of existentials

*(Moved from RFC-0172, 2026-12-26, language owner.)* RFC-0172 defines the sized kind, `T: ~Sized`, `CoerceUnsized`,
pointer metadata and the unsizing conversion, with `[T]` as its unsized type. The rules for existentials that rest on
them are this RFC's, and enter the spec with it:

1. **Unsized existentials are unsized types.** The unsized existentials of section 8 rule 1, and so `Dyn<A>`, are
   unsized in RFC-0172's sense: written only where RFC-0172 section 1c allows an
   unsized type, and used behind a pointer that implements `CoerceUnsized`. A closure's own type is sized.
2. **Default aspects of the hidden type.** A hidden type has the default aspects unless its binder suppresses them:
   `exists<T: Shape> T` hides a sized type, and packing a `[i64]` into it is an error. The binder is a third position
   for RFC-0172 section 2b's opt-outs, beside a type parameter and an associated type: `exists<T: Show + ~Sized> &T`.
   A default aspect is a fact about the hidden type and is not forwarded to the existential by section 8 rule 6:
   `Dyn<A>` does not implement `Sized`, or an aspect that requires it, by that rule. What an existential implements on
   its own account follows from its body, as for any type: `exists<T: ~Sized> &T` is sized because its body is a
   pointer.
3. **Hidden unsized types.** `exists<T: Show + ~Sized> &T` is a sized existential with one layout whatever is packed:
   the evidence table, the address and one metadata word. Every unsized type has exactly one word of metadata, a length
   or a table, and a sized hidden type leaves the word unused; packing `&i64` and packing `&[i64]` give values of the
   same layout. It is packed and opened as a value (section 3): opening gives a `&T` for a fresh `T: Show + ~Sized`,
   statically, and at run time the original address and metadata, so a body cannot use it as a `&[i64]`. Section 8
   rule 2's equivalence holds only where `B` proves `T` sized, since a pointer to an unsized existential has one table,
   not a metadata word and a table.
4. **Metadata.** The table of section 8 rule 2 is the metadata (RFC-0172 section 3b) of a pointer to an unsized
   existential: the evidence for each bound, and the hidden type's size, alignment and destructor. Dispatching a method
   and destroying the value (item 7) read it; no program names or reads it.
5. **Packing is a case of unsizing.** RFC-0172 section 5a gains a second case: `S` unsizes to an unsized
   `exists<T: B> Body` when there is a sized witness `C` such that `S` is exactly `Body` with `C` for `T`, `C` satisfies
   `B`, and the packing judgment of this RFC holds in full: the existential's own anchor holds the anchors of what it
   hides (RFC-0303 section 4), the opened anchors stay hidden, and a quantified anchor does not escape its call (section
   2's escape judgment). The metadata is built after the judgment holds: the evidence for `B` comes from `C`, and the
   size, alignment and drop glue from the whole packed body, so packing `.{ .state: C, .guard: Guard }` keeps `Guard`'s destructor. `Dyn<Shape>` from `Circle`, and
   `Dyn<Show>` from `[i64; 3]`: `let d: &Dyn<Shape> := &circle;`. When `Body` is not `T` and the witness is not
   determined by `S`, the packing is written explicitly (section 2). A sized existential, such as `exists<T: A> &T`, is
   not a target of unsizing: it is packed as a value. An unsized `S` does not unsize further: `[T]` does not become
   `Dyn<A>`, since its table would need a size.
6. **`Self` and sized-only methods.** `Dyn<A>` implements `A` by section 8 rule 6 because an aspect's `Self` starts
   without `Sized` (RFC-0172 section 2d). A sized-only method is not callable on an unsized `Self`, except that section
   8 rule 5 calls it through an owning pointer on the sized hidden value, and section 8 rule 5a calls a method returning
   `Self` and writes the sized result into the storage a placing constructor provides.
7. **Copying and destruction.** An unsized existential is not copied; a boxed object is cloned by section 8 rule 6a, and
   the `+ Copy` addition on objects and the earlier `Box::copy_of` are withdrawn (2026-12-29). An existential is destroyed as its
   hidden value is, through the table, and drop checking treats it as a type whose destruction is not known
   (`spec.ownership.borrow-checking.liveness.legality-2` clause 6). Dropping a `Box<Dyn<A>>` runs the destructor in the
   table before the storage is released (RFC-0289 section 6).
8. **Places.** `*p`, for a pointer `p` to an unsized existential, may be borrowed and reborrowed, which passes the table
   on, and opened (section 3). An `&var Dyn<A>` is an exclusive view of one hidden value, through which its methods may
   change it; it is not a slot, and the value cannot be replaced through it. Replacing a stored object goes through
   `&var Box<Dyn<A>>`, which is invariant in its target. The same holds for an `&var` of a callable object; an `&var` of
   a written function type keeps its slot meaning until RFC-0275 (section 9).
9. **Obligations.** Packing into an owning pointer moves ownership, and with it the payload's destructor and its
   `Discard` obligations. A borrowing conversion moves none, and the lender keeps them: `let view: &Dyn<Display> := &tx`
   leaves `tx` owned where it was. Linear payloads are RFC-0194's (section 4).
10. **Callables.** RFC-0172 section 5d's rule that unsizing never applies to a callable's parameters or result holds for
    callable objects too. Of RFC-0232's widening, forgetting a marker keeps the table (section 6), and upcasting
    the principal from `Call` to `CallMut` to `CallOnce` keeps it as well, since a callable's table holds an entry for
    each call form its principal allows, as Rust's vtable for `Fn` holds `call_mut` and `call_once`.
11. **Programs.** `dyn A` by value becomes `Box<Dyn<A>>` (section 8 rule 4, RFC-0289 section 6).
12. **Integration.** With this RFC, following section 10's audiences:
    - **The everyday chapter,** `declarations/aspects/dyn-aspect.md`, is rewritten around `Dyn<A>`: `&Dyn<A>`,
      `&var Dyn<A>`, `Box<Dyn<A>>` and `&var Box<Dyn<A>>`, coercion, calls through an object, and the upcasting of callables (section 6).
      `legality-1` and `legality-6` change: owned objects by value end with section 8, and `dyn` is respelled `Dyn<A>`
      across the spec. An `&var` of a callable object is a view, not a slot (item 8).
    - **A new library chapter,** `types/existentials.md`, holds the general type `exists<..>`, packing, opening,
      brands, sized existentials and hidden unsized types. It is introduced as the mechanism under `Dyn<A>`, and
      under the domains, arenas and `Private` of RFC-0290 and RFC-0291. The everyday chapter links to it and does not
      depend on it.
    - **`types/anchors.md`** gains RFC-0067 section 3 (opened anchors) as a library section, and the outlives rule over
      opened anchors (section 2).
    - **Checker rules** go where their subject is: variance with conversions, the escape judgment with packing,
      coherence with coherence.
    - **Written function types** keep the meaning of `spec.functions.callable-types` `legality-6` and `legality-10`
      until RFC-0275 (section 9).

    Until this RFC is integrated, RFC-0172's unsizing applies to `[T]` only.

## 10. Audiences

*(Added 2026-12-29, language owner: the three tiers of metel-core#2618.)* The rules of this RFC are for three readers.
The everyday programs of the usability audit (metel-docs-internal `reports/usability/`, 2026-12-29) need only the
first tier.

| Tier | Who needs it | Rules |
|---|---|---|
| **Programmer** | anyone using objects | `Dyn<A>` as the spelling (section 8 rule 4); `&Dyn<A>`, `&var Dyn<A>` and `Box<Dyn<A>>`, and their coercion sites (sections 6, 7, 8 rule 3); calls through an object, including consuming ones through a `Box` (section 8 rule 5) and `-> Self` ones whose result `Box::new` or another placing constructor places (rule 5a); cloning a boxed object when its aspect requires `Clone` (rule 6a); an `&var Dyn<A>` as a view and `&var Box<Dyn<A>>` as a slot (section 9a item 8); one aspect per object, a combination named as an aspect (section 1); `Dyn<A>` meeting a bound `S: A + ~Sized` (section 8 rule 6) |
| **Library author** | writers of `Private`, domains, arenas, GC heaps, typed handles | the type `exists<..> Body` and its equality (section 1); code generic over an object's aspect, `Dyn<A>` with `A: Object` (section 8 rule 4); brands as hidden parameters (section 1); written packing, `pack<C>` (section 2); opening and its rules 1 to 7 (section 3); `Copy` and `Clone` of existentials, and brands that forbid them (section 4); the two kinds of borrowed existential (section 5); sized existentials and their evidence (section 8 rule 1); the `~Sized` binder and hidden unsized types (section 9a items 2 and 3); RFC-0067 section 3 |
| **Checker** | met through an error | the escape judgment (section 2); an exclusive opening keeping its loan (section 3 rule 5); sizedness for every witness (section 8 rule 1); variance (section 6a); representation kept inside containers (section 6); coherence of the provided implementation (section 8 rule 6); metadata, packing as unsizing, destruction and obligations (section 8 rule 2, section 9a items 4, 5, 7, 9 and 10) |

A program in the ordinary-programs corpus (metel-core#2620) must not need a library-tier rule. A library-tier rule
that an everyday program comes to need is a sign that a library type is missing, not that the rule should move.

---

## Tests for the design

Each of these needs a clear answer before acceptance:

1. A list of shapes of different types.
2. A state and a function over it, used together after opening.
3. The function of one value applied to the state of another: rejected.
4. The hidden type in a result: rejected, and accepted when packed again.
5. A payload with a destructor, consumed after opening by value through a `Box`, and one dropped with the box: each
   destroyed once.
6. A callable object with `Call` and a marker; one whose hidden type lacks the marker is rejected when packed. A
   callable with a tracing aspect that declares methods is rejected in this release (section 1).
7. A `&var` borrow of a user callable passed where `&var Dyn<CallMut<..>>` is expected: a view, not a slot.
8. An existential that contains a borrow and would outlive the owner: rejected.
9. A brand opened through `&var` whose key outlives the opened binding, then a second opening: rejected (section 3,
   rule 5).
10. A `Copy` handle mentioning an opened brand packed into `Box<Dyn<A>>` for an `A` that requires `Clone`: rejected
    (section 4).
12. `List<Box<Dyn<Shape>>>` cloned, for `aspect Shape requires Clone`: each element cloned into a new box (section 8 rules
    5a and 6a); a `scaled(&self, k) -> Self` call through an object returns `Box<Dyn<Shape>>`.
11. `&Wrap<Box<Dyn<A + B>>>` to `&Wrap<Box<Dyn<A>>>` for a `Wrap` with a shared-writable field: rejected (section 6a).
    Kept for metel-core#2634: in this release `Dyn<A + B>` is itself an error (section 1).
13. A sized existential returned from a function with no `pack` written; `exists<T: Tag> i64` with no `pack`:
    rejected, asking for the witness; `pack<Red> 7` where the expected type gives the target, and with an ascription;
    a `pack` whose witness the value already gives: rejected as redundant; a `pack` with no expected type: rejected;
    two branches packing different witnesses to one expected type (section 2).

## Interactions

- **RFC-0303 (integrated 2026-12-25).** `spec.types.anchors.elision.legality-3` gives the own anchor of an aspect
  object or function type in a function type's result the union of what the parameters hold. Integrating this RFC
  extends it to every existential in that position, `Dyn<T>` included, as RFC-0303 section 3 says. It also states
  that opened anchors are never quantified, since no caller chooses them, and that packing into an existential with a
  quantified bound proves the bound for every anchor and keeps it universal
  (`spec.functions.callable-types.legality-16` and `-17`, `spec.ownership.borrow-checking.outlives.legality-3`).
- **RFC-0008, RFC-0266, RFC-0232.** Section 7. Their accepted rules stay until this RFC is accepted.
- **RFC-0252** (opaque types). An opaque type has one representation for the whole program, chosen by its module. An
  existential can have a different one in each value. Both check stated facts about a hidden type.
- **RFC-0275** (closure environments). The hidden type of a function value is its environment. It takes section 9's
  lowering of written function types (2026-12-29).
- **RFC-0237** (aspects as comptime values). `Dyn<A>` (section 8) takes an aspect or a sum of aspects as its argument;
  until RFC-0237, the lang key `dyn` gives the parameter that kind.
- **RFC-0172** (Sized and Unsized). Section 8: an existential that holds its hidden type by value is unsized, and its
  evidence is pointer metadata; packing is a case of RFC-0172's unsizing conversion. Section 8 rule 5a amends rule 1b:
  an unsized initializer is the one unsized value an expression may produce, and only a placing constructor takes it
  (2026-12-30). Section 9a holds the rules moved
  from RFC-0172 on 2026-12-26.
- **RFC-0289** (`Box`). An owned object is `Box<Dyn<A>>` (its section 6, option B); a slot is `&var Box<Dyn<A>>`.
- **RFC-0301** (owning references). `&own Dyn<A>`, an unsized handover with no allocation, is its own (2026-12-29).
- **RFC-0245** (effect rows). The effect row of a function type and of an existential's destruction are its own.
- **RFC-0194, RFC-0305.** Linear existentials and destruction rows are their own.
- **RFC-0232, RFC-0240.** Written function types keep their spelling and, in this RFC, their meaning (section 9).
- **RFC-0089, RFC-0147.** `Discard` and destruction.
- **RFC-0290.** Shared-writable positions (section 6a) and shared openings (section 3).
- **RFC-0067, RFC-0122.** Origins and loans of section 5; brands are RFC-0067's opened anchors (its section 3), which
  hold no loans and are the only anchors an existential may hide.
- **RFC-0291, RFC-0076.** Brands are hidden parameters of existentials (section 1); RFC-0291's freshness and scope rules
  are rules 1 and 2 of section 3.
- **RFC-0265, RFC-0270.** They need a method that is generic only over rows on a hidden value (question 5).

## Non-goals

Downcasts, reflection on a hidden type, implicit opening at any generic call, and inference of existential types.

## Alternatives considered

1. **Extend `dyn` aspect by aspect.** Consuming calls, upcasts, `Copy` and several aspects could each be added to `dyn`.
   Each addition needs the rules above, and hidden types shared by several fields would still be missing.
2. **Existentials only in the kernel.** `dyn` and function types would be explained by them, with no surface syntax. This
   is a possible first step, and it answers GAP-DECLARATIONS-008 without new syntax.
3. **Hidden parameters on declarations,** `struct Job hides<T: Send> { .. }`, as in Haskell and OCaml constructors. Every
   use needs a declaration, and type inference has less to do.

## Open questions

1. ~~Is there a surface form?~~ Answered 2026-12-21: the type `exists<..>`, with `Dyn<A>` as the std name of the common
   case (section 8).
2. ~~How is opening written?~~ Answered 2026-12-29 (language owner): an `open x as <T> v { .. }` block. Changed
   2026-12-30: the type-binder pattern `<T> p` of section 3 is the one form, in every construct that takes a pattern;
   RFC-0291's opening `let` is its shorthand for brands, and opening at `with` is RFC-0290's. Implicit opening at a
   call of a generic function is metel-core#2636.
3. ~~Can the hidden parameter be a row, a label or an aspect?~~ Answered 2026-12-29: types and brands only (section 1).
   An anchor that holds loans cannot be hidden, since a reference that borrows from an unknown place could not be
   checked.
4. ~~Can an aspect be implemented for an existential type?~~ Answered 2026-12-21: `Dyn<A>` implements `A` for aspects
   callable through evidence (section 8, rule 6).
5. ~~Which methods can be called through evidence?~~ Answered 2026-12-29: those of section 8 rule 5. A method with
   generic parameters of its own, rows included, is not, also on an opened value; one compiled entry for all rows is
   left to a later RFC (RFC-0265 and RFC-0270 need it).
6. ~~Negative bounds on a hidden type?~~ Answered 2026-12-29: not admitted; deferred to RFC-0276 (section 1).
7. ~~Does `exists<T: A> T` in a field always mean a pointer?~~ Answered 2026-12-21: it is unsized, so the author writes
   the pointer (`Box<Dyn<A>>`); inline storage for small values is a library type (RFC-0274 section 8 rule 8, option D).
8. ~~The parameter rule of section 9.~~ Answered 2026-12-29, and moved with section 9 to RFC-0275: only a function
   type written directly as a parameter's type is generic; a `Dyn<A>` parameter is a type, and a generic over an
   aspect is written `<T: A>`, one spelling. *Revised 2026-12-31 in RFC-0275 section 8 rule 1:* the whole type of a
   parameter or a result, after aliases are expanded, so an alias of a function type is generic too, and a result is
   an opaque type.
9. ~~Migration from `dyn`.~~ Answered 2026-12-29: no transition release and no tool, since no release precedes B1
   (section 8 rule 4).
10. ~~Methods with a pointer receiver, called through an object.~~ Deferred 2026-12-29 to its own RFC,
    metel-core#2612, with the proposal recorded there (a `DispatchFromDyn`-like marker). The spec allows only `self`,
    `&self` and `&var self`.
11. ~~**`Dyn<A>` implementing an aspect with `-> Self` methods**~~ Deferred 2026-12-30 (language owner) to
    metel-core#2633, with `Self` nested in a result and `Self` as a parameter. Earlier question (added 2026-12-29,
    section 8 rule 6): Today `Dyn<Shape>`
    does not implement `Shape` when `Shape requires Clone`, and the program splits the aspect. Should the provided
    implementation cover such an aspect, its rule 5a methods giving an initializer where the aspect says `Self`? That
    would make `Dyn<A>`'s implementation differ from the aspect's signature, which no written implementation may do.

## Decision

**Outcome:** Accepted 2026-12-30 (language owner) for v0.18.0, Existential types, in the batch confirmation (metel-docs#987). Integrated 2026-12-30 into types/existentials.md, declarations/aspects/dyn-aspect.md, types/anchors.md (with RFC-0067 section 3) and types/sized.md (metel-docs#988, #989; pin metel-core#2639). Revised 2027-01-02: packing is a conversion (metel-docs#996), and existentials with no evidence (metel-docs#999). Implementation: metel-core#2554, in Rewrite backlog.
