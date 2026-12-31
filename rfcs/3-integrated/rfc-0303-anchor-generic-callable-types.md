---
id: rfc-0303
title: "Anchor-Generic Callable Types"
date: '2026-12-22'
coverage:
  "1": { spec: "spec.functions.callable-types.legality-16" }
  "2": { spec: "spec.functions.callable-types.legality-15" }
  "3": { spec: "spec.types.anchors.elision.legality-3" }
  "4": { spec: "spec.ownership.borrow-checking.outlives.legality-3" }
  "5": { spec: "spec.functions.closures.legality-38" }
  "6": { spec: "spec.functions.callable-types.legality-18" }
  "7": { kind: untestable, reason: "Anchors are erased: that a quantified callable has the representation of the same callable without the quantifier is not observable by a program." }
  "8": { spec: "spec.functions.first-class-functions.legality-1" }
status: integrated
bucket: core
tracking: 'https://github.com/metel-lang/metel-core/issues/2582'
updated: '2026-12-24'
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/848'
impl_status: not-started
---

> **Opened 2026-12-22 (language owner, Memory model settlement).** The review of metel-docs#941 found that RFC-0242
> section 1a's projection, `fun map<U>(self, f: once fun<'s>(&var('s) T) -> &var('s) U)`, uses a callable type
> generic over an anchor, which no RFC defines, and the owner chose to take it out of the specification until one does.
> The same gap breaks every callback that takes a reference its callee lends, so this RFC also corrects RFC-0067's
> elision for function types.

> **Review, 2026-12-24 (language owner chose the resolutions).** A named function's type quantifies only the anchors no
> `where` bound mentions (section 5); a native lend's anchor is call-scoped, not opened, so its implied bounds hold
> (section 4, with RFC-0290 section 3); the grammar takes RFC-0307's optional result (section 8); associated types are
> read at a call's instance or through an equality bound (section 1); elision counts on the written signature (section
> 3); inference under the binder is scoped (sections 4 and 5); and conversions keep the callable's contract (section 6).

> **Status — accepted (2026-12-24).** Accepted by the language owner, 2026-12-24, after three bounded review rounds (metel-docs#955)

> **Status — integrated (2026-12-24).** Spec text landed in callable types, first-class functions, anchors, closures, borrow checking and dereference; the checker work is metel-core#848, with the rest of anchors
>
> **Revised 2026-12-31 (language owner, after integration): no methods as values.** Section 2's "a method used
> as a value" meant a function of an `extend` block, and its example, `Slot<'env>::echo`, takes no receiver. Since
> metel-core#2466 a type path to a method with a receiver is `T0003` (`spec.functions.associated-functions.legality-1`),
> so `spec.functions.first-class-functions.legality-11` now says "associated function" and drops the clause on a
> receiver's anchor, which described a case that cannot occur.

## Summary

A callable type may be generic over anchors. `fun<'s>(&var('s) T): &var('s) U` is a function that can be called with a
reference of any anchor, and returns a reference with the same one; each call chooses `'s`, as each call of a generic
function chooses its anchor parameters. The general form is an anchor-quantified aspect, `for<'s> Call<..>`, written in
a bound or an aspect object; `fun<'s>(..)` is its spelling for function types, as `fun(..)` is for `dyn Call<..>`.

Left-out anchors in a function type's own parameters are that function type's anchors, not the enclosing function's,
so the usual callback needs no annotation:

```metel
extend<T> List<T> {
    fun each(&self, f: var fun(&T): ()) {         // f: var fun<'s>(&('s) T): ()
        var g := f;                                 // a `var fun` is called through a place it can borrow exclusively
        for (i in 0..self.len()) { g(&self[i]); }   // lends an element for one call
    }
    fun sort_by(&var self, less: fun(&T, &T): boolean) { .. }
}

extend<'m, T> Guard<'m, T> {
    fun map<U>(self, f: once fun(&var T): &var U) -> MappedGuard<'m, T, U> { .. }   // f: once fun<'s>(&var('s) T): &var('s) U
}
```

Anchors are erased: an anchor-generic callable has one implementation and one representation, and nothing changes at
run time. Type parameters are not quantified; a callable generic over a type is an aspect with a generic method.

---

## Motivation

