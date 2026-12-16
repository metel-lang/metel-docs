---
id: rfc-0294
title: "Cyclic Imports, Acyclic Evaluation"
date: '2026-12-16'
status: draft
bucket: core
---

## Summary

Modules may import each other in cycles. What must not form a cycle is evaluation: a module-level initializer, a
compile-time evaluation (a `comptime let`, an attribute's body) or any other value computed once may not depend, directly
or transitively, on its own result. The loader registers every declaration of the module graph before it resolves a
name, module-level values are initialized in dependency order, and a cycle of values is an error naming the chain.

```metel
// a.mtl                                   // b.mtl
import b::Parser;                          import a::Token;
pub struct Token { .. }                    pub struct Parser { tokens: List<Token> }
pub fun lex(s: &str) -> Parser { .. }      pub fun next(p: &var Parser) -> Option<Token> { .. }
// accepted: names refer to each other; nothing is evaluated in a cycle
```

```metel
// a.mtl                                   // b.mtl
import b::y;                               import a::x;
let X: i64 := y() + 1;                     let Y: i64 := x() + 1;
pub fun x() -> i64 { X }                   pub fun y() -> i64 { Y }
// error: `a::X` depends on itself: a::X → b::y → b::Y → a::x → a::X
```

---

## Motivation

1. **The ban protects the resolver, not the meaning of programs.** RFC-0009 made circular imports an error to keep "the
   module resolution algorithm simple"; RFC-0030 §8 kept the rule unchanged. No rule of the spec relies on the module
   graph being acyclic for what a program means.
2. **Std cannot be written under it.** After RFC-0095 and RFC-0249, `std::core` tags its items with `std::lang`'s keys
   and `std::attr`'s `@native`; `std::lang`'s keys take `std::meta` receivers and are marked `@std_only` from
   `std::attr`; `std::attr` uses `Option` from `std::core`. That is a cycle, `core → lang → attr → core`, among modules
   each of which has one meaning. The alternatives are an exception for std, or a module shaped by the loader rather
   than by its content (adversarial review of RFC-0249, finding 13, 2026-12-16).
3. **User code meets the same shape.** A parser and its AST, a type and its builder, a service and its errors: each pair
   refers to the other, and the only way out today is a third module holding what both need, created for the loader.
4. **What does need ordering is evaluation.** A module-level value computed from another module's value needs that value
   first. That constraint is real, and it is about values, not imports.

Prior art draws the same line. Rust lets a crate's modules refer to each other freely, and rejects a `const` or `static`
whose evaluation depends on itself. Go forbids import cycles between packages but orders a package's variable
initializers by dependency and rejects an "initialization cycle". Zig resolves declarations lazily and reports a
"dependency loop" only when a value depends on itself. Java and C# allow cycles and let a class initializer observe
default values mid-cycle, which is the outcome this RFC rules out. OCaml forbids cycles; Haskell allows them only with
hand-written boot files.

---

## Proposal

### 1. Imports may form cycles

An `import` or `export` may name a module that, directly or through others, imports the current one. This replaces
`spec.modules.module-graph-loading.legality-2`'s "circular dependencies are load errors" and the "Circular Imports"
section. A `root::` or `super::` path into a module that depends on the current one is likewise accepted.

Missing modules stay load errors, and a bare re-export still loads its target.

### 2. Loading in phases

1. **Load the graph.** The root file is parsed, and every module reachable through `import` and `export` is loaded, once.
   A module already loaded is not loaded again, so a cycle ends the traversal instead of failing it.
2. **Register declarations.** Every declaration of every module is entered with its name and kind; no signature is
   checked yet.
3. **Resolve names.** Imports, re-exports and paths are resolved against the registered declarations. Every name already
   exists, so the order of modules does not matter.
4. **Check signatures, then bodies,** by strongly connected components of the module graph, in topological order of the
   components (the graph of components is acyclic). The modules of one component are checked together: all their
   signatures, then all their bodies. A module in no cycle is a component of its own, so a program without cycles is
   checked in the order RFC-0031 gives today.
5. **Evaluate,** in dependency order (section 3).

### 3. Evaluation must not cycle

A **value computed once** is a module-level `let` or `var` initializer, a module-level statement, a `comptime let`, an
attribute's evaluation (RFC-0095), and any other compile-time evaluation of a declaration. It **depends on** another such
value when its evaluation reads it, directly or through the functions it calls.

- **A value computed once may not depend on itself.** The error is reported at the first value of the cycle in source
  order and names the chain:

  ```text
  error[L00xx]: `a::X` depends on itself
    --> a.mtl:2:5
    = note: a::X → b::y → b::Y → a::x → a::X
  ```
- **The dependency is the evaluation's, not the import's.** A function that is only declared, not called while a value
  is computed, adds no dependency, so mutually recursive functions across modules are unaffected.
- **Static check where possible.** Dependencies through direct calls and references are found when the program is
  checked. A dependency the checker cannot see (through a function value chosen at run time) is caught when the value is
  first read during its own initialization, as a load-time error with the same message, never as a default value.
- **Types containing themselves by value** (`struct A { b: B }`, `struct B { a: A }`) are a separate error, infinite
  size, and are unaffected.

### 4. Module-level values are initialized in dependency order

Module-level initializers and statements of every loaded module run once, before the root module's own statements, and
each runs after every value it depends on. Values with no dependency between them run in the order modules are first
reached from the root in phase 1, and within a module in source order, so a program's behaviour does not depend on the
loader. The spec does not define today when an imported module's module-level code runs; this section defines it.

Compile-time values (`comptime let`, attributes) are evaluated during checking, under the same rule, before any run-time
initializer.

### 5. Std

Std's modules are loaded by the same phases, as embedded source compiled into the binary, before the user's modules.
They may import each other in cycles like any modules. `std::core` stays in the prelude and need not be enumerable, but
it is no longer a module "seeded by the runtime" outside these rules (RFC-0249).

---

## In Metel-Core

Modules and imports are surface structure; Core sees declarations and their dependencies. A Core program is a set of
mutually recursive declarations whose module-level values are given in a dependency order, and the rule that no value
depends on itself is what makes that order exist. No Core rule changes. RFC-0241's formal model needs a sentence that
initialization follows that order; no further sketch is needed.

---

## Alternatives considered

| Alternative | Why not |
|---|---|
| Keep the ban; exempt std | An exception in the spec, kept only because the general rule was not written; user code keeps the third-module workaround. |
| Keep the ban; restructure std into one acyclic module | Std's layout decided by the loader, a growing module of unrelated declarations, lang keys found through re-exports. |
| Allow cycles with Java's semantics | A value read mid-cycle has a default value: a silent wrong result instead of an error. |
| Haskell-style boot files | A second declaration of each module's interface, kept in sync by hand. |
| Lazy initialization on first use (Zig, Java's class init) | The order of side effects would depend on which function runs first; dependency order fixed at load time keeps it predictable. |

---

## Interactions

- **RFC-0009, RFC-0030.** The circular-import rule is replaced (section 1).
- **RFC-0031.** Per-module checking in topological order becomes per-component checking in topological order of the
  components (section 2, phase 4).
- **RFC-0095, RFC-0249.** Std's modules may cycle (section 5). An attribute whose evaluation reads another attribute on
  the same item that reads it back is an evaluation cycle (section 3).
- **RFC-0132.** `comptime let` and comptime evaluation follow section 3.
- **RFC-0241.** Initialization order in the formal model.

---

## What changes in the spec

- `reference/spec/modules.md`: "Circular Imports" is replaced by section 1; "Module Graph Loading" by section 2;
  `spec.modules.module-graph-loading.legality-2` keeps missing modules and re-exports and drops circular dependencies;
  a new section on initialization order (sections 3 and 4); the "virtual module" sentence for `std::core` (section 5).
- `reference/error-codes.md`: the load error for circular imports is retired; a new error for evaluation cycles.

---

## Open questions

1. **Run-time dependencies the checker cannot see.** Whether section 3's load-time detection is enough, or whether a
   module-level initializer should be restricted to what the checker can follow (no calls through function values).
2. **Order of independent initializers.** First reached from the root (proposed), or source order of the root's imports.
3. **Whether module-level statements in non-root modules run at all**, or only their `let` and `var` initializers.

---

## Decision

**Outcome:** *(pending)*
