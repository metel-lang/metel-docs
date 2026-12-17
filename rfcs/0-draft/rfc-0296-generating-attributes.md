---
id: rfc-0296
title: "Generating Attributes"
date: '2026-12-16'
status: draft
bucket: undecided
---

> **Draft (language owner, 2026-12-16).** Split out of RFC-0095 when its attribute model was revised: an attribute maps
> its item to the same item with metadata appended, and cannot add items. This RFC is the place to decide whether, and
> how, attributes may generate code. Nothing in it is decided.

## Summary

An attribute may declare **roles**, each naming a kind of item it may add next to or inside the item it annotates. It
stays a comptime function from an item to the same item (RFC-0095 section 2); a role adds a primitive that emits items
of that kind. Generation is additive only: an attribute never removes, replaces or rewrites what was written.

```metel
// a test registry: adds a peer function next to each test
pub attribute test(self: meta::Fun) adds peer {
    self.@emit_peer(fun register() { test_registry::add(self) });
}

// a builder: adds a peer type and a member function
pub attribute builder(self: meta::Struct) adds peer, member { .. }
```

---

## Motivation

RFC-0095's attributes record metadata and check items; derivations (`derives`) and comptime `emit` generate code. Some
common uses fit neither well:

- **Registration** (`@test`, `@route("/users")`): each annotated item is added to a list the program reads.
- **Companions** (`@builder`): a type or function generated next to the item, named after it.
- **Wrapping** (`@memoize`, `@trace`): the item's body runs inside generated code.

Other languages show the range (RFC-0095's discussion, 2026-12-16):

| Language | Model | Can remove or replace |
|---|---|---|
| Rust | attribute macros, `TokenStream -> TokenStream` | yes |
| Swift | macros with declared roles: peer, member, accessor, member-attribute, extension | no |
| TypeScript (stage 3) | decorator returns a replacement; `addInitializer` | yes (replace) |
| Python | decorator returns any object | yes |
| Nim | macro pragmas rewrite the AST | yes |
| Java, Kotlin | annotation processors generate new files | no |

Swift's roles are the closest to Metel's goals: what an attribute may add is in its signature, so a reader and the
checker know it without running the attribute.

---

## Proposal (direction, not decided)

1. **Roles in the declaration.** `adds peer`, `adds member`, `adds extension` (an `extend` block for the item). Each role
   gives the attribute a primitive (`@emit_peer`, `@emit_member`, `@emit_extend`); emitting outside the declared roles
   is an error.
2. **Additive only.** The result is still the receiver, with metadata appended; generated items are added beside or
   inside it. Wrapping a function is a peer that calls it, not a replacement.
3. **Names.** Generated names are derived from the item (`User` gives `UserBuilder`) or declared in the role; a clash
   with a written item is an error naming both.
4. **Visibility to other code.** Generated items exist once the item's attributes have applied, so code that names them
   depends on that item's checking task (RFC-0294 section 2); a cycle is reported with its chain.
5. **Generated items may carry attributes**, which apply in turn.

---

## Open questions

1. Whether a role may add compiler attributes (`@inline`, `@repr`) to generated items, as Swift's member-attribute role
   does, declared in advance so the compiler knows what an attribute may add. RFC-0095 forbids composing them
   (2026-12-17).
2. Whether wrapping deserves a role of its own (`adds wrapper`), or stays a peer.
3. Hygiene: how names inside emitted code resolve, at the attribute's declaration or at the item.
4. Whether this replaces some uses of `derives`, or stays beside it.
5. How generated items are shown in diagnostics and documentation.

---

## Interactions

- **RFC-0095.** The attribute model this extends; generation was left out of it on 2026-12-16.
- **RFC-0094, RFC-0132.** Comptime `emit` and evaluation.
- **RFC-0207, RFC-0234.** Derivations, the existing way to generate impls.
- **RFC-0294.** Checking tasks and the cycles generated names can create.

---

## Decision

**Outcome:** *(pending)*
