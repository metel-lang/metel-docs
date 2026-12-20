---
id: rfc-0067
title: "Lifetime Anchors"
date: '2026-06-28'
updated: '2026-12-20'
status: under-review
tracking: 'https://github.com/metel-lang/metel-core/issues/2557'
bucket: core
---

> **Status — under review (2026-12-18).** scheduled into v0.18.0 (gap analysis, language owner 2026-12-15). Rewritten
> 2026-12-18 from the syntax up (language owner): the reference types are named types, `Ref<T>` and `RefVar<T>`, with
> `&T` and `&var T` as their shorthand, and an anchor is written only as a type argument.

## Summary

A reference's type says what the reference may borrow from. This RFC calls that its **anchor** and decides how it is
written and what it means:

- `&T` and `&var T` are shorthand for `Ref<T>` and `RefVar<T>`, the language's two reference types, which `std` declares
  and the compiler finds by their lang keys (RFC-0249).
- An anchor is a type argument marked with `&`. `Ref<&items, T>` borrows from `items`. An anchor names a binding, a field
  path of one (`&self.count`), a union of these (`&(x, y)`), or an abstract anchor declared among the generic parameters
  (`<&a>`).
- Every type that borrows takes its anchor the same way: `Ref<&a, T>`, `Iter<&a, T>`, `Guard<&m, T>`.
- A brand, written `#name` (RFC-0291), is an identity and holds no loan. `&#g` is the anchor that is a loan under a brand: a loan of the
  value the brand was opened for, which keeps the brand's identity where it is declared (`Gc<&#g, T>`).
- The one bound on anchors is an outlives bound, `X: &a`, where `X` is an anchor or a type: `where &long: &short`,
  `where T: &a`. Aspect objects and function types state their anchor this way on their hidden type.
- An anchor may be left out of any type. Elision (section 4) infers it, and most signatures write none.
- An anchor denotes a set of loans, not a scope. A reference is valid at most while those loans are, and the borrow
  checker (RFC-0122) decides where each loan ends.

```metel
fun first<T>(items: &List<T>) -> &T                                 // elided: borrows from `items`
fun get<T>(list: &List<T>, index: u64) -> Ref<&list, T>             // from one parameter of two
fun longer(x: &String, y: &String) -> Ref<&(x, y), String>          // from either

extend Widget {
    fun counter(&var self) -> RefVar<&self.count, i64> { &var self.count }   // from one field
}

struct Iter<&a, T> { list: Ref<&a, List<T>>, pos: u64 }             // an abstract anchor
fun iter<T>(list: &List<T>) -> Iter<&list, T> { Iter(list = list, pos = 0) }
```

This replaces the text of 2026-06-28 to 2026-12-15, which wrote anchors as `&r T` and `&r var T` and also covered the
allocator pointer `@a T`. Section 8 says where each part of it went.

---

## Motivation

### A signature has to say what a reference borrows from

