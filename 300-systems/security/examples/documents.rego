package documents
import rego.v1

default allow := false

grants := {"viewer": {"read"}, "editor": {"read", "edit"}, "approver": {"read", "approve"}}

valid if {
    is_string(input.principal.issuer)
    is_string(input.principal.subject)
    is_string(input.principal.tenant)
    is_boolean(input.principal.suspended)
    is_array(input.principal.roles)
    every role in input.principal.roles { is_string(role) }
    is_string(input.resource.tenant)
    is_boolean(input.resource.locked)
    is_string(input.action)
}
role_permits if {
    some role in input.principal.roles
    input.action in grants[role]
}
forbidden if { input.principal.suspended }
forbidden if {
    input.resource.locked
    input.action != "read"
}
forbidden if {
    input.action == "approve"
    input.principal.issuer == input.resource.creator_issuer
    input.principal.subject == input.resource.creator_subject
}
requirements if { input.action != "approve" }
requirements if {
    input.action == "approve"
    is_number(input.resource.amount)
    is_number(input.context.approval_limit)
    is_string(input.resource.creator_issuer)
    is_string(input.resource.creator_subject)
    input.resource.amount >= 0
    input.resource.amount <= input.context.approval_limit
}
allow if {
    valid
    role_permits
    requirements
    input.principal.tenant == input.resource.tenant
    not forbidden
}
