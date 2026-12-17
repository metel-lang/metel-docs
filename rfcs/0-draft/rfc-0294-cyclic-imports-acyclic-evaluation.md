---
id: rfc-0294
title: "Cyclic Imports, Acyclic Evaluation"
date: '2026-12-16'
status: draft
bucket: core
---

> **Stage (language owner, 2026-12-17).** Joins v0.18.0's stage Lang items and metadata with RFC-0297: RFC-0249's
> std has an import cycle (`core → lang → attr → core`), which the current spec rejects (v0.18.0 review, finding 6).

## Summary

Modules may import each other in cycles. What must not form a cycle is evaluation: a module-level initializer, a
compile-time evaluation (a `comptime let`, an attribute's body) or any other value computed once may not depend, directly
or transitively, on its own result. The loader registers every declaration of the module graph before it resolves a
name. Values are computed at compile time, on demand, and a cycle of values is an error naming the chain. Nothing at
module level runs at run time (RFC-0297), so a cycle of modules never needs an initialization order.

```metel
// a.mtl                                   // b.mtl
import b::Parser;                          import a::Token;
pub struct Token { .. }                    pub struct Parser { tokens: List<Token> }
pub fun lex(s: &str) -> Parser { .. }      pub fun next(p: &var Parser) -> Option<Token> { .. }
// accepted: names refer to each other; nothing is evaluated in a cycle
```

```metel
// a.mtl                                   // b.mtl
import b::Y;                               import a::X;
pub let X: i64 := Y + 1;                   pub let Y: i64 := X + 1;
// error: `a::X` depends on itself: a::X → b::Y → a::X
```

```metel
let X: boolean := false && Y;     // accepted: `Y` is never evaluated, so there is no evaluation cycle
let Y: boolean := X;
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

### 2. Loading and checking by declaration

1. **Load the graph.** The root file is parsed, and every module reachable through `import` and `export` is loaded, once.
   A module already loaded is not loaded again, so a cycle ends the traversal instead of failing it.
2. **Register declarations.** Every declaration of every module is entered with its name and kind; no signature is
   checked yet.
3. **Resolve names.** Imports, re-exports, qualified and lexical paths, and attribute identities are resolved against
   the registered declarations. An attribute's path is resolved before the names inside it; if it is a reserved entry
   (RFC-0095 section 6), that error is reported and its arguments and turbofish are not resolved, as rustc resolves an
   attribute's path first (sixth stage review). A reference whose meaning depends on a type is resolved later, in the checking task
   that has the expected type or signature it needs (step 4): a variant written by its short name (`None` with an
   expected `Option<i64>`), a method, an associated item. Swift resolves its implicit member expressions (`.none`) in
   type checking the same way. *(Stage review, language owner, 2026-12-17.)* Every name already
   exists, so the order of modules does not matter. Every reference becomes an edge to the declaration it names,
   whether written as an import, an export, a qualified path or a `root::` or `super::` path; visibility is checked on
   each as today.
   - **A re-export resolves to a declaration.** If a re-export's path names another re-export, resolution follows the
     chain until it reaches a declaration; every reference, visibility check and task edge goes to that declaration. A
     chain that loops without reaching one (`a: export root::b::F;` and `b: export root::a::F;`) is a resolution error
     at the re-export that closes the loop, naming the chain. Visibility is checked at the declaration (public in its
     own module, `T0009`) and at each step of the chain.
   - **Glob re-exports across a cycle** (`export m::*`) take the smallest set of names consistent with every glob, so
     `a: export root::b::*;` and `b: export root::a::*;` export what `a` and `b` declare and nothing more. The set is
     of (name, declaration identity) pairs: one declaration reached by two routes is one candidate, and only two
     different declarations under one name conflict, `T0011` when the name is used; the precedence of local
     declarations, explicit imports and glob tiers is unchanged. This is how ECMAScript's `export *`, Rust's glob
     imports and Haskell's imports compare names. *(Adversarial review, 2026-12-17.)*
   - **Precedence applies at each module's export boundary.** A module exports its own declarations and explicit
     re-exports, plus the glob candidates they do not shadow; the fixed point is over these boundary sets, and an
     explicit re-export resolves against the same fixed point. So if `a` and `b` each declare `F` and glob-re-export
     each other, `a` exports `a::F` and a module importing `a::*` sees one `F`. ECMAScript's `export *` never re-exports
     a name the module exports itself, and Rust's `pub use b::*` does not re-export a name the module defines.
     *(Adversarial review, 2026-12-17.)* Shadowing is by name, before visibility: if `a` declares a private `F` and
     glob-exports `b`'s public `F`, `import a::F` finds the private `a::F` and is `T0009`, as in Rust. Visibility never
     changes which declaration a name means within the declaring module's lookup; adding or removing `pub` never
     silently changes how a path or import resolves. A bare variant (`On` for `Mode::On`) is a fallback only on a
     genuine lexical miss, so an importer that loses a constant `On` when it stops being `pub` falls back to the
     variant, and an importer that loses a glob-imported `clock` falls back through the glob tiers to the prelude's
     `std::core::clock`, as in Rust, where glob imports shadow the prelude. The guarantee covers selecting a candidate
     inside the module being queried; an importer's fallback through the bare-variant rule and the tiers is tracked in
     metel-core#2564 (fourth and fifth stage reviews, 2026-12-17). *(Adversarial review, 2026-12-17.)* **Only public candidates propagate** across a glob boundary: a private declaration
     blocks its name locally and is not exported. So if `a` and `b` glob-re-export each other, `a::F` is private and
     `b::F` public, and `c` glob-re-exports both, `import c::F` finds `b::F`; `import a::F` stays `T0009`. Rust's
     glob re-export of a module carries only its public names in the same way. *(Stage review, language owner, 2026-12-17.)*
   - Tests at integration: a productive chain inside one cycle loads; the looping chain is an error; mutual globs add no
     names. *(Adversarial review, 2026-12-16.)*
4. **Check on demand, by declaration.** Each declaration has separate tasks: complete its signature, check its body, and,
   for a compile-time value, evaluate it (sections 3 and 4). A task first runs the tasks it needs:
   - a signature that mentions a compile-time value (`fun buf() -> [u8; N]`) needs that value evaluated;
   - evaluating a value needs the bodies of the comptime functions it runs checked;
   - checking a body needs the signatures of what it calls, not their bodies, so recursive functions, across modules
     too, form no task cycle.

   **Every declaration's tasks run**, whether or not anything demands them; demand only orders them, so an unused
   function is still checked, as today. **Generic code is checked once, symbolically;** a value that depends on a
   generic parameter (`comptime let M := N + 1` in `fun f<comptime N: u64>`) is evaluated per instantiation (RFC-0132
   section 1.2), and an error there is reported at the instantiation with its chain. An uninstantiated generic has no
   such task. Values that depend on no generic parameter, and attributes, which cannot (RFC-0095 section 8), are
   evaluated once, unless they sit inside a `comptime if` whose condition does: a value in a `comptime if` is
   evaluated only when its branch is selected, both arms being checked symbolically, as C++'s `if constexpr` discards
   the untaken branch and Zig does not analyze it (adversarial review, 2026-12-17). Rust's post-monomorphization constants and C++'s two-phase lookup draw the same line.
   *(Adversarial review, 2026-12-17.)* **A declaration's work is split by what can affect it**, and each task depends
   only on what it reads:
   - **declared shape**: fields, variants, parameters and types as written, which no attribute can change;
   - **layout**: size, alignment and representation, after the shape and the compiler attributes whose spec row says
     they affect layout (`@repr`, RFC-0249's descriptors). Compiler attributes are outside the attribute pipeline:
     their arguments are evaluated in the task that uses them, whatever their position in the stack, as Rust reads
     `#[repr]` directly; so `@repr(align = 8) @limit(@size_of(Header))` works in either order (adversarial review,
     2026-12-17);
   - **attribute validation**: one task per compiler attribute that layout does not consume (`@doc`, `@deprecated`,
     `@must_use`, the hints), depending on its arguments' values and its receiver's kind, never on the item's value,
     so `@doc(TEXT) pub let TEXT: String := "text";` is no cycle, as Java allows an annotation to read the field it
     annotates. Every task runs, so an invalid `@doc` is reported even when no documentation is generated (fifth stage
     review, 2026-12-17);
   - **attribute application**: RFC-0298 section 4's pipeline of library attributes, nearest first, after whatever its arguments and bodies
     read;
   - **metadata queries** (`get`, `get_all`, `has`, the item's final form), after attribute application.

   *(These examples use library attributes and comptime calls, RFC-0298 and RFC-0132, v0.19.0; in v0.18.0 only the
   compiler's attributes exist, with the tasks declared shape, layout and attribute validation.)* A metadata query for
   a compiler attribute's key depends only on that key's validation task, as RFC-0298 makes library queries depend per
   key (sixth stage review, 2026-12-17). So `@limit(@size_of(Header)) struct Header` is no cycle, while `@repr(align = @size_of(Header))` is one, reported
   with its chain. An attribute that rejects the item still runs, since every task runs. *(Adversarial review,
   2026-12-17; this replaces applying attributes as part of signature completion.)*

   A cycle among tasks is an error naming the chain, as section 4 reports evaluation cycles: a signature that needs a
   value whose evaluation needs that signature. Modules scope names and visibility; they do not order checking. A
   program with no cycles and no compile-time values in signatures is checked in the order RFC-0031 gives today, as a
   special case. *(Adversarial review, 2026-12-16: checking by strongly connected components of modules, all signatures
   before all bodies, missed `root::` paths and deadlocked on an acyclic compile-time value in a signature.)*

### 3. Module-level values

Module-level declarations are RFC-0297's: a module-level `let` is a constant computed at compile time, there is no
module-level `var`, and no module has statements. This RFC relies on one consequence: nothing at module level runs at
run time, so modules in a cycle need no initialization order. *(Split out to RFC-0297, language owner, 2026-12-17, so
that cyclic imports do not depend on the design of global state.)* *(Language owner, 2026-12-16, adversarial review:
compile-time values replaced run-time initialization in dependency order, which could either miss a dependency through
a function value chosen at run time, or needed a run-time guard to catch it.)*

### 4. Evaluation must not cycle

A **value computed once** is a module-level constant (RFC-0297), a `comptime let`, an attribute's evaluation
(RFC-0095), and any other compile-time evaluation of a declaration. It **depends on** another when its evaluation reads it.

- **The evaluator follows the actual evaluation.** A value read while another is computed is computed first, on demand.
  Calls through function values, aspect objects and generic bounds are followed as they happen, so no dependency is
  missed, and a branch not taken adds none.
- **Order is not observable.** Compile-time evaluation performs no I/O and no effect outside the compiler, so computing
  values on demand gives the same result in any order. No initialization order is specified, and none is needed.
- **A value computed once may not depend on itself.** The evaluator meets the cycle when it reads a value whose
  computation is in progress; the error is reported at that value and names the chain:

  ```text
  error[L00xx]: `a::X` depends on itself
    --> a.mtl:2:5
    = note: a::X → b::Y → a::X
  ```
- **The dependency is the evaluation's, not the import's.** A function that is only declared, not called while a value
  is computed, adds no dependency, so mutually recursive functions across modules are unaffected.
- **Exact.** Dependencies are the reads that happen, found by the evaluator, so there are no false cycles from untaken
  branches and no missed ones through function values. No run-time check is needed, since nothing is initialized at
  run time.
- **Types containing themselves by value** (`struct A { b: B }`, `struct B { a: A }`) are a separate error, infinite
  size, and are unaffected.

### 5. Std

Std's modules are loaded by the same phases, as embedded source compiled into the binary, before the user's modules.
They may import each other in cycles like any modules. `std::core` stays in the prelude and need not be enumerable, but
it is no longer a module "seeded by the runtime" outside these rules (RFC-0249).

---

## In Metel-Core

Modules and imports are surface structure; Core sees declarations and their dependencies. A Core program is a set of
mutually recursive declarations whose module-level values are constants, computed by the compiler; the rule that no
value depends on itself is what makes them well defined. No Core rule changes, and Core has no initialization step.

**Implementation order** (not a language rule; the spec describes the final language). Section 2 and section 5 can land
with std's cutover (RFC-0249), before RFC-0132's general evaluator; until section 4 lands, the implementation reports
a value it cannot yet compute at compile time as unsupported, naming it. *(Replaces the
two-stage language rule of the 2026-12-17 adversarial review, language owner, 2026-12-17.)*

---

## Alternatives considered

| Alternative | Why not |
|---|---|
| Keep the ban; exempt std | An exception in the spec, kept only because the general rule was not written; user code keeps the third-module workaround. |
| Keep the ban; restructure std into one acyclic module | Std's layout decided by the loader, a growing module of unrelated declarations, lang keys found through re-exports. |
| Allow cycles with Java's semantics | A value read mid-cycle has a default value: a silent wrong result instead of an error. |
| Haskell-style boot files | A second declaration of each module's interface, kept in sync by hand. |
| Run-time initializers in a static dependency order, with a run-time guard | The static order can miss a dependency through a function value; the guard turns it into a load error at run time. |
| Run-time initializers ordered by a sound call graph (every function a call could reach by its type) | No guard, but false cycles grow with the program, and the analysis needs the whole program. |
| Lazy run-time initialization on first use (Java's class init) | The order of side effects would depend on which function runs first. Compile-time evaluation is lazy too, but has no effects, so its order is unobservable. |

---

## Interactions

- **RFC-0009, RFC-0030.** The circular-import rule is replaced (section 1).
- **RFC-0031.** Per-module checking in topological order becomes on-demand checking by declaration (section 2, step
  4); RFC-0031's order is its acyclic case.
- **RFC-0095, RFC-0249.** Std's modules may cycle (section 5). An attribute whose evaluation reads another attribute on
  the same item that reads it back is an evaluation cycle (section 4).
- **RFC-0132.** Values are evaluated by its compile-time evaluator; `comptime let` follows section 4.
- **RFC-0297.** Module-level declarations (section 3): constants computed at compile time, no module-level `var` or
  statements.
- **RFC-0241.** Initialization order in the formal model.

---

## What changes in the spec

- `reference/spec/modules.md`: "Circular Imports" is replaced by section 1; "Module Graph Loading" by section 2;
  `spec.modules.module-graph-loading.legality-2` keeps missing modules and re-exports and drops circular dependencies;
  a new section on evaluation cycles (section 4); the "virtual module" sentence for `std::core` (section 5).
- `reference/error-codes.md`: the load error for circular imports is retired; a new error for evaluation cycles.
- Module-level declarations are RFC-0297's changes.

---

## Open questions

None. The former questions on the lazy cell and on allocation in module-level values moved with section 3: allocation to
RFC-0132 section 2.1 (by way of RFC-0297), the lazy cell to RFC-0145 (2026-12-17).

---

## Decision

**Outcome:** *(pending)*