Inside a function body the borrow checker works from the loans it issues itself (RFC-0122). At a call it sees only the
callee's signature, so the signature must say which arguments a returned reference may borrow from, and a struct that
stores a reference must say the same in its field's type (metel-core#274). Without it the release has no single rule for
whether a borrow may escape (metel-core#2557). Elision covers most signatures; an anchor is the spelling for the rest.

### The earlier spelling read as part of the mode

`&r T` and `&r var T` put a bare binding name beside `&` and the `var` mode. The anchor and the mode keyword were both bare
words in one slot, so forms that mean very different things differed by one word or by word order alone, and an anchor
named like a keyword read as a mode.

### The types that borrow are named types

RFC-0242 makes guards, iterators and arena boxes ordinary named types that carry their anchor as a type argument:
`Guard<&m, T>`, `Iter<&a, T>`. A sigil-based anchor would have been a second notation used by references alone. With
`Ref` and `RefVar` as named types, every anchor is written in one place, `< >`, the place where `<&a>` declares it.

The same direction is taken elsewhere: Swift made first-class references two standard-library types, `Ref` and
`MutableRef` (SE-0519, 2026), and Mojo's `Pointer` and `Span` take their origin as a parameter.

---

## Proposal

### 1. Reference types

| Shorthand | Named type | Reference |
|---|---|---|
| `&T` | `Ref<T>` | shared |
| `&var T` | `RefVar<T>` | exclusive |

- **They are the language's reference types.** `std` declares `Ref` and `RefVar` with lang keys (RFC-0249), so that their
  implementations, such as `extend<T> Ref<T>: Copy`, are written in `std`. Their rules are the language's (RFC-0122): a
  library cannot change them. This is option A of RFC-0242 section 7 (metel-core#2117), one primitive reference, which now
  has a name.
- **Both spellings are accepted wherever a type is.** The formatter writes the shorthand when no anchor is written and
  the named type when one is. The shorthand takes no anchor: an anchored reference is always `Ref<&a, T>`.
- **Expressions and receivers do not change.** `&x`, `&var x.field`, `&self` and `&var self` are borrows and receiver
  modes, not types. `&x` has type `Ref<T>`, with its anchor inferred.
- **What a reference is does not change.** `RefVar<T>` coerces to `Ref<T>` and not the reverse; `Ref<T>` is `Copy` and
  `RefVar<T>` is not; `Ref<[T]>`, written `&[T]`, is a slice (RFC-0124).
- **Diagnostics print the anchor when it matters:** "cannot borrow `names` as exclusive: `first` (a `Ref<&names,
  String>`) is used at line 9."

### 2. Anchors

An anchor argument is `&` followed by one of:

| Form | Example | What a reference with this anchor may borrow from |
|---|---|---|
| a binding | `&items` | `items`, or what `items` borrows from |
| a field path | `&self.count`, `&p.pos.0` | that field only |
| an abstract anchor | `&a`, declared as `<&a>` | what the user of the declaration supplies |
| a union | `&(x, y.name)` | any of the listed anchors |
| a loan under a brand | `&#g` | the value brand `#g` was opened for |

**A binding or field path.**

- *In a signature*, `&p` for a parameter `p` names the loans the caller gave the function through `p`: the anchors of
  `p`'s type, narrowed to the field path when there is one. `Ref<&list, T>` for `list: &List<T>` borrows from whatever
  the caller's `list` reference borrows from. `RefVar<&self.count, i64>` for `&var self` borrows only the `count` field of
  the caller's value.
- *In a body*, `&p` for a local `p` also names a loan of `p`'s own storage.
- A function's own storage is never part of what a signature names. `fun f(s: String) -> Ref<&s, u8>` is rejected: `s`
  carries no anchors of the caller, and its storage ends when `f` returns.

**Field paths** name statically known fields and tuple elements, the places that RFC-0122 tracks separately. A place
reached through an index, such as `items[i]`, is named by its whole value, `&items`.

**Abstract anchors** are declared among the generic parameters of a function, struct, enum, aspect, `extend` block or type
alias, as `<&a>`. They come before the type parameters, and a type's anchor arguments are either all written or all left
out:

```metel
struct Pair<&a, &b, T> { left: Ref<&a, T>, right: Ref<&b, T> }

fun lefts<&a, &b, T>(p: Pair<&a, &b, T>) -> Ref<&a, T> { p.left }
```

**Loans under a brand.** A brand is written `#name` and declared `<#g>`. It is a kind of its own, neither a type nor an
anchor, and it is opened as the hidden parameter of an existential (RFC-0274 section 1, RFC-0291): `let heap :=
GcArena::new();` opens `#heap`. A brand is an identity: a value that carries it, such as a token, a cell, a root or the
arena itself, holds no loan, so an exclusive borrow of the arena or token does not conflict with it. `&#g` is the
anchor that adds a loan to the identity:

| Written | Identity | Loan | Example |
|---|---|---|---|
| `&heap` | no | a loan of `heap` | `Ref<&heap, Node>` |
| `#g` | yes | none | `Root<#g, T>`, `Cell<#b, T>`, `GcArena<#g>` |
| `&#g` | yes | a loan of `#g`'s owner | `Gc<&#g, T>` |

1. **The owner.** A brand opened from `exists<#g> X<#g>` (RFC-0274, RFC-0291) has the owner type `X<#g>`. A loan under
   `#g` is a loan of a value of that type. A brand given to a body together with a value, by a function generic over the
   brand (`once fun<#d>(Domain<#d>): R`, written `with d := domain();` by RFC-0291), has that value's type as owner. A
   brand that is not opened for a value, such as one introduced by a block, has no owner, and `&#g` with it is an error.
2. **The conflict.** An exclusive borrow of any place whose type is `#g`'s owner type conflicts with every live loan under
   `#g`. The rule is stated by type, so it holds in a function that receives only `&var GcArena<#g>`, and it stays sound
   if values of the owner type can be copied.
3. **Variance is the declaration's.** A parameter declared `<&#g>` introduces the brand `#g` and takes loans under it; it
   cannot be shortened or unified with another brand, so a `Gc<&#g, T>` stays in its arena. A `&#g` given for an ordinary
   `<&a>` parameter is a loan like any other: it can be shortened and joined in a union, and the identity is not kept.
   `Ref<&(#g, #h), T>`, a reference into an object of either of two arenas, is accepted.
4. **Storage the owner owns.** A loan under `#g` held inside a value that the owner itself stores (a handle in a field of
   an arena object) is not a live loan of the owner. A loan under `#g` held anywhere else follows the ordinary rules, and
   elision and anchor flow carry it: `&n.value` for `n: Gc<&#g, Node<#g>>` is a `Ref<&#g, i64>`, and a closure that
   captures `n` carries `&#g`.
5. **Bounds** take it like any anchor: `where &a: &#g`, `where T: &#g`.
6. **Effects over a brand are uses of its owner.** Where effects are indexed by a brand (RFC-0290's `Read<#d>` and
   `Write<#d>`), an operation of `Write<#d>`, or a call whose row has it, is an exclusive use of `#d`'s owner, and one of
   `Read<#d>` a shared use. A call whose row has `Write<#e>` or `..E`, where `#e` or `E` may be `#d` (RFC-0290 section 3,
   brand distinctness), counts as a write to `#d`. So a reference with a loan under a domain's brand, such as the
   `Ref<&(self, #d), T>` that RFC-0290's `Cell::borrow` returns, can be returned and kept, and the borrow checker rejects
   a write to the domain while it is live. A loan under a brand taken at a place, such as the cell that `Cell::borrow`
   is called on, is recorded there: an operation on another cell conflicts with it only when the two places may be the
   same, while a call conflicts with every loan under the brand (RFC-0290 section 3, "Loans at a place"). Everything
   that runs at a point counts there: a drop counts as a call with its destruction summary, an unknown summary as both a
   read and a write, and performing an operation as a call with its own entry joined with the row its interface declares for its handlers
   (RFC-0245 rule 7a), an undeclared row as unknown. A call counts with its effective row: its row joined with its
   operation entries' handler rows and with the destruction summaries of the values it consumes, every entry kept.

RFC-0139's collection rule is rule 2 with `collect(&var self)` on `GcArena<#g>`: "a value exposes `#g`" is "its anchors
include `&#g`".

**Outlives bounds** are written `X: &a` in a `where` clause and mean that `X` stays valid wherever `a` is. `X` is an
anchor or a type:

- `where &long: &short`: a `Ref<&long, T>` may be used as a `Ref<&short, T>`.
- `where T: &a`: everything a `T` borrows from outlives `a`, so a `T` may be stored where only `a`'s loans are allowed.

```metel
fun shorten<&long, &short, T>(x: Ref<&long, T>) -> Ref<&short, T> where &long: &short { x }

struct Handlers<&a, E> { list: List<Box<exists<H: Handler<E> where H: &a> H>> }

extend<&a, E> Handlers<&a, E> {
    fun add<H: Handler<E>>(&var self, h: H) where H: &a { self.list.push(Box::new(h)); }
}
```

An outlives bound is the only bound on anchors. `+` keeps its one meaning on aspect objects, adding an aspect
(RFC-0286).

### 3. Anchors in other types

- **Any type** that borrows declares anchor parameters and takes anchor arguments the same way: `Iter<&list, T>`,
  `Guard<&self, T>` (RFC-0242), and an arena's allocator `ArenaRef<&arena>` in `Box<T, ArenaRef<&arena>>` (RFC-0289
  section 10.1).
- **Aspect objects and function types** are shorthand for existentials (RFC-0274): `dyn Shape` for
  `exists<T: Shape> T`, and `fun(i64): i64` for an existential over `Call`. Like `&T`, the shorthand leaves the anchor
  out, and elision (section 4) supplies it. The long form states it as an outlives bound on the hidden type, inside the
  existential's binder so that it cannot be read as the enclosing function's `where`:

  | | Shorthand, anchor left out | Long form, anchor written |
  |---|---|---|
  | Reference | `&T` | `Ref<&a, T>` |
  | Aspect object | `dyn Shape` | `exists<T: Shape where T: &arena> T` |
  | Function type | `fun(i64): i64` | `exists<F: Call<.{ .0: i64 }, i64> where F: &base> F` |

  RFC-0274 owns the existential's syntax; this RFC fixes only that its anchor is an outlives bound.
- **Type aliases** may take anchor parameters: `type Names<&a> = List<Ref<&a, String>>`.

### 4. Elision

Where an anchor is left out:

1. **In a body,** every anchor is inferred from the loans the checker issues (RFC-0122).
2. **In a parameter's type,** each left-out anchor is a fresh abstract anchor of the function.
3. **In the result type,** a left-out anchor is the receiver's when the function has a `&self` or `&var self` receiver;
   otherwise it is the one parameter's whose type carries anchors, when exactly one does. Otherwise it is an error that
   lists the parameters the result could borrow from. The receiver rule can be unsound for an API whose result must also
   keep another argument borrowed: `fun borrow_mut(&self, token: &var Token<#b>) -> &var T` would release the token at
   the call. Such a result names the union, `RefVar<&(self, token), T>`, and the compiler warns when a function with a
   receiver takes another exclusive reference and returns an exclusive one with an elided anchor (RFC-0242 section 5).
4. **In a field of a struct or enum,** a left-out anchor borrows from nothing, so the field holds only values that are
   never freed. This is what an owned `Box<dyn Shape>` field needs. A reference field that should borrow names its
   anchor: storing `&x` of a local in `struct Holder { r: &i64 }` is rejected, with a fix-it that declares
   `struct Holder<&a> { r: Ref<&a, i64> }`. RFC-0289 section 10.1's left-out allocator, the global heap in a field, is
   this rule: the global heap is the allocator that borrows from nothing.
5. **In the header of an `extend` block,** each left-out anchor is a fresh abstract anchor of the block, so
   `extend<T> &T: Copy` covers every shared reference.

Rules 2 and 3 apply to aspect methods as to functions. The rules treat the hidden type of an aspect object or a
function type as they treat a reference: its anchor is left out, and the rule for its position supplies it. In rule 3 a
parameter whose type is or contains a type parameter counts as carrying anchors, since its argument may.

```metel
fun first<T>(items: &List<T>) -> &T                 // rule 3: from `items`
fun name(&self) -> &String                          // rule 3: from `self`
fun either(x: &String, y: &String) -> &String       // error: the result could borrow from `x` or `y`

fun adder(base: &i64) -> fun(i64): i64 {            // rule 3: the closure borrows from `base`
    [&base] |x: i64| -> i64 { *base + x }
}
fun views(arena: &Arena) -> List<dyn Shape>         // rule 3: from `arena`

struct Shapes { items: List<Box<dyn Shape>> }       // rule 4: the shapes borrow from nothing
```

When elision cannot decide, the long form is written:

```metel
fun labeled<&a, T: Show>(prefix: Ref<&a, String>, value: T)
    -> exists<F: Call<.{}, String> where F: &a> F
    where T: &a
{
    [prefix, value] || -> String { "${prefix}${value.show()}" }
}
```

### 5. What an anchor means

An anchor names a set of loans, which RFC-0122 calls an **origin**. This is model 3 of the earlier text's "Decision
boundary": anchors are the written notation, and their meaning is a set of loans. An abstract anchor is an origin
variable, which is model 4's construct.

- **An anchor is a bound, not a duration.** A `Ref<&x, T>` is valid at most while the loans named by `&x` are. It stops
  mattering at its last use, as every borrow does under RFC-0122's liveness rule, and it never extends a loan.
- **A union is the union of the sets.** A field path names the loans of that place alone, so a disjoint field stays
  usable:

```metel
fun pick(flag: boolean, p: &var Point) -> RefVar<&(p.x, p.y), i64> {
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

### 6. Under B0

The syntax does not depend on how far references may escape. `Ref`, `RefVar`, the shorthand, anchor arguments and
elision can land together, and RFC-0122 sets which escapes are checked at each stage (B0, B1, B2). Until stored
references are checked, the anchor of a struct field is written and recorded but checked only as far as RFC-0122's stage
allows (metel-core#274).

### 7. In Metel-Core

`Ref` and `RefVar` are Core's reference type in its two modes. Each anchor elaborates to an origin variable with the
constraints its form implies: a parameter's anchors, the loans of a field, the union of a list. The shorthand and elision
are surface notation and do not reach Core.

### 8. Where the earlier text went

| Earlier text | Now |
|---|---|
| `&r T`, `&r var T` | `Ref<&r, T>`, `RefVar<&r, T>` (sections 1 and 2) |
| `<&r>` declarations | kept |
| ordering bounds `<&s, &t: &s>` | `where &t: &s` (section 2) |
| "valid for exactly as long as `r` is in scope" | a bound on validity; liveness ends a borrow earlier (section 5) |
| the design amendment's four models | model 3, with model 4's origin variables as abstract anchors (section 5) |
| auto-dereference of `@a T` and its coercion to `&T` | dropped: `@a T` was refused with RFC-0063. The owning pointer is RFC-0289's `Box<T>` |
| moving out of `@a T` | dropped; moving out of a `Box` is RFC-0289's |
| RFC-0065 section 2's elision rules | restated here (section 4); RFC-0065 is refused |

The earlier open questions are answered here: whether an anchor survives liveness (section 5), at what granularity
(section 2), what stored references need (section 4, rule 4), whether `<&r>` stays (it does, and anchors name bindings
as RFC-0122's diagnostics do), and whether anchors are names for origins (they are).

---

## Alternatives considered

### Spelling the anchor

| Spelling | Example | Against |
|---|---|---|
| Anchor beside the mode (the earlier text) | `&r T`, `&r var T` | The anchor reads as part of the mode |
| Braces | `&{items} T` | A notation used only by references; every other borrowing type takes its anchor in `< >` |
| Angle brackets after the sigil | `&<items> T` | Looks like type arguments without a type; the same split as braces |
| A tick | `&'items T`, `&'(x, y) T` | `'` already starts a character literal; a union needs a second form; Rust's lifetimes look the same and mean a region of code |
| A trailing word | `&T from items` | A keyword inside types; the anchor sits far from the `&` it qualifies |
| Square brackets | `&[items] T` | `&[u8]` is a slice reference: the two are told apart only by what follows `]` |
| A keyword with brackets (Mojo) | `ref[items] T` | A second way to write a reference |

### The reference types

| Option | Against |
|---|---|
| Named types only, `Ref<T>` everywhere | Longer for the common case, an unanchored parameter |
| The shorthand for unanchored references only, a bare `Ref<T>` rejected | A rule for `Ref` alone: every other type may leave out its anchors |
| Anchors on aspect objects and function types after `+` (Rust's `dyn Shape + 'a`) | `dyn Shape + &arena`, `fun(i64): i64 + &base`: `+` already adds an aspect (RFC-0286), and a second bound form beside `X: &a` |
| Anchor slots always visible, `Iter<&_, T>` and `Ref<&_, T>` (Rust's `elided_lifetimes_in_paths` lint) | Every guard and iterator signature grows; the formatter's preference gives one written form without it |
| `&` and `&var` as parameter conventions, with a separate first-class `Ref<&a, T>` (Swift, Mojo) | Two kinds of reference, one of them second-class |

### Anchors and brands as one concept

Anchors and brands could share one sigil and one kind: `#x` names a value at the type level, and each parameter declares
what its type does with it: borrows from it (`<#a>`, the default), belongs to it (`<id #g>`), or both (`<id loan #g>`).
This is RFC-0159's one region index with roles, and Rust's lifetimes, which serve as both borrows and brands (`GhostCell`,
`gc-arena`), with the role following from variance. The rules still differ by role (only a loan can be shortened, joined
in a union or narrowed to a field; only an identity can be hidden in an existential or survive a move), so the merge saves
notation, not concepts. The role cannot be a bound: it says how the type uses the name, not what a caller must supply, and
as a bound it would make a type that stores a `Gc` declare a loan it never holds.

It was compared with the separate design on four cases (2026-12-19): a collected arena, a token-gated cell, a mutex guard
and a branded arena. The cell and the guard read equally well. Where loans and brands meet, the merged form hides which
values hold a loan:

```metel
// separate                                                  // merged
let n := ring.get(heap = heap);    // Gc<&#g, Node<#g>>       // Gc<#g, Node<#g>>
let node: Box<Node, BrandedArenaRef<&#arena>> := ..         // Box<Node, BrandedArenaRef<#arena>>
let key: Key<#arena, Node> := ..                            // Key<#arena, Node>
// arena.reset();  error: `node` holds a loan; `key` does not
```

In the merged form `node` and `key` look alike, and only the declarations of `BrandedArenaRef` and `Key` say that one
blocks `reset` and the other does not. These are the cases brands exist for, so the design keeps the two kinds separate
(language owner, 2026-12-19).

---

## Prior art

- **Swift** made first-class references library types, `Ref` and `MutableRef` (SE-0519, accepted with that rename in
  2026), next to the `borrowing` and `inout` parameter conventions. Lifetimes are written on the declaration,
  `@_lifetime(borrow x)`, which cannot describe a stored reference.
- **Mojo** writes origins in brackets after `ref` (`ref[self.names[0]] String`, `ref[a, b]`). Its `Pointer[T, origin]` and
  `Span[T, origin]` take the origin as a parameter; mutability is part of the origin.
- **Austral** names its reference types `Reference[T, R]` and `WriteReference[T, R]`, with `&[T, R]` and `&![T, R]` as
  their shorthand.
- **Rust** writes lifetimes as `'a`. Its project goals on field projections and reborrow traits are the work of letting a
  library pointer do what `&mut` does. Matsakis's place-based lifetimes (`&'self.model str`) name places as this RFC's
  anchors do.
- **C#** lets the library type `Span<T>` follow the compiler's reference rules by declaring it a `ref struct`.

### Where this goes past shipped precedent

Two parts of this design have no shipped precedent, and review should test them rather than rely on the languages above:

1. **Field-path anchors in stored types.** Mojo ships place origins on references and function results
   (`ref[self.names[0]]`), and Rust's place-based lifetimes (`&'self.model str`) are an idea in a 2024 blog post, not a
   proposal. No language checks a field path as the anchor of a struct's field or a type argument
   (`Iter<&self.items, T>`), or through a library type's projection (RFC-0242 section 1a). What needs showing: that
   field-path anchors survive moving the value that holds them, reborrowing, and the variance of the types that carry
   them, and that RFC-0122's per-field loans are precise enough to make them useful.
2. **An allocator parameter that is also an anchor.** `Box<T, ArenaRef<&a>>` (RFC-0289 section 10.1) puts an arena's
   borrow in the allocator type, and elision makes the parameter generic. No language ships this: Rust's
   `Box<T, A = Global>` has been unstable since 2016, and its arena boxes (`bumpalo`'s `Box<'a, T>`) are separate handle
   types. See RFC-0289's prior art for what has to be shown.

---

## Interactions

- **RFC-0122.** The checking rules: loans, liveness, outlives, reborrow suspension, B0 to B2.
- **RFC-0242.** Guards, iterators and arena boxes take anchors as in section 3; option A of its section 7.
- **RFC-0159.** Abstract regions: an abstract anchor is the region-index substrate's lifetime role, and a brand its
  identity role.
- **RFC-0291, RFC-0076.** Brands, opened at a binding; `&#g` is a loan under one (section 2).
- **RFC-0139.** Garbage-collected arenas: handles are `Gc<&#g, T>`, and the collection rule is section 2's rule 2.
- **RFC-0249.** `Ref` and `RefVar` are declared in `std` and found by lang keys.
- **RFC-0274, RFC-0275.** Aspect objects, function types and closure environments are existentials; their anchor is an
  outlives bound on the hidden type (section 3), whose place in RFC-0274's syntax that RFC settles.
- **RFC-0289.** `Box<T>` replaces the allocator pointer of the earlier text. Its allocator parameter (section 10.1)
  carries an arena's anchor, `Box<T, ArenaRef<&a>>`, and its elision rules for `A` follow section 4.
- **RFC-0124, RFC-0172.** `&[T]` and `&str` are `Ref<[T]>` and `Ref<str>`.
- **RFC-0109, RFC-0144, RFC-0146.** Views narrow which fields an operation uses; field-path anchors name which fields a
  reference borrows.

---

## Open questions

1. **The exclusive type's name.** `RefVar<T>` follows `&var`; `MutableRef<T>` follows Swift.
2. **The union form.** `&(x, y)` against a separator such as `&x | &y`.
3. **Indexed places.** Whether an anchor may name `items[i]`, or only `items`, while RFC-0122 tracks an index as the
   whole value.
4. **Anchors whose referent moves.** A borrowed value cannot move; RFC-0242's question 2 asks for values whose storage
   does not move with them.
5. **What a left-out anchor of a returned existential means.** Rule 3 asks for the anchor when two parameters could
   supply it. The alternative is the union of every parameter's anchors, as Rust's return-position `impl Trait` captures
   every lifetime in scope: never an error, but the result keeps every argument borrowed.
6. **Loans under a brand.** Whether a parameter declared `<&#g>` introduces the brand or needs `#g` declared beside it
   (`<#g, &#g>`), and whether rule 4 of "Loans under a brand" holds for every owner or needs the owner type to declare
   what it stores.
7. **Interior references.** A field that borrows from another field of the same value needs a rule that moving the value
   keeps the reference valid. It is out of this RFC's scope.

---

## Decision

**Outcome:** *(pending)*
