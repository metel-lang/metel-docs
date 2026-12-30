---
id: rfc-0315
title: "Anchor Families"
date: '2026-12-27'
status: draft
updated: '2026-12-27'
bucket: core
tracking: 'https://github.com/metel-lang/metel-core/issues/2624'
---

> **Draft (2026-12-27).** Nothing here is accepted or implemented. Syntax not already in the spec is illustrative.

## Summary

A type parameter may stand for a type with one anchor left open. The declaration takes the type without the anchor, and
supplies the anchor itself where it uses the parameter:

```metel
struct Ring<'g> { head: Cell<'g, Option<Gc<'g, Node<'g>>>> }

extend<R<'_>> GcHeap<R> { .. }       // R is a family: R<'g> is a type for every anchor 'g
type Heap := GcHeap<Ring>;           // Ring, with its anchor left open
```

RFC-0139 (`GcHeap<Ring>`, `Stashed<Node>`) and RFC-0290 (`Private<Memo>`) already rely on this and call it a convention.
Neither says what may be passed, when two such arguments are equal, how one is inferred, or what a bound on every instance
means. This RFC gives those rules.

A family is a function from one anchor to a type and nothing more. It is not a type constructor over types: `F<A>` with a
parameter `F` stays an error.

---

## Motivation

1. **Two RFCs need it and neither defines it.** RFC-0139 section 1 writes `once fun<'g>(Domain<'g>) -> R<'g>` for a plain
   parameter `R`, then says "no higher-kinded parameter is written". RFC-0290 section 6b, rule 5, describes "a type
   constructor over one brand given as an argument", and its open question 9 asks whether that is an alias or a real
   constructor. RFC-0304 section 6 adds a third user, `Private`'s `view`. No rule of the spec or of RFC-0067 says what applying
   a type parameter to an anchor means.
2. **The pattern has one shape.** Long-lived state is stored with its anchor hidden, and each entry sees it at a fresh
   anchor: a collected heap's root, a stashed handle, a private mutation domain. The container must name the state's type
   at an anchor that does not exist where the container's type is written.
3. **The unanswered questions decide programs.** Is `Private<Pair>` legal when `Pair` has two anchors? Is `Private<&String>`?
   Which `S` does `m.stash(n)` choose? Does `Private<S>` implement `Send`, when `Send` must hold for a brand that has no
   name outside?
4. **Library authors will want it.** A type like `Private` or `Stashed` should be writable outside std. If only std's types
   follow the convention, it becomes special treatment of a list of names.

---

## 1. Declaring and applying a family parameter

**1a. Declaration.** `R<'_>` in a generic parameter list declares a **family parameter**. `'_` marks the open anchor and
has no name.

```metel
struct Private<S<'_>> { state: exists<'d> S<'d>, busy: Flag }     // illustrative

extend<S<'_>> Private<S> {
    fun new(f: once fun<'d>(Domain<'d>): S<'d> effects .{ Write<'d> }) -> Private<S>;
    fun enter<R, ..E>(&self, f: once fun<'d>(&S<'d>, &Entered<'d>): R effects .{ Mutate<'d>, E }) -> R effects .{ .Private, E };
}
```

It may appear wherever a type parameter may: on functions, methods, structs, enums, aspects, `extend` blocks and type
aliases. It is written among the type parameters, after the anchor parameters.

**1b. Application.** `R<'g>` with an anchor `'g` in scope, or `R<'(list)>` with an anchor list, is a type. A family is used
only applied, or as an argument for another family parameter (`Stashed<R>`). A bare `R` where a type is expected is an
error that asks for the anchor, and `T<'g>` with an ordinary parameter `T` is an error that suggests declaring `T<'_>`.

**1c. One anchor.** A family has exactly one open anchor. `R<'_, '_>` and a family that takes a family are errors
(open question 1).

---

## 2. Family arguments

**2a. What a family is.** A family argument is a type in which one anchor is left open. Written `[x] T` in this RFC only,
it stands for `T` with `x` open; `[x] T` applied to `'g` is `T` with `'g` in place of `x`. There is no syntax for `[x] T`:
a type alias with an anchor parameter names one.

**2b. How one is written.** In the position of a family parameter:

