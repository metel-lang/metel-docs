---
sidebar_position: 11
---

# Anchors

> **Pending** metel-core#848 the parser and checker do not yet accept anchors; references stay parameters and block-scoped locals.

An **anchor** says what a reference may borrow from. `&(items) T` may borrow only from `items`, `&('a) T` from what the
anchor parameter `'a` stands for. A signature with anchors states, for its caller, which arguments its result keeps
borrowed. The [borrow checker](../ownership/borrow-checking.md) checks every flow against them.

## Reference types

[`&T` and `&var T` are the standard-library types `Ref` and `RefVar`](#spec.types.anchors.reference-types.legality-1),
written with sugar. `&T` is `Ref<T>`, with its anchor left out; `&(items) T` is `Ref<'(items), T>`; `&var(p.x) T` is
`RefVar<'(p.x), T>`. The two types carry the lang keys `ref` and `ref_var`
([Lang Items](../attributes/lang-items.md)), which give them what the library cannot say: the borrow rules, two-phase
borrows and implicit reborrowing at calls, the borrow expressions `&x` and `&var x`, and their variance. `Ref` is
covariant in its anchor and its target; `RefVar` is covariant in its anchor and invariant in its target.

The named form is writable anywhere a type is, `extend<'a, T> Ref<'a, T>: Display` included. The formatter writes the
sugar wherever a reference type is written. What a reference is does not change: `&var T` coerces to `&T` and not the
reverse, `&T` is `Copy` and `&var T` is not, and `&x`, `&var x.field`, `&self` and `&var self` are borrows and receiver
modes, not types.

[In a type, `&(` and `&var(` begin an anchor list](#spec.types.anchors.reference-types.legality-2) when the matching
`)` is followed by a token that can start a type. Otherwise the parenthesis is a tuple or grouped type: `&(i64,
boolean)` is a reference to a tuple, and `&(t) i64` is a reference anchored at `t`. The formatter writes a space
between `)` and the type.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.anchors.reference-types.legality-1}

`&T` and `&(list) T` denote `Ref` applied to the anchor and `T`; `&var T` and `&var(list) T` denote `RefVar`. A left-out
anchor is filled by [elision](#spec.types.anchors.elision.legality-1). `Ref` is covariant in both parameters; `RefVar`
is covariant in its anchor and invariant in its target.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#848" reason="Anchors are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0067](../../../rfcs/3-integrated/rfc-0067-lifetime-anchors.md), [rfc-0242](../../../rfcs/3-integrated/rfc-0242-library-defined-references-and-generalized-place-access.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#848: Anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.anchors.reference-types.legality-2}

In a type, `&(` or `&var(` begins an anchor list when the token after its matching `)` can begin a type; otherwise the
parenthesized text is a type. A type inside an expression is parsed by the same rule and as far as it extends.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#848" reason="Anchors are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#848: Anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Anchor lists

An anchor list is written in parentheses after `&` or `&var` in a reference, and after a tick in a type argument. A
list of several entries is their union, `&(x, y.name) T`. [Its entries are](#spec.types.anchors.anchor-lists.legality-1):

| Entry | Example | What a reference with it may borrow from |
|---|---|---|
| a binding | `items` | `items`, or what `items` borrows from |
| a field path | `self.count`, `p.pos.0` | that field only |
| an anchor | `'a` | the loans the anchor stands for |

In a signature, a parameter `p` names the loans the caller gave the function through `p`: the anchors of `p`'s type,
narrowed to the field path when there is one. `&(list) T` for `list: &List<T>` borrows from whatever the caller's
`list` reference borrows from, and `&var(self.count) i64` for `&var self` borrows only the `count` field of the
caller's value. In a body, a local `p` also names a loan of `p`'s own storage.

[A function's own storage is never part of what a signature names](#spec.types.anchors.anchor-lists.legality-2):
`fun f(s: String) -> &(s) u8` is rejected, since `s` carries no anchor of the caller and its storage ends when `f`
returns. A field path names statically known fields and tuple positions; a place reached through an index, such as
`items[i]`, is named by its whole value, `items`.

An anchor is written with a tick wherever it appears: `<'a>` declares one, `'a` uses one. A tick followed by a name and
a closing quote, `'a'`, is a character literal. [An anchor parameter](#spec.types.anchors.anchor-lists.legality-3) is
declared among the generic parameters of a function, struct, enum, aspect, `extend` block or type alias, before the
type parameters: `struct Pair<'a, 'b, T> { left: &('a) T, right: &('b) T }`.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.anchors.anchor-lists.legality-1}

An anchor list entry is a binding, a field path of statically named fields and tuple positions from a binding, or an
anchor. In a signature a binding must be a parameter, and names the anchors of its type, narrowed to the field path.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#848" reason="Anchors are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0067](../../../rfcs/3-integrated/rfc-0067-lifetime-anchors.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#848: Anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.anchors.anchor-lists.legality-2}

A result type's anchor list may not name a by-value parameter whose type carries no anchor.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#848" reason="Anchors are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#848: Anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.anchors.anchor-lists.legality-3}

Anchor parameters are declared before the type parameters of a generic parameter list, and are written with a tick.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#848" reason="Anchors are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#848: Anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Anchors in other types

[A type that borrows declares anchor parameters](#spec.types.anchors.anchors-in-other-types.legality-1) and takes an
anchor argument for each: `'a` for an anchor, `'( list )` for a list, as in `Iter<'(list), T>`. A type's anchor
arguments are either all written or all left out. A list whose first entry is an anchor is written `'('a, p)`: there
the lexer reads the character literal `'('`, and [the parser splits it](#spec.types.anchors.anchors-in-other-types.legality-3)
into the list's opener and the anchor's tick, as `>>` is split into `> >` to close two argument lists. Type aliases may take anchor
parameters: `type Names<'a> := List<&('a) String>;`.

Storing a borrow into a value gives the value's anchor parameter the loan: storing `&x` into a `Holder<'a>` makes it a
`Holder<'(x)>`, which is then live only while the loan of `x` may be.

[A field's anchor list names only anchors](#spec.types.anchors.anchors-in-other-types.legality-4) in scope, such as
an anchor parameter of its declaration or one a callable type declares, never a binding: a field cannot borrow from
another field of the same value, `&(self.buf) T`, and a block-local `struct Local { r: &(p) i64 }` is written
`struct Local<'a> { r: &('a) i64 }` and built from `&p`. A buffer and views into it are held as an owner with indices,
borrowing from the owner on each access, or with the owner kept outside the value and the value taking an anchor
parameter.

**Bounds.** [`X: 'a`, where `X` is an anchor or a type](#spec.types.anchors.anchors-in-other-types.legality-2),
means that `X` stays valid wherever `'a` is. `where 'long: 'short` lets a `&('long) T` be used as a `&('short) T`;
`where T: 'a` lets a `T` be stored where only `'a`'s loans are allowed.

<!-- doc-example: skip reason="pending: metel-core#848 anchors are not yet implemented" -->
```metel
struct Holder<'a> { r: &('a) i64 }

fun shorten<'long, 'short, T>(x: &('long) T) -> &('short) T where 'long: 'short { x }

fun main() {
    let x := 42;
    let h := Holder(r = &x);      // Holder<'(x)>
    println(*h.r);
}
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.anchors.anchors-in-other-types.legality-1}

A generic type with anchor parameters takes an anchor argument for each, written as an anchor or as a ticked anchor
list; its anchor arguments are all written or all left out.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#848" reason="Anchors are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0067](../../../rfcs/3-integrated/rfc-0067-lifetime-anchors.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#848: Anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.anchors.anchors-in-other-types.legality-2}

A bound `'a: 'b` holds when every loan in the origin of `'a` is in that of `'b`, so a value with anchor `'a` may flow
where `'b` is expected; a bound `T: 'a` holds when every anchor of
`T` outlives `'a`. A function's anchor parameters satisfy only the bounds it declares.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#848" reason="Anchors are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#848: Anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.anchors.anchors-in-other-types.legality-3}

Wherever an anchor argument may appear (the arguments of a type and of an aspect in a bound), the character literal
`'('` directly followed by an identifier, with no space between, is read as
the opener `'(` of an anchor list followed by the anchor `'` and that identifier, so `'('a, p)` and `'( 'a, p)` are the
same list. A character literal is not a type or bound argument: any other one there is a parse error. Expressions
are not affected.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2577" reason="Anchors are not yet parsed; the split comes with them." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2577: Anchors are not yet parsed; the split comes with them._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.anchors.anchors-in-other-types.legality-4}

In the type of a field of a struct or of an enum variant, every entry of an anchor list is an anchor, including the
lists nested in its type and anchor arguments, in an anonymous record type written there, and in a type alias it
names, after expansion. A binding, `self` and a field path are errors there, also when the binding is in scope:
`struct Frame { buf: [u8; 256], head: &(self.buf) [u8] }` is rejected at `self.buf`, and `List<&(self.buf) Node>` as
a field type at the same place. An anonymous record type elsewhere, such as a result type, follows the rules of its
position.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#848" reason="Anchors are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#848: Anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Elision

Where an anchor is left out, [it is filled by position](#spec.types.anchors.elision.legality-1):

1. **In a body,** every anchor is inferred from the loans the borrow checker issues.
2. **In a parameter's type,** each left-out anchor is a fresh anchor parameter of the function, outside any function
   type written in it.
3. **In the result type,** a left-out anchor is the receiver's when the function has a `&self` or `&var self`
   receiver; otherwise it is the one parameter's whose type carries anchors, when exactly one does. Otherwise it is an
   error that lists the parameters the result could borrow from.
4. **In the result type, for an aspect object or a function type,** also inside another type, a left-out anchor is the
   union of every parameter's anchors, the receiver's included, and is never an error.
5. **In a field of a struct or enum,** a left-out anchor borrows from nothing, so the field holds only values that are
   never freed. A reference field that should borrow names its anchor.
6. **In the header of an `extend` block,** each left-out anchor is a fresh anchor parameter of the block, so
   `extend<T> &T: Copy` covers every shared reference.

A parameter whose type is or contains a type parameter counts as carrying anchors, since its argument may. The
receiver rule releases every other argument at the call for a reference result; a returned aspect object or function
type keeps the union of rule 4. A result that must keep another exclusive argument borrowed
names the union, `&var(self, token) T`, and [the compiler warns](#spec.types.anchors.elision.legality-2) when a
function with a receiver takes another exclusive reference and returns an exclusive one with its anchor left out.

[Inside a function type, left-out anchors follow these rules at the function type's own
level](#spec.types.anchors.elision.legality-3): one in its parameters is quantified by it, so `fun(&T): ()` is
`fun<'s>(&('s) T): ()`, a callback that accepts a reference of any anchor and cannot keep it, and one in its result
is the one anchor of its parameters, so `fun(&var T): &var U` is `fun<'s>(&var('s) T): &var('s) U`. What the function
value's captures borrow still follows the position it is written in.

<!-- doc-example: skip reason="pending: metel-core#848 anchors are not yet implemented" -->
```metel
fun first<T>(items: &List<T>) -> &T { &items[0] }                 // rule 3: from `items`
fun either(x: &String, y: &String) -> &String { x }               // error: from `x` or `y`?
fun adder(base: &i64) -> Box<fun(i64): i64> {                      // rule 4: may borrow from `base`
    Box::new([base] |x: i64| -> i64 { *base + x })
}
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.anchors.elision.legality-1}

A left-out anchor is inferred in a body; is a fresh anchor parameter in a parameter type or an `extend` header; in a result type is the receiver's, else that of the only parameter that carries anchors, else an error; for an aspect
object or function type in a result is the union of all parameters' anchors; and in a field borrows from nothing. Inside a function type written in any of these positions, legality-3
decides instead, except for that function value's own anchor.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#848" reason="Anchors are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0067](../../../rfcs/3-integrated/rfc-0067-lifetime-anchors.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#848: Anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.anchors.elision.legality-2}

A function with a `&self` or `&var self` receiver that takes another `&var` parameter and returns a `&var` type with
its anchor left out is warned about.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#848" reason="Anchors are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#848: Anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.anchors.elision.legality-3}

Inside a function type, left-out anchors follow the rules of a signature at that function type's own level. In its
parameter types each is a fresh anchor quantified by that function type; a function type written inside a parameter
type binds its own. In its result type, every left-out anchor, of a reference or of a type argument, is the one anchor
of its parameter types at its own level, else an error that lists the candidates: the count is made on the written
signature, a type parameter fixed outside contributes none, a nested function type's quantified anchors are not
counted, and a nested callable's own anchor is. The own anchor of an aspect object or function type in the result is
still the union of what the parameters hold, type parameters included. The function value's own anchor, what its captures
borrow, follows the position the function type is written in, as legality-1 says; in a type alias, elision applies after the alias is
expanded at its use, so each function type inside it keeps the position it has in the expansion. Elision never quantifies an anchor written in an enclosing signature:
`fun(&('a) T): ()` takes references of `'a`. The anchors a function type declares, `fun<'s>(..)`, are quantified by
it. Inside a written aspect application left-out anchors follow the enclosing position.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#848" reason="Anchors are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0303](../../../rfcs/3-integrated/rfc-0303-anchor-generic-callable-types.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#848: Anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Opened anchors

> **Pending** metel-core#2554 opened anchors are not yet implemented; no construct in this version produces a brand existential.

An anchor is **opened** when a [type-binder pattern](existentials.md#spec.types.existentials.opening.legality-1)
unpacks a [brand existential](existentials.md#spec.types.existentials.the-type.legality-3): `let <'b> a := arena;`
opens `'b`. [An opened anchor is fresh](#spec.types.anchors.opened-anchors.legality-1), so a `Key<'a, T>` from one arena
is never a `Key<'b, T>` of another. [It holds no loans](#spec.types.anchors.opened-anchors.legality-2): a value whose
type mentions it holds nothing through it. [Its owner](#spec.types.anchors.opened-anchors.legality-3) is the value it
was opened for. [A pack hides it only where no second name for its owner can
arise](#spec.types.anchors.opened-anchors.legality-4), and [it is
invariant](#spec.types.anchors.opened-anchors.legality-5).

The rules are stated once here for every construct that will produce a brand: constructors that mint one, brand
blocks, and the opening `let` and `with` of later chapters. In this version none of them exists yet, so a brand
existential reaches a program only by repacking an anchor opened by value.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.anchors.opened-anchors.legality-1}

An opened anchor is equal only to itself. Two anchors opened by value or through `&var` have two owners, by the
[hiding rule](#spec.types.anchors.opened-anchors.legality-4). Two openings of one value through shared access may name
one owner, and are not counted as distinct. Access is judged at the owner: opening by value a package that holds a
shared reference to its owner is a shared opening.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="Opened anchors are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0067](../../../rfcs/3-integrated/rfc-0067-lifetime-anchors.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: Opened anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.anchors.opened-anchors.legality-2}

An opened anchor holds no loans, and none can be added to it: any constraint that would add a loan is an error,
wherever it arises, whether storing a borrow where the anchor is expected, an outlives bound `'x: 'd` or `T: 'd` whose
left side holds a loan, a coercion, or instantiating a generic parameter with it. The diagnostic says that opened
anchors hold no loans. The anchors of a payload count as for any value: a `Cell<'d, &(s) String>` keeps `s` borrowed
while it lives.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="Opened anchors are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0242](../../../rfcs/3-integrated/rfc-0242-library-defined-references-and-generalized-place-access.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: Opened anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.anchors.opened-anchors.legality-3}

The owner of an opened anchor is the value it was opened for. A loan of the owner is an ordinary loan of that place,
and is not the opened anchor. An exclusive opening keeps its loan of the owner by the
[opening rule](existentials.md#spec.types.existentials.opening.legality-4).

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="Opened anchors are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: Opened anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.anchors.opened-anchors.legality-4}

A pack may hide an opened anchor only when the function that packs minted it, or opened it by value from a package it
owns and not through a shared reference, and when no value that mentions it, other than the packed one, is live after
the pack, counting the package it was opened from. The function that packs is the enclosing function wherever its
code sits; an anchor a callback receives as its own parameter was opened by the function that calls it. Every pack that
hides a type hides the anchors that the hidden type mentions and the existential's type does not, whatever the
existential's spelling, and this rule governs them. An outlives bound keeps an anchor visible: `F: 'a`, with `F`
mentioning `'g`, needs `'a` to name `'g`. A place cannot be hidden.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="Opened anchors are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: Opened anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.anchors.opened-anchors.legality-5}

An opened anchor is invariant: it is not shortened and does not unify with another anchor. A generic declaration's
anchor parameter may be given an opened anchor or an ordinary one, and the declaration's rules do not depend on which.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2554" reason="Opened anchors are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2554: Opened anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## What an anchor means

[An anchor names a set of loans, an **origin**](#spec.types.anchors.what-an-anchor-means.legality-1): an anchor
parameter is an origin variable, a place names the loans of that place, and a list is the union of its entries' sets.
So a field path names the loans of that field alone, and a disjoint field stays usable.

An anchor is a bound, not a duration. A `&(x) T` is valid at most while the loans named by `x` are; it stops mattering
at its last use, as every borrow does, and it never extends a loan.
[Every anchor in a live value's type is live](#spec.types.anchors.what-an-anchor-means.legality-2): no position in a
type is exempt. A value whose type has drop glue stays live until its drop for the anchors
[its drop uses](../ownership/borrow-checking.md#spec.ownership.borrow-checking.liveness.legality-2).

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.anchors.what-an-anchor-means.legality-1}

An anchor denotes an origin: a parameter is an origin variable, a binding or field path the loans of that place or,
for a parameter, the anchors of its type, and a list the union of its entries. An origin is a set of loans and
[opened anchors](#spec.types.anchors.opened-anchors.legality-1): an opened anchor is an origin that holds no loans and
only itself as an identity, and `'g: 'a` holds when `'a` holds `'g`. Opened anchors in an origin are identities, not
loans, and conflict with nothing.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#848" reason="Anchors are not yet implemented." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0067](../../../rfcs/3-integrated/rfc-0067-lifetime-anchors.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#848: Anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.types.anchors.what-an-anchor-means.legality-2}

Every free anchor in the type of a live value is live at that point. An anchor quantified by a function type or a
`for<..>` within the type is not free: it stands for no loans of its own. The anchors a call instantiates it with are
free anchors of that call's arguments and result, and ordinary liveness follows them, so after `let r := id(&x)` the
loan of `x` stays live while `r` is. A value live only because its drop is ahead keeps live
only the anchors its drop uses ([liveness](../ownership/borrow-checking.md#spec.ownership.borrow-checking.liveness.legality-1)).

<!-- rfc.py:exemption kind="blocked" ref="metel-core#848" reason="Anchors are not yet implemented." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#848: Anchors are not yet implemented._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Syntax

```text
ReferenceType    → "&" AnchorList? Type
MutReferenceType → "&" "var" AnchorList? Type
AnchorList       → "(" AnchorEntry ( "," AnchorEntry )* ")"
AnchorEntry      → ANCHOR | AnchorPlace
AnchorPlace      → ( IDENTIFIER | "self" ) ( "." ( IDENTIFIER | INTEGER ) )*
ANCHOR           → "'" IDENTIFIER
GenericParam     → ANCHOR | ...
TypeArg          → ANCHOR | "'" AnchorList | ...     // "'('" + IDENTIFIER is split here (legality-3)
BoundArg         → ANCHOR | "'" AnchorList | ...     // the same split
WhereConstraint  → ( ANCHOR | Type ) ":" ANCHOR | ...
FunType          → FunTypeQualifier* "fun" AnchorParams? "(" TypeList? ")" ( ":" Type )?
AnchorParams     → "<" ANCHOR ( "," ANCHOR )* ">"
Bound            → "for" AnchorParams TypePath ( "<" BoundArg ( "," BoundArg )* ","? ">" )? | ...
DynType          → "dyn" ( "for" AnchorParams )? NamedType ( "+" NamedType )*
```

The anchor list after `fun` or `for` is a delimited span, and the retired `fun(..) -> R` stays an error with
`AnchorParams` written, as without.
