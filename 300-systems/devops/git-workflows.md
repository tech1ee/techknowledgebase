---
title: "Git Workflows: Integration, History, and Release Safety"
created: 2025-11-24
modified: 2026-10-29
technical_review: 2026-10-29
lang: en
type: concept
status: published
tags:
  - topic/devops
  - devops/git
  - workflow/branching
  - collaboration/version-control
  - type/concept
  - level/intermediate
related:
  - "ci-cd-pipelines.md"
  - "../architecture/technical-debt.md"
  - "../architecture/microservices-vs-monolith.md"
---

# Git Workflows: Integration, History, and Release Safety

Two changes can pass their own tests and fail together. One adds a caller that divides by a helper's return value; another changes the helper to return zero. Git can merge them without a textual conflict because they edit different files. The combined program still fails. A workflow must therefore coordinate more than branch names: it needs feedback on the integrated result, rules for review and history changes, and a connection between source revision and deployed artifact.

This chapter starts with Git's local model, then compares collaboration and release policies. You need to recognize files and shell commands; Kubernetes is not a prerequisite. The [disposable-repository exercise](examples/git_history_contract.py) demonstrates the mechanics with real Git, including the conflict-free behavioral failure above. [Ci Cd Pipelines](ci-cd-pipelines.md) develops automated checks and artifact delivery; [Technical Debt](../architecture/technical-debt.md) explains how to improve a workflow using observed friction rather than slogans.

## Commits, references, and the three places a change can live

