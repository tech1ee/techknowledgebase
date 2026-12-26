---
title: "Authorization Models: Objects, Roles, Attributes, and Relationships"
created: 2026-02-11
modified: 2026-10-28
type: deep-dive
status: published
confidence: high
lang: en
tags:
  - topic/security
  - type/deep-dive
  - level/intermediate
related:
  - "authentication-authorization.md"
  - "auth-api-service-patterns.md"
  - "auth-sessions-jwt-tokens.md"
  - "web-security-owasp.md"
  - "security-fundamentals.md"
  - "../databases/databases-monitoring-security.md"
prerequisites:
  - "authentication-authorization.md"
reading_time: 40
difficulty: 7
---

# Authorization Models: Objects, Roles, Attributes, and Relationships

An editor can edit documents. That rule is incomplete until the system knows which organization's documents, whether the editor is still a member, which documents are shared with them, and whether the requested operation is editing or changing access itself. Authorization turns those facts into an enforced decision for a particular action and object.

A model helps organize policy. It does not authenticate a caller, make supplied attributes trustworthy, or ensure every endpoint applies the result. A carefully written policy behind an unprotected download route still leaves a broken system. Read [Authentication Authorization](authentication-authorization.md) for the identity boundary and [Auth Sessions Jwt Tokens](auth-sessions-jwt-tokens.md) for the distinction between a valid artifact and current authority.

This chapter compares ACLs, DAC/MAC, RBAC, ABAC, relationships, and capabilities as tools with overlapping uses. It then connects them to database enforcement, caches, policy engines, delegation, testing, and a concrete approval example. The local exercises run both explicit application models and a real OPA policy, including negative cases.

## Start with a resource and an invariant

Represent the decision as a function of principal, action, resource, and context under a policy and data snapshot. Its public result may be permit or deny, while its internal evaluation can also encounter missing data, an authority error, or an incomplete result. The enforcement point must handle those outcomes deliberately; “could not evaluate” must not accidentally become permission.

An application can authorize anonymous access to a public object. For a protected operation, construct the principal from validated identity evidence rather than a request body. Keep the issuer/subject namespace or a safely provisioned internal account identity. Load the object's actual tenant, owner, state, and relevant relationships from trusted sources. A tenant ID in a route is a lookup input, not proof of membership.

For an approval service, useful invariants might be: only active tenant members may read tenant documents; an editor can edit permitted unlocked documents; an approver's amount ceiling applies; and the creator of a payment cannot approve that same payment. The last rule needs persistent creator identity. Merely switching the user's active role or opening another session must not defeat it.

| Concern | Concrete question |
|---|---|
| Authentication | Which principal does the request's validated evidence establish? |
| Action scope | Is this a read, edit, approve, export, or access-administration operation? |
| Object scope | Does the rule apply to this exact resource and tenant? |
| Data authority | Who supplies role, membership, owner, amount, and device facts? |
| Freshness | Which changes must this decision observe? |
| Enforcement | Which read or mutation is prevented when permission is absent? |