**A callee that lends its own storage cannot call the callback today.** RFC-0067 section 7, rule 2, makes each
left-out anchor in a parameter's type a fresh anchor parameter of the function. For `fun each(&self, f: var fun(&T): ())`
that anchor is a parameter of `each`, so the caller chooses it: `f` accepts references of that one anchor, which can be
any loan the caller has. `each` holds no such reference. The one it has, `&self[i]`, borrows from `self` for one
iteration, and nothing guarantees that this loan is the one the caller chose, so the call `f(&self[i])` is rejected by
RFC-0122 section 5. Writing the anchor does not help either: `fun each<'a>(&('a) self, f: fun(&('a) T): ())` lets `f`
keep the element past the call, and an exclusive version (`&var self`, `fun(&var('a) T)`) suspends `self` for as long
as `'a` lives, so a second element cannot be lent.

What the callee needs is a callback that works for **every** anchor: one that cannot keep the reference, since it does
not know how long the reference lives. Rust writes that `for<'a> Fn(&'a T)`, and elides it in its `Fn(&T)` sugar.

**The idiom is already in the integrated text.** RFC-0067 section 6 recommends "lending through a callback",
`fun with_first<R>(&self, f: once fun(&T): R) -> R`, for state behind a private domain, and RFC-0242 section 1a gives
guards a `map` projection. Neither works under rule 2 as written; both work with this RFC and need no change.

