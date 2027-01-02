---
id: rfc-0276
title: "Packages and Identity"
date: '2026-12-04'
status: draft
bucket: core
tracking: 'https://github.com/metel-lang/metel-core/issues/1357'
---

## Summary

A **package** is a tree of modules that is named, versioned and compiled as a unit. This RFC says what a package is, how its
modules are named from outside, and which package may implement an aspect for a type. The main point for the rest of the
language is identity: every declaration belongs to a package, and two packages never share a declaration.

A small first version is enough: packages found by a path on disk, with no registry and no version ranges. Syntax and file
formats are illustrative. Nothing here is accepted or implemented.

## Motivation

- A program is one module tree today, plus the built-in `std`. A library cannot be used without copying its files.
- The first real project, the Godot integration, is planned as a package of its own (metel-core#1359).
- `std` should be versioned apart from the compiler.
- Identity is hard to add later. Declarations, implementations and generated types all need to say which package they come
  from, and the module rules of RFC-0030 do not mention one.

---

## 1. What a package is

A package is a directory with a manifest, `metel.toml`, and a root module.

```toml
[package]
name = "json"
version = "0.2.0"

[dependencies]
text = { path = "../text" }
```

A package lists the packages it uses. The graph of packages has no cycles. Within a package, modules may import each other
as they do today.

A single file without a manifest is a package too, with no name and no dependencies. Every program that runs today keeps
running.

## 2. Identity

The identity of a declaration is its package, its module path and its name. The identity of a package is:

- **its source**, which is a path in the first version and a registry or a repository later,
- **its name**, and
- **its exact version.**

Two versions of one package are two packages. `json` 0.2.0 and `json` 0.3.0 may be in one program, and their `Value` types
are different types. An error that mentions both says which version each comes from.

A generated type (RFC-0272, RFC-0094) belongs to the package whose code caused it, and its identity includes the arguments.

## 3. Paths

`root::` is the root of the package that the file belongs to. So code in a library means its own root, whichever program
uses it. A dependency is a path root with the name that the manifest gives it:

```metel
import json::Value;         // the package `json`
import root::json::Value;   // a module `json` of this package
```

`import parser::Ast` means a module of the program today. With packages, a first segment can be either. Proposed: a
dependency with the same name as a top-level module is an error in the manifest, so a path never depends on the order of a
search. A dependency can be renamed there.

## 4. Visibility

`pub` makes a name visible to other modules today. Other packages need a decision:

| Option | Meaning of `pub` |
|---|---|
| **A. What the root exports** | `pub` is visible in the package. Another package sees what can be reached from the root module through `export` |
| **B. Everything public** | `pub` is visible everywhere. A second word is needed for names that only the package may see |

Proposed: A. `export` already exists for facades, and the public interface of a package is then written in one place.

## 5. Implementations

RFC-0060 allows an implementation in the module that declares the aspect or the type. This also keeps packages apart: two
packages that do not know each other cannot implement the same aspect for the same type. Two points need a decision.

**The unit.** With packages, the rule could say "in the same package". That gives a library more freedom in how it
distributes its code. It asks nothing new of the checker, since a package is compiled as a unit. Proposed: yes.

**Negative bounds.** RFC-0060 section 3 assumes that every implementation in the program is known, so `T: !Aspect` holds
when none is found. A package is checked once and used by programs that it has never seen. For a type and an aspect that
both come from packages it can see, the answer is final, because only those two packages could add an implementation. A
later version of either package may still add one, and then code that relied on `!Aspect` is rejected or selects another
implementation. So either:

- adding an implementation is a breaking change of a package, or
- a package may rely on `!Aspect` only when the owner of the type has written `extend T: !Aspect`.

Proposed: the second, across packages only. Inside a package the rule stays as it is.

## 6. `std`

`std` is a package. Three things are special about it:

- every package depends on it without saying so,
- it may declare what the compiler knows by identity (lang items, RFC-0249), and
- it may declare native functions by key. Other packages reach native code through the contract of metel-core#1344.

Splitting it into a core that is fixed to the compiler and a library with versions of its own is wanted. The first version
keeps all of it embedded.

## 7. Versions

The first version has no choice to make: a path names one package. Later questions are how a range is written, which
version is chosen for a range, and a lock file that records the choice. They change no rule above, because identity uses
the exact version.

---

## Tests for the design

1. Two packages with a module of the same name.
2. Two versions of one package in a program, and the error when their types are mixed.
3. Two packages that implement an aspect of a third one for their own types.
4. A generic function in a library, used with a type of the program.
5. A package that relies on a negative bound, and a new version that breaks it.

## Interactions

- **RFC-0030.** Modules and `root::`. **RFC-0099.** Dot-separated paths would change the spelling only.
- **RFC-0060, RFC-0097.** The orphan rule and overlap.
- **RFC-0017.** An edition is one field in the manifest. Deciding it per package is simpler than per module.
- **RFC-0027, RFC-0280.** Native libraries of a package are listed in the manifest.
- **RFC-0249.** Lang items.
- **RFC-0274.** What a negative bound means for a hidden type.

## Non-goals

A registry, publishing, build scripts, workspaces, and features that switch parts of a package on and off.

## Open questions

1. Is the exact version part of the identity, or only its compatible part, so that 0.2.1 and 0.2.2 are the same package?
   The tool would then have to choose one of them.
2. Section 3: is one name space for modules and dependencies right, or should dependencies have a root of their own?
3. Section 4: A or B?
4. Section 5: both proposals.
5. May a dependency of a dependency be named? Proposed: no. A package that shows a type of another package in its
   interface exports it.
6. Where do tests and programs inside a library package live?

## Decision

**Outcome:** *(pending)*
