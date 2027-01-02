---
id: rfc-0294
title: "Cyclic Imports, Acyclic Evaluation"
date: '2026-12-16'
coverage:
  "1": { spec: "spec.modules.circular-imports.legality-1" }
  "2": { spec: "spec.modules.name-resolution-order.legality-2" }
  "3": { spec: "spec.modules.module-level-declarations.legality-1" }
  "4": { spec: "spec.modules.checking-order.legality-2" }
  "5": { spec: "spec.modules.std-core-auto-import.legality-3" }
status: integrated
bucket: core
updated: '2026-12-17'
tracking: 'https://github.com/metel-lang/metel-core/issues/2565'
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2567'
impl_status: not-started
---

> **Stage (language owner, 2026-12-17).** Joins v0.18.0's stage Lang items and metadata with RFC-0297: RFC-0249's
> std has an import cycle (`core → lang → attr → core`), which the current spec rejects (v0.18.0 review, finding 6).

> **Status — under review (2026-12-17).** reviewed with the stage Lang items and metadata on PR #935

> **Status — accepted (2026-12-17).** stage Lang items and metadata: last confirmation review found no blocker or high finding

> **Status — integrated (2026-12-17).** spec text landed in reference/spec (stage Lang items and metadata); implementation tracked by metel-core#2567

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
   attribute's path first (sixth stage review). A reference whose meaning depends on a type is resolved later, in the query
   that has the expected type or signature it needs (step 4): a variant written by its short name (`None` with an
   expected `Option<i64>`), a method, an associated item. Swift resolves its implicit member expressions (`.none`) in
   type checking the same way (tier 5 of the resolution order below). *(Stage review, language owner, 2026-12-17.)* Every name already
   exists, so the order of modules does not matter. Every reference becomes an edge to the declaration it names,
   whether written as an import, an export, a qualified path or a `root::` or `super::` path; visibility is checked on
   each as today.
   - **One resolution order.** An unqualified name is looked up in these tiers, in order; a hit ends the lookup, and a
     miss falls through to the next. This table is the only statement of the order; the spec's import-conflict rules,
     the prelude and bare variants become its rows. *(Design review of the stage's findings, language owner,
     2026-12-17: the tiers were spread over the module, prelude and variant chapters, and each review found an
     interaction between two of them.)*

     **Each module has two sets**, as Rust separates `use` from `pub use`: its **lexical scope**, which the tiers below
     search, and its **export set**, which other modules see. Its own declarations are in both, the public ones in the
     export set. An `import` adds to the lexical scope only, an `export` to the export set only (an exported name is
     not visible locally, as the spec says today), and `export m::*` adds `m`'s exported names that the module's own
     declarations and explicit exports do not shadow; a plain `import m::*` never exports.

     | Tier | Contains | On two candidates |
     |---|---|---|
     | 1. Local scope | `let` and `var` bindings, parameters, generic parameters and block-local declarations (a local `fun`), innermost scope first. Across a local function's boundary only enclosing blocks' *items* stay visible, not the enclosing function's locals or type parameters (the spec's local-function rule), so a local `run` calling `pick()` finds a sibling local `pick` before the module's | the inner one |
     | 2. Module scope | the module's own declarations and its explicit imports | an error at the import (`T0011`); an explicit import and an `export` that bring different declarations under one name also conflict, as today and as Rust's `use left::f; pub use right::f;` does, so the two sets never disagree on a name the module writes |
     | 3. User globs | names from `import m::*`, from `m`'s export set | `T0011` when the name is used |
     | 4. Prelude | the export set of `std::prelude`, one module that exports `std::core`'s and `std::attr`'s names, as Rust's prelude is one module; a collision inside it is an ordinary export conflict, reported when std is loaded | none: one module |
     | 5. Bare variant | in an expression or a type position, a variant of the expected type's enum, resolved in the query that has the expected type (step 4); reached only under the spec's condition, that the name means nothing else in scope in the expression and type categories (attributes are not among them, RFC-0095 section 5): no binding, no declaration, and no unit struct, though a struct is not a value there (`struct Red {}` keeps `Red` from meaning `Colour::Red`) | none: one type |

     **The tiers order lookup; they change no other rule.** Which namespace category a position sees, how a type and a
     value of one name conflict (a glob that supplies a type `Foo` and another that supplies a value `Foo` is still
     `T0011` when `Foo` is used), and local values not shadowing types (`let i64 := 1; let x: i64 := i64;`) stay the
     spec's current rules (modules, "Unified type and value namespace"; scoping and shadowing). *(Ninth stage review, 2026-12-17.)*

     **Patterns are not looked up in tiers.** They keep the spec's pattern rules: a bare name is a unit variant of the
     scrutinee's enum if it has one by that name, and otherwise a new binding, so `match (m) { On => .. }` with
     `m: Mode` matches `Mode::On` even if a local `On` is in scope, and `Payload => ..` for a variant with fields is a
     binding.

     **Qualified paths keep the spec's rules** (modules, "Paths"): a path starts at a root (`root::`, `std::`, `self::`,
     `super::`), an imported module handle, a module path the file mapping finds, or a type in scope (`Option::None`,
     `Self::new()`); each further segment names a submodule, a declaration or export of the module named so far, or,
     once a type is named, a member of that type, as Rust walks modules and then types. Visibility is checked on the
     declaration selected, so `self::helper` reaches a private helper and `import a::F` of a private `F` is `T0009`.
     This RFC changes only that segments resolve against registered declarations, so a module in an import cycle can be
     named. *(Ninth stage review, 2026-12-17.)*

     Visibility never changes which declaration a tier selects inside the queried module; when a declaration stops
     being visible to an importer, the importer's lookup falls through to a lower tier, as Rust's does when a glob
     stops supplying a name the prelude also has. Whether that fall-through warns is metel-core#2564's decision. *(Seventh stage review, language owner, 2026-12-17.)*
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
     glob-exports `b`'s public `F`, `import a::F` finds the private `a::F` and is `T0009`, as in Rust. Visibility never changes which declaration a tier selects (the resolution order above). *(Adversarial review, 2026-12-17.)* **Only public candidates propagate** across a glob boundary: a private declaration
     blocks its name locally and is not exported. So if `a` and `b` glob-re-export each other, `a::F` is private and
     `b::F` public, and `c` glob-re-exports both, `import c::F` finds `b::F`; `import a::F` stays `T0009`. Rust's
     glob re-export of a module carries only its public names in the same way. *(Stage review, language owner, 2026-12-17.)*
   - Tests at integration: a productive chain inside one cycle loads; the looping chain is an error; mutual globs add no
     names. *(Adversarial review, 2026-12-16.)*