**The cost is lowest now.** Anchors are specified and not yet implemented (metel-core#848), so no program in use
changes. The integrated text does change: with `fun ignore(f: fun(&i64): ()) {}`, the call in
`fun forward<'a>(f: fun(&('a) i64): ()) { ignore(f); }` is accepted by the integrated rule, which lets `ignore`'s elided
anchor be `'a`, and rejected by this RFC, since a callable for one anchor is not one for every anchor. Integration
records the change (section 3); no anchor checker has shipped, so it reaches no checked program.

---

## Proposal

### 1. Anchor-quantified aspects

An aspect application in a bound or an aspect object may quantify anchors: `for<'s, 't> A<..>`. It holds for a type
when the type implements `A` at every choice of the quantified anchors.

```metel
fun apply<F>(f: F, xs: &List<String>) -> i64 where F: for<'s> Call<.{ .0: &('s) String }, i64> { .. }
let g: Box<dyn for<'s> Call<.{ .0: &('s) String }, i64>> := Box::new(|s: &String| -> i64 { s.len() });
```

- **Satisfied by an implementation generic over the anchor**, or by one that does not mention it.
  `extend<'s> Len: Call<.{ .0: &('s) String }, i64>` satisfies `for<'s> Call<.{ .0: &('s) String }, i64>`; an
  implementation for one fixed anchor does not.
- **One proof for every anchor.** The implementation is checked with each quantified anchor rigid: its `where` clauses
  and the well-formedness of its types must follow from the quantified signature's implied bounds and the facts in
  scope, never from a bound on the quantified anchor itself. An implementation that needs `where 's: 'a` holds only for
  those `'s`, so it does not satisfy `for<'s> ..`. Otherwise `struct Save<'cap, 'a> { slot: &var('cap) Option<&('a) i64> }`
  with `extend<'s, 'cap, 'a> Save<'cap, 'a>: CallOnce<.{ .0: &('s) i64 }, ()> where 's: 'a` could be called with a
  temporary and keep it. The same check is made when a bound is forwarded (`F: for<'s> A<..>` proving another such
  bound) and when a value is packed into `dyn` or `Dyn` with a quantified aspect.
- **Identity and coherence.** Two quantified applications are the same when they are equal up to renaming of their
  binders. Implementations are written for an aspect at its arguments (`extend<'s> T: A<'s>`), never for `for<'s> A<'s>`,
  and are matched by exact type identity; callable conversions (section 6) take no part in matching. For overlap
  (RFC-0228), a universal bound entails each of its instances: `extend<'a, F> Wrap<'a, F>: Tag where F: for<'s>
  Parse<'s>` and `extend<'a, F> Wrap<'a, F>: Tag where F: Parse<'a>` overlap, since a type with a generic `Parse`
  implementation satisfies both, and are rejected.
- **Using a quantified bound.** A method of the aspect called through `F: for<'s> Parse<'s>`, such as `f.parse(s)`,
  chooses `'s` for that call, as a call of a quantified callable does (section 4): from its arguments, and when no
  argument determines it, as for `f.make()` with `fun make(&self) -> Ticket<'s>` in `aspect Factory<'s>`, by ordinary
  inference from the uses of the result, as an anchor parameter of a generic call is inferred:
  `let t: Ticket<'a> := f.make();` chooses `'a`. An instance that inference leaves unresolved is an error, as an
  unresolved type argument is (RFC-0228 section 2); nothing is looked up in reverse through a projection, so an
  expected `F::Output` shared by several instances identifies none. This does not conflict with the occurrence rule below:
  `'s` is an argument of `Factory` and need not appear in `make`'s parameters. For the callable aspects, whose
  arguments are the parameter record, it must appear there. An associated type is read at the instance a
  call chooses: `f.parse(s)` has type `F::Output` at that `'s`. Outside a call it is named through an equality bound in
  the quantified application, `F: for<'s> Parse<'s, Output = O>`, whose `O` is chosen outside the quantifier and so
  cannot mention `'s` (section 4). No projection names an instance directly.
- **Only anchors are quantified.** `for<T> ..` is an error: a value generic over a type is an aspect with a generic
  method, and it would need a representation per instantiation.
- **A quantified anchor must appear in the aspect's arguments other than a result.** For the callable aspects, it must
  appear in the parameter record. One that appears only in the result would be chosen by no one and is an error, as in
  Rust (E0582).
- **Bounds are implied by well-formedness of the parameters, not written.** `for<'s> Call<.{ .0: &('s) &('a) T }, ..>`
  ranges over the anchors `'s` for which `&('s) &('a) T` is a type, that is those with `'a: 's`. No `where` is written on
  a quantifier. Only the parameters imply bounds: a result whose well-formedness needs a bound the parameters do not
  imply, as in `fun<'s>(&('s) T): &('a) &('s) T` (which needs `'s: 'a`), is an error at the type that asks for the
  anchor to be written, so the result never narrows what a caller may choose.

### 2. Function types

A function type may declare anchor parameters after `fun`, before its parameter list:

```metel
fun<'s>(&('s) T): &('s) U            // dyn for<'s> Call<.{ .0: &('s) T }, &('s) U>
once fun<'s>(&var('s) T): &var('s) U // dyn for<'s> CallOnce<.{ .0: &var('s) T }, &var('s) U>
```

The qualifiers keep their place (`once`, `var`, `copy`), and `fun<'s>(..)` elaborates as `fun(..)` does
(`spec.functions.callable-types.legality-1`), with the anchors quantified over the aspect.

### 3. Elision inside a function type

A function type is a signature, and its left-out anchors follow the rules of a signature (RFC-0067 section 7) at its
own level:

1. **In a function type's parameter types,** each left-out anchor is a fresh anchor of that function type, quantified
   by it, distinct from every other anchor it quantifies, written or left out (`fun<'s>(&('s) T, &U): &('s) V`
   quantifies `'s` and a fresh anchor for `&U`). A function type written inside a parameter type binds its own left-out
   anchors, not the enclosing function type. This replaces rule 2 for anchors inside a function type: rule 2 still gives the enclosing function a fresh
   anchor parameter for a left-out anchor in its own parameter types, outside any function type. Integration amends
   `spec.types.anchors.elision.legality-1`, which makes a left-out anchor in a parameter type a fresh anchor parameter
   of the enclosing function: it then reads "in a parameter type, outside any function type written in it". Without
   the amendment the integrated rule alone cannot type a lending callback such as RFC-0067 section 6's `with_first`.
2. **In a function type's result type,** a left-out anchor is the one anchor of its parameter types, when there is
   exactly one, counted as anchors and not as parameters. Otherwise it is an error that lists the anchors the result
   could borrow from, as rule 3: `fun(& &T): &T` has two and asks for one to be written. A function type has no
   receiver, so rule 3's receiver case does not apply. A function type in the result of another follows this rule at
   its own level: in `fun make(x: &i64, y: &i64) -> Box<fun(&i64): &i64>`, the inner `&i64` result borrows from the
   inner parameter. The count is made on the written signature, before any type parameter is substituted, and counts
   the anchors of the function type's own level: those written in its parameter types and those rule 1 gives them. A
   type parameter fixed outside the function type contributes none, whatever it is later instantiated with, so
   `fun(&var T): &var U` has one anchor in a `Guard<'m, &('a) i64>` as in any other. An anchor quantified by a function
   type nested in a parameter is bound there and not counted, but that nested callable's own anchor (rule 3) is an
   anchor of the outer level: in `fun(fun(&i64): ()): &i64`, the result borrows from what the callback captures. This count replaces RFC-0067
   section 7 rule 3 for every left-out anchor in a function type's result, of a reference or of a nominal type
   argument alike: `fun(T, &List<i64>): Iter<i64>` gives `Iter` the one anchor of `&List<i64>`. It does not replace rule 3a: the own anchor of an
   existential in the result, a `Box<Dyn<Show>>`, a `Box<dyn A>` or a nested callable, is still the union of what the
   parameters hold, what a type parameter such as `T` holds included, so `fun(T, &i64): Box<Dyn<Show>>` may return a
   value that borrows from either.
3. **The function value's own anchor,** what its captures borrow, is not one of these: it follows the position the
   function type is written in, rules 2, 3a and 4 of RFC-0067, unchanged. `f: fun(&T): ()` in a parameter list is a
   value whose captures borrow from a fresh anchor parameter of the enclosing function, and that accepts a reference
   of any anchor; in `make` above, the returned callable's captures may borrow from `x` and `y` (rule 3a's union).
   In a type alias, `type Callback := fun(&i64): ();`, the function value's own anchor is left to the position where
   the alias is used, as if it were written out there.

