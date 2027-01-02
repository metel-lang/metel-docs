---
id: rfc-0280
title: "Calling Rust Through Generated Bindings"
date: '2026-12-04'
status: draft
bucket: addition
---

## Summary

A tool reads the public functions of a Rust crate and writes both sides of a binding: a layer in Rust with a C interface,
and a Metel module with ordinary Metel signatures. A Metel program then calls Rust without hand-written glue. RFC-0027
already allows this with a layer written by hand, and leaves the tool to a later RFC, which is this one.

The tool uses only what calling C needs, so it adds nothing to the language. It comes after calling C and `unsafe` work. It
is exploratory, and nothing here is accepted.

## Motivation

The Rust ecosystem is the fastest way to a useful set of libraries. Writing the layer by hand takes time for each function,
and each one is a place for a memory error that neither compiler can see.

Rust has no stable binary interface. Its calling convention and the layout of its types can change with each version of
its compiler. So "directly" cannot mean that Metel calls Rust functions as they are.

---

## 1. Options

| Option | How | Judgement |
|---|---|---|
| **A. A generated layer** | The tool writes `extern "C"` functions and the Metel module | Proposed. Works with any version of Rust |
| **B. A declared interface** | The user lists the functions in a file that both sides check, as `cxx` does for C++ | Safer for complex types. Could be the input of A |
| **C. Rust's own interface** | The Metel compiler follows one version of the Rust compiler | Breaks with every version |

## 2. What crosses the boundary

| Rust | Metel | How |
|---|---|---|
| numbers, `bool`, `char` | the same | by value |
| `&str`, `&[T]` as a parameter | `&str`, `&[T]` | pointer and length, for the duration of the call |
| `String`, `Vec<T>` as a result | `String`, `List<T>` | copied, then freed by Rust |
| `Option<T>`, `Result<T, E>` | the same | a tag and the value |
| a struct or enum with public fields only | a struct or enum | by a layout that the tool defines |
| any other type `T` | a type with no visible fields | a pointer to a Rust value. Its `Drop` calls Rust |
| `&T`, `&mut T` as a parameter | `&T`, `&var T` | a pointer |
| a reference as a result | a reference with an origin | needs RFC-0067. Left out until then |
| a closure as a parameter | a Metel closure | a function pointer and an environment |
| `async fn`, macros, most uses of traits | none | left out, with a report |

The report lists every public item that was left out and the reason. A crate is usable when the needed part is there.

## 3. Generic functions

Rust compiles a generic function for each type. The layer is compiled before the Metel program, so the tool needs a list of
types: `sort<i64>`, `sort<String>`. The list is written by hand at first. Later the Metel compiler could report which types
a program uses, and the tool would run again.

## 4. Safety

- **The generated Metel functions are safe to call** when the Rust function is safe. The layer is the trusted part.
- **Aliasing.** Rust assumes that `&mut` is the only access. Metel's `&var` promises the same, if the borrow check is on. A
  type that can be changed through shared access (RFC-0281) is not passed as `&T` of a plain type.
- **Panics.** A Rust panic must not cross a C call. The layer catches it and reports it, and Metel panics.
- **Threads.** The layer contains a check that fails to compile when a type is not `Send`. The Metel type gets `Send` only
  if it passes (RFC-0080).
- **Memory.** Each side frees what it allocated.

## 5. Both ways of running

The interpreter loads the layer as a dynamic library. The compiler links it. The Metel module is the same for both, under
the contract of metel-core#1344.

---

## Interactions

- **RFC-0027** (calling C) and **RFC-0026** (`unsafe`): needed first. Both were written for an older memory model and need a
  rewrite.
- **RFC-0276.** The crate and its version are listed in the manifest of a package.
- **RFC-0277.** `&str` and `String`.

## Prior art

`cxx` (Rust and C++), UniFFI (Rust to several languages from one interface description), PyO3 (Rust and Python, with
annotations in Rust) and Crubit (Rust and C++, generated from both compilers) all use a generated layer.

## Open questions

1. Does the tool read Rust source, the JSON output of `rustdoc`, or annotations in a small crate written for the purpose?
   Annotations are the most stable, and they need a crate for each library.
2. Is the copy of `String` and `Vec` acceptable, or should they stay Rust values with Metel methods?
3. Which crate is the first test? One with plain data, such as a JSON or a regular expression library, covers the first
   half of section 2.

## Decision

**Outcome:** *(pending)*
