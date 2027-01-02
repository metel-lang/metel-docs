---
id: rfc-process
title: "RFC Process"
type: process
last_updated: '2026-09-09'
---

# RFC Process

This document did not exist before 2026-07-09 — the lifecycle below had been running as
an implicit convention (directory names only) for 94 RFCs with nothing written down
explaining it. Written down now alongside `INDEX.md`, prompted by two things surfacing
in the same sitting: RFC-0055 sat undiscovered in draft for five weeks while RFC-0092
independently reinvented a large part of it, and RFC-0063 — this project's own concrete
precedent for the failure `integrated` exists to catch.

**Correction, 2026-07-10: "nothing written down" above was wrong.** `metel-docs-internal/internal/versioning.md`
(2026-05-21) already had a written RFC-lifecycle section — 6 stages, a `spec_status:
pending/done` field tracking spec-sync — that nobody checked against when this document
was created, so it went un-reconciled for a full day while this document and
`integrated` were built independently of it. This is the same failure mode as the
RFC-0055 duplication above, one level up: it happened to *this document's own creation*,
not to an ordinary RFC. `versioning.md`'s RFC-lifecycle section is now retired in favor
of this document; its `spec_status` field is retired in favor of `integrated` +
`impl_status`/`impl_tracking`, which do the same job as a real lifecycle stage rather
than a side field. Worth remembering: "check what's already written down" applies to
process documents too, not only to RFC content.

**The RFC-0063 precedent, traced from git history rather than repeated from memory:**
RFC-0063 ("Region Handles" at the time) was accepted, alongside seven siblings —
RFC-0065, 0066, 0067, 0068, 0069, 0073, 0077 — in one commit. Later, while working on
RFC-0066 specifically (individual move-out/drop), it became clear that RFC-0066's own
natural semantics — a value's lifetime can end *before* its backing region's lifetime —
directly broke RFC-0063's founding premise: that one region name simultaneously served
as lifetime tag, disjointness proof, *and* allocation strategy, bundled into a single
identity. All eight accepted RFCs had to be demoted back to under-review in one commit;
three more were flagged for outright retraction as collateral; a new position report and
a new unifying principle (Storage Transparency) were needed to put the cluster back
together. **This was caught by reasoning, not by implementation** — nobody built
anything and hit a wall; someone working through RFC-0066's consequences noticed it
contradicted RFC-0063's own stated invariant. That is exactly a worked-example-style
catch (construct the case where RFC-0066's move-out happens, ask what RFC-0063's
region-name-as-lifetime-tag then means, watch it stop making sense), done informally,
after acceptance, instead of formally, before it. `integrated` exists to do this
catch on purpose and earlier, so it costs one RFC's amendment instead of eight RFCs'
joint demotion.

## The lifecycle

```
draft → under-review → accepted → integrated → implemented
                                       ↘
                                 superseded / refused (from any stage)
```

**Where an RFC lives (2027-01-02, language owner).** Every RFC is one file directly in `rfcs/`,
`rfcs/rfc-NNNN-slug.md`. Its stage is its frontmatter `status:` field and nothing else: there is no
folder per stage, and a transition edits the field and never moves the file, so a link to an RFC does
not change when it advances. The slug is set when the RFC is created (`rfc.py new`) and kept when its
title changes, for the same reason. What the website publishes is decided by the status: draft,
under-review, accepted and refused RFCs are not published. Until this date each stage was a folder
(`draft/` to `refused/`) and the folder was the source of truth; old links through those folders
are reported as dangling by `rfc.py check`.