So `fun(&T): ()` is `fun<'s>(&('s) T): ()`, `fun(&var T): &var U` is `fun<'s>(&var('s) T): &var('s) U`, and
`fun(&T, &T): &T` is an error that asks for the anchor. A written anchor is never quantified: `fun(&('a) T): ()` takes
references of `'a`, an anchor of the enclosing declaration, as today.

The rule applies wherever a function type is written: a parameter, a result, a field, a `let`, a type argument, an
alias. Inside a written aspect application (`Call<.{ .0: &T }, ()>`) left-out anchors follow the enclosing position, as
for any other aspect; the quantification is implied only by the function-type spelling, whose purpose is callables.

### 4. Calls

A call of a value whose type quantifies anchors chooses them for that call, as a call of a generic function chooses its
anchor parameters (RFC-0122 section 5). The argument's loans fit the chosen anchor, and the result holds them, narrowed
as RFC-0122 section 4 says for a result whose anchor names a parameter.

**What is outside the quantifier is fixed before it is instantiated.** A type parameter or row written outside the
quantifier, such as `R` and `E` in `f: once fun(&T): R effects .{ E }`, is chosen for the whole call of the function
that takes `f`, not for each call of `f`, so it cannot mention a quantified anchor. `c.with(|p| p)` asks for an `R`
equal to `&('s) T` for every `'s`, and is rejected as not general enough (Rust's E0582), whatever the caller of `f`
then instantiates `'s` with. A native caller, such as RFC-0290's `with`, instantiates it as any caller does; what it
passes is its own rule (RFC-0290 section 3).

**An instance must meet the quantifier's implied bounds.** The caller proves them for the anchor it chooses. A native
caller may instead create a **call-scoped anchor** for its own duration, as `with` does for its lend. It is fresh: it
equals only itself and is rigid under the quantifier, so nothing chosen outside the call can name it. It is not an
opened anchor (RFC-0067 section 3), which holds no loans: every anchor live for the whole call, the callee's parameter
anchors included, outlives it, and their loans may flow into it. So for `c: Cell<'d, &('a) String>` with `'a` holding
a loan of a local, `c.with(|p| *p)` instantiates `'s` with the lend's anchor, `'a: 'lend` holds, and the closure copies
out the `&('a) String`: `R` is `&('a) String`, which does not mention the quantified anchor. What keeps the lent
reference in the call is that `R`, `E` and every capture are fixed outside the quantifier, not an absence of loans.
A call-scoped anchor is an identity in origins, as an opened anchor is (RFC-0067 section 8): an origin that holds it
keeps it through every reborrow, union, capture and packing, beside any loans and any opened anchor such as `'d` the
value also needs. So `c.with(|p| { let q := &*p; Box::new([q] || q.len()) })` is rejected as the direct capture is:
`q`'s origin holds `'lend`, the box's anchor then holds it, and `R` cannot. It differs from an opened anchor only in
what may flow into it, never in what it lets out. A continuation captured inside the call holds it the same way
(RFC-0290 section 3, rule 4).

**A quantified anchor never leaves through inference or erasure.** This is a rule of scope. Inference under the
binder may use the rigid anchor: in a closure body, `let q := keep(p);` instantiates `keep`'s `X` with `&('s) i64`,
since that call and `q` are under the binder. What is chosen outside the quantifier may not mention it: `R` or `E`, a
type parameter of a call outside the closure that the closure's result flows into, the type of a capture or of a
variable declared outside the closure, and stored state.
Packing keeps the anchors of what it hides (RFC-0067 section 3, RFC-0274 section 2), so a packed closure that captures
`p` has the quantified anchor in its own anchor. With `fun keep<X>(x: X) -> X`, `c.with(|p| keep(Box::new([p] || p.len())))`
needs `R = Box<fun(): i64>` whose own anchor holds `'s`, and is rejected, through `dyn` and `Dyn` alike. A quantified
callable may return a closure that captures its argument when its result type names the anchor:
`fun(&String): Box<fun(): i64>` gives the returned callable's own anchor the parameter's (section 3, rule 3), so it is
the instantiated origin at each call.

**Rows under the binder.** An `effects` clause is part of the function type and under its binder: an entry written in
it may mention a quantified anchor, as RFC-0290's `once fun<'d>(Domain<'d>): R effects .{ Mutate<'d>, E }` does, and
is checked after substitution and the expansion of RFC-0245 rule 7a. `R`, `E`, and the row parameter that rule 4b gives
an unwritten row, are outside it and fixed.

```metel
extend<'m, T> Guard<'m, T> {
    fun map<U>(self, f: once fun(&var T): &var U) -> MappedGuard<'m, T, U>;   // a trusted std primitive
}
```

`f` is called at the loan of `*self`, and its result holds that loan. Moving `self` into the mapped guard while the
result is live would conflict with the reborrow, so `map` is not written in checked Metel: it is a std primitive whose
body is trusted, with RFC-0242 section 5's obligations. The mapped guard keeps the lock and the target together, gives
access to the target only through itself, and releases the lock exactly once. This RFC gives the signature its meaning;
the body is the trusted part.

### 5. Closures

A closure literal has a written function type (`spec.functions.callable-types.legality-4`), so section 3 applies to its
written parameter types:

- **With an expected type that quantifies anchors**, the expected type gives an unannotated literal its signature, and
  the body treats the quantified anchors as universal, as a function body treats its anchor parameters: it may assume
  only that the reference is valid for the call.
- **Without one**, a reference type written in a parameter is quantified by section 3, and an unwritten result that
  carries an anchor follows rule 2: `let id := |p: &i64| { p };` is `fun<'s>(&('s) i64): &('s) i64`.
- **A parameter whose reference type is inferred only from the body** is not quantified: it gets one anchor that the
  literal's uses fix, as `spec.functions.closures.legality-26` fixes an unresolved type.
- **A named function used as a value** has its own type (RFC-0275 section 3), quantified over the anchor parameters that
  appear in its parameters and that no declared bound mentions, Rust's late-bound lifetimes. The declared bounds are
  all of them after normalization (RFC-0040 section 3, RFC-0228 section 2): inline ones (`T: Save<'s>`), `where`
  clauses (`'s: 'a`, `T: 's`), and those of an enclosing `extend`. An anchor parameter that a declared bound mentions,
  or that appears only in the result, is fixed where the function is named, as a type
  parameter is, and the bound is checked there, so no bound is lost: `fun save<'s, 'a, 'b>(p: &('s) i64, slot:
  &var('b) Option<&('a) i64>) where 's: 'a` named as a value is `fun<'b>(&('x) i64, &var('b) Option<&('y) i64>): ()`
  for anchors `'x: 'y` chosen at the naming, and does not convert to `fun<'s, 'a, 'b>(..)`. Bounds implied by the
  parameter types are not declared bounds and fix nothing.
- **An associated function used as a value** *("a method used as a value" before the 2026-12-31 revision)* follows
  the same rule after its owner is fixed. Naming `Slot<'env>::echo` fixes the
  enclosing type's anchors (`'env`), or the selected aspect instance's for an aspect method named as a value (RFC-0228
  section 3.4). The function's own anchors are then classified
  as above, and the quantified signature's result must be well-formed from the parameters' implied bounds (section 1):
  `fun echo<'s>(p: &('s) i64) -> &('env) &('s) i64 where 's: 'env` declares the bound its result needs, which no
  parameter implies, so `'s` is fixed at the naming, and the naming proves `'s: 'env` for the anchor it fixes, as a
  direct call proves it for the anchor it chooses. A declaration whose types need a bound it does not declare is an
  error at the declaration, as today. The quantified type converts to a quantified function type as
  a quantified callable does (section 6). `spec.functions.first-class-functions.legality-2` concerns type parameters,
  which are never quantified.
