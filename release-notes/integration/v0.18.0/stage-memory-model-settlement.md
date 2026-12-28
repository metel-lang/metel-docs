# Stage gate — v0.18.0, Memory model settlement

**Run:** 2026-12-28 · against `develop` at `ca895bcc` (docs pin `9859418d`), with the gate's fix metel-core#2603.
**Result:** PASS.
**Stages in scope:** Memory model settlement, Lang items and metadata (gated 2026-12-28).
**Kind:** spec. A design stage: its exit is the design half; the implementation is built in the new pipeline.

## Exit test

- The `@s` storage identity and `T@a` placement dropped as target design (2026-11-20), and RFC-0063 settled: RFC-0063
  is `6-refused` (2026-12-02); #2116 closed.
- RFC-0242 (rewritten 2026-12-15) reviewed with #2117: `3-integrated` (#2556 closed).
- Origins settled as the target reference model (#2557 closed): RFC-0067 and RFC-0122 are `3-integrated`, rewritten
  around merged anchors; RFC-0159 is `5-superseded` by RFC-0067 (2026-12-21), which carries its region-index
  direction.
- RFC-0143 moved to Raw storage, typed handles and custody (v0.20.0): its direction note of 2026-12-15; it stays
  `0-draft`.
- RFC-0076 narrowed to generative brands: its status note of 2026-12-21 (#2116), respelled for merged anchors.
- RFC-0159 re-scoped to origins and rigid brands: superseded instead, since RFC-0067's anchors serve as lifetime and,
  when opened, as rigid brand.
- `&T` and `&var T` as privileged std reference items decided (#2117 closed): option A, the one primitive reference,
  named `Ref` and `RefVar` by lang keys. Deref and DerefVar are reconciled with RFC-0080 in RFC-0242 section 1. Slices'
  origins are routed: `&[T]` to RFC-0124 and `&str` to RFC-0277, in Storage contract.
- RFC-0122 and RFC-0067 state the B1 and B2 boundaries (#2116; B0 dropped 2026-12-23, metel-docs#948).
- RFC-0303 (anchor-generic callable types): `3-integrated` (#2582 closed).
- The shared-mutation choice (#2518): decided on 2026-12-21, RFC-0290 with RFC-0300. #2518 moved to Effects design
  settlement on 2026-12-23 and stays open until RFC-0290 is accepted with effects in v0.19.0; it no longer holds this
  stage.
- Every issue of the stage is closed: #2116, #2117, #2556, #2557, #2582.

### Formal-model status

Under option B (language owner, 2026-12-15):

- RFC-0122: deferred to #2083, as its section on Core records.
- RFC-0067, RFC-0242 and RFC-0303: deferred to #2083. RFC-0242's library proof obligations (its rule 5) are stated
  for the formal model, not tracked by the compiler.

## Features exercised

None run: a design-only stage. Its rules are routed to `pending:` fixtures and Pending markers naming implementation
issues in the Rewrite backlog.

## Matrix

The conformance check is the same run as the Lang items gate (one release-wide check): 773 rules, 189 new since
v0.17.0, 0 unrouted, with #2603.

## Findings

- **#2602** — the stale registry rule id, shared with the Lang items gate. Fixed on #2603.

## Verification

The same run as the Lang items gate, on `develop` at `ca895bcc`: 2864 tests passed, 0 clippy warnings,
`user_move_violations=0`, skipped generic bodies 5 (baseline 5), doc examples 213 passed and 0 failed; no open
soundness bug or regression; `rfc.py check` clean.
