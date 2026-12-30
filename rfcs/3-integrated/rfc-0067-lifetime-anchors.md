---
id: rfc-0067
title: "Lifetime Anchors"
date: '2026-06-28'
coverage:
  "1": { spec: "spec.types.anchors.reference-types.legality-1" }
  "2": { spec: "spec.types.anchors.anchor-lists.legality-1" }
  "3": { kind: blocked, reason: "Opened anchors are unpacked from brand existentials, which enter the specification with RFC-0274.", ref: "rfc-0274" }
  "4": { kind: blocked, reason: "Cell content is lent only by RFC-0290's scoped access, which enters with RFC-0290.", ref: "rfc-0290" }
  "5": { spec: "spec.types.anchors.anchors-in-other-types.legality-1", deferred: [{ ref: "rfc-0274", what: "the long form of an existential anchor as an outlives bound" }, { ref: "metel-core#2576", what: "distinctness bounds (planned `#`) and `in` loans in type arguments" }] }
  "6": { kind: blocked, reason: "Aspect methods over cell state lend through callbacks under RFC-0290's scoped access, which enters with RFC-0290.", ref: "rfc-0290" }
  "7": { spec: "spec.types.anchors.elision.legality-1" }
  "8": { spec: "spec.types.anchors.what-an-anchor-means.legality-1", deferred: [{ ref: "rfc-0274", what: "opened anchors as identities in origins" }] }
  "9": { kind: untestable, reason: "Worked examples of sections 2 to 8; no rule of their own." }
  "10": { kind: untestable, reason: "States what each stage allows; the rollout, not a rule." }
  "11": { kind: untestable, reason: "States the Metel-Core elaboration, which the language specification does not describe." }
  "12": { kind: untestable, reason: "Where the earlier text went; no rule." }
updated: '2026-12-23'
status: integrated
tracking: 'https://github.com/metel-lang/metel-core/issues/2557'
bucket: core
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/848'
impl_status: not-started
---

> **Status — under review (2026-12-21).** scheduled into v0.18.0 (gap analysis, language owner 2026-12-15). Rewritten
> 2026-12-18 from the syntax up, and again 2026-12-21 (language owner): anchors and brands are one concept, Rust's
> lifetime read as a set of loans, written `'a`; an anchored reference is written `&(items) T`, which desugars to std's
> `Ref<'(items), T>` (section 1, the same day); an anchor opened by `with` holds no loans; a loan of a cell's content is
> written `p in 'd`. Adversarial review the same day: opened anchors are rigid placeholders, and a pack hides one only
> where it was opened (section 3); `in` names every domain on the way and conflicts follow RFC-0290 by mode (section 4);
> elision carries loans it is given (sections 4, 7); `Ref` derives `Copy`; parsing uses the full type first set.
> Confirmation round: only an anchor minted or opened by value can be hidden, a package hiding one is not `Clone`, and the
> pack site is the enclosing function under `with` (section 3); disjointness needs one root (section 4); types inside
> expressions parse greedily (section 1). Prepared for acceptance 2026-12-21 (Memory model settlement): the stages B0, B1
> and B2 with one escape rule per stage (section 10), a drop as a use of every anchor (section 8), `Dyn` spellings, and
> the open questions split into the two decided at acceptance and the rest. Section 12 says where the earlier text went.

> **Status — accepted (2026-12-22).** Memory model settlement: merged anchors, stages B0/B1/B2, drop as a use; open questions decided (language owner, 2026-12-22)

> **Revised (language owner, 2026-12-23).** Cell content is lent only by RFC-0290's scoped access (section 4). Returned
> and stored content borrows, `p in 'd`, and distinctness bounds (`'d != 'e`, planned as `'d # 'e`) are deferred to
> metel-core#2576; sections 4 and 6 and the examples are rewritten without them. Stage B0 is dropped: the spec states B2,
> and B1 then B2 are the implementation's rollout (section 10).

> **Integration (2026-12-22).** Sections 1, 2, 5, 7 and 8 are in `reference/spec/types/anchors.md`, with the keys `ref` and `ref_var` in the lang-item table. Sections 3, 4 and 6, and the parts of 1, 5 and 7 that use them (`&[T]` and `&str`, the long form of an existential's anchor), enter with RFC-0274, RFC-0290, RFC-0124 and RFC-0277; `!=` bounds and `in` loans are
> deferred (metel-core#2576).

> **Status — integrated (2026-12-22).** Spec text integrated 2026-12-22 (Memory model settlement)

## Summary

A reference's type says what the reference may borrow from. This RFC calls that its **anchor** and decides how it is
written and what it means. The model is Rust's lifetimes with Polonius's reading (a lifetime is a set of loans), plus
three additions: anchors that name places, anchors opened by a binding, and loans of a cell's content.

- **References.** `&T` and `&var T` leave the anchor out. `&(items) T` and `&var(p.x, p.y) T` write it: a list in
  parentheses between the sigil and the type. They desugar to std's types `Ref<'( list ), T>` and
  `RefVar<'( list ), T>`, which carry lang keys, as `[T; N]` would desugar to `Array<T, N>` (metel-core#1123).
- **Anchor lists.** In a list, a bare name is a **place** (a binding or a field path of one) and a ticked name is an
  **anchor** (`'a`): a parameter declared `<'a>`, or an anchor opened by a binding. No anchor covers a cell's content,
  which is lent only inside a scoped call (section 4).
- **Type arguments.** Every type that borrows takes its anchor the same way: `Iter<'a, T>` for one anchor,
  `Iter<'(items), T>` for a list.
- **Opened anchors.** `with arena := BrandedArena::new();` (RFC-0291) opens `'arena`. It is an identity: it holds no loans, ever,
  so a value whose type mentions it (a `Key<'arena, T>`, a `Cell<'d, T>`) blocks nothing. This is how Rust's branded
  types (`GhostCell`, `gc-arena`) work, without the closure.
- **Bounds** are Rust's: `where 'long: 'short` and `where T: 'a`.
- **Elision** (section 7) leaves the anchor out of most signatures.

```metel
fun first<T>(items: &List<T>) -> &T                              // elided: borrows from `items`
fun get<T>(list: &List<T>, index: u64) -> &(list) T              // from one parameter of two
fun longer(x: &String, y: &String) -> &(x, y) String             // from either

extend Widget {
    fun counter(&var self) -> &var(self.count) i64 { &var self.count }   // from one field
}

struct Iter<'a, T> { list: &('a) List<T>, pos: u64 }             // an anchor parameter
fun iter<T>(list: &List<T>) -> Iter<'(list), T> { Iter(list = list, pos = 0) }

