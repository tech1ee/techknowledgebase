"""Authorize a proposed refund against trusted records. Does not execute it."""
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Actor:
    id: str
    tenant: str
    roles: frozenset[str]


@dataclass(frozen=True)
class Order:
    id: str
    tenant: str
    revision: int
    remaining_minor: int
    currency: str


@dataclass(frozen=True)
class Proposal:
    operation: str
    order_id: str
    amount_minor: int
    currency: str


@dataclass(frozen=True)
class Approval:
    actor_id: str
    tenant: str
    operation: str
    order_id: str
    order_revision: int
    amount_minor: int
    currency: str
    expires_at: int


def authorize(actor, order, proposal, approval, now):
    # actor, order, and approval must come from trusted server-side records.
    if 'refund_support' not in actor.roles or actor.tenant != order.tenant:
        raise PermissionError('current actor cannot refund this order')
    if (not isinstance(proposal.operation, str) or not proposal.operation
            or proposal.order_id != order.id
            or type(proposal.amount_minor) is not int
            or not 0 < proposal.amount_minor <= order.remaining_minor
            or proposal.currency != order.currency):
        raise ValueError('invalid refund intent')
    expected = (actor.id, actor.tenant, proposal.operation, order.id, order.revision,
                proposal.amount_minor, proposal.currency)
    recorded = (approval.actor_id, approval.tenant, approval.operation, approval.order_id,
                approval.order_revision, approval.amount_minor, approval.currency)
    if recorded != expected or now >= approval.expires_at:
        raise PermissionError('approval absent, stale, expired, or for a different intent')
    return proposal  # Authorization is not evidence of execution.


def fixture():
    actor = Actor('support-1', 'shop-a', frozenset({'refund_support'}))
    order = Order('order-1', 'shop-a', 8, 2500, 'USD')
    proposal = Proposal('refund-1', 'order-1', 700, 'USD')
    approval = Approval(actor.id, actor.tenant, proposal.operation, order.id, order.revision,
                        proposal.amount_minor, proposal.currency, 200)
    return actor, order, proposal, approval


def main():
    actor, order, proposal, approval = fixture()
    print('authorized intent:', authorize(actor, order, proposal, approval, 100))
    try:
        authorize(actor, order, replace(proposal, amount_minor=1700), approval, 100)
    except PermissionError as error:
        print('modified intent:', error)
    print('No refund executed by this exercise.')


if __name__ == '__main__':
    main()
