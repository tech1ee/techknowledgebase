---
title: "Infrastructure as Code: Plans, State, and Controlled Change"
created: 2025-11-24
modified: 2026-10-29
technical_review: 2026-10-29
lang: en
type: concept
status: published
tags:
  - topic/devops
  - devops/iac
  - devops/terraform
  - automation/infrastructure
  - type/concept
  - level/intermediate
related:
  - "ci-cd-pipelines.md"
  - "kubernetes-basics.md"
  - "docker-for-developers.md"
prerequisites:
  - "git-workflows.md"
  - "ci-cd-pipelines.md"
---

# Infrastructure as Code: Plans, State, and Controlled Change

An infrastructure description can say that an application needs a network, identity, database and compute service. Turning that description into a running system requires provider APIs, credentials, observations of existing resources and a record of which real objects belong to which declarations. Infrastructure as code makes those decisions reviewable and repeatable. It does not make cloud services identical, eliminate external changes or turn a series of remote operations into one atomic transaction.

This chapter develops Terraform/OpenTofu-style planning and state management using a local-only example. No cloud account is required. The experiment uses OpenTofu's built-in `terraform_data` resource to exercise the engine's identity, plan and locking behavior without creating servers or charging a provider. Cloud examples need additional verification of provider versions, permissions, network design and actual service behavior.

Begin with [Git Workflows](git-workflows.md) and [Ci Cd Pipelines](ci-cd-pipelines.md) for review and artifact identity. [Docker For Developers](docker-for-developers.md) supplies a concrete deployable-image example; knowing containers is helpful but not required to understand the state model. [Cloud Platforms Essentials](../cloud/cloud-platforms-essentials.md) and [Networking Overview](../networking/01-fundamentals/networking-overview.md) supply service-specific concepts when you progress to real infrastructure.

## Desired state, execution order, and provider behavior

A declarative configuration describes intended relationships and properties. The engine constructs a dependency graph and asks providers how to observe and change the corresponding objects. Provider code still performs imperative operations against APIs. A declaration does not make those operations infallible or prove that applying twice has no extra effects under changing inputs, provider behavior or remote conditions.