A commit identifies a snapshot, metadata and parent commit identities. A branch is a movable reference to a commit, rather than a separate copy of every file. `HEAD` usually identifies the currently checked-out branch, or a particular commit in detached mode. Creating a branch at the current commit initially creates another reference to the same history. Advancing one branch does not advance the other. See the [branch reference documentation](https://git-scm.com/docs/git-branch).

The working tree contains checked-out files. The index, also called the staging area, describes the snapshot intended for the next commit. The current commit is the last recorded snapshot at the checked-out position. A file can have both staged and unstaged changes, so reviewing only its visible working-tree contents may not reveal exactly what will be committed.

A remote is a named repository location. A remote-tracking reference such as `origin/main` records the locally observed remote branch state; it is not a live query of the remote. Fetch updates those observations and downloads relevant objects. It does not automatically merge the result into your checked-out branch. The exercise uses a second local clone to demonstrate that `origin/main` advances after fetch while local `main` remains unchanged.

In a repository you already intend to work on, inspect before changing history:

```bash
git status --short
git diff
git diff --cached
git log --oneline --graph --decorate -12
```

These commands answer different questions: what differs, what is staged, and which history you are about to extend. Select intended paths when staging rather than assuming every unrelated modification belongs in a commit. Shared working directories and concurrent agents make that distinction especially important.

## Integration is a behavior, not a particular diagram

Continuous integration means integrating changes frequently and obtaining feedback on the shared result. A central trunk can be named `main`, `master` or something else. [DORA's trunk-based development guidance](https://dora.dev/capabilities/trunk-based-development/) emphasizes small batches and frequent integration, typically with very short-lived branches or direct integration under suitable controls. A local branch that is frequently rebased but never integrated is still accumulating unpublished work.

Long-lived divergent work increases exposure to intervening changes, but branch age alone does not determine conflict cost. Two brief changes to a central contract may conflict deeply; two long-running independent edits may combine easily. The practical concern is the size and uncertainty of the integration batch, review delay, feedback quality and coordination across affected boundaries. A universal four-hour limit or a claim that a three-day branch proves failure hides that mechanism.

Frequent integration needs a way to keep incomplete work from harming users. Small compatible changes, an unused implementation behind a stable interface, feature flags or branch-by-abstraction can help. Flags are one option, not a mandatory property of every trunk-based workflow. Test quality, responsive review and a recovery process matter regardless of the branch model. A green build is evidence for its covered conditions, not proof that every commit is safe to deploy.

## Three workflow families and their actual tradeoffs

| Family | Main coordination pattern | Conditions to examine |
|---|---|---|
| Trunk-based development | Integrate small changes into one main line frequently; use direct or short-branch collaboration under the team's controls | Feedback speed, review capacity, compatibility during incomplete work and repair of a broken trunk |
| GitHub Flow | Create a branch, commit, discuss a pull request, check and merge the change | Branch divergence, review turnaround, integration-result checks and the chosen deployment policy |
| Gitflow | Separate development, release preparation, supported releases and hotfix paths | Required parallel versions, forward/backport rules and the cost of synchronizing multiple lines |

[GitHub's own flow guide](https://docs.github.com/en/get-started/using-github/github-flow) describes a lightweight branch/PR process. Its use is not restricted to teams of two to ten people. The overlap with trunk-based development depends on integration frequency and batch size, not merely whether a pull request exists.

[Vincent Driessen's original Gitflow article](https://nvie.com/posts/a-successful-git-branching-model/) includes a March 2020 reflection recommending a simpler workflow for continuously delivered software while retaining the original model's relevance to explicitly versioned products. That is more useful than classifying Gitflow as inherently broken or mandatory for mobile applications. An app-store review delay does not automatically require a permanent `develop` branch. Maintaining several supported customer releases can require release branches even in an otherwise trunk-focused team.

Choose the minimum coordination structure that serves actual release obligations. If fixes must reach multiple supported versions, record where each fix originates, how compatibility is checked and how the fix reaches the main line. Cherry-picking copies a change into another history; it does not establish that the older version has compatible dependencies or behavior. Company anecdotes and unsupported deployment-frequency multipliers are not a substitute for these requirements.

## Merge, rebase, squash, and cherry-pick

A [fast-forward merge](https://git-scm.com/docs/git-merge) can advance the target reference when it is an ancestor of the source. No merge commit is required. A non-fast-forward merge normally creates a commit with multiple parents and a combined tree. That preserves the topology of the integrated histories. Successful textual merging does not prove semantic compatibility, as the exercise's division-by-zero case shows.

```mermaid
flowchart LR
    A[Shared ancestor A] --> B[Topic commit B]
    A --> C[Main commit C]
    C --> M[Merge result M]
    B --> M
    M --> T[Test the combined behavior]
```

Arrows run from ancestors to descendants. M has both B and C in its ancestry. The first parent normally identifies the branch that was checked out for the merge, which matters when later interpreting or reverting the merge. A linear-looking history can still contain an integration error; a visible merge commit can make the combination easier to inspect but does not validate it.

[Rebase](https://git-scm.com/docs/git-rebase) replays selected commits onto a new base. New parent identities usually produce new commit identities, even when the replayed file change is equivalent. This can simplify a private topic history, but rewriting commits on which other contributors depend requires explicit coordination. Rebase is not automatically safer than merge, nor does a linear history prove the absence of conflicting behavior.

A squash merge prepares the combined change without preserving the topic's commits as ancestors of the resulting ordinary commit. This can make the target history easier to navigate as review-sized changes. It also means that a stacked branch based on the old topic commits may need careful restacking after the squash. The exercise verifies both retained content and absent topic ancestry instead of treating squash as file compression.

Cherry-pick applies selected changes as new commits on another base. For a backport, review prerequisites, public interfaces, migrations and tests on that base. Keep a traceable link to the originating fix. Avoid assuming that a matching patch implies a matching deployed artifact or a correct result in another release line.

## A daily branch workflow with explicit choices

Start from a known base and a clean or deliberately preserved working state. In the following command sketch, `origin` and `main` are the project's intended remote and integration branch:

```bash
git fetch origin
git switch -c topic/avatar origin/main
# Edit the intended files, then inspect and stage those paths.
git diff --check
git diff --cached
git commit -m "feat(profile): add avatar validation"
```

The sketch assumes you stage actual changes before committing; it is not an installer or a command to run blindly in an unrelated checkout. Fetching does not itself authorize adopting remote changes into an existing topic. Choose merge or rebase according to the project's shared-history policy and inspect the result. There is no need to set a machine-wide `pull.rebase` preference merely to explain one workflow.

Keep commits and reviews understandable. A change description should explain the problem, resulting behavior and relevant validation. Split independent concerns, but preserve a complete behavior boundary that can be checked. A tiny diff that depends on undocumented manual setup is not necessarily a safer unit than a slightly larger self-contained change.

Stacked PRs help when a larger change has ordered dependencies. Make the base of each review explicit, verify each meaningful combination, and merge/restack in the agreed order. After a lower change is rewritten or squashed, the upper changes may still depend on its old commit identities. An ordered stack reduces review scope; it does not make all layers independent or remove migration compatibility requirements.

## Required checks must describe what is actually integrated

GitHub's [rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets) and branch-protection facilities can constrain updates, required reviews and status checks. Their configuration belongs in supported UI/API or the organization's actual infrastructure tooling. A file named `.github/branch-protection.yml` is not automatically interpreted as repository policy. If a project uses a tool to apply such a file, document that tool and verify the applied settings.

Decide which references are protected, which actors can bypass rules, what check names/providers are trusted, and what happens when a new commit arrives after review. Required reviews and required checks serve different purposes. Also inspect path-filtered or conditional CI: a required check that never reports can block integration, while a misleading success can fail to cover the intended change.

Two PRs can each pass against an earlier base yet fail together. A [merge queue](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue) can check candidate integration combinations. GitHub Actions workflows that supply required queue checks need the documented `merge_group` event in addition to relevant PR events. Queue availability and settings depend on the product/account context; the local example does not configure a hosted queue.

Do not expose write credentials or trusted deployment context to untrusted change code merely to obtain a check result. Connect identity, artifact provenance and deployment permissions to [Ci Cd Pipelines](ci-cd-pipelines.md) and [Auth Api Service Patterns](../security/auth-api-service-patterns.md). Repository access and code review are parts of that trust model, not automatic permission for every external side effect.

## Feature flags separate activation from integration

A flag can keep integrated code inactive, enable a controlled cohort or provide an operational fallback. Define its owner, intended states, trusted evaluation inputs, failure default, observation criteria and retirement condition. A percentage rollout needs stable cohort assignment if repeated requests are supposed to see the same behavior. “Ten percent enabled” does not alone define who receives it or whether results are comparable.

```mermaid
flowchart LR
    I[Compatible code integrated] --> O[Off or internal validation]
    O --> R[Observed controlled rollout]
    R --> F[Full activation]
    F --> D[Remove obsolete branch and flag]
    R -. harmful outcome .-> B[Disable or recover under defined policy]
```

A flag is not an authorization check. Hiding a client button does not protect the server operation. Disabling new code also does not reverse committed data, external messages, payments or irreversible schema changes. Both enabled and disabled paths need appropriate tests while they exist. [Microservices Vs Monolith](../architecture/microservices-vs-monolith.md) and [Distributed Transactions 2Pc Saga](../architecture/distributed-transactions-2pc-saga.md) explain compatibility and recovery where toggling a route cannot undo an effect.

Avoid an arbitrary global limit of two or three flags. Manage interaction risk and stale paths according to their purpose and state. A permanent operational switch differs from a temporary rollout flag; keep the former documented and retire the latter once no supported reader or workflow needs its old behavior. Treat this as owned lifecycle work rather than an optional cleanup reminder.

## Undoing a change is not the same as rewriting history

[Revert](https://git-scm.com/docs/git-revert) records a new inverse change. The original commit remains in ancestry, which makes it suitable for many corrections to published history. A revert can itself conflict or be behaviorally inappropriate after later edits. Reverting source does not revert an already applied migration, revoke a leaked credential or undo an external effect.

Reverting a merge requires choosing the mainline parent. `git revert -m 1 <merge-commit>` means compute the inverse relative to parent one; it does not mean “revert the most recent merge” or “select branch one.” Inspect the parents before choosing. The official documentation also warns that reverting a merge affects what later merges treat as already integrated. Reintroducing the feature can require a deliberate new change or a revert of the revert, with fresh validation.

[Reset](https://git-scm.com/docs/git-reset) changes the current position and, depending on its mode, the index and working tree. A soft reset leaves index and working-tree contents; a mixed reset resets the index while preserving working-tree changes. These are useful local editing mechanisms when their effects are intended. They are not a general recovery instruction for shared published history. The exercise verifies the staged versus unstaged results in disposable repositories.

[Reflogs](https://git-scm.com/docs/git-reflog) record local reference movements and may help recover a recently abandoned commit. They are local, subject to expiration, and not a permanent backup. A deleted branch's own log may be gone; another retained log or reference may still identify the commit. The exercise deliberately recovers a deleted topic from a retained HEAD log without implying that every deletion can be recovered indefinitely.

A history rewrite that must update a remote needs an agreed policy. [Force-with-lease](https://git-scm.com/docs/git-push) can refuse an update if the remote reference differs from an expected value. An explicit expected commit binds the check to a particular observation; implicit leases based on tracking references can be weakened by background fetches. The fixture verifies refusal after another local clone advances the remote. Passing a lease proves only that reference comparison, not that overwriting the observed history is organizationally appropriate or that it preserves all collaborators' work.

## Commit conventions and the release boundary

[Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) defines a machine-readable message convention, including optional scope and breaking-change markers. A `feat` conventionally correlates with a minor version and a `fix` with a patch under the chosen release policy, but breaking changes can occur under any type and must be represented accordingly. Git itself does not enforce semantic versioning, publish a package or certify API compatibility from a message.

Choose a convention when tooling and readers benefit, and preserve the actual context of nontrivial changes. A well-formed `refactor` message can still contain a behavior change. Release automation needs explicit package/version rules, verification and provenance. A source tag identifies a source revision; connecting it to an artifact and deployment requires additional evidence. Distributed releases may temporarily run several versions, so compatibility matters after merge as well as before it.

## Run the experiments and choose a policy from evidence

```bash
python3 300-systems/devops/examples/git_history_contract.py
```

The runner creates owned temporary repositories and a bare local remote, uses a fictional author, excludes global/system Git configuration, and removes its data afterwards. Sixteen actual checks cover branch references, fast-forward and merge parents, squash ancestry, a clean merge with broken behavior, merge/rebase abort, rewritten identities, revert, index reset modes, reflog recovery, cherry-pick, fetch and a pinned lease refusal. It requires no GitHub account, network service or production repository changes.

These checks establish local history semantics on the recorded Git version. They do not execute a hosted PR policy, merge queue, CI pipeline, flag provider or deployment rollback. Measure the project's actual integration delay, review waiting, failure discovery and recovery effort before changing policy. A rule should explain its purpose and exception path, rather than hide those decisions behind a universally preferred branch diagram.

As practice, predict the parents and file state after each experiment before running it. Explain why the conflict-free merge fails, why a squash changes restacking needs, and why reverting code is insufficient after a data-format change. Then write a short team policy covering integration, shared-history rewrites, review/check requirements, supported release lines and incomplete-feature activation. Continue to [Ci Cd Pipelines](ci-cd-pipelines.md), [Gitops Argocd Flux](gitops-argocd-flux.md) and [Devops Incident Management](devops-incident-management.md) to connect that policy to reproducible delivery and operational recovery.