| Written | Family | Use |
|---|---|---|
| `Ring`, a struct, enum or alias that declares exactly one anchor parameter; `Table<i64>`, where `Table<'g, T>` does | `[x] Ring<x>`, `[x] Table<x, i64>` | the short form |
| `Pair<'a, '_>`, `List<Gc<'_, i64>>`, `T::Item<'_>` (RFC-0316) | `[x] Pair<'a, x>`, `[x] List<Gc<x, i64>>`, `[x] T::Item<x>` | `'_` marks the open anchor, once, anywhere in the type |
| `R`, a family parameter in scope | `R` itself | forwarding |
| `String`, `List<i64>`, a type parameter `T` | `[x] String` | a **constant** family, which ignores its anchor |

```metel
type Edge<'g> := Pair<Gc<'g, Node<'g>>, Gc<'g, Node<'g>>>;
let s: Stashed<Edge> := ..;          // several uses of the open anchor: through an alias
```

**2c. Everything else is written out.** Any other left-out anchor in a family argument is an error; no elision rule
fills it. So these are errors, each with the forms that would be accepted:

- `Private<Pair>`, where `Pair` declares two anchors: "write `Pair<'a, '_>` or `Pair<'_, 'a>`".
- `Private<List<Memo>>`: "write `List<Memo<'_>>`". Only the outermost name may leave its anchor open in silence.
- `Private<&String>`: "write `&('a) String`". Without this rule, `&String` could mean a borrow of the hidden anchor, of
  nothing, or of the enclosing scope. `Ref<String>` is the same type and the same error.
- `Private<Dyn<Show>>`: the object's own anchor is written as its long form requires (RFC-0067 section 5).

Anchors that a function type quantifies itself (RFC-0303) are bound there and are not left out.

**2d. `'_` twice is an error.** Two marks could mean one anchor or two. As with RFC-0314's `_`, each mark is its own
opening, and a family has one. An alias says "the same anchor twice".

**2e. `'_` has no other use.** Outside a family parameter's declaration and a family argument it is an error. In particular
it is not a spelling of a left-out anchor in an ordinary position.

**2f. A family is not a packed type.** `Private<exists<'d> Memo<'d>>` is not `Private<Memo>`. Its argument is an ordinary
type that mentions no anchor, so it is a constant family, and the state would be a package inside a package.
RFC-0290 writes the two as equal; only `Private<Memo>` is meant (see Interactions).

---

## 3. Well-formedness

**3a. At every anchor, without help.** A family argument must be a well-formed type for a **rigid** open anchor, with no fact
assumed about it. This is the check RFC-0303 section 1 makes for a quantified bound.

```metel
struct View<'v, 'a> where 'a: 'v { r: &('v) &('a) i64 }

Private<View<'_, 'a>>                // error: needs 'a to outlive every anchor
Private<Memo>                        // fine: Memo<'d> asks nothing of 'd
```

`&('_) T` is a family for `T := i64` and not for a type parameter `T`: `&('v) T` is a type only where `T: 'v`. This keeps
lending iterators out (section 9). Unlike a function type, a family has no parameters from which such a bound could be
implied, and an application in a body would have to prove a fact its reader cannot see.

**3b. Applications need no proof.** By 3a, `R<'g>` is well formed for every `'g`, so a generic body may write it freely.

**3c. Default bounds.** `R<'_>` has the default bounds of a type parameter (`Sized`, and RFC-0308's `Move`), each for every
anchor. `~` suppresses one as it does there.

**3d. Anchors a family mentions.** The anchors of a family other than the open one, `'a` in `Pair<'a, '_>`, are free anchors
of every type the family is an argument of. `Private<Pair<'a, '_>>` keeps the loans of `'a` live, by RFC-0067 section 8. The
open anchor is bound, stands for no loans, and does not count.

---

## 4. Equality and variance

**4a. Equality.** Two families are equal when their bodies are equal at one rigid anchor, after aliases are expanded. So
`Ring`, `Ring<'_>` and `type A<'g> := Ring<'g>;`'s `A` are one family, and `R` is equal to `[x] R<x>`.

This is decidable by substitution and comparison. An application of a known family always reduces, and a family contains no
other family's application waiting for an argument, so there is no computation in types.

**4b. Invariance.** A type is invariant in a family argument: `Private<Pair<'long, '_>>` is not a
`Private<Pair<'short, '_>>`. An abstract `R<'g>` is invariant in `'g`. A relation between families, "at every anchor a
subtype", could be added later and would only allow more programs.

**4c. No injectivity.** `R<'a>` and `R<'b>` being equal does not show that `'a` and `'b` are, since `R` may be constant.

---

## 5. Inference

A family parameter is solved in one of two ways.

**5a. Directly.** An argument whose type has the family as an argument gives it: `m.fetch(&s)` with `s: Stashed<Node>`
gives `S := Node`. A written argument does the same. This is tried first.

**5b. From an application.** A parameter type `R<'g>` met by a type `T` gives `R := [x] T'`, where `T'` is `T` with **every**
occurrence of `'g` replaced by `x`. This needs `'g` to be rigid where the call is checked: quantified by a function type or a
`for`, opened, or an anchor parameter of the enclosing declaration.

```metel
GcHeap::new(|d| Ring(head = Cell::new(Option::None)))     // result Ring<'g>, for the callback's 'g: R := Ring
m.stash(n)                                                // n: Gc<'m, Node<'m>>: S := Node
m.stash(name)                                             // name: Gc<'m, String>: S := String, a constant family
```

**5c. When the answer is the only one.** In `new`, `'g` is quantified inside `R`'s scope, so `R` cannot mention it (RFC-0303
section 4). Replacing every occurrence is then the only solution, and inference loses nothing.