The distinction is not simply Terraform versus shell, or YAML versus a programming language. [Ansible's file module](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/file_module.html) can declare that a directory should exist. [Pulumi](https://www.pulumi.com/docs/iac/concepts/how-pulumi-works/) uses programs to describe resources consumed by its deployment engine. Procedural steps, desired-state modules and arbitrary side effects can coexist; inspect the actual execution model.

Terraform and OpenTofu are distinct, versioned tools. This chapter tests OpenTofu 1.13.2, resolved from the [upstream release record](https://api.github.com/repos/opentofu/opentofu/releases/latest) on October 29, 2026. Its Terraform-like configuration does not certify every Terraform version, provider or backend. Compatibility, licensing and product features need checking for the intended installation rather than assuming that a shared language guarantees identical behavior.

Immutable infrastructure is one deployment strategy: create replacements and move traffic instead of modifying every running instance in place. IaC can also update resources in place. Replacement may incur capacity, data-transfer, compatibility and cleanup costs. A declaration saying “create before destroy” does not solve every constraint involving unique names, quotas or stateful services. [Microservices Vs Monolith](../architecture/microservices-vs-monolith.md) explains why a new deployment boundary also needs an explicit data and recovery contract.

## Configuration, observations, and state have different roles

Configuration expresses intent. Provider observations describe the portion of remote reality that the provider can read under its permissions and schema. [State](https://opentofu.org/docs/language/state/) records bindings between configuration addresses and managed object identities, along with values and engine metadata needed for later operations. It is neither the configuration itself nor a complete inventory of everything that exists in an account.

A resource address such as `terraform_data.release` belongs to the configuration graph. Its ID identifies the corresponding provider-managed object or record. Changing an address is different from changing a property, and neither necessarily means replacing the underlying object. Losing state does not itself delete real resources, but can cause the next operation to plan creation or lose important ownership information. Restore or reconstruct bindings deliberately instead of blindly applying into an apparently empty inventory.

```mermaid
flowchart LR
    C[Reviewed configuration and inputs] --> P[Plan]
    S[Selected backend state] --> P
    R[Provider observations] --> P
    P --> A[Apply selected actions]
    A --> E[Provider effects and outcomes]
    E --> N[Updated state and receipts]
    N -. next operation .-> S
```

The arrows do not imply a transaction across the provider and state backend. An operation can succeed remotely while a response or subsequent state write fails. An apply can also complete some resources before another fails. Recovery begins by establishing what happened and which identities are now managed, rather than assuming a failed command rolled everything back.

## A complete local configuration

The [fixture](examples/iac-lab/main.tf) declares one built-in resource and two outputs. Its fake sensitive value exists solely to demonstrate display versus storage behavior. `terraform_data` stores and manages a record through the built-in provider; it does not deploy a real release or validate the revision's application behavior. Its [official resource documentation](https://opentofu.org/docs/language/resources/tf-data/) describes that scope.

```hcl
terraform {
  required_version = ">= 1.10, < 2.0"
}
variable "revision" {
  type    = string
  default = "v1"
}
variable "fixture_secret" {
  type      = string
  sensitive = true
  default   = "public-fixture-do-not-use"
}
resource "terraform_data" "release" {
  input = {
    revision = var.revision
    token    = var.fixture_secret
  }
}
output "release_id" {
  value = terraform_data.release.id
}
output "redacted" {
  value     = terraform_data.release.output.token
  sensitive = true
}
```

Variables have declared types and values. Resource references create graph dependencies; for example, an output referring to the resource's result depends on that result being known. Some values can be unknown during planning and become known after creation. Use explicit dependencies when they express a genuine relationship not already represented by values, rather than forcing every resource into a manually ordered sequence.

For a real provider, declare its source and an appropriate version constraint, configure its region or endpoint and establish its authentication policy. A data source that selects “most recent” image metadata is a changing input, not a reproducible image pin. A successful syntax validation does not establish that an instance type exists in a region, a subnet has the intended routes or the caller has permission to create the service.

## Read plans as candidate changes, not promises

[Planning](https://opentofu.org/docs/cli/commands/plan/) normally reads managed objects to refresh its observations, compares configuration and prior state, and proposes actions. Manual changes can therefore appear in a normal plan. Disabling refresh or lacking provider visibility can weaken those observations. A provider also cannot report every property or unmanaged resource in the world, so a clean plan is bounded evidence, not a universal absence-of-drift certificate.

Distinguish creation, in-place update, replacement and destruction. Inspect why an identity must change, which dependents are affected and which outputs remain unknown. Check the actual backend/workspace, variable inputs, provider selection, source revision and credentials associated with the plan. The right resource names in the wrong account are still the wrong deployment.

A speculative plan is useful review feedback. Saving a plan with `-out` creates a candidate that can be supplied to [apply](https://opentofu.org/docs/cli/commands/apply/). In the local experiment, a plan for revision v2 still applies v2 after the configuration default is edited to v3. Applying a saved plan and running a fresh automatic apply are different actions: the latter creates a new decision from its current inputs.

The engine refuses the experiment's saved plan after another apply updates the selected state. That stale-plan protection does not freeze the external cloud between plan and apply. A manual API change or other controller can alter a real object without first updating this backend's state. Define how long a candidate remains acceptable, which observations require refresh and what approval must bind to when a candidate changes.

```mermaid
flowchart LR
    S[Plan based on state version N] --> V[Review exact candidate]
    V --> U[Another apply updates state to N plus one]
    U --> X[Old saved plan refused as stale]
    V --> A[Apply while candidate is valid]
    A --> R[Record actual outcome]
```

A production gate should identify the exact plan artifact, source, inputs, intended state and authorized principal. Preserve and authenticate that evidence as described in [Ci Cd Pipelines](ci-cd-pipelines.md). Protect plan files as potentially sensitive data; do not upload an unrestricted public report merely because it was generated by a plan rather than an apply.

## Locking protects a selected state, not the entire account

The [local backend](https://opentofu.org/docs/language/settings/backends/local/) uses operating-system APIs to lock its state. The experiment holds a lock during one owned operation and confirms that a second operation refuses to proceed. Saying “local state has no locking” is incorrect. This single-machine result does not establish the semantics of every network filesystem or remote backend.

[State locking](https://opentofu.org/docs/language/state/locking/) depends on backend support and configuration. A remote backend can provide shared access and recovery facilities, but the word “remote” does not automatically enable versioning, safe locking or suitable permissions. Two independent states can also target the same real resource, bypassing the protection each lock gives within its own state. Assign a clear owner for each managed object.

Lock configuration is versioned. Current [Terraform S3 backend guidance](https://developer.hashicorp.com/terraform/language/backend/s3) describes opt-in S3 lockfiles and deprecates DynamoDB-based locking. [OpenTofu's S3 backend](https://opentofu.org/docs/language/settings/backends/s3/) currently documents both S3 and DynamoDB locking as supported, with no plan to deprecate either. Apply deprecation guidance to the engine it actually describes. Verify the selected engine version, storage permissions and migration requirements rather than copying an old backend block unchanged. Versioning and restore rehearsals remain separate from concurrent-writer protection.

A stuck operation deserves investigation. Do not disable locking or force-unlock another live owner's state to get a pipeline moving. The local test releases its own waiting operation through an owned fixture file, then checks successful completion. It does not break a foreign lease. [Devops Incident Management](devops-incident-management.md) develops the broader operational process for recovering from uncertain or abandoned work.

## Workspaces, directories, and permission boundaries

[CLI workspaces](https://opentofu.org/docs/language/state/workspaces/) select separate states within a backend/configuration arrangement. They do not all share one state file. The local experiment creates another workspace, obtains a different managed-record ID, then returns to the original state and observes its preserved ID.

Separate state is not necessarily separate authority. Workspaces can share credentials and configuration, and the official documentation advises against using them as a substitute for separate access-control needs or system decomposition. Likewise, `environments/prod` and `environments/dev` directories do not magically create IAM separation. Their backend locations, identities, allowed actions, pipeline policies and secret access need explicit configuration.

Use root modules and state boundaries to reflect coherent ownership and change domains. Reuse lower-level modules where they express a stable interface, but avoid splitting every resource into a separately coordinated state merely to make files smaller. Cross-state output reads can add dependencies and broaden access to sensitive information. Model who needs which values and how failures or incompatible versions propagate.

## Modules, stable keys, imports, and address changes

A module groups related declarations behind inputs and outputs. A useful network module should define its routing, subnet and access assumptions, not just hide many lines of provider code. Validate related inputs: indexing an availability-zone list with a subnet index requires compatible lengths and intended mappings. Reducing repetition without preserving those relationships can make mistakes harder to inspect.

Resource identity also depends on address keys. Removing an item from a positional `count` arrangement can shift later indices. A carefully chosen `for_each` key can give a more stable identity when it corresponds to a durable domain key, but renaming that key still needs a migration plan. Modules do not automatically reduce the blast radius if they remain part of one large apply and state boundary.

[Refactoring with moved addresses](https://opentofu.org/docs/language/modules/develop/refactoring/) tells the engine how an existing binding maps to a new address. The experiment renames `terraform_data.release` to `terraform_data.service`, plans a no-op action for the object and preserves its ID after applying the move. Without the appropriate mapping, a rename can instead look like a removed resource plus a new resource. Keep migration declarations for the supported upgrade paths that still need them.

[Import](https://opentofu.org/docs/language/import/) associates an existing object identity with managed state under the applicable provider and configuration. It does not prove that the desired configuration matches the object or safely capture every dependency. Inspect the plan after import before accepting changes. State removal, configuration removal and actual resource destruction have different meanings; use the operation that matches the intended ownership transition.

## Sensitive display, encrypted storage, and credentials

A [`sensitive` variable or output](https://opentofu.org/docs/language/values/variables/) can redact ordinary CLI presentation while retaining the underlying value in state or plan data. The experiment verifies both redaction and readable fake value in unencrypted local state and machine-readable output. Do not treat a presentation marker as encryption or an access boundary.

[OpenTofu state and plan encryption](https://opentofu.org/docs/language/state/encryption/) can protect stored data when configured with an appropriate key-management and recovery policy. It does not protect against an authorized process that decrypts the data, nor against loss of the only usable key. [Terraform's current sensitive-data guidance](https://developer.hashicorp.com/terraform/language/manage-sensitive-data) also describes supported ephemeral and write-only mechanisms that can avoid storing selected values. Applicability depends on tool, version, provider and argument; it is incorrect to say that every possible attribute must always persist.

Protect state, plans, backups, logs and automation outputs according to what they actually contain. Use narrowly scoped credentials and a trusted execution environment. Provider binaries, configuration expressions, data-source helpers and provisioners can execute code or access services. An untrusted contribution is not safe merely because its pipeline intends to run only a plan. [Auth Api Service Patterns](../security/auth-api-service-patterns.md) explains workload identity, while [Ci Cd Pipelines](ci-cd-pipelines.md) develops the execution and artifact trust boundaries.

## Versioning, delivery, and recovery

[Provider requirements](https://opentofu.org/docs/language/providers/requirements/) select provider sources and versions. The [dependency lock file](https://opentofu.org/docs/language/files/dependency-lock/) records provider selections and checksums; it is not a backend state lock and does not freeze every module, remote input or service behavior. Review provider upgrades as executable dependency changes with potential planning and schema consequences.

A delivery workflow can format and validate configuration, obtain an appropriately authorized plan, run policy and compatibility checks, review the exact candidate, apply it to its intended state and retain the outcome. A branch condition alone is not evidence that the plan's scope, state and permissions are correct. Serializing jobs helps only if it covers the actual writers and state identity involved.

After a failure, establish provider outcomes and state consistency before retrying. Some changes require restoration, a compensating operation or a forward fix rather than a generic rollback. Reverting an infrastructure source file can request another destructive change; it cannot automatically restore a deleted database's data. [Databases Backup Recovery](../databases/databases-backup-recovery.md), [Cloud Databases Complete](../databases/cloud-databases-complete.md) and [Distributed Transactions 2Pc Saga](../architecture/distributed-transactions-2pc-saga.md) connect that recovery problem to stronger data and workflow guarantees.

Tool choice should follow provider coverage, backend and policy requirements, deployment ownership, language needs and operating capacity. Multiple cloud providers do not make their network or database semantics interchangeable. Avoid unsourced company-speedup stories, universal cost reductions or a fixed ranking of Terraform, OpenTofu, Pulumi and configuration-management tools. Test the actual service and engine combination required by the system.

## Run the native local experiment

```bash
python3 300-systems/devops/examples/iac_state_contract.py --tofu /absolute/path/to/tofu
```

The runner copies the complete fixture into an owned temporary directory, selects an explicitly empty [engine CLI configuration](https://opentofu.org/docs/cli/config/config-file/) and removes common cloud-provider environment variables, and uses the built-in provider. Eighteen native checks cover initialization, validation, plan exit codes/actions, apply and repeated no-op planning, sensitive display/storage, saved-plan values, stale-plan refusal, workspace separation, address moves, selected-state destruction and actual local locking. The sole `local-exec` wait helper exists to hold an owned lock; it is not a production provisioning recommendation.

The review used OpenTofu 1.13.2 on darwin arm64, downloaded to a temporary directory. Its archive matched the upstream release checksum file; no separate signature verification is claimed. All fixture states, plans, waiting processes and the temporary CLI installation were removed. No cloud credentials, remote backend, real infrastructure drift, provider import, encryption configuration or production resource was exercised.

For practice, trace which state and identity a plan uses, then explain why a second workspace can have independent records yet insufficient permission isolation. Predict the effect of a resource-address rename and compare it with an explicit move. Finally, follow an approved plan through an intervening state update and a partial external failure, identifying which safeguards are demonstrated locally and which require provider-specific evidence. Continue to [Kubernetes Basics](kubernetes-basics.md), [Gitops Argocd Flux](gitops-argocd-flux.md) and [Devops Incident Management](devops-incident-management.md) for reconciliation and operations beyond this planning foundation.