- **Written annotations are checked against the expected signature.** With an expected type that quantifies anchors, a
  parameter annotation is checked with the anchors rigid: `|p: &i64|` matches `fun(&i64): ()`, and `|p: &('a) i64|`
  does not. This holds for a braceless body, `|p| p` (RFC-0306), and for a closure returned by a `:=` body.

Storing the argument into a capture is then an outlives error (RFC-0122 section 5):

```metel
var seen: List<&String> := List::new();
names.each([&var seen] |s: &String| { seen.push(s); });     // `each` takes a `var fun`, so the capture may write
// error: `s` may borrow for this call only, and `seen` outlives it
//   help: collect owned values, `seen.push(s.clone())`, or name the anchor in `each`'s signature
```

A closure that should keep its argument is passed where the anchor is named:
`fun each_kept<'a>(&('a) self, f: fun(&('a) T): ())`.

### 6. Conversions

A quantified type converts to each of its instances: a `fun(&T): U` is usable where `fun(&('a) T): U` is expected,
for any `'a` that meets its implied bounds (section 4), since it accepts that anchor among all others. The reverse is
rejected. Nested callables convert by the position rules of `spec.functions.callable-types.legality-8`, with
instantiation as one more step at each position, so the direction reverses where a callable is a parameter:
`fun(fun(&('a) T): ()): ()` converts to `fun(fun(&T): ()): ()`, since a callee that accepts a callback for `'a`
accepts one for every anchor. A callable in an `&var` slot is invariant: through a specialized view, a caller could
store a fixed callable where a universal one is expected. Qualifier widening (`spec.functions.callable-types.legality-6`)
composes with instantiation in either order. Instantiating quantified anchors is a check, not a change of
representation, since anchors are erased. The other steps of a composed conversion are unchanged: widening and the
nested conversions of `spec.functions.callable-types.legality-8` may call through an adapter, and a conversion keeps
the value's contract. The environment's loans stay live until the converted value's last use or drop, so a `var
fun(&i64)` capturing `[&var state]` specialized to `once fun(&('a) i64)` keeps `state` borrowed. A packing checks the
value's row (RFC-0245) and destruction effects (RFC-0305) as any packing does, and a projected destructor (RFC-0147
section 5) counts the free anchors of the selected fields' types, never the placeholders a call binds.

### 7. Erasure and implementation

Anchors are compile-time only: an anchor is a set of loans the checker reasons about (RFC-0067 section 8), and no value carries one. So an anchor-quantified callable has the representation
of the same callable without the quantifier, and calling it is the same call. The cost is in the checker:
instantiating quantified anchors at a call, treating them as universal in a closure body, and checking an
implementation against a quantified bound, the same operations it performs for a generic function's anchor
parameters.

### 8. Grammar

```text
FunType           → FunTypeQualifier* "fun" AnchorParams? "(" TypeList? ")" ( ":" Type )?
AnchorParams      → "<" ANCHOR ( "," ANCHOR )* ">"
QuantifiedAspect  → "for" AnchorParams AspectApplication
Bound             → QuantifiedAspect | ...
AspectObject      → "dyn" ( QuantifiedAspect | AspectApplication ) ( "+" ... )*
```

The result follows RFC-0307: a `:` after the parameter list always begins it, an omitted one is `()`, and the retired
`fun(..) -> R` is still diagnosed before the optional result is read. `fun<` cannot begin anything else in a type
position, and `for<` cannot begin a bound today, so neither form makes an existing program ambiguous. The anchor list is
a delimited span for RFC-0306's token rules, and nests inside a turbofish: in `use_it::<Box<fun<'s>(&('s) i64)>>(cb)`
the inner list belongs to the type and the outer `::<..>` to the call. A function declaration's own generic parameters (`fun name<..>`) are unaffected.

---

## Prior art

- **Rust** has higher-ranked trait bounds, `for<'a> Fn(&'a T) -> &'a U`, and elides them in the `Fn` sugar by the same
  rules as a function signature, which is section 3 here. It restricts quantification to lifetimes in stable code and
  rejects a bound lifetime that the input types cannot determine (E0582); section 4's `c.with(|p| p)` is rejected for a
  different reason, that an `R` chosen outside the quantifier would depend on it. Its pain points are closure literals whose
  higher-ranked type must be inferred without an expected type; section 5 avoids inference by applying section 3 to a
  literal's written parameter types.
- **Swift** has no named lifetimes. `@escaping` decides whether the closure itself may outlive the call, not what it
  may keep of its arguments; a stored closure can still be given short-lived references. Section 5's guarantee is about
  the arguments, which Swift does not state.
- **Mojo**'s documented `map` example writes a borrowing callback with an origin of the enclosing function, the shape
  this RFC replaces for lending callbacks.

---

## Interactions

- **RFC-0067.** Section 7's rules 2 and 3 now apply at the level of each function type as well as of each function
  (section 3). Its "lending through a callback" idiom works as written. Section 5's long form of a function type is
  `exists<F: for<'s> Call<..> where F: 'a> F`.
- **RFC-0122.** A call through an anchor-quantified callable is checked as a call of a function with anchor parameters
  (sections 4 and 5); a closure body checked against one treats the anchors as universal.
- **RFC-0242.** Section 1a's `map` is written `f: once fun(&var T): &var U`; this RFC gives that callback its type.
  The guard API itself, `Mutex`'s `map` and `MappedGuard` with the obligations of its trusted body (section 4), is not
  specified here: it is RFC-0003's open question 6. Integration (2026-12-25) states no rule for `map` in the spec.
- **Parts that wait for other RFCs.** Integration (2026-12-25) left out of the spec what needs a feature the spec does
  not have yet, and recorded each in the owning RFC's Interactions: the call-scoped anchor of a native lend (section 4)
  in RFC-0290, effect rows under the binder (sections 4 to 6) in RFC-0245, destruction effects through a conversion
  (section 6) in RFC-0305, and `Dyn<T>` in elision (section 3) in RFC-0274.
- **RFC-0232, RFC-0161.** The callable aspects are unchanged; `fun<'s>(..)` elaborates over them as `fun(..)` does.
- **RFC-0269.** A result determined by the arguments is determined at each choice of the quantified anchors.
- **RFC-0290.** Section 3's lend is a call-scoped anchor (section 4), not an opened one, so a payload that borrows can be
  read in a lend.
- **RFC-0274.** An aspect object with a quantified aspect is an existential whose bound is quantified; opened anchors
  are not quantified, since they are not chosen by a caller.
- **What it is checked against.** This RFC is stated against the integrated texts: under RFC-0232, a written function
  type in a parameter is an erased callable. RFC-0274 section 9 (under review) would make it generic over an
  environment; the quantification carries over unchanged, as a bound `F: for<'s> Call<..>` on that parameter. RFC-0275
  and RFC-0290 (under review) and RFC-0245 and RFC-0269 (drafts) use it as stated here when they are integrated.

---

## Alternatives considered

- **Keep rule 2 and write `fun<'s>` every time.** Every callback that takes a reference would need the annotation, and
  the elided form would mean something a callback almost never wants: a reference chosen by the caller of the
  enclosing function, which the callee does not have.
- **Rust's `for<'s> fun(..)` for function types too.** One spelling per construct: a function type is a signature, and
  a signature's generic parameters follow `fun`, as in `fun name<..>(..)`. `for<..>` is kept for the general form,
  where there is no `fun` to attach to.
- **Quantify type parameters as well.** That is rank-N polymorphism over types: an erased callable would need a
  representation for every instantiation, or dictionary passing, and inference becomes undecidable in general. A
  generic method on an aspect covers the use.
- **Infer the quantification from the body.** Whether a callable keeps its argument would then be visible in its
  callers' signatures and change when the body changes, which RFC-0067 rules out for anchors.

---

## Open questions

1. ~~**The `for` keyword in bounds.**~~ Decided 2026-12-23 (language owner): `for`, as Rust writes it. A bound never
   stands where a loop can, so the two uses do not meet.
2. ~~**Quantified anchors in a bound on a type parameter's own aspects.**~~ Answered 2026-12-23 (acceptance review):
   section 1 states the proof for every anchor, identity up to renaming, coherence, method calls and projections
   through a quantified bound; RFC-0228's declarations need nothing more.

---

## Decision

**Outcome:** *(pending)*