**5d. When it is a choice.** In `stash`, `'m` is in scope at the call, so `Gc<'m, Node<'m>>` also fits the constant family
`[x] Node<'m>`. The rule takes `Node`. That is the useful answer: a constant family that mentions `'m` gives a `Stashed` that
cannot leave the block, which is the only reason to stash. The other family can be written.

**5e. When it is not determined.** If `'g` is an ordinary anchor that the borrow checker would infer, the occurrences to
replace are not known, and the call is an error that asks for the family to be written, `f::<Holder>(..)`. If two parameters
give different families, the call is an error too, even where a third family would fit both. Inference does not search.

---

## 6. Bounds

**6a. On one instance.** `where S<'g>: Trace<'g>` with `'g` in scope is an ordinary bound on an ordinary type.

**6b. On every instance.** `for<'g> R<'g>: A` holds when `R<'g>` implements `A` for a rigid `'g`. RFC-0303 section 1 quantifies
the arguments of an aspect; here the quantified anchor may also appear in the type that is bounded. Its rules carry over:
one proof for every anchor, and no bound assumed on the quantified anchor. One is widened: a quantified anchor
must appear in the aspect's arguments **or in the bounded type**.

```metel
where for<'g> R<'g>: Trace<'g> + 'g        // RFC-0139: traceable by its own heap, and holds no loans
extend<S<'_>> Private<S>: Send where for<'d> S<'d>: Send;
```

The second line is RFC-0290 section 6a's "`Send` when `S<'d>`, with the brand set aside, is `Send`".

**6c. What `for<'g> R<'g>: 'g` says.** An opened anchor holds no loans (RFC-0067 section 3, rule 2), so at an opened `'g` the
bound says that `R<'g>` holds no loans and mentions no other opened anchor. `Pair<'(names), '_>` fails it. A constant family
passes when its type mentions no anchor.

**6d. Using one.** A method called on an `R<'h>` uses the quantified bound at `'h`. A hypothesis `for<'g> R<'g>: A<'g>` is
matched by its bounded type, so nothing is searched for.

**6e. Without a bound, nothing is known.** `R<'g>` has the ownership class of an unbounded type parameter. It is `Copy`, `Clone`,
`Discard` or `Send` only where a bound says so.

**6f. Aspects are not implemented for families.** `extend Ring: Functor` has no meaning; `for<'g> R<'g>: A` is a bound on
types. RFC-0242 section 1a met this question first: a written `reborrow` method "would need the same type with a shorter
anchor in its signature, which aspects cannot name". It chose markers that the compiler checks (decided 2026-12-22, its open
question 5), and "aspects over a type with its anchor left out" were the alternative it set aside. This RFC keeps that
decision. In an `extend` header, a family parameter must appear as a direct argument, as in `extend<S<'_>> Private<S>`. One that
is only applied, as in `extend<'g, R<'_>> R<'g>: Tag`, would match every type, and is an error. Two headers
overlap by RFC-0228's rules with families compared by 4a: `Private<Ring>` and `Private<Memo>` do not overlap.

---

## 7. Hiding and reopening

Families add no way to hide or open an anchor. RFC-0067 section 3 and RFC-0274 govern both.

- **Hiding.** `exists<'d> S<'d>` is the existential RFC-0274 section 1 already allows, over an application. Only the function
  that minted or opened the anchor may pack it.
- **Opening** gives `S<'e>` for a fresh `'e`. What a bound says for every anchor holds at `'e`.
- **Nothing leaks through the family.** `S` is chosen outside the anchor's scope, so it cannot mention the anchor. A callback
  cannot smuggle its `'d` out in the type `Private<S>`.