**Status in references (2027-01-02, language owner).** A document does not state another RFC's status:
not `RFC-0074 (Shared Ownership, draft)`, not `RFC-0062, which is still a draft`, not `the integrated
RFC-0071`. The status is the other RFC's `status:` field; a copy of it in prose goes stale when that RFC
advances, and misleads the reader who trusts it. Name the RFC by number and title, and let the reader
look the status up (`REGISTRY.md`, the website's RFC index). Three things are allowed: a status word
with a date in the same sentence ("accepted on 2026-12-08"), since a dated event never goes stale; a
relation (`superseded by RFC-0146`); and an RFC speaking of itself. A dependency is not written as a
condition on another RFC's status (`until RFC-0109 is accepted`): it is the `depends:` field, or a link
to the issue it waits for. Dated records keep what was true when they were written and are exempt:
release notes, reports, ADRs, the blog, archives, and superseded and refused RFCs. `rfc.py check`
reports a statement of another RFC's status as a problem.

**Design issues (2027-01-02, language owner).** An issue whose title begins with an RFC's id
(`RFC-0283: ...`) is about that RFC: its design issue, the one the RFC's `tracking:` field names, or an
implementation issue titled the same way. Its body starts with a line of its own linking the RFC's text:

```text
RFC: https://github.com/metel-lang/metel-docs/blob/main/rfcs/rfc-0283-panic-unwinding-and-destructor-semantics.md
```

The link never changes, because an RFC file never moves. `rfc.py new` prints the line for a new RFC,
and `rfc.py check` warns about an open design issue whose line is missing or names another file
(a warning, since issues change outside a docs change; `check --strict`, run at a release, fails on it).

**draft.** A design sketch. May be thorough or a one-paragraph stub (RFC-0005 was
currently the latter — that's fine, drafts are allowed to be incomplete). No obligation
to check for conflicts yet, but see "Before opening a new RFC" below. An RFC also waits here when nobody is settling it
now, however complete it is. It may keep a tracking issue in a theme or in the backlog (2026-12-04, language owner).

**under-review.** It is being settled now. It has a substantiated primary proposal, not just an option list, and real
open questions that block acceptance.

**Which RFCs are under review *(2026-12-04, language owner)*.** Only these:

- an RFC that a numbered release needs, or a stage of one (`v0.17.0`, `[v0.17.0] Linear types`), and
- an RFC of the kernel or of the foundation that is being built.

When an RFC stops being one of them, it goes back to `draft` with `rfc.py transition <id> --to draft` and keeps its
`tracking:` field. Nothing is lost by that. It says that the RFC waits, so that the RFCs under review are the list of
what is being decided. `rfc.py check` warns about a draft whose tracking issue is in a release or a stage.

**Buckets *(2026-12-04, language owner)*.** Every draft and every RFC under review has a `bucket:` field. It says how far the
feature is from the kernel (RFC-0241), and so when it can be decided:

| `bucket` | Meaning |
|---|---|
| `core` | It changes the kernel or a foundation: types, ownership, places, evidence, effects. Decided first, because everything else is checked against it |
| `extended` | It needs new rules in the type checker, and they can be explained with the kernel's |
| `addition` | It translates into existing features or is a library. It can be added at any time |
| `undecided` | Nobody has decided whether the language should have it |

`rfc.py new --bucket` sets it, and `undecided` is the default. `REGISTRY.md` shows it. The bucket may change when the design
does. From `accepted` on, the field is not used.

**Additional trigger, added 2026-08-23 — starting to interact with development *is*
earning it.** The rule at that time ("RFCs move here when they've earned it, not on a schedule") was written against a different failure (promoting a draft
just because time passed, with no real work behind it) and reads, taken alone, like it
could also block the case this adds: an RFC gets a real, planned point of contact with
engineering — most concretely, its design settlement or implementation becomes committed
to a specific release milestone — before anyone has written a word of review prose.
Found live, 2026-08-22: four records-cluster RFCs (0117/0119/0120/0121) had sat `draft`
for 29 days with zero tracking of any kind, then were committed straight to `v0.13.0`/
`v0.14.0` and given real tracking issues without a status change to match — the issue
existed, the milestone existed, the RFC's own lifecycle stage still said "nobody's
looked at this yet." Filing a tracking issue against a specific release, with a real
dependency-chain analysis behind it (what does this RFC need before it, what does it
block after), *is* the substantiated engagement the original rule asks for — it just
isn't drafting the RFC's own prose. Concretely:

- **The moment an RFC's design settlement or implementation is committed to a specific
  release** (a milestone assignment, not a vague future intention) **, two things happen
  in the same change:** the RFC transitions to `under-review`, and a tracking issue is
  created and linked to that milestone, if one doesn't already exist.
- **This does not lower the bar `accepted` still requires.** Landing in
  `under-review` this way says "this is now real, scheduled work," not "the design
  questions are answered" — those still block acceptance exactly as before.
- Applied retroactively the same day to close the gap it was written against: RFC-0117,
  RFC-0119, RFC-0120, RFC-0121, RFC-0123, RFC-0125 (all committed to `v0.13.0`/`v0.14.0`
  2026-08-22), and RFC-0132 (comptime — its own design-settlement issue, `#726`, had
  targeted `v0.13.0` since 2026-08-13, nine days before anyone moved its status to match).

**Addition, added 2026-08-23 — "linked" means the RFC's own frontmatter says so, not just
that an issue happens to exist somewhere.** The rule above talked about a tracking issue
existing; it didn't say a reader of the RFC file itself could find it, and the first
batch of RFCs moved under it (above) initially couldn't — the issues existed on GitHub,
the RFCs didn't point at them. Fixed the same day it was noticed, not left for a future
correction to catch, matching this document's own discipline of not letting a gap sit
once seen. Mechanism:

- **`under-review` gets its own `tracking:` frontmatter field**, deliberately not
  reusing `impl_tracking` — a design-settlement issue and an implementation issue are
  usually not the same issue (RFC-0132's `#726` is explicitly design-only; real
  implementation issues get filed separately, once accepted), and conflating them under
  one field name would make a reader guess which kind of issue they're looking at.
  `impl_status`/`impl_tracking` stay exactly as before, added at `integrated` onward.
- **`rfc.py transition <id> --to under-review` now requires `--tracking <task/URL>`**,
  mechanically enforced the same way `--to integrated` already required it — not left to
  memory a second time, having just found it *was* left to memory the first time.
- ~~**Not retroactively required of RFCs already `under-review` before this
  addition** — matching the same non-retroactive scoping this document already uses for
  `impl_status`/`impl_tracking`. RFC-0067 and RFC-0122 predate this and have no natural
  single tracking issue to point at (both are still pure design work, no implementation
  issue filed yet); `rfc.py check` does not require `tracking` from them.~~
  **Reversed 2026-08-23, same day.** Wrong on its own claim: RFC-0067 and RFC-0122 both
  *did* have a natural single tracking issue the whole time — `metel-core#274`, cited in
  each RFC's own prose ("Tracked as metel-core#274") but never wired into frontmatter,
  exactly the gap this addition exists to close. Auditing all 20 `under-review` RFCs
  turned up seven predating the field (RFC-0050, RFC-0067, RFC-0080, RFC-0099, RFC-0100,
  RFC-0113, RFC-0122, RFC-0134 — RFC-0050 already backfilled earlier the same day with
  `#803`), not just the two named above. Two (RFC-0067, RFC-0122) pointed at an existing
  issue (`#274`); RFC-0134 pointed at `#269` (the issue its own text says it exists to
  satisfy); the remaining four (RFC-0080, RFC-0099, RFC-0100, RFC-0113) had none and got
  fresh design-settlement issues (`#805`-`#808`). `rfc.py check` now hard-requires
  `tracking` from every `under-review` RFC with **no grandfather exemption** — unlike
  `impl_status`/`impl_tracking`'s genuinely-optional-for-old-RFCs scoping, a missing
  tracking issue is exactly the kind of gap that sits silently until someone asks, which
  is what happened here. Applies retroactively, not just going forward.

**accepted.** The design is settled: no more open questions block it, alternatives have
been weighed and one chosen. This is where RFC lifecycle has stopped, historically, for
anything not yet implemented — 14 RFCs sat here with no further gate before
"implemented" when this stage was introduced (2026-07-09; 13 as of 2026-07-10, after the
allocator/lifetime cluster's ratification sweep, RFC-0067a/0072/0078/0081/0082/0083
moving on to `integrated`, and RFC-0079/0084 leaving by refusal instead) — which is
exactly the gap
that let RFC-0063's history happen: a design can
be accepted on paper and still be wrong in ways nobody notices until it's checked against
everything else that's also accepted, or in flight alongside it.

**integrated *(new)*.** The RFC's content is incorporated into `reference/spec/`
— not just cross-referenced from RFC text, actually merged into the language reference —
and detailed worked examples are written combining this RFC's feature with other
already-integrated features, specifically hunting for soundness gaps at the
intersection, not just re-checking the RFC in isolation. **Critically, per the RFC-0063
precedent above: this cross-checking must also cover sibling RFCs still moving through
the same cluster, not only work that has already reached `integrated` itself.**
RFC-0063 and RFC-0066 were developing concurrently, in the same tightly-coupled cluster,
neither settled independently of the other — "checked against everything already
integrated" alone would not have caught their conflict, because by a strict reading
neither had gotten there yet. A worked example combining a still-in-flight sibling RFC's
consequences with this RFC's own stated invariants counts, and is often exactly where
this kind of contradiction lives. Exit criterion: no known unsoundness or contradiction
between this RFC and the rest of the currently-integrated spec, *and* no known
contradiction with sibling RFCs still active in the same cluster. A contradiction counts
against this criterion when the integration introduces it or the RFC's own text decides it; one
that already stood in spec text the RFC does not change is recorded as a gap and does not hold
the integration (see "Bound review rounds" below). If a worked example
surfaces a real problem (as happened repeatedly this session — the comptime/structural-
records circular dependency, the `Linear` auto-impl-vs-derive miscategorization,
RFC-0080 shipping syntax RFC-0012 had already rejected), that's this phase doing its
job, not a failure of it — the RFC goes back for amendment rather than proceeding to
implementation carrying the problem forward.

**Additional exit criterion, added 2026-07-31 — an RFC that changes existing syntax
must sweep prose, not only code.** RFC-0115 renamed the struct-literal field separator
from `:` to `=` and migrated 566 sites across `stdlib/` and `tests/`. It never touched
documentation, so for two months the RFCs, the reports and the public blog post kept
teaching syntax that no longer compiled — and it cost real time when RFC-0071 §3's stale
example was about to be copied into an implementation task (metel-core#585).

Concretely, for any RFC that changes the spelling of something already written down:

- **Sweep this whole repo, and `metel-docs-internal`'s `reports/`, in the same change as
  the code migration** (ADR-0051: this repo holds the RFCs and the rest of the exported
  surface; `reports/` — the strategy corpus, substructural-types notes, and similar
  design exploration — stays in `metel-docs-internal`, a separate repo, so the sweep now
  spans two repos rather than two directories in one), not as a follow-up. Prose examples
  are what implementers reach for first, so a stale one is not cosmetic.
- **Do not use a blind regex.** Three separate sweeps have now corrupted files this way:
  `fun clone(self: &T)` rewritten to `self = &T`, `type Item: Display` to `type Item =
  Display`, and — during metel-core#585 itself — a parameter list `part_b: &pb var [i64]`
  rewritten as an initializer. A field separator and a type annotation are spelled alike;
  only context tells them apart. Scope by code-fence language too: a ```rust fence
  describing the interpreter's own AST must not be swept as if it were Metel.
- **Verify by compiling, not by reading.** Extract at least one complete example from the
  swept prose and run it. That is what confirmed metel-core#585's sweep.
- **Watch for line endings.** At least one file in this repository is CRLF; a
  read/split/join in Python will silently rewrite every line of it.
- **Decide the treatment of dated documents explicitly.** A published blog post is not
  wrong *for its date*, but a reader today will copy what it shows. metel-core#585
  corrected the syntax in place, on the grounds that a code sample is an instruction
  rather than a historical claim. Superseded and refused RFCs, and `metel-docs-internal/reports/archive/`,
  were deliberately left alone — those are records of what was thought, not guidance.

**Additional acceptance-review check, added 2026-08-31 — a new binding/initializer
separator must match RFC-0136's invariant.** RFC-0136 ("Walrus for Kept Bindings")
establishes a normative rule: a grammar site that uses a **separator between a name and
an initializer, definition, or renamed source** picks `:=` when it introduces a *kept*
name (referenceable later in the same scope/body/arm) and `=` when it labels a one-shot
value/type, with the kept name on `:=`'s left. Any RFC that adds such a site — a new
declaration form, a `comptime`/`const`-style binding, pattern-position renaming, a
standalone `type` alias — inherits that choice; it does not re-decide it. The
acceptance review of such an RFC must state which token it uses and why, checked against
RFC-0136's invariant. Landing a separator site on the wrong token is a `accepted`
blocker (it would reopen RFC-0136's audit after that RFC's migration closed it).

**Additional exit criteria, added 2026-07-10 — implementation-tracking, not just spec
text.** Landing in the spec is exactly the moment a real gap opens between "what the spec
says" and "what the interpreter does," and nothing before this tracked that gap
explicitly. Modeled on Swift Evolution's convention (every accepted proposal document
itself carries an `Implementation:` field — a compiler version, or "Not yet implemented"
— updated as the compiler catches up) rather than Rust's or TC39's multi-implementation
tracking (a single-engine language doesn't need a per-engine comparison table, just an
honest single status). Concretely:

- **A linked implementation-tracking task must exist before an RFC enters
  `integrated`.** `rfc.py transition <id> --to integrated` refuses to run without
  `--tracking <tracking task/URL>` — the same discipline as Rust's rule that no feature
  ships behind `#![feature(x)]` without an open tracking issue, enforced mechanically
  rather than left to memory.
- **Every existing `rfc =`/prose fixture citation must migrate to a `spec =` id before
  entering `integrated` (ADR-0050 §8, added 2026-08-23).** `rfc.py transition <id>
  --to integrated` refuses to run if any of the RFC's sections are still cited the old
  way — restructure the relevant spec content into Legality Rule/Dynamic Semantics
  blocks, add `coverage.spec` frontmatter links, and update each citing fixture's
  sidecar key in the same change, not as a follow-up sweep (a follow-up sweep is exactly
  what metel-core#769 had to clear by hand, one RFC late). `rfc.py check` separately
  flags any `rfc =`-only section it finds on an already-integrated-or-later RFC as a
  hard failure, so a citation reverted or re-added the old way after this gate passes
  doesn't go unnoticed either.
- **Exactly one, added 2026-08-23.** `impl_tracking` was always a single field, but
  nothing stopped the *actual* tracking from being spread across several independent
  top-level issues anyway — RFC-0071 shipped as four ("N/4") issues (`#578`-`#579`
  closed, `#261`-`#262` still open), and `impl_tracking` pointed at `#579`, one of the
  closed ones, while the RFC as a whole stayed only partially implemented. Not malicious,
  just what happens when the convention only names the field and not the issue count
  behind it. Going forward: one implementation tracking issue per RFC, full stop. If the
  work genuinely has several independent, separately-schedulable parts (as RFC-0071's
  did), the tracking issue is an umbrella — a checklist linking each real sub-issue, kept
  current as they open and close — not a peer issue that happens to be first. `--tracking`
  always points at that one issue, never at whichever part happened to be filed first.
  RFC-0071 itself corrected the same day: `#795` is now its sole tracking issue,
  `impl_tracking` repointed at it, `#578/#579/#261/#262` all cross-linked to it.
- **Every RFC frontmatter gains two fields once integrated:** `impl_status`
  (`not-started` / `in-progress` / `implemented`) and `impl_tracking` (the task link).
  These are the RFC's own Swift-Evolution-style status field — a reader of the RFC sees
  both "is the design settled" (the lifecycle `status`) and "does the interpreter
  actually do this yet" (`impl_status`) without cross-referencing a second system.
  `rfc.py impl-status <id> --set in-progress|implemented` updates it as work proceeds;
  `rfc.py transition <id> --to implemented` sets it to `implemented` automatically.
- **A `Planned for` marker is required at every section the RFC touches** while the feature is not yet released
  (2026-11-19: this replaces the earlier availability-marker convention). The public spec states the language as it
  is: it has no `Since`, `Changed in` or `Available in` callouts, because the changelog and the versioned docs
  snapshots carry when something shipped. A section an integrated RFC changes carries one line,
  `> **Planned for vX.Y.Z (RFC-NNNN).** …`, so a reader of the spec directly, not the RFC, sees that the text
  is ahead of the release. The marker is exactly one line, so removing it, in the same change that moves the RFC
  to `implemented`, is an unambiguous single-line deletion. The lifecycle tool may verify that an integrated
  RFC's content has been merged into the spec. The RFC id is allowed in a `Planned for` marker and in the other
  tracking markers (`Gap`, `Limitation`, `Pending`) and nowhere else in the spec; issue numbers and tracking
  links stay out of the prose entirely.

**Not retroactive.** The 25 RFCs already `implemented` before 2026-07-10 predate this
convention and are not required to carry `impl_status`/`impl_tracking` after the fact —
`rfc.py check` only enforces this from `integrated` onward, matching this document's
existing policy of not re-litigating the pre-existing accepted backlog (below) all at
once. It started applying in full the same day, once RFC-0067a/0072/0078/0081/0082/0083
became the first RFCs to actually reach `integrated` under this definition.

**Additional exit criterion, added 2026-09-28, corrected 2026-11-27 — a bare "Planned
for" callout undersells what a formal, rule-bearing integration needs, but a `LIMIT-*`
record is not the default fix for that either.** The "Inline markers... required, not
optional" guidance above, written 2026-07-10, describes only the lightest of three real
cases. The 2026-09-28 addition reached for ADR-0057's `LIMIT-*` record as the answer for
*every* RFC entering `integrated` with a real Legality Rule or Dynamic Semantics
block — overreaching, caught 2026-11-27 while integrating RFC-0100: it misread
ADR-0050 §6's own bare `rfc.py:exemption` mechanism (2026-08-19, a month *before*
ADR-0057) as needing a `LIMIT-*` record to back it, when ADR-0050 §6 is explicitly
self-contained — no separate record of any kind — and its own worked example
(`spec.functions.turbofish.legality-2`, `metel-core#775`) never had one.

**The three cases, and which marker each one takes:**

- **No formal rule exists yet for the touched behavior** (a wholly new section, nothing
  to attach a fixture exemption to). The one-line `> **Planned for vX.Y.Z (RFC-NNNN).**
  ...` callout above is still correct and sufficient — there is no rigor block for
  `rfc.py index --write-spec-origins` or `check_architecture.py` to validate against, so
  a heavier record has nothing to attach to.
- **An RFC's own Legality Rule or Dynamic Semantics block states its accepted design,
  reaching `integrated` with nothing implemented yet** (the ordinary case: a design
  just agreed, a compiler not yet caught up — not a discovery, since "new design,
  nothing built yet" is true by construction of every RFC between `integrated` and
  `implemented`). **State the design as current fact in the rule text itself — never
  hedge it to match what the interpreter does today** (`STYLEGUIDE.md`'s "state the
  design, not the bug"). Pair it with exactly one marker, ADR-0050 §6's self-contained
  `rfc.py:exemption`:
  - A hand-authored `<!-- rfc.py:exemption kind="blocked" ref="metel-core#NNN"
    reason="..." -->` trigger line directly under the rule, `ref` pointing at this RFC's
    own `impl_tracking` issue. Never hand-write the rendered span underneath it —
    `rfc.py index --write-spec-origins` generates that, same as an origins backlink.
  - Nothing else. No `LIMIT-*`/`GAP-*` record and no section-level callout — the
    exemption's own `ref` and the RFC's own `impl_tracking` field already answer "why
    no fixture" and "what's tracking this," and a record whose entire content is "this
    RFC was just accepted and nothing is built yet" has no independent fact to catalog.

  The worked model already in the corpus, found rather than invented: `spec.functions.
  turbofish.legality-2` (`metel-core#775`). Copy its shape exactly — rule text states
  the design, one exemption comment underneath, done — rather than improvising or
  reaching for the heavier mechanism below.
- **A limitation is discovered independently of any one RFC's transition** — by a
  systematic audit (the per-stage limitation analysis, `metel-core#1209`-`#1218`, is
  where this mechanism actually originates), a bug report, or review of already-shipped
  code — and is a durable fact about the *existing* implementation worth cataloging in
  its own right: who owns it, how it was found, whether and how it's tracked, independent
  of which RFC's rule it happens to fall under. This is what actually warrants a
  `LIMIT-<AREA>-<NNN>` record (`architecture/limitations/`, ADR-0055 §4's shape, shared
  with `GAP-*` per ADR-0057 §4) with `disposition: planned`, `tracked_by` the tracking
  issue, `rfc:` the relevant RFC's id if any, and `## Resolution` naming the same
  tracking issue — paired with the *same* rule-level `rfc.py:exemption`, plus a
  section-level `> **Limitation** LIMIT-<AREA>-<NNN>` callout rendering the record's
  summary. Use `LIMIT-*`, never `GAP-*`, when the gap is an implementation shortfall
  against an already-settled spec (ADR-0057 §2's sorting test); `GAP-*` is for the
  different case where the spec itself, correctly implemented in full, still wouldn't
  cover something.

  The worked model already in the corpus: RFC-0071's drop order
  (`spec.ownership.drop-order.dynamics-1`/`-2`, `LIMIT-EVALUATION-005`,
  `metel-core#261`) — not a case of RFC-0071 *itself* reaching `integrated` (it had
  already integrated earlier, with no such record), but a gap the later, independent
  per-stage audit found in code already presumed to implement it. **Do not copy this
  shape for an RFC's own integrated transition** — that was the exact mistake this
  correction fixes.

**A syntax-changing RFC integrates its rule text, not its examples — those stay on the
old spelling.** The 2026-07-31 criterion above governs sweeping prose examples to a new
spelling "in the same change as the code migration" — at `integrated`, no code migration
has happened yet, so existing ` ```metel ` examples must keep compiling against today's
actual parser and therefore keep the pre-RFC spelling, even while the Legality Rule two
paragraphs above now states the post-RFC spelling as the accepted design. This looks like
a contradiction on the page and is not one: it is the same "spec versus interpreter" gap
every `LIMIT-*` marks, just visible in two adjacent blocks instead of one. A bridging
sentence should say so explicitly rather than leaving a reader to notice the seam
unaided. If a worked example of the *new* spelling earns its place before the migration
lands, write it as a real ` ```metel ` fence and mark it
`<!-- doc-example: skip reason="..." -->` (`STYLEGUIDE.md`'s Code examples section) —
never let an uncompilable example run through `check_doc_examples.py` unmarked, and never
invent pseudo-code that looks like a fenced example but isn't one.

**Implementation gate *(stated explicitly 2026-11-10, language owner)*.** Implementation of an RFC merges only
after it reaches `integrated`: no code, fixture or migration is merged for an RFC at `draft`,
`under-review` or `accepted`. `accepted` means the design is agreed; `integrated` means it has been
written into the spec and checked against the rest of it, and that is the text implementation is built from.
Spec text is never hand-edited ahead of the transition; it lands with `rfc.py transition <id> --to integrated`.
An implementation issue for an RFC below `integrated` is not started, except as a prototype (below): take the RFC
through the missing stages first, or ask the owner to fast-track it in writing. A change that turns out to need a decision the integrated
spec does not make goes back to the RFC for amendment (this stage's exit criterion), not forward into code.
`/start-issue` and `metel-core/AGENTS.md` check this at the start of every issue.

**Prototypes *(2026-12-04, language owner)*.** A prototype in the interpreter may start while its RFC is at
`under-review` or `accepted`, when running the feature helps to answer an open question. It stays on a branch
or in a draft pull request that names the RFC, and its findings go into the RFC. It merges to `develop` only after the
RFC reaches `integrated` and the code matches the integrated text. An RFC at `draft` moves to `under-review` first.

**Partial implementations *(2026-12-04, language owner)*.** An integrated RFC may be implemented in parts, and a release
may ship with some parts missing. The parts that exist work together with the other features. A case that is not handled
yet is rejected with an error that says so. The missing parts keep their `Pending` marker or record, and the RFC stays
at `integrated` with `impl_status: in-progress` until the last part lands.

**Dependent parts *(2026-12-14, language owner)*.** An integrated RFC's exit is its own work. A part that cannot be
built until another RFC or milestone lands is transferred to that dependency, so that the RFC does not wait at
`integrated` on work it does not own:

- The spec rule stays where it is. Its `Pending` marker, or its fixture exemption, cites the dependency's
  implementation issue.
- That issue lists the rule in its checklist, and the dependency RFC names the rule in its text as one it takes over.
- The RFC's `coverage` entry for the section becomes `kind: elsewhere`, with `ref` naming the dependency RFC, as
  RFC-0151 section 3 did for RFC-0011.
- The RFC's status note records the transfer. It then moves to `implemented` when its own parts land.

Every integrated RFC has a stated exit: the open issues of its own work, each in a milestone with a planned release.
An issue that is unscheduled (`Backlog`, or a milestone with no planned release) is either scheduled or transferred.

**Integration checks *(2026-12-22, metel-docs#941's follow-up)*.** The memory-model integration (RFC-0067, RFC-0122,
RFC-0242) showed where the rules above were followed by hand and could be missed. `rfc.py check`, `spec_lint.py` and
`check_architecture.py` now check them:

- **A rule ahead of the code is pending, not uncovered.** A rule that carries a `blocked` exemption counts as
  *pending* in the coverage report, like a rule with only `pending:` fixtures. An integrated RFC whose rules are
  blocked needs no `COVERAGE-BASELINE.json` entry. Only an exemption that names an issue, or an RFC that is not
  refused or superseded, makes a rule pending. The baseline only shrinks: `index --write-coverage-baseline`
  refuses to record a new uncovered section, and CI fails a pull request that adds an entry to the file by hand
  (`RFC_BASELINE_BASE`, the pull request's base). A regression is fixed with a fixture or an exemption.
- **What a section leaves out is recorded where it is linked.** When the spec states only part of an RFC section,
  and another RFC or issue owns the rest, the section's coverage entry lists it:
  `"5": { spec: "spec.x.y.legality-1", deferred: [{ ref: "rfc-0290", what: "in loans" }] }`. Each `ref` is an RFC id
  or `metel-core#N`. `check` fails on a `ref` that is not an RFC or issue, on an RFC ref that is refused or
  superseded, on an item of another shape, and on a section listed twice. It warns on a ref that is already integrated: the deferred part should be in the spec by now. A
  coverage entry that `check` cannot read is an error, so it is never silently ignored.
- **A section blocked on an RFC is reviewed once that RFC is integrated.** `check` warns when an integrated RFC's
  coverage `kind: blocked` names an RFC that is integrated or implemented: either state the section in the spec or
  change the coverage entry to `elsewhere`.
- **The reviewed text of a rule is pinned.** The `last_reviewed` marker also records a hash of the rule's prose,
  `<!-- rfc.py:last_reviewed <sha> text=<hash> -->`. Editing the rule invalidates the review, as a changed fixture
  does. Re-read the rule against its fixtures, then copy the new hash that `check` prints into the marker. A new
  marker gets its hash from `rfc.py index --stamp-review-text`.
- **A new production is marked until the parser has it.** `grammar.md` is generated from the parser. A production
  that a chapter states in a `text` block, and that `grammar.md` does not have, needs a `Pending` marker on that page
  (the `grammar-unpending` rule of `spec_lint.py`).
- **A pending doc example names its issue.** A `doc-example: skip` whose reason starts with "pending" must be
  written `reason="pending: metel-core#N ..."`. `metel-core/tools/check_doc_examples.py` checks that the issue is
  open and has a milestone, the same check as a `Pending` marker.
- **A gap closes when its RFC lands.** `check_architecture.py` warns when a `known` or `planned` `GAP-*` record
  names RFCs in its `rfc:` field that are all integrated. `rfc:` names the RFCs that carry the remaining work, not
  the one that set the current rule. Resolve the record, or point `rfc:` at the RFC that still has to land; when no
  RFC proposes the work, drop `rfc:` and say so in the record's Resolution.
- **The transition updates `INDEX.md`.** `rfc.py transition` writes the new stage, date and tracking issue at the
  start of the RFC's `INDEX.md` entry. `--no-check` skips the check run that follows, when several RFCs move
  together; run `rfc.py check` once after the last one.

**implemented.** Built against the integrated spec, not against the accepted RFC text
directly — by the time something reaches this stage, "the spec" and "the RFC" should
agree, because §integrated is what makes them agree.

**When to transition to `implemented`, added 2026-07-12.** This stage's own definition
says what it means but never said when to flip it — three rules, settled alongside
`metel-core`'s branching/release rework:

- **Trigger: at issue-close, not at `develop`-merge or release.** Run
  `rfc.py transition <id> --to implemented` in the same session/commit that closes the
  Codeberg issue implementing it, on that issue's own branch — the same "update it when
  it's true, not batched for later" discipline the changelog follows
  (`metel-core/AGENTS.md`). The release gate's RFC-state check (`rfc.py check` clean,
  `impl_status`/`impl_tracking` correct) is a *verification* that this already happened,
  not the trigger; finding a problem there means the transition was missed earlier, not
  that it is now due.

  *Revised 2026-07-28:* originally written as "at issue-close, not at sprint-close", with
  the verification assigned to the sprint-close gate. `metel-core` retired the `sprint/N`
  branch tier (see its `AGENTS.md` § "Why `sprint/N` was retired"); the verification moved
  to the release gate. The trigger itself is unchanged — it was always issue-close.
- **An RFC implemented across multiple issues waits for the last one.** Not previously
  addressed. `impl_status` stays `in-progress` until the final tracked issue closes;
  `impl_tracking` points at whichever issue is understood to be that last one (or a
  parent/tracking issue covering all of them) — not just the first issue opened.
  Transitioning on partial coverage would claim the spec and interpreter agree when they
  don't yet. **2026-08-23:** this scenario shouldn't recur under the "exactly one"
  tracking rule above — with a single umbrella issue from the start, there is no "last
  one" to identify after the fact, since `impl_tracking` never pointed anywhere else.
- **A bug found later in already-`implemented` behavior does not roll the stage back.**
  File it as an ordinary bug issue and fix forward. `implemented` is a statement about
  a point in time — spec and interpreter agreed when this was declared — not a live
  guarantee that gets revoked the moment a bug surfaces, the same way a shipped feature
  with a later-found bug doesn't get "unshipped."

**superseded / refused.** Terminal states, reachable from any stage. Superseded RFCs
keep a pointer to what replaced them; refused RFCs are kept as historical record with
the refusal reason. Living reports (`metel-docs-internal/reports/substructural-types/*.md` and similar) are
not superseded when an RFC is extracted from them — they remain the exploratory source
material, cross-referenced from the RFC, per the existing convention.

## Backlog this creates

The 14 currently-accepted RFCs that existed when this stage was introduced (RFC-0008,
0036, 0037, 0060, 0061, 0067a, 0071, 0072, 0078, 0079, 0081, 0082, 0083, 0084 — see
`INDEX.md`) had not been through `integrated` under this definition; they were
accepted before this stage existed. This is not retroactively re-litigated all at
once — it's a real backlog, sized honestly, to be worked through over time rather than
blocking anything immediately.

**Updated 2026-07-10:** RFC-0067a, RFC-0078, and RFC-0083 became the first three to move
through it — merged into `reference/spec/` (`types.md`, `expressions.md`,
`modules.md`), each gaining `impl_status`/`impl_tracking` and a linked tracking task. All
three surfaced real problems while writing the worked examples this stage requires,
confirming the stage does what it was built for: RFC-0067a's own text removed the
explicit dereference operator without specifying how to read a plain value out of a
reference (fixed, extending RFC-0066 §3a's type-directed-binding pattern); RFC-0083's
motivating example turned out to be obsolete under the ratified allocator design and was
rewritten; and a pre-existing, unrelated contradiction between `types.md` and
`expressions.md` over `&var`-on-field-paths (RFC-0045, already implemented, was reflected
in one file but not the other) was caught and fixed along the way. 6 RFCs remain in the
backlog: RFC-0008, 0036, 0037, 0060, 0061, 0071. (RFC-0079 and RFC-0084 left the backlog
by refusal rather than integration, same day — both had reverted to proposing nothing
beyond what already exists.)

**Updated 2026-07-11:** RFC-0060 (Aspect Impl Coherence) integrated on its own, ahead of
implementing issue #542 (the coherence pipeline this RFC specifies) — deliberately, since
every prior integration this pass had found a real problem, and this RFC cross-references
two already-integrated RFCs (RFC-0072, RFC-0081) plus two still-unsettled ones (RFC-0036,
RFC-0080). Merged into `declarations.md` as a new "Aspect Implementation Coherence"
section; two forward-references in "Negative Bounds"/"Negative Impls" that had been
written anticipating this integration now point here instead of saying "accepted, not yet
integrated." Also surfaced a real, unrelated staleness bug: `error-codes.md` never
actually documented T0009-T0012 despite the interpreter using them, and two still-draft
RFCs (RFC-0032, RFC-0033) had recommended error codes (T0013, T0014) that were both
already claimed by other, unrelated shipped features by the time anyone checked — T0014
is what RFC-0060 itself needed, so RFC-0033's stale recommendation was flagged in place
rather than silently left to collide. 5 RFCs remain in the backlog: RFC-0008, 0036, 0037,
0061, 0071.

**Updated again, same day:** RFC-0072 (Negative Bounds), RFC-0081 (Negative Impls), and
RFC-0082 (Associated Types) followed RFC-0067a/0078/0083 into `integrated` — merged
into `reference/spec/declarations/index.md`. All three needed real fixes first, not
just formalities: RFC-0072's own examples still used pre-split bracket-channel allocator
syntax (`@[r] T`); RFC-0081 pointed to `#[derive(Send)]` and RFC-0012, both retired
(now `@derive`/RFC-0093); RFC-0082 still named the allocator aspect `Region` and used
`@[r] expr`, and its §7 amended RFC-0069's `SubRegion`, a concept that no longer exists
anywhere in the ratified design — marked historical-only rather than integrated, not
silently carried forward as if still current. A pre-existing gap from the *previous*
integration pass was also caught here: `declarations.md`'s "Receiver Forms" section
still described `*T`/`*mut T` pointers, missed when RFC-0067a's `&T`/`&var T` rename
touched `types.md` and `expressions.md` but not this file.

## Working rules, adopted 2026-07-09

**Check `INDEX.md` before opening a new RFC.** RFC-0055 (Comptime, draft since
2026-06-05) already covered a large fraction of what RFC-0092/0093/0094 ended up
specifying independently, discovered only after the fact because nothing was checked
against it first. This is the single highest-leverage rule here — it's what would have
prevented the concrete, expensive failure that prompted this whole document.

**Every dated strategic-overview snapshot does a triage pass, not just narration, and
reads from/writes back to `metel-docs-internal/reports/strategy/OBJECTIVES.md`.** Explicitly call out stale
drafts, dangling dependency pointers (e.g. an RFC still depending on something
now-refused), and mergeable/supersedable RFCs each cycle — not just what moved, but what
should move and hasn't. Before writing one: `OBJECTIVES.md` did not exist before
2026-07-09 because nothing in this repo persisted long-term priorities or open triggers
between dated snapshots — each strategic-overview only referenced the previous one in
prose, so "what are we currently prioritizing" had to be reconstructed by finding
whichever dated file was most recent. Now: check its open triggers (§3) against real
progress, update its priorities (§2) in place, add anything new, append to its review
log (§4), and only then decide whether a new dated narrative snapshot is warranted (see
"Triggering a new strategic overview" below — this document changing is not always
itself sufficient reason for one).

**Triggering a new strategic overview stays event-based, not calendar-based** —
matching the actual history (07-01 → 07-05 → 07-06 → 07-08, each written at a real
inflection point). Natural triggers: a cluster's `integrated` backlog has real
candidates ready, `rfc.py check`/`index --check-drift` reports meaningful drift, or
enough has changed that `OBJECTIVES.md` no longer reflects reality. Do not tie this to
a specific lifecycle transition (e.g. `integrated` promotions) — that conflates a
planning document with a technical soundness-checking gate, which is `integrated`'s
own concern (above), performed whenever a promotion is actually attempted, not deferred
to wait for the next planning cycle.

**Before accepting an RFC, re-read its own Summary and Scope against its resolutions,
and ask what is promised there but specified nowhere.** *(Adopted 2026-08-01, after
RFC-0122 became the corpus's third `accepted` → `under-review` reversion and fired
`metel-docs-internal/reports/strategy/OBJECTIVES.md` Trigger 14.)* All three reversions share one mechanism:
the accepting review checked the questions **the RFC itself had listed** and treated that
list as complete. `accepted`'s bar is *"no open question blocks it"* — a claim about the
RFC — not *"every question the RFC asked is answered"*, which is a claim about its own
checklist and is much weaker. RFC-0122 makes the difference legible: its §2 was an
explicit five-item list, every item genuinely resolved, and the RFC was still missing
half of its own stated scope — its Summary promised two headline rules and specified one.
The check costs minutes: read the Summary, read §1's in-scope list, and for each item
name where it is settled. Anything you cannot point at is an open question the RFC did
not know it had.

**Prune open questions inside RFC bodies harder.** Only genuinely blocking questions
stay inline. RFC-0012 accumulated 18 open questions before being split — most weren't
blocking anything, they just made the document read as permanently unfinished. If a
question isn't load-bearing for acceptance, it either gets resolved, cut, or moved
somewhere it won't be re-read on every pass.

**A mix of blocker *kinds* across one RFC's open questions is a split signal, not just a
long list (adopted 2026-08-13).** The rule above prunes a list that's too long; this one
is about a list that's short but incoherent — questions that read as equally open while
actually needing entirely different things to resolve. Three kinds recur:

- **Settleable now** — a design decision nobody has made, with everything needed to make
  it already in hand.
- **Blocked on a dated dependency** — resolves when another named, in-flight RFC settles.
- **Blocked on nothing that exists** — no RFC, issue, or design owns the prerequisite at
  all; there is no document to wait on and no milestone that could contain it.

A document mixing these cannot be accepted *or* scheduled as one unit: the "blocked on
nothing" question can block acceptance (it's still an open question) while having no
content anyone could put on a roadmap, and the "settleable now" question sits captive
behind it regardless of being ready to go. This happened three times before it was named:
RFC-0012 → RFC-0092/0093/0094/0095 (2026-07-09, the original prompt for this document's
own "check `INDEX.md`" rule); RFC-0092 → RFC-0132, where §0's base execution model sat
next to `type`-as-value/reflection for 35 days after RFC-0092 itself had written down the
option to ship §0 alone and nobody could act on it, because it had no independently
schedulable identity; and RFC-0124 → RFC-0133, same day, where a mutable-slice question
blocked on RFC-0067 (a known, dated dependency) sat beside "can `List<T>` ever be written
in Metel source," which needs two prerequisites that have no owning RFC at all — the
document could not be accepted (the second question is a stated acceptance precondition)
or scheduled (it has nothing schedulable), so it sat `draft` and untargeted for 19 days
as one unit. **The check, applied when an RFC's open-questions list stops shrinking**: for
each question, name what actually closes it — a decision, a named RFC, or nothing that
exists yet. If the answers span more than one kind, that is the split, not another prune
pass. Split RFCs record the connection explicitly (a status blockquote citing what moved
where and why), the same way `integrated`'s exit criteria already require for spec
sweeps — a split is not a reason to lose the trail between the two documents.

**Brief design review adversarially (adopted 2026-07-26).** Whoever reviews an RFC — for
`under-review`, for acceptance, or for `integrated`'s worked-example soundness hunt —
is asked to **break the design, and told which decisions to attack**, not asked whether it
looks reasonable. Three things belong in that request. **Name the specific choices the
reviewer should attempt to falsify, and state that they are not settled merely because the
author wrote them down** — otherwise a reviewer reads the RFC's own rationale as the
premise and checks only internal consistency, which by construction cannot surface a wrong
decision; RFC-0063 was internally consistent throughout. **Supply what has already gone
wrong in this cluster**, because the useful prior is where this design has been wrong
before, not where a fresh reader would look. **Ask for a counterexample rather than an
opinion** — a worked example that produces a contradiction, in the same form
`integrated` already requires. Say explicitly that an honest all-clear is an acceptable
outcome, so that a reviewer with nothing to report does not manufacture something; an
invented objection costs a real amendment cycle to disprove. This is the design-stage
instance of the same practice `metel-core`'s `AGENTS.md` specifies for branch review, and
the two should stay recognisably the same discipline.

**Bound review rounds (adopted 2026-12-18).** The stage-1 integration (RFC-0095, 0249, 0294,
0297) ran seven review rounds, and every one found a high finding, because each asked for "any
remaining contradiction with the rest of the spec", a question a large spec always answers.
Many findings were older contradictions the integration only exposed, some were caused by
the previous round's fixes, and several fixes were design decisions made inside a patch.
Five rules follow:

1. **Scope.** A round reviews the change: the diff, the rules it adds or edits, and the rules that
   cite them or that they cite. A contradiction found outside that scope becomes a gap record or
   an issue, not a fix in the same pull request.
2. **Classification.** Each finding is either *introduced* (by this change, or by a fix in an
   earlier round) or *pre-existing*. Only introduced high or blocker findings hold the change.
3. **Stopping.** The change leaves review after one round with no introduced high or blocker
   finding, or after the number of rounds the language owner set, whichever comes first. What
   is left is listed in the pull request, not reviewed again.
4. **Decisions are not fixes.** When a fix needs a new concept, a new rule or a choice between
   designs, it is written up as a decision for the language owner, with the options and a
   recommendation, and listed in the pull request description. It is not folded into a fix
   commit.
5. **General rule first.** A new design starts from the most general rule; it is narrowed only by
   a decision, not widened one counterexample at a time. RFC-0299 went from written names
   through four substitution patches to type privacy at each use, the rule it could have started
   from.

Reviews of a draft RFC are design exploration and run on their own, not in an integration's
rounds.

**An RFC body is a living design document of the *current* design, not its history
(adopted 2026-09-01).** Do not accumulate dated amendment notes, "adversarial-review
fixes, pass N" blocks, "still `under-review` / needs to reach accepted" status-tracking,
or superseded-bullet trails inside RFC text. When a review or a decision changes the
design, **edit the body to say the new thing** and delete the old — git history and the
Decision section carry how it got there; a reader on pass 7 should see one coherent
design, not an archaeology of six. The `rfc.py`-inserted status blockquote from the most
recent transition is the one status marker that stays; earlier ones are pruned on the
next edit. A split records its trail in a single status blockquote (existing rule above),
not a running log. *(Adopted after the v0.13.0 closure cluster — RFC-0050/0134/0152/0153/
0157 — accreted ~six stacked review-log blocks per file over seven passes, which a
readiness review then had to disentangle from the actual rules.)*

**Implementation detail belongs in an ADR, not the RFC (adopted 2026-09-01).** RFCs in
this project are language-design documents: what the language does and why, in terms a
user or a spec reader needs. Runtime data-structure shapes, checker phase wiring, enum
match-site enumerations, error-code allocations, migration/sweep recipes — these are how
the design is built, they change independently of the design, and they do not survive
contact with the codebase unamended. An RFC may carry a **short Implementation Guidance
section** (a paragraph or two: constraints the representation must not foreclose, a
pointer to the ADR), but the detail lives in `architecture/decisions/`. When acceptance
review finds the RFC is sound but "not ready for the implementation PR," the deliverable
is usually an ADR, not more RFC text.

## Specification rules, adopted 2026-07-14

These rules govern what belongs in `reference/spec.md` and
`reference/spec/*.md` once RFC content is integrated.

**The spec is normative; RFCs are design history.** The public spec states what the
language is. RFCs explain how a design was reached, what alternatives were rejected,
and what is still under review. Once integrated, the spec should stand on its own.

**Only integrated content belongs in the spec.** `accepted` is not enough. Until an
RFC reaches `integrated`, the public spec does not grow text for it beyond a
version-based future-availability marker where genuinely needed.

**The spec describes behavior, not motivation.** Public spec text should define syntax,
static semantics, dynamic behavior, and availability. Design rationale, historical
notes, trade-off discussion, and issue triage stay in RFCs, reports, changelog notes,
or internal docs unless they are needed to prevent a reader from misreading the rule.

**Every language-visible feature must specify all three layers.** A spec addition is
not complete unless it covers:
- syntax: what source forms are accepted;
- static semantics: name resolution, typing, validity constraints, and compile-time
  errors where relevant;
- runtime behavior: evaluation order, side effects, produced values, and runtime
  failures where relevant.

**New syntax does not silently weaken old syntax.** If a proposal removes, narrows, or
steals a previously valid source form, that has to be called out explicitly in the RFC
and settled as a design decision before integration. "Rare in practice" is not enough
on its own.

**Surface-syntax RFCs must prove adjacent interactions, not only the happy path.**
Grammar changes are checked against nearby syntax, precedence, existing parses,
destructuring forms, type syntax, overload behavior, and evaluation-order consequences.
The integration examples should stress the collision boundaries, not just showcase the
feature working in isolation.

**Examples in the spec should carry weight.** Prefer examples that pin down ambiguity,
edge conditions, or interaction rules over examples that merely restate the obvious.
An example that would not catch a misunderstanding is usually documentation garnish,
not spec work.

**The public spec has no version provenance.** It states the current language. It has no `Since vX.Y.Z`,
`Changed in vX.Y.Z` or `Available in` callouts, and it does not mention RFC ids, issue numbers, tracking links or
other internal process artifacts, except in the tracking markers (`Planned for`, `Gap`, `Limitation`, `Pending`)
that say what is not yet true. When something shipped is a product question, answered by the changelog and the
versioned docs snapshots, not by the spec. `rfcs/tools/spec_lint.py` enforces it.

**If spec text and interpreter behavior differ, that is a defect to resolve, not a
state to normalize.** Either the implementation is fixed to match the spec, or the spec
is corrected deliberately in the same work. The public spec must not drift into
describing a half-remembered or aspirational language.

**A citing fixture that starts failing is a strong signal about the rule it backs, not
just about the fixture.** The default move is not to patch the fixture (or, worse,
unlink it) until it passes again — a fixture cited by `spec = […]` exists specifically
to keep a Legality Rule or Dynamic Semantics block honest, so its failure means that
rule may now be stale. Re-examine and, if needed, correct the rule block first. Then
follow STYLEGUIDE.md's "link prose to the rule it restates" convention backward: every
other spec sentence elsewhere that links into that rule's id is likely restating the
same claim the rule just needed correcting, and needs the same look before the failure
is considered resolved.

**The spec entry point must match the section files.** `reference/spec.md`
cannot describe an older language model than the detailed sections it links to. When a
cluster materially changes the language model, the top-level overview needs the same
update pass, not a deferred "later" cleanup.

## Before opening a new RFC

1. Check `INDEX.md`'s thematic groupings for anything adjacent.
2. Check `REGISTRY.md` for the exact current corpus and status/path inventory.
3. If nothing turns up there but the topic feels like it should have prior art, grep
   `rfcs/` directly — the registry is exact, but the right adjacent RFC may
   still sit in a cluster you weren't expecting.
4. If a real overlap is found, reconcile it as part of the same piece of work, not as a
   follow-up — an unreconciled overlap discovered later costs more than a few extra
   minutes checking now.

## Roadmap and scheduling

*Added 2026-09-09.* The RFC corpus records design state; **GitHub milestones are
the single source of truth for future release scheduling.** This keeps a proposed
date from being copied into frontmatter, RFC prose, a registry, and an issue tracker
and then silently disagreeing in four places.

- An RFC records its lifecycle `status` and links its `tracking:` issue. It does
  **not** carry a `target:` frontmatter field. `rfc.py check` rejects that retired
  field, and `rfc.py new` no longer creates it.
- A tracking issue's GitHub milestone is the RFC's current schedule. No milestone
  means the RFC remains active design work without a release commitment. Work owned by
  another Metel repository follows the same rule in that repository: for example, the
  v0.13.1 Core tooling work enables the [metel-lsp v0.1.0 milestone](https://github.com/metel-lang/metel-lsp/milestone/2)
  and [its MVP umbrella](https://github.com/metel-lang/metel-lsp/issues/1), with
  `metel-core`'s matching milestone linking to that cross-repository delivery.
- Milestone descriptions define the release's purpose and exit criteria. Issues
  provide the execution detail. An issue may carry `needs-design` when a milestone
  commits design settlement rather than implementation.
- A future roadmap page may present the same information, but it reads open
  milestones from the relevant Metel GitHub repositories at runtime. Shipped releases
  remain static release notes.

When a scheduling decision changes, update the issue's milestone and its milestone
description if the release scope changed. Do not add a second target field to the
RFC. Existing dated target statements in RFC history describe the decision at the
time they were written; GitHub is authoritative for the present plan.

## Tooling

**Local git hooks (metel-core#1268), one-time per clone:**

```bash
git config core.hooksPath .githooks
```

`commit-msg` rejects Claude/Anthropic attribution; `pre-commit` runs this repo's own
tooling unit tests (`rfcs.tools.test_rfc`, `architecture.tools.test_generate_architecture_evidence`,
`architecture.tools.test_check_architecture` — fast, no network, no metel-core adjacency
needed); `pre-push` runs `rfc.py check` (which already degrades gracefully to an
informational skip when `metel-interpreter/tests` isn't reachable, per ADR-0049 §6). Not a
CI replacement — catches the same classes of mistake earlier, for whoever has it enabled.

`rfcs/tools/rfc.py` (stdlib-only Python 3.11 or newer, no dependencies; it reads fixture
sidecars with `tomllib`) mechanizes the parts
of this process that don't need judgment:

- `rfc.py new "Title" -d "description"` — creates a draft with the next free number,
  and runs a TF-IDF/cosine-similarity check against every existing RFC first, printing
  anything above a similarity threshold before you commit to writing it. Caught the
  RFC-0055/RFC-0092 case in testing (0.47 similarity) — this is the automated version
  of "check the curated map plus the exact registry before opening a new RFC," not a
  replacement for actually reading what it flags.
- `rfc.py transition <id> --to <stage> -r "reason" [--tracking LINK]` — updates the
  frontmatter (`status`, `updated`) and inserts a dated status blockquote; the file does not
  move, so no reference changes (flat layout, 2027-01-02). Rebuilds `REGISTRY.md` and runs `check` afterward automatically (`--no-check` skips
  it). `--to integrated` refuses to run without `--tracking`, and sets
  `impl_status: not-started` alongside it; `--to implemented` sets
  `impl_status: implemented`. *Since 2026-12-22* it also writes the stage, the date and
  the tracking issue at the start of the RFC's `INDEX.md` entry.
- `rfc.py impl-status <id> --set not-started|in-progress|implemented [--tracking LINK]`
  — updates `impl_status` (and optionally `impl_tracking`) on an RFC already at
  integrated or implemented, and rebuilds `REGISTRY.md`. The
  day-to-day command for recording implementation progress between transitions.
- `rfc.py supersede <id> --by <ids> -r "reason"` — the same, plus `superseded_by`. Does
  not write the reconciliation content (what carried forward, what didn't) — that still
  needs a human, or an agent, to actually think about it. Rebuilds `REGISTRY.md`.
- `rfc.py check` — validates that every RFC's frontmatter `status:` is one of the stages above,
  no duplicate RFC ids, no dangling `rfcs/rfc-....md` path references anywhere in the
  repo (a path through a retired stage folder, `rfcs/N-stage/rfc-....md`, is one), that a draft has no tracking metadata, and (via GitHub when reachable) that no
  open, milestoned issue whose title begins `RFC-NNNN` points at an RFC still in
  `draft` (authenticated CI fails closed if that lookup cannot run); that generated
  `REGISTRY.md` matches the current RFC corpus exactly; that the
  curated `INDEX.md` mentions every current RFC at least once, and (since 2026-07-10,
  not retroactive — see above) that any RFC at
  `integrated` has `impl_tracking` set, `impl_status` set to a valid value and not
  already `implemented`, and that `reference/spec/` references the RFC at all;
  an RFC at `implemented` with `impl_status` present is checked for consistency
  (`implemented`) but not required to have the field at all. Read-only. Running it
  against this repo for the first time found, and a follow-up fixed, 21 pre-existing
  problems predating this document: 19 older RFCs using ad hoc status vocabulary
  ("incorporated", "active", "deferred") never standardized against the lifecycle names
  above, normalized to match; and dangling path references, which turned out to be far
  more widespread than the first pass found — the initial path-reference regex silently
  failed to match multi-hyphen directory names like `1-under-review` (the folder layout of the time), so references into
  that whole directory were never actually checked until the regex itself was fixed.
  Once corrected, 20 dangling references surfaced (not 2) across the
  RFC-0025/0028/0046/0047/0048/0050/0051 cluster plus RFC-0006/0049/0052 — all now
  fixed. A later pass (2026-07-10) also found and fixed two RFCs whose own frontmatter
  title/filename still said "Region ..." after the rest of the allocator cluster
  renamed region → allocator (RFC-0066, RFC-0068) — `check` doesn't catch stale titles
  itself, that was found by reading the cluster before ratifying it. `rfc.py check`
  reports clean as of 2026-07-10.

  **Added 2026-08-19, CI-enforced:** `check` also runs the coverage
  ratchet against `COVERAGE-BASELINE.json` — every `implemented`/`integrated` RFC's
  currently-uncovered normative sections are compared against what the baseline already
  grandfathered in when it was last written, and `check` fails if any RFC has gained an
  uncovered section on top of that. This is the piece the per-transition gate
  (`transition --to implemented` below) can't provide on its own: that gate only fires
  once, at the moment an RFC crosses into `implemented`; it says nothing about an RFC
  that was already there and has since regressed (a citation quietly deleted, a fixture
  disabled). Wired into metel-core's `rfc-check` CI job (`.github/workflows/ci.yml`),
  which already ran `rfc.py check` for the structural checks above — no new job, this
  gate rides the existing one. metel-docs-internal's own CI runs `rfc.py check` too
  (new job, same workflow pattern as `check-examples.yml`), where it correctly degrades
  to an informational skip, since `metel-interpreter/tests` isn't
  reachable from a bare docs-internal checkout — real enforcement only happens where the
  fixture corpus actually lives, in metel-core's CI.

  **Added 2026-12-04:** a fixture with a `skip` never counts as coverage. A section whose rule
  has only skipped fixtures is reported as *pending*: allowed while the RFC is `integrated`,
  uncovered once it is `implemented`, and refused by `transition --to implemented`.

  **Added 2026-08-20:** `check`'s coverage summary now also reports
  spec-anchoring migration progress — per RFC, how many of its covered normative sections
  are spec-anchored (`coverage.spec` frontmatter link + a citing `spec =` fixture, both
  required) versus still covered only by a direct `rfc =`/prose citation, plus a
  corpus-wide `spec-anchoring migration: N/M citable normative sections
  spec-anchored (X%)` line. Tracks the migration sequence (pre-integration
  citations stay `rfc =`; a `integrated` RFC's existing citations move to `spec =` as a
  condition of that transition) without needing a separate report — same coverage-summary
  output `check` already prints, extended rather than duplicated.

  **Added 2026-09-25 (metel-core#1192):** `check` also flags a cited Formal Rule
  (Legality Rule / Dynamic Semantics block) whose citing fixture(s) moved on since a
  human last reviewed them against the rule's own prose — the same shape as
  metel-core#1191's `last_reviewed` staleness check for the Architecture Spec, applied
  per rule instead of per requirement. A rule with a citing fixture carries a
  `<!-- rfc.py:last_reviewed <sha> -->` comment right after its prose (never inside the
  `rfc.py:origins`/`rfc.py:fixtures` marker pairs those regenerate wholesale on every
  run); `check` compares that SHA against the most recent commit to touch the citing
  fixture's `.toml`/`.mtl` file(s) and fails if the fixture moved after the recorded
  review. Like #1191's field, the SHA is hand-typed and never auto-written — the tool only
  ever audits it. *Since 2026-12-22* the marker also carries `text=<hash>`, a hash of the
  rule's prose with its generated regions and tracking markers removed. `check` fails when
  the hash is missing or no longer matches, so an edit to the rule also needs a review.
  After the review, copy the new hash that `check` prints into the marker. Scoped to rules that actually have a citing fixture: an uncited rule
  has nothing to review yet, and that gap is already the "untested" list `check` prints
  separately. Migrated once, corpus-wide (350 cited rules at the time), seeding each
  with its fixture's own current last-touch commit.
- `rfc.py index --rebuild-registry` — regenerates `REGISTRY.md` from the current RFC
  corpus. This is the exact state inventory, meant to be machine-trustworthy.
- `rfc.py index --check-drift` — checks whether generated `REGISTRY.md` still matches the
  current RFC corpus exactly, and whether curated `INDEX.md` still mentions every current
  RFC at least once. Read-only.
- `rfc.py index --suggest-placement <id>` — cosine similarity between an RFC and each
  `INDEX.md` cluster section's combined text; suggests where it belongs rather than
  deciding it. Verified against three existing placements (RFC-0091, RFC-0074, RFC-0003)
  and agreed with the manual choice in all three.
- `rfc.py milestones` — prints a Markdown report of the currently open GitHub
  milestones: each milestone's purpose, progress, and its explicitly titled RFC
  tracking issues. It writes no roadmap file; the report is a live view of the
  scheduling authority described above.
- `rfc.py index --write-coverage-baseline` (added 2026-08-19) — regenerates
  `COVERAGE-BASELINE.json` from the current per-RFC coverage state, after a gap closes.
  *Since 2026-12-22* the baseline only shrinks: the command refuses to record a section
  that is not already in it, and names it. A new gap gets a fixture, or a `blocked`
  exemption that makes it pending, instead. Needs `metel-interpreter/tests` reachable,
  same as `check`'s coverage summary.
- `rfc.py index --stamp-review-text` (added 2026-12-22) — writes the `text=` hash into
  every `last_reviewed` marker that lacks one. It never changes a recorded hash: only a
  review does that.

None of this replaces the `integrated` phase's actual judgment work (is the design
sound, do the worked examples really stress-test the interaction) — it only makes the
procedural half (move the file correctly, don't lose a cross-reference, don't forget to
check for an existing RFC first) hard to get wrong by accident.

## Spec text ahead of the code (metel-core#1418)

An RFC reaches `integrated` when its spec text is merged, which is usually before the code that
implements it. Mark each part of that text that the implementation does not deliver yet with a
`> **Pending** metel-core#N` marker citing the implementation issue (`impl_tracking` is the
natural one); do not file a `GAP-*` or `LIMIT-*` record for a gap that the same milestone closes.
The marker leaves with the issue. If the part is deliberately left out of a release, convert the
marker to a record then. See `reference/spec/STYLEGUIDE.md`.

## `rfc.py check`: problems and warnings (metel-core#1510)

`rfc.py check` separates two kinds of finding.

- **Problems** are properties of the change under review, and they fail the check: a
  missing or unknown `status:`, a missing `tracking` or `impl_tracking`, a
  duplicate id, a dangling reference or citation, a missing rule id, an exemption that is
  malformed, expired or blocked on a closed issue, a rigor block with a citing fixture but no
  `last_reviewed` marker, a coverage regression, registry or index drift.
- **Warnings** are freshness signals, which depend on time or on code outside the change: a
  spec block's citing fixture changed after its recorded `last_reviewed`, its recorded commit
  is no longer reachable (core merges by rebase), or an open milestoned tracker exists for an
  RFC that is still a `draft`. They print as `warning:` lines and the exit status stays 0, so a
  pull request that only moves a cited fixture is not failed by it.

`rfc.py check --strict` treats warnings as problems. `/cut-release` runs it, so every review
that came due is settled before a tag. The architecture checker follows the same rule
(`generate_architecture_evidence.py --strict`).