extend<'d> Inventory<'d> {                                       // 'd: a domain (RFC-0290)
    fun count(&self) -> u64 effects .{ Read<'d> } { self.items.with(|l| l.len()) }   // content is lent, not returned
}
```

---

## Motivation

### A signature has to say what a reference borrows from

Inside a function body the borrow checker works from the loans it issues itself (RFC-0122). At a call it sees only the
callee's signature, so the signature must say which arguments a returned reference may borrow from, and a struct that
stores a reference must say the same in its field's type (metel-core#274). Without it the release has no single rule for
whether a borrow may escape (metel-core#2557). Elision covers most signatures; an anchor is the spelling for the rest.

### One concept, not two

The text of 2026-12-18 to 2026-12-20 kept anchors (`&a`) and brands (`#g`) apart, with a third form for a loan under a
brand (`&#g`), and wrote every anchored reference as a named type, `Ref<&a, T>`. Rust shows that one concept serves
both: a lifetime is a borrow in `&'a T` and an identity in `GhostToken<'id>`. A brand works in Rust because nothing ever
borrows from it, so the lifetime that names it holds no loans. Keeping that property, and adding the small things Rust
lacks (anchors at places, opening by a binding, a spelling for loans of a cell's content), gives one concept with fewer
rules to learn than two (language owner, 2026-12-21).

### What the earlier merged design got wrong

The merged design compared on 2026-12-19 gave each parameter a role (borrows, belongs, or both), or inferred the role from
the fields of the type. Both make whether a value holds a loan depend on the declaration of its type rather than on what
is written where it is used, and the inferred form is unsound for types built on raw pointers unless they add marker
fields. This RFC needs neither: an opened anchor never holds a loan, and a type that holds one says so with an ordinary
anchor parameter (section 5).

---

## Proposal

### 1. Reference types

| Written | Reference |
|---|---|
| `&T`, `&(list) T` | shared |
| `&var T`, `&var(list) T` | exclusive |

- **They desugar to two std types.** The sugar is the written form; what it means is a type `std` declares:

  | Written | Desugared |
  |---|---|
  | `&T` | `Ref<T>` (anchor left out; section 7 fills it by position) |
  | `&(items) T`, `&('a) T` | `Ref<'(items), T>`, `Ref<'a, T>` |
  | `&(x, y.name) T` | `Ref<'(x, y.name), T>` |
  | `&var T`, `&var(p.x) T` | `RefVar<T>`, `RefVar<'(p.x), T>` |
  | `&[T]`, `&str` | `Ref<[T]>`, `Ref<str>` |

  ```metel
  @lang::ref     pub copy struct Ref<'a, T: ~Sized> { ptr: *const T }   // Copy for every T, granted in the declaration (RFC-0206)
  @lang::ref_var pub struct RefVar<'a, T: ~Sized>             { ptr: *mut T }

  extend<'a, T: ~Sized> Ref<'a, T>: Deref<Target = T> { .. }
  extend<'a, T: ~Sized> RefVar<'a, T>: DerefVar<Target = T> + Reborrow + CoerceShared<Ref<'a, T>> { .. }
  extend<'a, T: Show + ~Sized> Ref<'a, T>: Show { .. }          // and Eq, Ord, Hash, ..
  ```

  `T: ~Sized` (RFC-0172 section 2b) was written `T: ?Sized` until RFC-0172's rewrite, 2026-12-25.

  References are the model case of RFC-0242's library pointers: they implement the same aspects any library type would.
  Declaring them over raw pointers needs no marker field for `'a`, because every anchor in a live value's type is live
  (section 8). A raw pointer is `Copy` for every target, so `Ref<'a, T>` is `Copy` for every `T`. When std is loaded, the
  two keyed types are checked against these shapes (RFC-0249 section 4).
- **The lang keys carry what std cannot say** (RFC-0249's `ref` and `ref_var`): the borrow rules (RFC-0122), two-phase
  borrows and implicit reborrowing at calls, variance (`Ref` covariant in `'a` and `T`, `RefVar` covariant in `'a` and
  invariant in `T`), the borrow expressions `&x` and `&var x`, and the representation of unsized targets (RFC-0172). A
  library cannot change these. This is option A of RFC-0242 section 7 (metel-core#2117), one primitive reference, and
  the split `Box` (RFC-0289) and `Array` (metel-core#1123) follow.
- **The named form is writable anywhere,** as any std type: `extend<'a, T> Ref<'a, T>: MyAspect`, `Ref<'a, T>` as a type
  argument, `Ref::map`. The formatter writes the sugar wherever a reference type is written, so formatted code has one
  form; the named form is the meaning, not a second style.
- **Parsing.** In a type, `&(` and `&var(` begin an anchor list when the matching `)` is followed by a token that can
  start a type, by the type grammar's full first set (a name, `&`, `*`, `(`, `[`, `.{`, `!`, `fun`, `once`, `dyn`,
  `exists`, and any later addition). Otherwise the parenthesis is a tuple or grouped type:
  `&(i64, bool)` is a reference to a tuple, `&(t) i64` a reference anchored at `t`. A complete type is never followed
  directly by another type, so one token decides. The formatter writes a space between `)` and the type. A type inside
  an expression (an ascription `e : T`, a conversion `e as T`) is parsed the same way and as far as it extends, as Rust
  parses the type after `as`: in `r : &(i64) * 2` the `*` commits to an anchored reference to a pointer type, which
  is an error with a fix-it, and the product is written `(r : &(i64)) * 2`.
- **Expressions and receivers do not change.** `&x`, `&var x.field`, `&self` and `&var self` are borrows and receiver
  modes, not types. `&x` has type `&T`, with its anchor inferred.
- **What a reference is does not change.** `&var T` coerces to `&T` and not the reverse; `&T` is `Copy` and `&var T` is
  not; `&[T]` is a slice (RFC-0124).
- **Diagnostics print the anchor when it matters:** "cannot borrow `names` as exclusive: `first` (a `&(names) String`)
  is used at line 9."

### 2. Anchor lists

An anchor list is written in parentheses after `&` or `&var` in a reference, and after a tick in a type argument
(section 5). Its entries are:

| Entry | Example | What a reference with it may borrow from |
|---|---|---|
| a place: a binding | `items` | `items`, or what `items` borrows from |
| a place: a field path | `self.count`, `p.pos.0` | that field only |
| an anchor | `'a`, `'arena` | the loans the anchor stands for |

A list of several entries is their union: `&(x, y.name) T`.

**Places.**

- *In a signature*, a parameter `p` names the loans the caller gave the function through `p`: the anchors of `p`'s type,
  narrowed to the field path when there is one. `&(list) T` for `list: &List<T>` borrows from whatever the caller's
  `list` reference borrows from. `&var(self.count) i64` for `&var self` borrows only the `count` field of the caller's
  value.
- *In a body*, a local `p` also names a loan of `p`'s own storage.
- A function's own storage is never part of what a signature names. `fun f(s: String) -> &(s) u8` is rejected: `s`
  carries no anchors of the caller, and its storage ends when `f` returns.
- **Field paths** name statically known fields and tuple elements, the places RFC-0122 tracks separately. A place reached
  through an index, such as `items[i]`, is named by its whole value, `items`.

**Anchors.** An anchor is written with a tick, wherever it appears: `<'a>` declares one, `'a` uses one. The tick tells an
anchor from a place in a list and from a type in `< >`. A tick followed by a name and a closing quote, `'a'`, is a
character literal; without the closing quote it is an anchor, as in Rust. A list in a type argument whose first entry
is an anchor, `'('a, p)`, begins with what the lexer reads as the character literal `(`. The parser splits it into the
list's opener and the anchor's tick, as Rust splits `>>` into `> >`. A character literal is never a type argument, so
nothing else is read differently, and expressions are not affected (decided 2026-12-23, metel-core#2577). An anchor is one of:

- **a parameter**, declared among the generic parameters of a function, struct, enum, aspect, `extend` block or type alias,
  before the type parameters: `struct Pair<'a, 'b, T> { left: &('a) T, right: &('b) T }`. It stands for whatever the
  user of the declaration supplies;
- **an opened anchor** (section 3).

### 3. Opened anchors

> **Amended 2026-12-29 (language owner; RFC-0274 review round, metel-core#2453).** This section enters the spec with
> RFC-0274, with these changes:
> - **Opening.** An anchor is opened by RFC-0274's type-binder pattern (`let <'b> v := p;`), the one opening form
>   (the `open` block it replaced, 2026-12-30).
>   Opening at a `let` or `with`, and minting a fresh anchor in a brand block or a fresh constructor, are RFC-0291's,
>   RFC-0290's, RFC-0076's and RFC-0139's, and enter with them. Until then, a brand existential is produced only by
>   repacking an anchor opened by value.
> - **Rule 1, distinctness, is judged at the owner.** Opening by value a package that holds a shared reference to its
>   owner is a shared opening.
> - **An exclusive opening keeps its loan.** It keeps its loan of the owner live while any value or evidence that
>   mentions the opened anchor is live (RFC-0274 section 3, rule 5), so a second exclusive opening cannot overlap a
>   key from the first.
> - **Rule 4, hiding,** is checked by RFC-0274 section 2's escape judgment for every pack. A pack that hides an opened
>   anchor cannot target a type that offers a way to duplicate the payload: a sized existential with `Copy` or `Clone`
>   among its facts, or `Dyn<A>` with `A` requiring `Clone` (RFC-0274 section 4; wording aligned 2026-12-30).
> - **Section 8's identity-sensitive origins**, in which an origin holds loans and opened anchors, enter the outlives
>   rule with this section.
> - **Scaffolding in v0.18.0** *(2026-12-30, language owner)*. Every producer of a brand existential (opening at `let`
>   or `with`, a brand block, a fresh constructor, `Private::new`, a heap's constructor) arrives with RFC-0291,
>   RFC-0290, RFC-0076 or RFC-0139, all drafts. Until one does, no program can create a brand, and this section is in the
>   spec so that RFC-0274's rules are stated once and those RFCs add producers without new rules. Its fixtures are
>   `pending:` until then.

An anchor is **opened** by a binding that unpacks a brand existential (RFC-0274 section 1, RFC-0291): `let heap :=
GcHeap::new();` or `with d := domain();` opens `'heap` or `'d`, named after the binding. RFC-0076's tokens and RFC-0290's
domains are opened this way.

1. **It is fresh.** It equals only itself (RFC-0274 rule 1), so `Key<'a, T>` from one arena is not a `Key<'b, T>` of
   another. Because of rule 4, two anchors opened by value or through `&var` also have two owners: no owner is reached
   under two such names. Two openings of one value through shared references may name one owner, and are not counted as
   distinct (RFC-0274 section 3, rule 3).
2. **It holds no loans, and none can be added.** An opened anchor is a rigid placeholder, as a `for<'id>` lifetime is in
   Rust. Any constraint that would add a loan to it is an error, wherever it arises: storing a borrow where it is
   expected, an outlives bound `'x: 'd` or `T: 'd` whose left side holds a loan, a coercion, or a generic parameter
   instantiated with it. "A borrow cannot be stored under the opened anchor `'d`: opened anchors hold no loans." So
   `shorten<'long, 'd, T>` accepts only a `'long` that holds no loans. This is what makes a value whose type mentions it
   hold nothing: a live `Cell<'d, T>` or `Key<'arena, T>` conflicts with no borrow through its opened anchor, because
   every anchor in a live value's type is live (RFC-0122's liveness rule, unchanged) and this one holds no loans. The
   anchors of its payload `T` count as for any value: a `Cell<'d, &(s) String>` keeps `s` borrowed while it lives.
3. **Its owner** is the value it was opened for: `heap`, `d`. A loan of the owner is an ordinary loan of that place
   (`&(heap) Node`), and is not the opened anchor.
4. **Hiding it.** A pack may hide an anchor only if
   - the function that packs minted it fresh (a brand block, RFC-0291 section 7), or opened it **by value** from a
     package it owns, and not through a shared reference;
   - and no value that mentions it, other than the packed one, is live after the pack, counting the package it was
     opened from.

   The function that packs is the enclosing function wherever its code sits: the rest of a block that `with` passes as
   a callback (RFC-0291 sections 4 and 5) packs as that function does. An anchor a callback receives as its own
   parameter (`once fun<'d>(..)`, `once fun<'g>(..)`) was opened by the function that calls it, not by the callback. A
   fresh constructor (`fun BrandedArena::new() -> exists<'b> BrandedArena<'b>`), `Private::new` (RFC-0290 section 6a) and a heap's
   constructor (RFC-0139) mint the anchor and pack it; their callbacks cannot. Re-packing a GC handle made in a mutation
   block, or a clone of a branded `Rc` beside its original, fails the rule. An existential that hides an anchor is never
   `Copy` or `Clone` (RFC-0274 section 4): a clone is taken after opening, where this rule forbids packing it again while
   the original lives. So an opened name is never a second name for an owner that another opened name reaches. A place
   cannot be hidden.

   **Every pack that hides a type hides its anchors.** An anchor that the hidden type mentions and the existential's
   type does not is hidden by the pack, whether the existential is written `exists<'b> ..`, `exists<F: ..> F`, `Dyn<A>`
   or a function type, and this rule governs it. An outlives bound keeps an anchor visible: an origin holds the opened
   anchors that outlive it (section 8), so `F: 'a` with `F` mentioning `'g` needs `'a` to name `'g`, and then the
   existential's type mentions it. A generic body never decides this: in `labeled<'a, T: Show>(.., value: T) where
   T: 'a`, the caller instantiates `'a` with an origin that holds every opened anchor `T`'s argument carries, so the
   result's type mentions them. So a closure that captures a `Gc<'g, Node<'g>>` cannot be returned from a mutation block
   as `Box<fun(): i64>`: packing the closure needs the result's anchor to name `'g`, and a block's result that names
   `'g` is its escape error (RFC-0139 section 2).
5. **Variance.** An opened anchor is invariant: it is not shortened and does not unify with another.

In a generic declaration, a parameter `'d` may be given an opened anchor or an ordinary one; the declaration's rules do
not depend on which.

### 4. Cell content is lent, not loaned

RFC-0290's cells live in a domain, `Cell<'d, T>`, read and written by the effects `Read<'d>` and `Write<'d>`. **No anchor
covers a cell's content.** `&(inv) T` admits loans of `inv` and what it borrows, not of the content of the cells inside
it, so a value that holds `&inv` (a `Shop<'(inv)>`) blocks no write to `'d`. The content is reached only inside a scoped
lend, `c.with(|v| ..)` or `c.with_var(|v| ..)` (RFC-0290 section 3). The lent reference's anchor belongs to the
closure's function type (RFC-0303), and each lend instantiates it with a fresh anchor opened for the call (section 3):
it holds no loans, so it blocks nothing, and it cannot leave the call. It is never an empty origin, which would outlive
everything. What the closure may do to the domain meanwhile is checked against its effective row, not against a loan.
RFC-0304 proposes instantiating it with a loan of the content instead.

```metel
with d := domain();
let inv := Inventory::new("shop");                           // Inventory<'d>: holds no loan
let n := inv.items.with(|l| l.len());                        // the list is lent for one call
inv.add(pear);                                               // fine: no lend is live
inv.items.with(|l| { inv.add(pear); l.len() });              // error: the closure writes 'd while `l` is lent
```

Borrows of content that are returned and stored, `p in 'd`, with loans recorded at the cell's place, and the
distinctness bound that generic code would need for them (planned as `'d # 'e`, RFC-0270's disjointness over
anchors read as sets), were designed here and are deferred
(metel-core#2576): they add a second kind of loan to every rule of the checker and a negative bound that every caller
proves. An extension that adds them only accepts more programs.

### 5. Anchors in other types

- **Type arguments.** A type that borrows declares anchor parameters and takes an anchor argument for each: `'a` for an
  anchor, `'( list )` for a list. `Iter<'(list), T>`, `Guard<'(self), T>`. A type's anchor
  arguments are either all written or all left out.
- **Stored borrows take an ordinary anchor.** A type that stores a borrow holds it in an anchor parameter of its own.
  A domain's anchor cannot hold it (section 3, rule 2):

  ```metel
  struct Report<'r> { names: &('r) List<String> }
  let report := Report { names: &names };           // Report<'(names)>

  struct Bad<'d> { inv: &Inventory<'d>, cache: &('d) List<String> }
  let b := Bad { inv: &inv, cache: &names };        // `inv: Inventory<'d>` fixes Bad's 'd to the opened 'd
  // error: a borrow cannot be stored under the opened anchor 'd: opened anchors hold no loans
  //   help: add an anchor parameter: `struct Bad<'d, 'r> { cache: &('r) List<String> }`
  ```

  A value that belongs to a domain and also holds a borrow takes two parameters, as Rust's branded types beside an
  ordinary lifetime do. The two have separate extents: the borrow can end while the value stays in its domain.
- **Aspect objects and function types** are shorthand for existentials (RFC-0274): `Dyn<Shape>` for `exists<T: Shape> T`,
  and `fun(i64): i64` for an existential over `Call`. Like `&T`, the shorthand leaves the anchor out, and elision
  (section 7) supplies it. The long form states it as an outlives bound on the hidden type, inside the existential's
  binder:

  | | Shorthand, anchor left out | Long form, anchor written |
  |---|---|---|
  | Reference | `&T` | `&('a) T` |
  | Aspect object | `Dyn<Shape>` | `exists<T: Shape where T: 'arena> T` |
  | Function type | `fun(i64): i64` | `exists<F: Call<.{ .0: i64 }, i64> where F: '(base)> F` |

  RFC-0274 owns the existential's syntax; this RFC fixes only that its anchor is an outlives bound.
- **Type aliases** may take anchor parameters: `type Names<'a> = List<&('a) String>`.

**Bounds.** `X: 'a`, where `X` is an anchor or a type, means that `X` stays valid wherever `'a` is: `where 'long:
'short` lets a `&('long) T` be used as a `&('short) T`; `where T: 'a` lets a `T` be stored where only `'a`'s loans are
allowed. There is no distinctness bound: opened anchors are distinct, and anchor parameters may be equal (RFC-0290
section 3); a declared bound, planned as `where 'd # 'e`, is deferred (metel-core#2576). `+` keeps its one meaning on aspect objects, adding an aspect (RFC-0286).

```metel
fun shorten<'long, 'short, T>(x: &('long) T) -> &('short) T where 'long: 'short { x }

struct Handlers<'a, E> { list: List<Box<exists<H: Handler<E> where H: 'a> H>> }
extend<'a, E> Handlers<'a, E> {
    fun add<H: Handler<E>>(&var self, h: H) where H: 'a { self.list.push(Box::new(h)); }
}
```

### 6. Aspect methods

An aspect method returns a borrow through the anchors of its own parameters, as any function does (section 7). A
borrow of a cell's content cannot be returned (section 4), so an aspect over state in cells lends it through a callback:

```metel
aspect Container<T, ..E> {
    fun with_first<R>(&self, f: once fun(&T): R effects .{}) -> R effects .{ ..E };
}

extend<'d> Inventory<'d>: Container<Item, .{ Read<'d> }> {
    fun with_first<R>(&self, f: once fun(&Item): R effects .{}) -> R effects .{ Read<'d> } { self.items.with(|l| f(&l[0])) }
}
extend<T> List<T>: Container<T, .{}> {
    fun with_first<R>(&self, f: once fun(&T): R effects .{}) -> R { f(&self[0]) }
}
```

- **The callback's row is written.** Left unwritten, it would be a fresh row parameter of the method, which the method
  performs (RFC-0245 rule 4b), so the aspect would accept a callback that calls `inv.add(..)`, and `Inventory`'s lend
  would reject its `Write<'d>` (RFC-0290 section 3). `effects .{}` states what every implementation can accept. An
  aspect whose callbacks may have effects names a bound the implementations can meet, which for a lend means naming the
  domain in the aspect.
- **An implementation may borrow less, and callers see the aspect's anchor.** An implementation may write an anchor no
  wider than its aspect's; the narrower borrow is sound wherever the wider is expected. Every caller, the concrete
  type's included, sees the aspect's anchor, so an implementation can change its body without changing what callers may
  do. A caller that needs the narrower borrow calls an inherent method. An opt-in refinement (Rust's `#[refine]`) can be
  added later without breaking a program.
- **An aspect's row parameter is invariant.** `Dyn<Container<Item, .{}>>` does not convert to
  `Dyn<Container<Item, .{ Read<'d> }>>`; code that accepts several rows is generic over `..E`. A later RFC may let an
  aspect declare a sign (`+..E`, `-..E`), checked against every method by the position rules of nested callable
  signatures (`spec.functions.callable-types.legality-8`), as Scala, C# and Kotlin check declared variance. Adding a sign
  only allows conversions, so it breaks no program. Variance is not inferred from use, so adding a method never changes
  what converts.
- **Lending through a callback** is the idiom for state in cells, for an aspect that should not carry a row, and for
  state behind a private domain, whose brand is hidden and whose content cannot leave a method.

### 7. Elision

Where an anchor is left out:

1. **In a body,** every anchor is inferred from the loans the checker issues (RFC-0122).
2. **In a parameter's type,** each left-out anchor is a fresh anchor parameter of the function.
3. **In the result type,** a left-out anchor is the receiver's when the function has a `&self` or `&var self` receiver;
   otherwise it is the one parameter's whose type carries anchors, when exactly one does. Otherwise it is an error that
   lists the parameters the result could borrow from. The receiver rule can be unsound for an API whose result must also
   keep another argument borrowed: `fun borrow_mut(&self, token: &var RcToken<'b>) -> &var T` would release the token at
   the call. Such a result names the union, `&var(self, token) T`, and the compiler warns when a function with a
   receiver takes another exclusive reference and returns an exclusive one with an elided anchor (RFC-0242 section 5).
   An elided anchor carries the loans in its input's origin.
3a. **In the result type, for an existential** (an aspect object or a written function type, also inside `Box` or any
   other type), a left-out anchor is the union of every parameter's anchors, the receiver's included. It is never an
   error. The short forms (`Dyn<A>`, `fun(..)`) have no place to write an anchor, so the long form is written only to
   borrow less, as Rust's `use<..>` narrows its 2024 rule for `impl Trait`. The rule chooses the origin;
   the body is checked against it as against a written one. With one parameter that carries anchors, rules 3 and 3a
   agree.
4. **In a field of a struct or enum,** a left-out anchor borrows from nothing, so the field holds only values that are
   never freed. This is what an owned `Box<Dyn<Shape>>` field needs. A reference field that should borrow names its
   anchor: storing `&x` of a local in `struct Holder { r: &i64 }` is rejected, with a fix-it that declares
   `struct Holder<'a> { r: &('a) i64 }`. RFC-0143 section 9.4's left-out allocator, the global heap in a field, is this
   rule.
5. **In the header of an `extend` block,** each left-out anchor is a fresh anchor parameter of the block, so
   `extend<T> &T: Copy` covers every shared reference.

Rules 2, 3 and 3a apply to aspect methods as to functions. Apart from rule 3a, the rules treat the hidden type of an
aspect object or a function type as they treat a reference. In rules 3 and 3a a parameter whose type is or contains a type
parameter counts as carrying anchors, since its argument may.

```metel
fun first<T>(items: &List<T>) -> &T                 // rule 3: from `items`
fun name(&self) -> &String                          // rule 3: from `self`
fun either(x: &String, y: &String) -> &String       // error: the result could borrow from `x` or `y`

fun adder(base: &i64) -> Box<fun(i64): i64> {       // rule 3a: the closure may borrow from `base`
    Box::new([base] |x: i64| -> i64 { *base + x })       // copies the reference, not a loan of the local `base`
}
fun greet(prefix: &String, name: &String) -> Box<fun(): String>   // rule 3a: from `prefix` and `name`
struct Shapes { items: List<Box<Dyn<Shape>>> }      // rule 4: the shapes borrow from nothing
```

To borrow less than rule 3a's union, or where rule 3 cannot decide, the long form is written. Here the result borrows
from `prefix` and from what `value` holds, which the bound `T: 'a` folds into `'a`:

```metel
fun labeled<'a, T: Show>(prefix: &('a) String, value: T)
    -> Box<exists<F: Call<.{}, String> where F: 'a> F>
    where T: 'a
{
    Box::new([prefix, value] || -> String { "${prefix}${value.show()}" })
}
```

### 8. What an anchor means

An anchor names a set of loans, which RFC-0122 calls an **origin**: a parameter is an origin variable, a place names the
loans of that place, and an opened anchor is an origin that holds no loans and
only itself as an identity. An origin is a set of loans and opened anchors: `'g: 'a` holds when `'a` holds `'g`, so a
value that mentions `'g` outlives `'a` only if `'a` names `'g` (section 3, rule 2). Opened anchors in an origin are
identities, not loans: they conflict with nothing. When section 3 is integrated, the outlives rule
(`spec.ownership.borrow-checking.outlives.legality-1`, which today names loans) counts the opened anchors of an origin
as well as its loans.

- **An anchor is a bound, not a duration.** A `&(x) T` is valid at most while the loans named by `x` are. It stops
  mattering at its last use, as every borrow does under RFC-0122's liveness rule, and it never extends a loan.
- **Every anchor in a live value's type is live**, as in Rust. No position in a type is exempt; opened anchors block
  nothing because they are empty.
- **A drop is a use.** A value stays live until it is moved or dropped, and dropping it is a use when
  the type has drop glue, that is when its elaborated destruction (RFC-0241) does anything: a `deinit` of its own, a
  native owner's release (a `Box` frees its storage), a field with drop glue, or a hidden type held by value whose
  destruction is not known (every existential that owns its value, RFC-0274). A reference to an existential,
  `&Dyn<Shape>`, has none, as `exists<T: Shape> &T` has none. So `let b: Box<exists<T where T: '(arena)> T> := ..;` keeps `arena` borrowed until `b`'s
  drop at the end of its scope, and `arena.reset()` before then is an error, though `b` is not used again. A type with no
  drop glue (no `deinit` anywhere, as `&T` or `Key<'a, T>`) is dead at its last use. What a drop uses follows the
  type (RFC-0122 section 2): a type with a `deinit` uses every anchor in it, a type without one what its fields' drops
  use, and std's storage types only what dropping their elements uses, so a `List<&String>` does not use the loan of
  the strings.
- **A union is the union of the sets.** A field path names the loans of that place alone, so a disjoint field stays
  usable:

```metel
fun pick(flag: boolean, p: &var Point) -> &var(p.x, p.y) i64 {
    if (flag) { &var p.x } else { &var p.y }
}

fun main() {
    var pt := Point(x = 1, y = 2, z = 3);
    let r := pick(flag = true, p = &var pt);
    pt.z += 1;                                      // fine: `r` borrows only `pt.x` or `pt.y`
    *r += 1;
}
```

- **The checking is RFC-0122's.** Conflicts with live loans, the outlives checks at a return, an assignment and a store
  into an aggregate, and the suspension of a reference while a reborrow of it is live are borrow-checking rules. This RFC
  gives them the names they check.

### 9. Worked examples

```metel
// A branded arena: which value blocks `reset` is visible where it is used
extend<'a> BrandedArena<'a> {
    fun insert<T>(&self, value: T) -> (&(self) T, Key<'a, T>)
    fun get<T>(&self, key: Key<'a, T>) -> Option<&(self) T>
    fun reset(&var self)
}
with arena := BrandedArena::new();
with other := BrandedArena::new();
let (node, key) := arena.insert(Node::new());   // node: &(arena) Node    key: Key<'arena, Node>
arena.reset();                                  // error: `node` holds a loan of `arena`
print(node.value);
arena.reset();                                  // fine: `node` is dead, and `key` holds nothing
other.get(key);                                 // error: expected Key<'other, _>, found Key<'arena, Node>

// Token cells (RFC-0076): the token is an ordinary place
extend<'b, T> RcCell<'b, T> {
    fun borrow(&self, token: &RcToken<'b>) -> &(self, token) T
    fun borrow_mut(&self, token: &var RcToken<'b>) -> &var(self, token) T
}

// Cells shared through Rc: a lend excludes writes to the domain, through any alias
struct Subject<'d> { observers: Rc<Cell<'d, List<Observer>>> }
let alias := Rc::clone(&subject.observers);
subject.observers.with(|list| {
    alias.replace(List::new());                 // error: the closure writes 'd while `list` is lent
    list.len()
});

// A collected heap (RFC-0139): mutation in a block, collection between blocks
var heap := GcHeap::<Ring>::new(make_ring);     // the root type with its anchor left out
{
    with m := heap.mutate();                    // opens 'g; `mutate` borrows `heap` exclusively for the rest of the block
    let n := m.alloc(Node(value = 1, next = Cell::new(None)));   // Gc<'g, Node<'g>>: holds nothing
    heap.collect();                             // error: `heap` is borrowed by `mutate`
}
heap.collect();                                 // fine: no Gc<'g, _> leaves the block
```

### 10. Rollout: B1, then B2

The spec states the target, B2: everything in this RFC and RFC-0122. The implementation reaches it in two steps, each
an implementation limit against the spec, not a stage of the language. The syntax is the same at both; what changes is
which escapes the implementation allows. An earlier first stage, B0, which checked escapes and no conflicts, was dropped
on 2026-12-23 (language owner): with the spec ahead of the implementation it only added a step that is not monotone.

| | B1, Basic borrow-conflict checking (first checker) | B2, Full borrow verification (the spec) |
|---|---|---|
| A reference may be | a parameter, or a block-scoped local; captured only by an explicit capture list | anywhere a type allows: a result, a field, a collection element, a capture |
| Anchors written | in parameters, and elided there (section 7, rule 2) | everywhere, with every elision rule |
| An opened anchor, `Cell<'d, T>`, `Key<'a, T>` | allowed: it holds no loans, so nothing escapes through it | as B1 |
| Cell content | only inside a `with`-style body (`c.with(\|r\| ..)`); not returned | as B1; returned borrows deferred (RFC-0304) |
| Checked | the escape restriction below, and every rule within a body: many readers or one writer, drops as uses, reborrows | everything here and in RFC-0122: outlives at returns, assignments and stores; drops as uses; reborrows |
| Claims | no general memory-safety claim | general static memory safety |

B2 is the rules integrated in the spec. A feature still in an RFC, such as RFC-0290's lends or RFC-0304's content
loans, joins both columns when it is integrated, and needs its own implementation besides.

What B1 accepts, B2 accepts (monotone): B1 checks every rule that applies within a body, drops as uses included, and
B2 adds only rules for what crosses a function boundary (RFC-0122 section 10). A program accepted at B1 has the same
meaning at B2.

**One escape rule, and B1's restriction.** A value may escape wherever its type's anchors allow: a value whose type
mentions an anchor may be stored, assigned or returned only where that anchor's loans are still live and its opened
anchors are in scope, which the outlives check at that point decides (section 8; RFC-0122 section 5). Storing `&x` into an aggregate gives the aggregate's type the
anchor (`Holder<'(x)>`); returning it names a parameter's loans in the result's anchor, and a local's loans, which end at
the return, cannot be named, so `fun make() -> Holder { let x := 42; Holder(r = &x) }` is an error. B1 rejects more,
since it does not check across a function boundary or into an aggregate: a value whose type mentions a loan (not only
an opened anchor) is not returned, not stored in a field or element of any aggregate, local ones included
(`let h := Holder(r = &x)` is rejected inside `x`'s block too), not assigned to a `var` declared outside its block, and
not captured outside an explicit list; each rejected form has its own diagnostic (metel-core#1360, #274, #1361). So at
B1 no function returns a reference, and every reborrow is written in the body.

*(Text at B1, RFC-0277 section 6, 2026-12-27.)* Two exceptions for text. The standard library's trusted text
operations (`&String` to `&str`, `&str` to `&text.os`, `as_bytes`, `get`, `get_var`, `split_once`, `split_at`,
`strip_prefix`, `strip_suffix`, `str::from_utf8` and `to_str`) are compiler intrinsics that return a reference at B1,
each call a new loan of its receiver or argument by elision 3 and 1. And a borrowed result of one of them inside an
`Option` or a tuple may be, at B1, the scrutinee of a `match` or an `if let` written around the call; the arm's
binding holds the call's loans, is local to the arm, and may be destructured but not stored, returned or moved out of
the arm. This temporary and that binding are the only aggregates at B1 that hold a loan. **Both
exceptions end at B2:** the operations become ordinary std functions whose results borrow by elision, a borrowed
result may be bound with `let parts := s.split_once(":")`, and the spec's `Pending` line for them (`types/text.md`,
citing metel-core#848) is deleted in the change that ships B2.

**A reborrow suspends what it borrows from.** `let q := project(p)` gives `q` a type whose anchor names `p`'s loans
(section 7, rule 3). While `q` is live, the places its anchor names are loaned, each in the mode of its own loan, so a
write through `p` to them (or any access, for an exclusive loan) conflicts with it; places the anchor does not name stay
usable (RFC-0122 section 4). At B1 a reborrow is a projection written in the body, `let q := &p.items`, since no
function returns one; `q` is a block-scoped local and the rule is checked within the block. At B2 `project(p)` may
return one, and the rule holds wherever `q` goes.

RFC-0242 section 8 lists the library forms that stand in for anchored results until B2 (guards as `with`-bodies,
auto-dereference as a compiler case); RFC-0290 section 3 the same for cell content.

### 11. In Metel-Core

Core has one reference type in two modes, `Ref` and `RefVar`, found by their lang keys. Each anchor elaborates to an origin variable with the constraints its form
implies: a parameter's anchors, the loans of a field, the union of a list, and an
origin that holds the opened anchor as an identity and no loans. The shorthand and elision are surface notation and do not reach Core.

### 12. Where the earlier text went

| Earlier text | Now |
|---|---|
| `&r T`, `&r var T` (to 2026-12-15) | `&(r) T`, `&var(r) T` (section 1) |
| `Ref<&a, T>`, `RefVar<&a, T>` as the written form (2026-12-18) | `&('a) T`, `&var('a) T`, desugaring to `Ref<'a, T>`, `RefVar<'a, T>` (section 1) |
| `<&a>` declarations, `&a` arguments | `<'a>`, `'a`, and `'( list )` for a list (section 5) |
| brands `#g`, declared `<#g>` (RFC-0291) | opened anchors `'g` (section 3) |
| a loan under a brand, `&#g`, `&(x, #d)` | an ordinary anchor parameter for stored loans (section 5); cell content is lent, not loaned (section 4) |
| "Loans under a brand" rules 1 to 6 | section 3 (owner, freshness, hiding); content loans and their conflicts deferred (section 4, metel-core#2576) |
| RFC-0139's "a value exposes `#g`" | dropped: RFC-0139 collects between mutation blocks (section 9) |
| ordering bounds `<&s, &t: &s>`, `where &t: &s` | `where 't: 's` (section 5) |
| "valid for exactly as long as `r` is in scope" | a bound on validity; liveness ends a borrow earlier (section 8) |
| the design amendment's four models | model 3, with model 4's origin variables as anchor parameters (section 8) |
| auto-dereference of `@a T` and its coercion to `&T` | dropped: `@a T` was refused with RFC-0063. The owning pointer is RFC-0289's `Box<T>` |
| RFC-0065 section 2's elision rules | restated here (section 7); RFC-0065 is refused |

---

## Alternatives considered

### Spelling the anchor of a reference

| Spelling | Example | Against |
|---|---|---|
| Anchor beside the mode (the text to 2026-12-15) | `&r T`, `&r var T` | The anchor reads as part of the mode |
| Named types as the written form (2026-12-18) | `Ref<&items, T>` | Every anchored reference changes form; visual noise. Kept as the desugaring (section 1), which the formatter writes as the sugar |
| Angle brackets after the sigil | `&<items> T` | Looks like type arguments without a type |
| Mode, anchor, type | `&items T`, `&var (p.x, p.y) T` | `&x i64` reads as a binding; needs lookahead for bare names |
| A tick after the sigil (Rust) | `&'items T` | A place is not an anchor; a union needs a second form |
| Braces | `&{items} T` | A notation used only by references |
| Square brackets | `&[items] T` | `&[u8]` is a slice reference, the far more common form |
| A trailing word | `&T from items` | A keyword inside types, far from the `&` it qualifies |

The tuple conflict of the chosen form (`&(i64, bool)` against `&(t) i64`) was weighed against other fixes: a new tuple
type syntax (`.(A, B)`) changes every tuple; requiring `&((A, B))` for a reference to a tuple is a rule for tuples alone;
a sigil before the list (`&~(items) T`) adds a character to every anchored reference; a colon (`&(items): T`) clashes with
function types. Deciding by the token after `)` costs nothing where it is written.

### A third mode: the owning reference (deferred)

`&own(a) T`, desugared to `RefOwn<'a, T>` with a lang key `ref_own`, owns the value and borrows its storage from `a`.
RFC-0301 proposes it; it is not part of this RFC. Nothing here rules it out: `own` after `&` is a mode as `var` is,
`&own(` parses as `&var(` does, and the lang key is free.

| Option | Against |
|---|---|
| Two kinds, `&a` and `#g`, with `&#g` for a loan under a brand (2026-12-19 to 2026-12-20) | Two concepts and a third form; visual noise; more to learn than Rust |
| One kind with a declared role per parameter (`<id #g>`, `<id loan #g>`) | A role is a concept of its own, and use sites still look alike |
| One kind with the role inferred from the type's fields | Unsound for types on raw pointers without marker fields (Rust's `PhantomData`); a private field decides a public property; the role leaks into the rules for existentials, moves and variance |
| One kind, opened anchors empty (chosen) | A value that belongs to a domain and holds a borrow takes two parameters; RFC-0139 collects between mutation blocks |

### Naming a loan of a cell's content

| Spelling | Example | Against |
|---|---|---|
| A domain beside the places | `&(self.items, under 'd) T` | The domain attaches to the whole list, not to the cell's place |
| The owner as a pseudo-field | `&(self.items, 'd.owner) T` | A field that does not exist |
| The cell's content as a place | `&(*self.items) T` | Not a place behind a shared pointer (`Rc<Cell<..>>`), and no place to name in a generic signature (a view's selector) |
| Implied by the cell | `&(self.items) T` | The signature does not show that the result blocks writes |
| Implied by the effect row | `&(self.items) T effects .{ Read<'d> }` | Over-approximates; invisible for private functions, whose rows are inferred |
| Passing the domain | `fun items(&self, d: &Domain<'d>) -> &(self.items, d) T` | Token passing on every cell operation: RFC-0281's `TokenCell`, which option A of metel-core#2518 set aside |
| A named type | `CellRef<'(self.items), T>` | The named form this RFC removes |

### Aspect methods that return cell borrows

| Option | Against |
|---|---|
| A wildcard, `&(self in _) T` | Every caller treats the result as conflicting with every write; the row parameter is still needed |
| A guard type, `type First<'s>: Deref<Target = T>` (Rust's generic associated types) | The named form again, with associated types that take anchors |
| No borrows from aspects, only callbacks | Works today, and is documented as the idiom, but leaves the gap |

---

## Prior art

- **Rust** writes lifetimes `'a` and uses one kind for borrows and brands (`GhostCell`'s `'id`, `gc-arena`'s `'gc`).
  Polonius reads a lifetime as a set of loans, as this RFC does. Matsakis's place-based lifetimes (`&'self.model str`)
  name places as this RFC's anchors do. `gc-arena` collects between `mutate` calls, the design RFC-0139 takes.
- **Swift** made first-class references library types, `Ref` and `MutableRef` (SE-0519, 2026), next to the `borrowing`
  and `inout` parameter conventions. Lifetimes are written on the declaration, `@_lifetime(borrow x)`.
- **Mojo** writes origins in brackets after `ref` (`ref[self.names[0]] String`, `ref[a, b]`): a list of places, as here.
- **Austral** names its reference types `Reference[T, R]` and `WriteReference[T, R]`, with `&[T, R]` and `&![T, R]` as
  their shorthand.
- **C#** lets the library type `Span<T>` follow the compiler's reference rules by declaring it a `ref struct`.

### Where this goes past shipped precedent

1. **Field-path anchors in stored types.** No language checks a field path as the anchor of a struct's field or a type
   argument (`Iter<'(self.items), T>`), or through a library type's projection (RFC-0242 section 1a). What needs showing:
   that field-path anchors survive moving the value that holds them, reborrowing, and variance, and that RFC-0122's
   per-field loans are precise enough to make them useful.
2. **Lending cell content by effects.** A lend excludes writes to the domain by the closure's effective row (RFC-0245
   rule 7a), where GhostCell excludes them by the exclusivity of a `&mut` token. What needs showing: that effective rows
   count every write. Loans of content by place and domain, `p in 'd`, are deferred (metel-core#2576).
3. **An allocator parameter that is also an anchor.** `Box<T, ArenaRef<'(arena)>>` (RFC-0143 section 9.4) puts an
   arena's borrow in the allocator type. See RFC-0289's prior art.

---

## Interactions

- **RFC-0122.** The checking rules: loans, liveness, outlives, reborrow suspension, B1 and B2.
- **RFC-0242.** Guards, iterators and arena boxes take anchors as in section 5; option A of its section 7.
- **RFC-0159.** Abstract regions: an anchor parameter is the region-index substrate's lifetime role; an opened anchor
  its identity role.
- **RFC-0291, RFC-0076.** Opening by a binding (section 3); tokens are opened anchors.
- **RFC-0290.** Domains are opened anchors; cell content is lent by scoped access, never loaned (section 4).
- **RFC-0303.** A lent reference is anchor-generic in the closure's type, so it cannot leave the lend (section 4).
- **RFC-0245.** Effective rows (rule 7a) decide what a closure writes during a lend.
- **RFC-0139.** The collected heap opens `'g` per mutation block (section 9).
- **RFC-0249.** `Ref` and `RefVar` carry the lang keys `ref` and `ref_var` (section 1).
- **metel-core#1123, RFC-0124.** `[T; N]` desugaring to `Array<T, N>` is the same pattern.
- **RFC-0274, RFC-0275.** Aspect objects, function types and closure environments are existentials; their anchor is an
  outlives bound on the hidden type (section 5). Only opened anchors can be hidden.
- **RFC-0289.** `Box<T>` replaces the allocator pointer of the earlier text. Its allocator parameter carries an arena's
  anchor, `Box<T, ArenaRef<'(arena)>>`, and its elision rules for `A` follow section 7.
- **RFC-0124, RFC-0172.** `&[T]` and `&str` are references to unsized types.
- **RFC-0109, RFC-0146, RFC-0302.** Views narrow which fields an operation uses; field-path anchors name which fields a
  reference borrows.

---

## Open questions

Questions 1 and 6, the two that blocked acceptance, are decided; the others do not block it and name where they will
be settled.

1. ~~**The keyword `in`.**~~ Decided 2026-12-21 (language owner): `in`, a contextual word as in `for (x in xs)`; inside an
   anchor list it cannot clash with an expression. `under`, `of` and `through` were the alternatives. The form itself is
   deferred 2026-12-23 (metel-core#2576); the spelling stands for when it comes.
2. ~~**Refinement.**~~ Decided 2026-12-22 (language owner): an implementation may declare a narrower anchor, and callers
   see the aspect's (section 6). Opt-in refinement, as Rust's `#[refine]`, is left for later.
3. ~~**Rows and `Dyn`.**~~ Decided 2026-12-22 (language owner): an aspect's row parameter is invariant; declared,
   checked signs may come later (section 6). Variance inferred from use was the alternative.
4. ~~**Indexed places.**~~ Decided 2026-12-22 (language owner): an index names the whole value, also a constant index on
   `[T; N]`; a position named by a destructuring pattern is its own place (RFC-0122 section 1, RFC-0302). A constant
   index as its own place was the alternative.
5. ~~**Anchors whose referent moves.**~~ Folded into question 7 on 2026-12-22 (language owner): a borrowed value cannot
   move, even when its storage does not move with it (a `Box`ed arena). A marker for stable storage alone is unsound,
   since the new owner may drop the value while its loans live; making the loans travel with the value is the interior
   reference rule. Until then a library may bundle an owner with its dependents as a trusted type (RFC-0242 section 5).
6. ~~**What a left-out anchor of a returned existential means.**~~ Decided 2026-12-21 (language owner): the union of every
   parameter's anchors (section 7, rule 3a), since the short forms have no place to write one; references keep rule 3.
   Rule 3's error was the alternative.
7. **Interior references.** A field that borrows from another field of the same value needs a rule that moving the value
   keeps the reference valid; so does moving an anchor whose dependents live on (question 5, RFC-0242 question 2). It is
   out of this RFC's scope.

   *(Added 2026-12-26, from RFC-0172's rewrite.)* Every type is moved today by copying its bytes, which RFC-0289
   relies on for `Box`. A value whose fields borrow from each other, some foreign types and suspended computations
   need values that do not move, or move only through a hook. Rust serves this with `Pin` and the auto trait
   `Unpin`; its rejected `?Move` would have been a default bound. With RFC-0172 section 2b's default aspects, the
   direct spelling is a default `Move` that such code suppresses, `T: ~Move`. The later RFC chooses between that,
   `Pin`, and storing interior references as offsets.

Not blocking: 7, with 5 folded into it, is settled in a later RFC on self-referential values.

---

## Decision

**Outcome:** Accepted 2026-12-22 (language owner) for v0.18.0, Memory model settlement. The open questions are decided or
assigned in the text; integration into the spec is the next step.

**`'('a, p)` (2026-12-23, language owner).** The earlier text required a space, `'( 'a, p)`, because the lexer reads `'('`
as a character literal. The parser now splits that token wherever an anchor argument may appear (section 2, metel-core#2577). A lexer rule
was set aside: `'('` followed by a letter would have changed `c == '('and d`, which is valid today. Respelling the list
argument (`&(list)`) was set aside because it reads as a reference type.