- **Re-instantiating.** RFC-0139's `fetch` takes a value stored at one block's anchor and returns it at another's. The type
  system does not allow that by itself: it is an unsafe step in std, justified by the heap. What this RFC guarantees to
  such code is 8a.

---

## 8. Representation and checking

**8a. One representation.** Anchors are erased, and 3a and 6b check a family once for a rigid anchor. So `R<'a>` and `R<'b>`
have the same layout, the same implementations and the same destruction. Unsafe code may rely on it.

**8b. Compilation.** Generic code over a family is compiled as generic code over a type is. At run time a family argument is
its body with the anchor erased.

**8c. In the kernel.** RFC-0241's Core needs type variables of two kinds, a type and a function from an anchor to a type, with
4a as their equality. Elaboration writes every family argument in the form `[x] T`.

**8d. Order of checking.** 5b compares anchors while types are inferred, which today's design leaves to the borrow checker. The
rigidity condition limits this to anchors that are known without solving loans (open question 2).

---

## 9. What this does not cover

- **Families over types**, `F<A>` with a parameter `F`, and so `Functor` or `Monad`. They need inference that chooses which
  parameter of `Result<T, E>` is open, and ownership classes that depend on both `F` and `A`. An anchor has neither problem:
  it is erased and has no class. `F<A>` stays an error, and nothing here prevents adding it.
- **Associated types with parameters**, `type Item<'a>;` or `type Of<B>;`. RFC-0316 proposes them. Lending
  iterators belong there, because their bound `Self: 'a` narrows the anchors.
- **Families over rows or effects.** No use is known.

---

## Prior art

