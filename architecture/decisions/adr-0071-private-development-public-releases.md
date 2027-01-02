---
id: adr-0071
title: "Development Is Private; the Public Repositories Receive Releases"
date: '2027-01-02'
status: accepted
supersedes: adr-0051
relates: adr-0051
---

## Context

Since ADR-0051, `metel-core` and `metel-docs` have been the repositories work happens in, in public: every pull request,
every issue, every milestone and stage, and every RFC from its first draft. The language owner decided on 2027-01-02
that the plan, the issue tracking and the work between releases become private, and that the public repositories show
what has been released.

Three constraints shape how:

- **The public repositories stay.** They keep their stars, their history, their closed issues and their URLs, and they
  stay the place an outsider reads the code, the specification and the RFCs and reports a bug.
- **GitHub does not allow a private fork of a public repository.** The private repositories are ordinary repositories
  seeded with the full history.
- **Issue numbers are cited everywhere.** An issue is cited by number in the docs (`tracking:` fields, "Pending" notes,
  gap and limitation records), in fixtures (`skip = "pending: #N"`), in code comments and in commit messages ("Fixes
  #N"). Moving an issue to another repository with GitHub's transfer gives it the next free number there; a bare `#N`
  would then point at a different issue.

## Decision

### 1. Two private repositories are where work happens

`metel-lang/metel-core-dev` and `metel-lang/metel-docs-dev` are private, and every branch, pull request, issue,
milestone and stage lives there. Their branches and their process are those of today's repositories: core works on
`develop` and releases from `main`; docs works on `main`. Core's `docs` submodule keeps the public URL in `.gitmodules`,
and checkouts that need the private repository (developers, agents, CI) redirect it with `git config url.<private>.insteadOf
<public>`, so the file is correct for a public clone.

### 2. The public repositories receive fast-forwards

On a release, `main` and the release tag are pushed from each private repository to its public one. The push is a
fast-forward, with the full history: commit ids are the same on both sides, so core's `docs` pin and every tag resolve in
the public repositories, and everything committed since the last push becomes public with the release. History is never
squashed or rewritten (squashing was considered and rejected: it breaks the submodule pin and makes history diverge). A
manual workflow, *publish now*, does the same push without a tag, for when the owner wants to show work between
releases. Nothing else pushes to the public repositories: their `main` is protected so that only the release automation
can push.

### 3. Issue numbers are kept

Before the private core repository takes any issue or pull request, every number of the public one (#1 to #2654) is
recreated in it, in order, with its full content: the body, then each comment under its original author and date, a
header naming the original (`metel-core#N`), its labels, its milestone and, for a closed issue, its close reason. A
pull request cannot be recreated as one; its number becomes an issue holding the description, the review comments, the
merge state and a link to the public pull request, whose diff stays there. The open issues stay open, and their public
originals are closed with a pointer to the private repository. The public closed issues and pull requests stay as they
are.

Because the numbers match, a bare `#N` means the same issue in both repositories, and only citations of the open issues
change, by repository name (`metel-core#N` becomes `metel-core-dev#N`). From the switch on, new numbers are private only:
a public issue opened later has an unrelated number, and a citation names its repository.

`metel-docs` has 2 open issues; they are copied, and its closed issues and pull requests stay public and untouched, since
every citation of them still resolves.

### 4. Citations on the public site

The published specification, guides and RFCs cite issues (about 770 citations in `reference/`, `getting-started/` and
`blog/`). A citation of a private issue is shown on the website as plain text, not as a link a reader cannot open.

### 5. CI runs on the owner's machine

Private repositories pay for GitHub-hosted runner minutes: over the 30 days to 2027-01-02, the checks of both
repositories would have used about four times the free allowance. Every check job of the private repositories runs on a self-hosted runner on the owner's
machine, as a dedicated user, registered on the private repositories only (a self-hosted runner must never serve a public
repository, where a fork's pull request runs arbitrary code). The release chain and the website stay on GitHub-hosted
runners. To fit one runner, core's CI was reduced from eleven jobs to two (metel-core#2654) and docs' from four workflows
to one (metel-docs#1004), which also removed three duplicate Rust builds per run.

Workflows that read another repository without credentials today (docs and website CI read core's binary, grammar and
issues; the website clones core) use a read-only token, stored as a secret.

## Consequences

- The public repositories move only at a release or a *publish now*. Between them they show nothing of the plan.
- An outside contribution to a public repository is applied to the private one as a patch, with its author kept, and
  reaches the public repository with the next push.
- CI needs the owner's machine to be on: a queued job waits, and GitHub cancels one that has not started within 24 hours.
- The design record is no longer public at every stage, as ADR-0051 put it. RFCs are public from the release or *publish
  now* that first carries them.
- The copies of the issues carry one author, the account that made them; the original authors and dates are in the text,
  and reactions and timeline events are not copied.

## Sequencing

1. This ADR.
2. Create the private repositories; copy labels and milestones (closed milestones closed).
3. Recreate core's numbers #1 to #2654 in order, each number checked as it is created; copy docs' 2 open issues. Nothing
   else may open an issue or pull request in the private core repository until this is done.
4. Push every branch and tag to the private repositories. Close the public open issues with a pointer; rename the
   repository in citations of the open issues and in the tools that name it (`rfc.py`, `check_doc_examples.py`,
   `wait-for-core-binary.sh`, the release-stage tools, the commands, `AGENTS.md`).
5. Install the self-hosted runner and point the private repositories' check jobs at it.
6. Add the read token; render private-issue citations as plain text on the website.
7. Move the release chain to the private core repository: fast-forward `main` and push the tag to both public
   repositories; add *publish now*; protect the public `main` branches.
8. Switch local remotes and worktrees to the private repositories; the public READMEs say where development happens and
   where to report a bug.

Work pauses from step 3 to step 4.