4. **Check on demand, by query.** *(Rewritten by the design review of the stage's findings, language owner,
   2026-12-17: a hand-written list of tasks gained one entry per review.)* **Every fact the compiler computes about a
   declaration is a query**, and a query depends exactly on the queries its computation reads, as in rustc's query
   system and Salsa. The facts are not listed here; each rule that computes one defines a query. Those of v0.18.0:
   - a declaration's **declared shape**: fields, variants, parameters and types as written, which no attribute changes;
   - its **signature**, with any compile-time value it mentions (`fun buf() -> [u8; N]` reads `N`'s value);
   - its **layout**: size, alignment and representation, reading the shape and the arguments of the compiler
     attributes whose spec row says they affect layout (`@repr`, RFC-0249's descriptors);
   - the **validity of each compiler attribute** on it, reading that attribute's argument values and its receiver's
     kind, never the item's value, so `@doc(TEXT) pub let TEXT: String := "text";` is no cycle, as Java lets an
     annotation read the field it annotates;
   - the **presence of each written compiler attribute** on it, reading only the item's attribute list, known once
     names are resolved, so asking whether `f` carries `@deprecated` never evaluates `@deprecated`'s arguments;
   - the **answer for each metadata key** on it, reading only that key's validity, so a key never waits on the item's
     other attributes;
   - the program's **set of aspect implementations**, read by every impl selection and every proof that an impl is
     absent (a negative bound, `!Deinit`); overlap (`T0015`) is checked over this set, not per module, since with
     cyclic imports both the type's module and the aspect's module may write `extend S: Tag` and each satisfies the
     orphan rule. Rust checks coherence over the whole crate, whose modules may cycle, in the same way; the spec's
     sentence that the check needs no whole-program scan is replaced. *(Ninth stage review, 2026-12-17.)*
     **This RFC changes only what cycles change.** Selection itself, which impl applies, under which substitution, with
     which priority, from which assumptions in a generic body, through which coercion, for `dyn`, and for the ownership
     aspects, stays the spec's current rules, chapter by chapter; this RFC does not restate them. A single formal model of
     the solver is RFC-0241's (the formal model, a pre-1.0 goal), recorded as a known gap on milestone 98. Cycles change
     three things:

     - **The impl set is program-wide**, read by every selection and every negative proof. Every impl has a header (its
       parameters, target, aspect, bounds and associated-type definitions), whether written in an `extend`, granted by
       a colon list or class keyword, derived, or provided by the compiler; the spec's chapters say which impls exist,
       and this RFC only gathers them. An impl std writes in source (`extend i64: Clone`) is that header, once; the
       compiler adds headers only for what no source declares, and those for types known only during checking (a
       closure's callable aspects) are schematic, one header per kind whose applicability is decided when the type is,
       as Rust's built-in closure impls are, so collecting them never waits on checking a body. Headers are read without validating the impl, so validating `extend S: Child`
       with `Child requires Base` reads the set without re-entering itself, as rustc's coherence works on impl headers.
       Overlap is the spec's current rule, unchanged (`T0015` where two headers cover one instantiation, the row
       chapter's shape disjointness), applied to the whole set instead of one module.
     - **Negation must be stratified, by aspect.** Each impl adds an edge from its aspect to every aspect its
       applicability depends on: the bounds of its parameters and its `where` clauses, in any bound form, and the bounds
       its target's declaration imposes on its arguments (`extend<T> W<T>: B` with `struct W<T: !A>` depends negatively
       on `A`, as if the bound were written). A method's own bounds (`fun test<T: !Mark>`) constrain calls, not the
       impl, and add no edge. An edge is negative for a `!` bound and for every aspect in a negative impl's body
       (`extend<T: B> T: !A` makes `A` depend negatively on `B`). A cycle through a negative edge is an error at the
       impls, before any type is asked about, as Datalog rejects an unstratified program. Aspects are compared without
       their arguments, so `extend<T: !A<String>> W<T>: A<i64>` is rejected too: a documented limitation, the price of a
       check that needs no types, which RFC-0241's model may refine. An aspect's `requires` is not an edge, and neither
       is `Copy`'s exclusion of `Deinit`: that is checked where grants overlap, at each instantiation, as the drop
       chapter says (`Copy` for `Reach<T>` beside `Deinit` for `Reach<String>` is legal; beside `Reach<i64>`, `T0015`),
       so `Deinit` under `T: !Copy` adds only its own bound's edge.
     - **A query has three results: holds, fails, or overflow.** Cyclic imports add no new way to recurse, but the spec
       gives none for termination. A query whose proof needs a nesting deeper than 128 goals (Rust's default
       `recursion_limit`), or needs itself (`extend<T: Mark> T: Mark` asked about `i64`), is an overflow, not a
       failure, as both are E0275 in Rust. Depth is the height of the proof, a cached answer counting at its own
       height, so whether a query overflows does not depend on what was asked before. An overflow met because a goal
       on the current proof stack recurs is provisional: it is not the recurring goal's answer, and it is not kept as
       the answer of any goal between them, since that goal may still fail finitely on its own (as rustc's solver
       treats cycle results as provisional). A candidate one of whose bounds fails is ruled out, whatever order its
       bounds are tried in and whatever another bound gives. An overflow is not a failure: an overflow that would decide an answer, a selection or a
       negative bound (`!Grow<i64>` when proving `Grow<i64>` grows forever), is an error naming the chain, as Rust's
       E0275 is; a candidate already ruled out by a failed bound is not affected by an overflow in another. A chain of
       more than 128 distinct blanket impls is rejected: a compatibility change, listed below.

     *(Stage reviews ten to twelve and three confirmation reviews, 2026-12-17: each round's case-by-case rule, and then a
     full stratified-Datalog model, disagreed with a spec chapter on selection, so the RFC keeps only what cycles
     change and leaves the solver's formal model to RFC-0241.)*
   - its **body**, checked against the signatures of what it calls, not their bodies *(at integration, 2026-12-17: except
     the hidden type of an `-> extends A` result whose associated type the body resolves, which reads the returning
     function's body check; a cycle through it is `T0051`, as Rust rejects cycles through `impl Trait`)*, so recursive functions, across
     modules too, read no cycle. A body's check completes before the body runs at compile time (RFC-0132 section 1.2,
     rule 3), so a body that mentions a value computed by running that body is a query cycle, whatever branch the run
     would take, as in Rust;
   - a **compile-time value** (section 4), reading what its evaluation reads.

   RFC-0298 adds the application of library attributes and RFC-0132 the general evaluator as queries of the same kind;
   nothing here changes when they do.

   **Every query with a diagnostic runs**, whether or not anything demands it; demand only orders them, so an unused
   function is still checked and an invalid `@doc` is reported though no documentation is generated. **A cycle among
   queries is an error naming the chain**, as section 4 reports evaluation cycles. Compiler attributes are read by the
   queries that use them, whatever their position among the item's attributes, as Rust reads `#[repr]` directly.

   **Generic code is checked once, symbolically;** a value that depends on a generic parameter (`comptime let M := N +
   1` in `fun f<comptime N: u64>`) is a query per instantiation (RFC-0132 section 1.2), and an error there is reported
   at the instantiation with its chain. An uninstantiated generic has no such query. Values owned by a declaration
   (a constant, a `comptime let`, a signature's value) that depend on no generic parameter, and attribute arguments, which cannot (RFC-0095 section 8), are computed once, unless they sit inside a
   `comptime if` whose condition does: a value in a `comptime if` is computed only when its branch is selected, both
   arms being checked symbolically, as C++'s `if constexpr` discards the untaken branch and Zig does not analyze it.
   Rust's post-monomorphization constants and C++'s two-phase lookup draw the same line. *(Adversarial reviews,
   2026-12-16 and 2026-12-17.)* A comptime call inside code the evaluator is running (a loop in a `comptime fun`) is
   not such a value: it is evaluated each time execution reaches it, with the current values, as any call is; only its
   body's check is a query. *(Eighth stage review, 2026-12-17.)*

   **Diagnostics that nothing reads are rendered last.** A warning such as `@deprecated`'s at each use outside the
   declaring module is collected from resolved identities and reported in a query that no checking or evaluation
   depends on, as rustc runs its lints after analysis. So two constants deprecated with each other's text
   (`@deprecated(B) pub let A ..` and `@deprecated(A) pub let B ..` across modules) form no cycle. *(Eighth stage review, 2026-12-17.)*

   Modules scope names and visibility; they do not order checking. A program with no cycles and no compile-time values
   in signatures is checked in the order RFC-0031 gives today, as a special case. *(Adversarial review, 2026-12-16:
   checking by strongly connected components of modules, all signatures before all bodies, missed `root::` paths and
   deadlocked on an acyclic compile-time value in a signature.)*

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
  computation is in progress; the error is reported at that value and names the chain. *(At integration,
  2026-12-17: the spec reports it at the cycle's value that comes first in program order instead, so the
  diagnostic does not depend on which value was demanded first, as section 4's "order is not observable"
  requires; a looping re-export chain is reported the same way.)*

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

- `reference/spec/modules/index.md`: "Circular Imports" is replaced by section 1; "Module Graph Loading" by section 2;
  `spec.modules.module-graph-loading.legality-2` keeps missing modules and re-exports and drops circular dependencies;
  a new section on evaluation cycles (section 4); the "virtual module" sentence for `std::core` (section 5).
- `reference/error-codes.md`: the load error for circular imports is retired; a new error for evaluation cycles.
- `reference/spec/declarations/aspects/declaration-clauses.md` legality-11 and legality-14, and
  `reference/spec/ownership/copy.md` legality-5: the exclusion of `Copy` and `Deinit` is a coherence rule, not a
  condition of holding `Copy`: coherence finds each instantiation where both grants apply and reports `T0015` there
  (`Reach<i64>`), and accepts the rest (`Reach<String>`), as the drop chapter and its fixtures already have it.
- `reference/spec/declarations/aspects/structural-bounds.md` legality-9 and `reference/spec/ownership/clone.md`
  legality-2: the `copy fun` exception of `callable-types.md` legality-7, under which a `copy fun(..)` type is `Copy`
  and `Clone`, so the impl set has both headers (an existing contradiction the integration resolves).
- `reference/spec/declarations/aspects/coherence.md` and `negative-bounds.md`: the impl set is program-wide, overlap
  checked over it with the current rules; stratification by aspect, a cycle through negation an error at the impls (a
  compatibility change: one inside a module was accepted before); a query's three results and the overflow error (a
  compatibility change for chains deeper than 128 goals); the sentence that coherence needs no whole-program scan is
  removed, and so are the locality claims under "Orphan rule" and "Overlap detection", since with cyclic imports two
  modules that each pass the orphan rule (`a` declaring `S`, `b` declaring `Tag`, each writing `extend S: Tag`)
  overlap, which is `T0015`.
- `reference/spec/modules/index.md`, the prelude section and the variant-constructor chapter: the resolution order of section
  2, step 3 replaces the tier table, the prelude's "lowest priority" sentence and the bare-variant "last resort" rule,
  which become its rows.
- Module-level declarations are RFC-0297's changes.

---

## Open questions

None. The former questions on the lazy cell and on allocation in module-level values moved with section 3: allocation to
RFC-0132 section 2.1 (by way of RFC-0297), the lazy cell to RFC-0145 (2026-12-17).

---

## Decision

**Outcome:** accepted, 2026-12-17 (language owner), after the stage reviews of v0.18.0's Lang items and metadata
(metel-docs PR #935, tracking metel-core#2565).

- Modules may import each other in cycles; only evaluation must be acyclic. Checking is a set of queries (rustc and
  Salsa's model), so the order of checking is not observable; a query cycle is an error naming the chain.
- One name-resolution order, five tiers, with a lexical scope and an export set per module; namespace categories,
  patterns and qualified paths keep the spec's rules.
- Impls: the impl set is program-wide and built from headers, overlap keeps the spec's rule over it, negation is
  stratified by aspect, and a query has three results (holds, fails, overflow at a proof height of 128). Selection
  itself stays the spec's chapter rules; a single formal model of the solver is RFC-0241's (a known gap on milestone
  98). The compatibility changes are listed in "What changes in the spec".
