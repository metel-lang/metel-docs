---
title: "Metel Language Specification"
type: spec
version: v0.12.0
created_date: '2026-05-16'
---

> This document is the single source of truth for the Metel language.
> Features not described here are not part of the language.
> Availability in this spec is stated by released or planned versions, not by RFC ids or issue numbers.

Source files use the `.mtl` extension.


## Overview

Metel is a statically typed, expression-oriented language with a Rust-inspired syntax.
This specification describes the language accepted by the current interpreter.

The language's core design principles are:

- **Strong static typing** with full Hindley-Milner type inference
- **No classes** — data and behaviour are defined separately via structs, enums, and aspects
- **Algebraic data types** — enums with data-carrying variants and exhaustive pattern matching
- **Explicit nullability** — absence of a value is represented by `Option<T>`, never by null
- **Explicit error handling** — errors are values, represented as `Result<T, E>`
- **Safe memory by default** — affine ownership: a value has one owner, and moves rather
  than being implicitly copied
  Ownership is checked by default; `--no-move-check` turns the check off, and then the interpreter behaves as if every value were `Copy`. See [Ownership and Move Semantics](spec/ownership/index.md).


## Contents

| File | Contents |
|---|---|
| [Lexical Structure](spec/lexical.md) | Comments, identifiers, keywords, literals, operators |
| [Modules](spec/modules/index.md) | Files, modules, imports, path roots, visibility, re-exports |
| [Type System](spec/types/index.md) | Primitive types, inference, tuples, [records and rows](spec/types/records/index.md#records-and-rows-at-a-glance), arrays, casting, generics, Never, `Option<T>`, `Result<T,E>` |
| [Ownership](spec/ownership/index.md) | Moves, `Copy`, `Deinit`, drop order, partial moves |
| [Declarations](spec/declarations/index.md) | Variables, constants, structs, named records, enums, aspects |
| [Attributes](spec/attributes/index.md) | The attribute form, kinds of item, compiler attributes, documentation comments |
| [Functions](spec/functions/index.md) | Functions, closures, the `?` operator |
| [Expressions](spec/expressions/index.md) | Pattern matching, control flow, [pipelines](spec/expressions/pipelines.md) |
| [Runtime](spec/runtime.md) | Panics, built-in functions |
| [Grammar](spec/grammar.md) | Formal grammar |
| [Error Codes](error-codes.md) | Every diagnostic the interpreter can report, with a real example |
| [Language Spec Health](../status/language-health.md) | How many Formal Rules are tested, which are exempt and why, and which gaps remain |
| [Limitations and Gaps](../status/limitations-and-gaps.md) | Every known implementation limitation and specification gap, with its status |

See [Changelog](../release-notes/changelog.md) for version history.
