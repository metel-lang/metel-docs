---
id: GAP-OWNERSHIP-005
title: "A lend of cell content admits no `ctl` operation handled outside it"
summary: "Inside `with` or `with_var`, an operation whose handler is outside the lend must be `fun` or `final ctl`; a `ctl` operation is rejected even when its handler would resume inside its clause."
scope: "reference/spec/ownership/borrow-checking.md"
owner: language
discovered_by: "adversarial review of metel-docs#943 and #945, 2026-12-23 (finding 1); language owner decision the same day"
disposition: known
rfc: RFC-0304
review: null
---

## Gap

RFC-0290 section 3 lends a cell's content to a closure and excludes writes to its domain by the closure's expanded effect
row. A `ctl` handler may store the continuation and return, and code after its `handle` then runs while the lend is
suspended, in no row the lend checks:

```metel
effect Pause { ctl fun pause(); }
handle { c.with_var(|p| { pause(); p.push(4) }) }
with Pause { ctl fun pause(k) { parked.set(Some(k)); } }
c.set(List::new());                 // would replace the content `p` points into
parked.take().unwrap().resume(());  // then push through a stale `p`
```

So the stage rule (RFC-0290 section 3, rule 4) rejects a `ctl` operation handled outside the lend. A correct
implementation of the design keeps this behaviour, which makes it a gap rather than an implementation limit. The spec
has no chapter for cells yet; the scope moves to it when RFC-0290 section 3 is integrated.

## Impact

Programs that suspend inside a lend are rejected: `await` or a generator's `yield` inside `with`, and a `ctl` handler
that would resume inside its clause (`c.with(|l| ask() + l.len())`), which is safe. The workaround is the usual one:
compute inside the lend, end it, then suspend. `fun` operations (logging, configuration, state reads) and `final ctl`
operations (exceptions) are unaffected. A suspension inside a private domain's entry, outside any lend, is allowed: the
entry's flag stays set while it is suspended (RFC-0290 section 6a, rule 2).

## Affects

- `RFC-0290`
- `RFC-0304`
- `RFC-0245`
- `RFC-0140`

## Resolution

Known, with the end state designed; it becomes planned when metel-core#2576 is scheduled. The end state is RFC-0304's, summarized in RFC-0290 section 3, "Lends across a suspension: the end state". A lend becomes a loan of the cell's content in
its domain (the content loans of metel-core#2576), a continuation's origin holds the loans of the frames it captured
(RFC-0140 section 4), and the ordinary conflict rule rejects a write to the domain only while such a continuation is
alive. Every program the stage rule accepts is accepted then, so the rule is removed with no change to accepted
programs. The gap closes when rule 4 is deleted from RFC-0290 and its rejection fixtures become acceptance fixtures,
with a new rejection fixture for a write while a stored continuation holds the lend.