[OWASP's authorization guidance](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) connects deny-by-default, least privilege, and checks on protected requests. Those principles apply to API handlers, background jobs, exports, alternate object encodings, and administrative paths. Hiding a button or checking only the top-level page is not enforcement of every protected effect.

## The access matrix is a useful abstraction

An access matrix associates subjects, objects, and permissions. It helps ask who can do what, without prescribing one storage layout. Lampson's protection work supplies this vocabulary; the later systems described here choose different ways to represent or derive authority. They did not arrive as a single ladder in which each new model made its predecessor obsolete.

An ACL commonly stores a resource-oriented list of permitted subjects or groups. A capability protects authority that can be exercised or delegated under its rules. Roles group permissions and assignments, while attribute policies calculate decisions from facts and relationship models derive specified permissions from typed connections. A model's expressiveness, administration, enforcement, and consistency are different dimensions.

The foundational reading has distinct scopes. Ferraiolo and Kuhn's RBAC work and later RBAC models formalize role assignment, activation, hierarchy, and constraints; the [NIST RBAC library](https://csrc.nist.gov/projects/role-based-access-control/rbac-library) provides the reference trail. [NIST SP 800-162](https://csrc.nist.gov/pubs/sp/800/162/upd2/final), published in 2014 and later updated, describes ABAC. The 2019 [Zanzibar paper](https://www.usenix.org/conference/atc19/presentation/pang) describes a globally distributed authorization system and its consistency mechanisms. Its publication is not the invention date of all relationship-based control.

## ACLs describe direct object access

An access-control list can state that Alice may edit a document and the design group may read it. It is easy to inspect direct entries for that object. Systems can add groups, inheritance, indexes, and explicit deny or ordering semantics. Those are implementation choices, so it is incorrect to define every ACL as an unindexed linear list with no groups or inheritance.

Unix owner/group/other mode bits are a compact permission mechanism; extended ACLs add richer entries. Windows ACLs have their own allow/deny, inheritance, and evaluation rules. Do not transfer an ordering rule from one system to another merely because both use the word ACL. A resource-oriented design also needs a way to answer the inverse question, “which objects can this user access?”, which may require additional indexes or computation.

An explicit sharing table can work for a large application when its cardinality, indexes, lifecycle, and administration fit the workload. Its worst-case subject-by-object matrix can be large, but that does not prove every implementation stores every possible cell. Measure actual grants, group expansion, query shapes, and deletion behavior. Unbounded sharing, orphan entries, and poor access-administration policy are more useful concerns than an arbitrary user-count cutoff.

A user allowed to read an object is not automatically allowed to share it, change its owner, or remove another user's grant. Model those actions separately. Otherwise an apparently narrow permission can become a path to broader authority. Deleting or moving an object also needs to remove or reinterpret its grants under an explicit lifecycle.

## DAC and MAC concern policy authority

Discretionary access control permits an authorized owner or another designated actor to grant access under system rules. Mandatory controls constrain actions according to an authority beyond the ordinary owner's discretion. They can coexist: a file's discretionary permissions may allow an operation while a mandatory policy still blocks it.

Bell–LaPadula's familiar “no read up, no write down” rules address confidentiality in a labeled model. Biba-style integrity rules address a different objective. The slogans are summaries of particular models, not universal algorithms for every mandatory-control system. SELinux and AppArmor enforce policies with their own mechanisms; they are not synonymous with one simple clearance table.

Neither category deserves a generic security score such as “MAC has no bypasses.” A privileged administrator may be able to change configuration, the trusted computing base can have defects, and an authorized recipient can disclose information through channels outside the modeled operation. Mandatory enforcement can constrain ordinary users without proving all information flow or human behavior safe.

Choose the authority and invariants that the product needs. A collaborative owner-managed sharing model can operate under organization-wide restrictions on external sharing or data classification. That combination is more precise than selecting a single acronym and assuming it supplies the whole policy.

## RBAC organizes roles, assignment, and activation

Role-based access control maps users to roles and roles to permissions. A tenant-scoped editor role can supply document-edit authority in that tenant. The role name alone is insufficient if the same user belongs to several organizations: retain the assignment's scope and the operation's resource boundary.

The RBAC0–RBAC3 family is useful vocabulary. RBAC0 supplies core roles and permissions; RBAC1 adds hierarchy; RBAC2 adds constraints; RBAC3 combines hierarchy and constraints. A hierarchy can inherit permissions through a partial order, not necessarily a single chain from viewer to editor to administrator. Define and validate that hierarchy rather than silently creating cycles or assuming every administrator should inherit every operational permission.

Static separation of duties can prohibit assigning conflicting roles together. Dynamic separation can restrict role activation within a session. A rule that one person must not approve the payment they created is a further object/history constraint: prohibiting simultaneous activation alone does not prevent creating under one role and approving later under another. The OPA exercise explicitly compares the persisted creator identity.

Role proliferation can indicate that scope, resource relationships, or context have been encoded into role names. But fifty or one hundred roles is not a universal failure threshold. A product can have many well-administered roles or only three dangerously broad ones. Inspect assignment churn, permission overlap, explanations, and the number of exceptions required to express the real rules.

A simple implementation that iterates over a user's roles has cost proportional to the number of roles inspected, plus permission lookup. Precomputation and indexing can change that cost. Calling every RBAC check O(1) while comparing it with an ABAC network round trip confuses a particular representation with an entire model. Measure equivalent boundaries, including data loading and invalidation.

## ABAC evaluates facts with defined provenance

Attribute-based access control evaluates properties of the subject, resource, action, and environment. Roles can themselves be subject attributes. A policy can require same-tenant membership, a permitted action, an unlocked resource, and an amount within a current approval ceiling. ABAC does not require every policy to use every possible attribute or fetch them remotely on every check.

The crucial question is who vouches for each fact. A verified device-management signal differs from a client field named `managed_device`. A server-loaded classification differs from a caller-supplied document label. A network address supplied by an untrusted forwarding header is not a verified network zone. Include provenance, freshness, and failure behavior in the data contract, not only the Boolean expression.

```mermaid
flowchart LR
    I[Validated principal] --> P[Policy evaluation]
    R[Authoritative resource state] --> P
    C[Trusted context and policy version] --> P
    P --> D{Permit under this policy?}
    D -->|No or unusable decision| X[Refuse protected effect]
    D -->|Yes| E[Enforcement at the read or mutation]
```

Policy composition must be explicit. Deny-overrides, permit-overrides, first-applicable, and domain-specific combination rules have different meanings. Missing attributes and evaluation errors also need a defined result. Reordering rules should not silently change a supposedly unordered policy. Explain a decision using the policy and data version without exposing secrets or sensitive attributes to unauthorized callers.

The PDP/PEP/PIP/PAP vocabulary is helpful even outside XACML: the decision point evaluates; the enforcement point controls the operation; information sources supply facts; and administration controls policy. A central PDP does not remove the need for an enforcement point on every relevant path. A local embedded PDP reduces a network dependency but still needs trusted policy distribution and current data.

### Run a real policy with default denial

The [Rego policy](examples/documents.rego) uses OPA **1.21.4**, Rego v1 syntax, a default-false `allow`, explicit input-shape checks, tenant equality, role permissions, and separate forbidding conditions. A suspended principal or a locked write blocks the operation even when a role permits it. Approval also requires the amount ceiling and a creator different from the current issuer/subject pair.

```rego
allow if {
    valid
    role_permits
    requirements
    input.principal.tenant == input.resource.tenant
    not forbidden
}
```

This is the final rule from the complete file, not a standalone policy with unspecified defaults. Its helpers and `default allow := false` are part of the contract. The application must supply trusted principal/resource/context values; a client can create syntactically valid JSON that lies about all three. Policy input validation establishes shape and required fields, not authentication of their origin.

```bash
opa test 300-systems/security/examples/documents.rego 300-systems/security/examples/documents_test.rego -v
```

The [seventeen policy tests](examples/documents_test.rego) check allowed reads/edits, viewer restrictions, tenant mismatch, unknown actions/roles, malformed or missing input, suspension, locked writes, permitted locked reads, approval ceilings, missing creator data, and creator self-approval. A known matching permit cannot bypass an applicable prohibition in this policy. These are actual OPA evaluations, not a handwritten imitation of Rego semantics.

## ReBAC uses a schema, not arbitrary reachability

A relationship tuple can say that Alice is an editor of a document or that a group's members may view it. The model defines how those relations imply permission. Merely finding any graph path from a person to an object is insufficient: being a colleague of an owner, a billing contact, or a member of an unrelated group need not grant access.

```mermaid
flowchart LR
    U[Alice] -->|member| G[Design group]
    G -->|members are viewers| D[Document]
    U --> M[Current tenant membership]
    D --> T[Document tenant]
    M --> C[Require compatible tenant scope]
    T --> C
    D --> V[Defined read permission]
    C --> V
```

The [typed graph exercise](examples/authorization_lab.py) defines read as owner/editor/viewer and edit as owner/editor. It resolves only user references and tenant-scoped group membership, requires current tenant membership, and rejects unknown actions or cross-tenant resources/groups. Subject equality retains both issuer and subject. Cycles terminate under a traversal bound; a cycle without a real membership does not invent access.

That model is intentionally small and OR-only. It does not implement a production Zanzibar engine, exclusion semantics, distributed evaluation, or a consistency protocol. Its purpose is to make permitted edge types and tenant boundaries inspectable. A production model also needs schema validation, bounded work, administrative authorization for tuple writes, and behavior for model migration or a missing dependency.

### Relationships and content must change consistently

Suppose Bob is removed from a document's sharing relation and then new sensitive content is added. Serving the new content using an older authorization snapshot can expose data after the removal. The [Zanzibar paper](https://www.usenix.org/system/files/atc19-pang.pdf) discusses causal ordering and consistency tokens in addressing this class of problem. Its mechanisms should be studied with the associated content and permission revisions, rather than summarized as a generic “always fresh” flag.

Current [OpenFGA consistency guidance](https://openfga.dev/docs/interacting/consistency) distinguishes default `MINIMIZE_LATENCY` behavior from `HIGHER_CONSISTENCY`, which skips caches and queries the database. That does not by itself establish an atomic transaction with the application's separate content store or every global linearizability property. Select and test the consistency boundary the product actually requires.

ReBAC can coexist with context. [OpenFGA conditions](https://openfga.dev/docs/modeling/conditions) are one concrete example of conditional relationship evaluation. It is therefore inaccurate to say relationships categorically cannot express contextual restrictions. The useful design question is which facts belong in persistent relationships, which are request context, and how their combined evaluation and invalidation work.

OpenFGA and SpiceDB are examples of relationship-authorization systems with model and consistency APIs. OPA and Cedar are examples of policy evaluation systems with their own languages and integration contracts. These categories overlap in what can be expressed, but their data ownership and operating responsibilities differ. Verify the current supported backends, licenses, and deployment behavior before choosing a stack; product names alone are not performance guarantees.

## Enforce the decision at the protected operation

A service may authenticate correctly and still fetch `document_id` without checking tenant or membership. It may check a list endpoint while leaving a direct-object endpoint open. It may authorize reading a record and then permit changing protected fields such as owner, tenant, or role. Every path needs the relevant action and object constraints, including exports, asynchronous work, and access administration.

The SQL exercise makes the tenant and current grant part of the actual read or mutation. Its edit statement is:

```sql
UPDATE documents
SET body = ?
WHERE id = ? AND tenant = ?
  AND EXISTS (
    SELECT 1 FROM grants AS g
    WHERE g.issuer = ? AND g.subject = ?
      AND g.tenant = documents.tenant
      AND g.role = 'editor'
  );
```

The placeholders are bound values. A zero-row result means the mutation did not obtain a matching authorized target under this statement; the external API can deliberately avoid distinguishing nonexistent and inaccessible objects. Do not interpolate a resource ID into SQL or load a protected body first and then try to hide it after an authorization failure.

The [SQL tests](examples/test_authorization_lab.py) execute this statement and its scoped read against SQLite. They deny cross-tenant access, wrong-issuer access, and a later edit after grant removal. A counterexample caches an earlier successful read, removes the grant, then performs an unscoped update: the database accepts the unsafe write. That demonstrates why an earlier application precheck alone is not the final mutation boundary.

A conditional statement establishes its decision under that database operation's snapshot/transaction semantics. It is not a claim that no concurrent revocation can ever race with a transaction already in progress. Define the ordering and isolation required for stronger revocation or multi-step invariants. A remote PDP decision plus a later database write may require version checks, transaction coupling, or another explicit protocol. [Databases Transactions Acid](../databases/databases-transactions-acid.md) explains those snapshot and isolation boundaries.

Database row-level security can add an enforcement layer, but its owner/superuser bypass rules, tenant-context provenance, and write checks matter. [Databases Monitoring Security](../databases/databases-monitoring-security.md) includes actual restricted-role tests. A mutable tenant variable is not authenticated identity; setting it from an unverified request field can defeat the policy's premise.

## Capabilities carry protected authority

A capability grants authority through an unforgeable or integrity-protected reference whose exercise follows the system's rules. It can be scoped to an object, action, expiry, or other condition and may support delegation. It is more than an ordinary list a caller can edit. Some capabilities are bearer-like, while others are bound to an actor or protected execution context; identity and capability checks can be combined.

[Macaroons](https://research.google/pubs/macaroons-cookies-with-contextual-caveats-for-decentralized-authorization-in-the-cloud/) support attenuation through caveats, including conditions and third-party discharge mechanisms under the protocol. [Biscuit](https://www.biscuitsec.org/docs/getting-started/introduction/) combines an attenuable token design with Datalog-based authorization logic. Verifiers must implement the caveat and policy semantics correctly; adding text that looks restrictive is not sufficient unless the verifier enforces it.

Delegating a narrower capability can reduce authority, but does not prove that a recipient cannot copy data already obtained. Revocation is possible through designs such as expiry, indirection, root/epoch state, key retirement, or revocation checks. Each adds assumptions and possibly state; revocation is not inherently impossible merely because a token is a capability. State the desired delay, granularity, and offline-verification tradeoff.

A signed download URL is a useful application example when it is scoped to the intended object, method, lifetime, and verification boundary. A long-lived link that works for any holder may be unacceptable for a sensitive document. A bearer capability's authority can also cross account boundaries intentionally; audit and delegation policy need to reflect that meaning rather than assume every action has a conventional user session.

## Policy engines supply semantics, not a complete security boundary

OPA evaluates Rego over supplied input and data. The application controls enforcement and must treat an unavailable, malformed, or unexpected response according to its refusal policy. OPA's [language](https://www.openpolicyagent.org/docs/policy-language) and [testing](https://www.openpolicyagent.org/docs/policy-testing) documentation describe concrete semantics; “policy as code” does not make every integration fail closed automatically.

Cedar has explicit default denial and satisfied-forbid precedence. Its [authorization semantics](https://docs.cedarpolicy.com/auth/authorization.html) also **skip policies that evaluate with an error**. An errored forbid is not a satisfied forbid, so another satisfied permit can still produce Allow. This is a reason to validate schemas and inspect diagnostics, not to claim that every policy evaluation error universally forces denial. The Cedar behavior is sourced here; the runnable engine exercise in this chapter is OPA.

AWS IAM combines identity policies, resource policies, permissions boundaries, organization controls, and other policy types under its documented [evaluation logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html). A single JSON Allow statement does not describe the whole effective authority. Network conditions or MFA keys also depend on the actual request context and principal type. Avoid copying a private-address condition into a public-cloud request and assuming the service observes the original workstation address.

An embedded engine, a sidecar, and a shared decision service have different latency and failure boundaries. A shared service can centralize evaluation and explanations while creating a dependency on policy/data distribution and availability. An embedded evaluator avoids that round trip while needing consistent policy updates and input data. A small explicit application policy can be appropriate too; the choice is an engineering decision rather than a universal ban on writing conditions in application code.

## Caching is a freshness and revocation design

A cached decision must include the identities and versions on which it depends. Subject alone is insufficient if the same subject string exists under another issuer. Resource ID alone is insufficient across tenants. Action, relevant resource state, activated roles, relationship/policy revision, assurance context, and time restrictions can affect the answer. If the key omits a changing condition, a valid cached permit can be reused in an invalid context.

A short TTL bounds some staleness under its assumptions; it does not make revocation immediate. Push invalidation needs ordering, failure recovery, and a way to detect missed events. A revision or consistency token is useful only when the receiving path actually applies its required ordering. For sensitive writes, a current transactional condition may be more appropriate than a cached permit derived from a separate stale snapshot.

Caching is neither universally required nor universally forbidden by complete mediation. Measure the cost and the acceptable stale authority. A very small policy evaluated against already loaded current data may not need a decision cache. A graph system can need specialized indexes and caches, while still respecting an explicit revision requirement. Include policy evaluation, attribute loading, and invalidation cost in measurements rather than inventing universal microsecond tables.

## Administration, explanations, and test coverage

The authority to change a role, grant sharing, edit a policy, or write a relationship tuple is itself a protected capability. Separate it from using the resource. Provisioning, employee transfers, account suspension, and tenant deletion need an explicit lifecycle so old authority does not accumulate. Schedule access reviews according to the organization's requirements; this chapter does not assert one review interval as a universal legal or certification rule.

Decision records should identify the subject namespace, action, resource/tenant, policy/data version, result, and relevant bounded reason. Protect the logs and minimize sensitive attributes. An explanation useful to an administrator can reveal private object existence to an ordinary caller, so distinguish internal diagnostics from external denial messages.

Build a matrix of operations, subjects, tenant relationships, object states, and authority changes. Test positive and negative cases, malformed/missing data, alternate routes, field-level changes, bulk operations, and delayed background execution. Code coverage alone cannot prove that every access path is protected; a claim of “100% authorization coverage” needs a defined inventory and behavioral evidence.

The [seventeen Python authorization tests](examples/test_authorization_lab.py) cover typed relationship grants, unknown actions, tenant and issuer separation, current membership, cycles, traversal bounds, scoped data access, mutation conditions, revocation ordering, unsafe prechecks, and SQL-looking identifiers. The session suite supplies identity-continuity and renewal cases, while the actual OPA suite supplies policy-language behavior. No test here certifies a production gateway, OpenFGA deployment, Cedar engine, or remote identity provider.

## Choose by the rule and operating contract

| Requirement | Useful starting representation | Questions to resolve |
|---|---|---|
| Explicit per-object sharing | ACL or typed relationship grants | Who may grant/revoke, how groups expand, and how object lifecycle is handled |
| Stable organizational responsibilities | Scoped roles and permission assignments | Assignment/activation, hierarchy, tenant scope, and separation of duties |
| Resource/context restrictions | Attribute policy | Provenance, missing-data behavior, combination, and freshness |
| Nested team/document collaboration | Relationship model | Permitted edge semantics, bounds, data revisions, and content ordering |
| Constrained delegation | Capability or delegated grant | Attenuation, audience/binding, expiry, revocation, and audit |

A product can combine these representations. Start from concrete examples and counterexamples, then choose the smallest model that expresses them clearly and can be administered and enforced reliably. Role count, vendor adoption anecdotes, and the label “modern” are poor substitutes for that evidence.

## Exercises and reading path

1. Give an editor access to one tenant and a document in another. Identify every namespace retained by the model, the query, and a decision-cache key.
2. Let a user create a payment under one activated role, then sign in again as an approver. Demonstrate why persistent creator identity is required beyond session-level role separation.
3. Add a group cycle with and without a real member. Show how the graph terminates and why only defined permission relations should be followed.
4. Remove a sharing grant, then update document content. State which policy/content ordering prevents a stale authorization view from releasing the new content.
5. Make a forbidding condition fail to evaluate. Compare this chapter's Rego default/validation behavior with Cedar's documented skip-on-error semantics; do not assume the languages are interchangeable.
6. Add a bulk-export endpoint and a background worker to the operation inventory. Define whether admission creates a bounded authorization reservation or whether current access is rechecked at execution.

Use [NIST's ABAC guide](https://csrc.nist.gov/pubs/sp/800/162/upd2/final) and [RBAC references](https://csrc.nist.gov/projects/role-based-access-control/rbac-library) for model vocabulary, [OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) for application enforcement, and the [Zanzibar paper](https://www.usenix.org/system/files/atc19-pang.pdf) for a particular relationship/consistency architecture. The [OPA tests](examples/documents_test.rego) and [application model tests](examples/test_authorization_lab.py) are the executable companions.

Continue with [Auth Api Service Patterns](auth-api-service-patterns.md) for service/gateway integration, [Databases Monitoring Security](../databases/databases-monitoring-security.md) for database enforcement, and [Web Security Owasp](web-security-owasp.md) for access-control failures in broader application paths. Technical claims and executable behavior were reviewed on **October 28, 2026**.
