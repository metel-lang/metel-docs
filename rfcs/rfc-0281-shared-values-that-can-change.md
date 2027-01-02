---
id: rfc-0281
title: "Shared Values That Can Change"
date: '2026-12-04'
status: refused
bucket: extended
updated: '2026-12-21'
tracking: 'https://github.com/metel-lang/metel-core/issues/2518'
---

> **Status — under review (2026-12-15).** scheduled into v0.18.0 (gap analysis, language owner 2026-12-15)

> **Status — refused (2026-12-21).** metel-core#2518 chose option A, shared mutation as an effect (RFC-0290, RFC-0300), on 2026-12-20; untracked cells cannot be combined with it (RFC-0290 section 7, option C)

## Summary

Some values are shared and still have to change: a counter that several objects hold, a cache behind a shared reference, the
links of a graph. `&T` does not allow a change, and `&var T` does not allow sharing. This RFC collects the types that allow
both, states the rule that each has to keep, and says what the rest of the language must not assume once they exist.

RFC-0145 (`static`) and RFC-0199 (`Lazy<T>`) both need such a type, and garbage-collected types will too. No RFC owned it
until now. All names are illustrative. Nothing here is accepted or implemented.

## Motivation

```metel
struct Button { label: String, clicks: Cell<i64> }

fun press(b: &Button) { b.clicks.set(b.clicks.get() + 1); }
```

Without `Cell`, `press` needs `&var Button`, and then only one part of the program can hold the button.

---

## 1. The rule

While a reference to the content exists, nothing else may change or remove the content. Every type below keeps this rule in
a different way:

| Type | How it keeps the rule | Cost | Fails |
|---|---|---|---|
| `Cell<T>` | Never gives out a reference. Values are copied or moved in and out | none | never |
| `RefCell<T>` | Counts the references at run time | a counter | at run time, when used twice |
| `TokenCell<T, 'b>` | A token with the same brand must be borrowed. `&var` token gives exclusive access | none at run time | never. One token for a whole group |
| `Mutex<T>` | Waits until no one else has access | a lock | can deadlock |

`Cell` is the base and the first to add. The others can be written as libraries with `unsafe` (RFC-0026), or on brands
(RFC-0076).

## 2. `Cell<T>`

```metel
extend<T> Cell<T> {
    fun replace(&self, value: T) -> T;      // the old value comes out
    fun set(&self, value: T);               // the old value is dropped
}
extend<T: Copy> Cell<T> { fun get(&self) -> T; }
extend<T: Default> Cell<T> { fun take(&self) -> T; }
```

- `&var Cell<T>` gives `&var T`, since nobody else has access.
- `set` drops the old value **after** the new one is in place, because its destructor may reach the same cell.
- `set` needs `T: Discard`. A linear value is exchanged with `replace`, and the result must be consumed.
- For a field, `Cell<Point>` allows a change of the whole point. Changing one field reads, changes and writes back. A view
  of the fields as cells, from `&Cell<Point>` to `&Cell<i64>`, is possible for structs and not for enums.

## 3. What `&T` no longer means

With these types, `&T` means "shared", and not "will not change". The following rely on "will not change":

| Assumption | With a `Cell` inside |
|---|---|
| Two reads through `&T` give the same result | not true |
| A refinement that was checked stays true (RFC-0202) | not true for a predicate that reads the cell |
| An opened existential keeps its hidden type (RFC-0274) | not true. It must not be opened inside a cell |
| A proof about a named value stays true (RFC-0279) | not true |
| A comptime value can be shared between uses (RFC-0132) | a cell must not be in one |
| A key in a map keeps its hash | the author's responsibility |
| `&T` can be sent to another fiber | only if `T: Sync`, and `Cell` is not |

So the language needs to know whether a type can contain a cell that is stored directly in it. This is a fact that follows
from the fields, like `Copy`. Proposed: an automatic marker, here called `Frozen`, that every type has unless a field lacks
it. A pointer to a cell does not count, because the content is elsewhere. Generic code that relies on "will not change"
asks for `T: Frozen`.

## 4. Fibers

`Cell` and `RefCell` can move to another fiber and cannot be shared between two (`Send`, not `Sync`). `Mutex` can be shared
when its content is `Send`. This keeps the promise of RFC-0003 that there are no data races.

## 5. What the kernel must provide

Reading and writing a shared field are operations of their own, beside reading and assigning a place. They are never
reordered as if the field could not change. If a tracing collector is ever added, this is also the place where it would
see every change.

---

## Tests for the design

1. A counter behind two shared references.
2. A list of listeners that a listener changes while it is being called.
3. A value whose destructor writes to the cell that held it.
4. A linear value in a cell.
5. An enum in a cell, with a reference to the content of one variant: there must be no way to get one.
6. A graph with links in both directions, with `TokenCell` and with `Cell`.

## Interactions

- **RFC-0074, RFC-0158.** `Rc<T>` shares. It needs a cell inside to change.
- **RFC-0076.** Brands for `TokenCell`.
- **RFC-0145.** A `static` that can change is one of these types. `Cell` is not `Sync`, so it needs `Mutex` or a token.
- **RFC-0199.** A `Lazy<T>` behind `&` is a cell that is written once.
- **RFC-0242.** It separates who keeps a value alive from who may access it. The types here are about access only.
- **RFC-0122.** The borrow check treats the methods of `Cell` as ordinary calls with `&self`.

## Alternatives considered

1. **Only tokens**, as RFC-0145 suggests. There is no check at run time and no failure. Every function that changes something
   takes the token as a parameter, which is a lot for a counter.
2. **Fields marked as changeable**, `shared var clicks: i64`. Shorter to use. The rule would be the same, the type of the
   field would not show it, and it needs syntax.
3. **No such types in safe code.** A cache and a graph would need `unsafe` in each library that has one.
4. **Shared mutation as an effect (RFC-0290).** Cells live in a branded mutation domain, and reading or writing one is an
   operation of a `Mutate<'d>` effect in the function's row. `&T` keeps its promise in code without the effect, no
   `Frozen` marker is needed, and lending the content of a cell is checked when the program is compiled instead of
   counted at run time. It needs brands and effect rows, and it cannot be combined with the untracked cells of this RFC
   (RFC-0290 section 7).

## Open questions

1. Which types come first? Proposed: `Cell` and `Mutex`, then `TokenCell` with brands. `RefCell` only if the others leave a
   real gap.
2. Is `Frozen` a marker that users can see and write as a bound, and what is it called?
3. Do field views of section 2 wait for the projections of RFC-0242?
4. `RefCell` gives out a guard. What happens when the guard is forgotten, and can the guard be linear?

## Decision

**Outcome:** *(pending)*
