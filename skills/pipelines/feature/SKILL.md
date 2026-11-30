---
name: feature
description: >-
  Ships a feature end to end from a one-line description: plans it, hardens the plan,
  implements it on its own branch, opens one pull request per repository, reviews every
  pull request, fixes what the review finds, and merges them in dependency order. Use when the
  user invokes /feature followed by a description of what to build.
disable-model-invocation: true
---

# Feature

The text after `/feature` is the feature description. Take it from description to merged pull
requests without handing control back between stages; the user asked for the whole pipeline.

Empty description → ask for it, then start. Nothing else is worth a question before stage 1.

## Track the pipeline

Before any work, create this todo list, each item verbatim, and keep it current. Mark an item done
only when the outcome after its colon holds. The list is what keeps a long run from silently
dropping the review or the merge at the end.

```text
0. Set up: feature branch checked out in every repository, dependencies installed
1. Plan: plan written
2. Harden: plan hardened in fix mode
3. Implement: plan executed
4. Open pull requests: one opened per repository
5. Review: every pull request reviewed
6. Fix: every finding fixed or rejected, checks rerun
7. Commit and push: fixes pushed to every branch
8. Merge: pull requests merged in dependency order
```

## Set up

Work in whatever checkout of each repository the feature touches is at hand: the session's own
directory when it belongs to that repository, otherwise the repository's clone. Whether it is a
linked worktree, the main clone, or shared with other agents does not matter: never stop over it,
and never create a worktree. Before any work, in each repository, fetch; when `HEAD` is the default
branch (`git symbolic-ref --short refs/remotes/origin/HEAD`) or detached, create the feature branch
there (`git switch -c feat/<slug>`); any other branch is already the work's branch. Changes you did
not make stay as they are: never stash, reset or commit them, and stage only your own. Install
dependencies when they are missing.

## Stages

1. **Plan.** Use the `write-plan` skill on the description. If the description leaves a requirement
   genuinely open (two readings that lead to different code), settle it first with the
   `brainstorm-design` skill; otherwise plan straight away. Skip `write-plan`'s closing
   execution-mode question: stage 3 decides it.
2. **Harden.** Run the `harden-plan` skill on the plan in its default fix mode, never `--no-fix`.
   The plan that comes out is the one you execute.
3. **Implement.** Run the `execute-plan` skill on the hardened plan, sub-agent per task where
   sub-agents are available, inline otherwise. When it offers merge / pull request / keep / delete at
   close-out, take neither: stage 4 owns that.
4. **Open pull requests.** One per repository touched, each from its feature branch to that repo's
   default branch. When the change spans repositories, say in each description which other pull
   requests it pairs with and which must merge first.
5. **Review.** Before the first review, run `ocr llm test`. It passes → run the `open-code-review`
   skill on every pull request. It fails, `ocr` is missing, no provider is configured, or the
   `open-code-review` skill is not installed → run the `open-code-review-delegate` skill on the
   same pull requests; it installs the `ocr` CLI itself when missing. A native review that fails
   mid-run on the LLM connection switches to the delegate on the same pull request. Invoking this
   pipeline is the user's agreement to that switch: do not stop to ask. Delegate not installed or
   its CLI cannot be installed → spawn an independent reviewer sub-agent per pull request with the
   diff and the plan; no sub-agents → review each diff yourself in a separate pass.
6. **Fix.** Address every finding: fix it, or, when a finding is wrong, record why on the pull
   request rather than silently skipping it. Re-run the project's checks after the last fix. If the
   fixes changed behaviour, review once more.
7. **Commit and push** the fixes to each pull request's branch.
8. **Merge in dependency order.** Providers before consumers: a library or schema change merges
   before the code that uses it, a backend before the frontend that calls it. Merge a pull request
   only when its checks are green and the ones it depends on are merged. Merging is the finish line:
   do not deploy or release anything.

## Stop conditions

Stop and report only on what tools cannot resolve: a credential or access you lack, a check failing
for a reason outside the feature, a merge conflict whose resolution needs a product decision. Park
that repository, finish the others as far as their dependencies allow, then report the blocker.

## Report

Per repository: pull request link, merge state, findings fixed and findings rejected with reason,
and anything left unverified.
