---
id: rfc-0014
title: "Panic Recovery"
date: '2026-05-21'
status: draft
updated: '2026-12-09'
tracking: metel-core#2122
bucket: core
---

> **Status — under review (2026-11-20).** Open milestoned tracking issue; PROCESS.md requires review

> **Status — draft (2026-12-04).** It waits. An RFC is under review only while it is being settled (PROCESS.md).

## Summary

Define whether and how Metel programs can recover from panics — the runtime errors currently triggered by `.yolo()` on `nope`/`Err`, out-of-bounds access, and division by zero.

---

## Motivation

The spec ([Panics](../../reference/spec/runtime.md#panics)) defines panics as hard, unrecoverable, and uncatchable. This is a deliberate simplicity choice for v0.1. The question is whether this should remain true permanently, or whether a recovery mechanism is needed for production use cases (e.g. server processes that must not crash on a single bad request).

---

## Open Questions

- **Should panic recovery exist at all?** The `Result<T, E>` / `?` pattern is the idiomatic way to handle expected errors. Panic recovery would be for truly unexpected failures. Is it worth the complexity?
- **If yes — semantics**: a `catch` expression? A top-level handler? A fiber-level boundary (panics are contained to the fiber they occur in)?
- **Interaction with `Result`**: does recovery produce a `Result<T, PanicError>` or use a different mechanism?
- **Stack unwinding**: does the runtime unwind the stack on panic, or is recovery only possible at a well-defined boundary?
- **Decided elsewhere (2026-12-08/09, metel-docs#874):** a panic always unwinds, handled or not (RFC-0283 section 1);
  panic is a non-resumable effect; a handler receives control after the abandoned frames are unwound; nested panics
  continue unwinding and are reported with the first; a panic's payload is `Discard`, so it carries no linear value
  out of an unwound frame (RFC-0089 section 2.5).
- **Payload anchors** (RFC-0290 section 3, 2026-12-23). A typed payload leaves the unwound frames as a result does,
  so every anchor in it, through generic and erased values too, must outlive the recovery point (RFC-0122 section 5).
  Otherwise `c.with(|p| panic(p))` would hand a lent reference to a handler outside the lend, which could replace `c`
  and then read it. An owned message payload meets the rule trivially. The arguments of an aborting effect operation
  follow the same rule.
- **Relationship to concurrency**: RFC-0003 specifies that a fiber panic terminates the program. Does panic recovery change this?

---

## Decision

**Outcome:** *(pending)*  
**Target:** *(blank until accepted)*

*(Decision rationale goes here when the RFC is evaluated.)*
