package documents_test
import rego.v1
import data.documents.allow

base := {
    "principal": {"issuer": "issuer-A", "subject": "alice", "tenant": "acme", "roles": ["editor"], "suspended": false},
    "resource": {"id": "doc-1", "tenant": "acme", "locked": false, "creator_issuer": "issuer-A", "creator_subject": "bob", "amount": 50},
    "action": "edit", "context": {"approval_limit": 100},
}

test_valid_edit if { allow with input as base }
test_default_missing_input if { not allow with input as {} }
test_viewer_cannot_edit if { not allow with input as base with input.principal.roles as ["viewer"] }
test_viewer_can_read if { allow with input as base with input.principal.roles as ["viewer"] with input.action as "read" }
test_other_tenant_denied if { not allow with input as base with input.resource.tenant as "other" }
test_unknown_action_denied if { not allow with input as base with input.action as "export" }
test_malformed_roles_denied if { not allow with input as base with input.principal.roles as "editor" }
test_unknown_role_denied if { not allow with input as base with input.principal.roles as ["administrator"] }
test_missing_resource_tenant_denied if { not allow with input as base with input.resource as {"locked": false} }
test_suspended_overrides_grant if { not allow with input as base with input.principal.suspended as true }
test_locked_write_denied if { not allow with input as base with input.resource.locked as true }
test_locked_read_allowed if { allow with input as base with input.action as "read" with input.resource.locked as true }
test_other_creator_approval_allowed if { allow with input as base with input.action as "approve" with input.principal.roles as ["approver"] }
test_creator_approval_denied if { not allow with input as base with input.action as "approve" with input.principal.roles as ["approver"] with input.resource.creator_subject as "alice" }
test_over_limit_denied if { not allow with input as base with input.action as "approve" with input.principal.roles as ["approver"] with input.resource.amount as 101 }
test_missing_ceiling_denied if { not allow with input as base with input.action as "approve" with input.principal.roles as ["approver"] with input.context as {} }
test_missing_creator_denied if { not allow with input as base with input.action as "approve" with input.principal.roles as ["approver"] with input.resource as {"tenant":"acme","locked":false,"amount":50} }