- **`gc-arena`** (Rust) has the same need for its arena's root. It has a trait `Rootable<'a>` with an associated type
  `Root`, and a macro, `Rootable![MyRoot<'_>]`, that builds an implementing type from a trait object. The macro replaces
  every elided lifetime with the branding one. RFC-0139 is modelled on this crate.
- **`yoke`** (Rust, ICU4X) stands for a family by its `'static` instance: `Yokeable<'a>` is an unsafe trait implemented on
  `Cow<'static, T>` with `Output = Cow<'a, T>`. Its documentation calls this "a stand-in for the HKT `Self<'_>`: lifetime ->
  type".
- **Rust RFC 1598** (generic associated types) notes that unrestricted parameters over type constructors "present serious
  problems for type inference", and lists restrictions close to 1b: every argument applied. It leaves such parameters out.

Both libraries encode in traits what section 1 writes directly. Both encodings need `for<'a>` bounds on the trait, and
`yoke` needs unsafe implementations or a derive.

---

## Interactions

If this RFC is accepted, the following texts change. None has been edited with this draft.

- **RFC-0139 (garbage-collected heaps, draft).** `extend<R> GcHeap<R>`, `extend<R, 'g> Mutation<R, 'g>`, `stash<S>` and
  `fetch<S>` declare `R<'_>` and `S<'_>`. "No higher-kinded parameter is written" becomes a reference to this RFC. "A type
  that mentions no anchor is its own family" is 2b's constant family. `Mutation<R, 'g>` also declares its anchor after its
  type parameter, which `spec.types.anchors.anchor-lists.legality-3` does not allow.
- **RFC-0290 (shared mutation, under review).** `Private<S>` declares `S<'_>`. Section 6b, rule 5, becomes a reference to
  section 2 here, and stops equating `Private<Memo>` with `Private<exists<'d> Memo<'d>>` (2f), also in section 6a's example.
  This answers the second part of its open question 9: a parameter over a brand, not an alias.
- **RFC-0304 (loans of cell content, draft).** Section 6's `extend<S> Private<S>` declares `S<'_>`.
- **RFC-0067 (anchors, integrated).** The rule that a type's anchor arguments are all written or all left out stands:
  `Pair<'a, '_>` writes both. A family position is one more place that fixes what a left-out anchor means.
- **RFC-0303 (anchor-generic callables, integrated).** Its occurrence rule is widened by 6b. Its rule that what is outside a
  quantifier is fixed first is what makes 5c exact.
- **RFC-0242 (library-defined references, integrated).** Unchanged. 6f keeps its decision against aspects over a type with its
  anchor left out.
- **RFC-0316 (generic associated types, draft).** Its quantified bounds use 6b. A projection with one anchor open,
  `T::Item<'_>`, is a family argument when 3a holds for it.
- **RFC-0274 (existentials).** `exists<'d> S<'d>` needs no new rule.
- **RFC-0291 (opening at `let`).** `with m := heap.mutate();` opens the anchor that `R<'m>` is then applied to.
- **RFC-0228 (coherence).** Overlap compares families by 4a.
- **RFC-0160 (type aliases).** An alias with one anchor parameter can be passed without its argument. It is expanded, not a
  type of its own.
- **RFC-0308 (self-referential values, draft).** Separate: it names an owner in the same value, where a family names no
  owner. Its `Move` is one of 3c's default bounds.
- **RFC-0314 (placeholder arguments, draft).** `'_` and `_` both mark an opening, and each mark is its own.
- **Implementation.** Anchors are not implemented (metel-core#848), so families cannot come before them.

---

## Costs

- **A second kind of parameter.** Readers meet `R<'_>` in the declarations of heaps and private domains. Their users write
  `GcHeap<Ring>` and may never see it.
- **A name without its anchor means two things.** `Ring` in `f(r: &Ring)` has a fresh anchor, and in `GcHeap<Ring>` an open one.
  The declaration of `GcHeap` decides which. RFC-0139 and RFC-0290 chose this already.
- **3a rejects families that would be sound at the anchors actually used**, such as `View<'_, 'a>` with a `'a` that is long
  enough.
- **5d is a choice** that a reader of `m.stash(n)` cannot see at the call.

---

## Alternatives considered

| Alternative | Why not |
|---|---|
| Keep the convention for `Private`, `GcHeap` and `Stashed` | Three std names with special treatment, no answer to the questions in Motivation 3, and no way to write such a type in a library. |
| Infer that `R` is a family from its uses, `extend<R> GcHeap<R>`, as RFC-0139 writes it | A signature would not show what may be passed, a private field could change it, and a declaration that never applies `R` could not say it. |
| Name the open anchor, `R<'g>` in the parameter list | Reads as a declaration or use of `'g`: in `extend<'g, R<'g>> Mutation<'g, R>` the two would be different anchors. |
| Always write `'_`, `GcHeap<Ring<'_>>` | Uniform, and removes the second cost above. Longer in the common case, and against both RFCs' spelling. Open question 3. |
| An aspect with an associated type, as `gc-arena` does: `aspect Rooted<'g> { type Root; }` | Every root needs a marker type and an implementation. RFC-0303 section 1 lets no projection name an instance, so `R::Root` at `'g` could not be written. |
| Pass the packed type, `GcHeap<exists<'g> Ring<'g>>` | The container has to name the state at its own anchor, so it would need an operator that takes a binder off a type. That is a family with a longer spelling. |
| Aspects implemented for a family, `extend View: Reborrow` | RFC-0242's rejected alternative (its open question 5). Its two uses, `Reborrow` and `CoerceShared`, are covered by checked markers that run no user code, and nothing here needs more. |
| Full higher-kinded types | Much larger, for uses the corpus does not show. See section 9. |

---

## Open questions

1. **More than one open anchor.** Does a use need `R<'_, '_>`, such as a heap that is also a domain of another brand? Nothing
   here depends on there being one, except 2d.
2. **Inference and the borrow checker.** Is 5b's condition enough for type inference to solve families without loan
   information, or should only the family's shape be inferred there, with its anchors checked later?
3. **The short form.** Should `GcHeap<Ring>` be accepted, or `'_` always be written? If the short form stays, should 2c accept
   it for a nested name with exactly one left-out anchor, `Stashed<List<Node>>`?
4. **Bounds on the open anchor.** Is there a need for `R<'_>` limited to anchors that `'a` outlives, which would accept
   `View<'_, 'a>`? It would make 3b's applications carry a proof.
5. **Constant families from inference.** `m.stash(name)` with a `Gc<'m, String>` infers `String`. Should a family parameter be
   able to refuse constant families, so that forgetting to use the anchor is reported?

---

## Evidence

- The interpreter at metel-core `bf77d73` does not parse an anchor parameter: `struct Ring<'g> { x: i64 }` is `P0001`. None of
  the rules here has been run.
- The rules were read against every declaration that applies a type parameter to an anchor in RFC-0139 (`GcHeap::new`,
  `Mutation::root`, `stash`, `fetch`) and RFC-0290 (`Private::new`, `enter`, `try_enter`), and RFC-0304's `view`. Each
  is expressible, with the changes listed under Interactions.
- No mechanized proof has been attempted. The claims to check first are 5c (one solution), 8a (one representation) and
  section 7 (no leak through the family).

---

## Decision

**Outcome:** *(pending)*
