from dataclasses import replace
import unittest
from action_authorization_lab import authorize, fixture


class AuthorizationTests(unittest.TestCase):
    def setUp(self):
        self.actor, self.order, self.proposal, self.approval = fixture()

    def check(self, **changes):
        args = dict(actor=self.actor, order=self.order, proposal=self.proposal, approval=self.approval, now=100)
        return authorize(**(args | changes))

    def test_exact_intent_is_authorized(self):
        self.assertEqual(self.check(), self.proposal)

    def test_cross_tenant_order_is_denied(self):
        with self.assertRaises(PermissionError):
            self.check(order=replace(self.order, tenant='shop-b'))

    def test_current_role_revocation_is_respected(self):
        with self.assertRaises(PermissionError):
            self.check(actor=replace(self.actor, roles=frozenset()))

    def test_changed_amount_or_operation_requires_new_approval(self):
        for change in [{'amount_minor': 1700}, {'operation': 'refund-2'}]:
            with self.assertRaises(PermissionError):
                self.check(proposal=replace(self.proposal, **change))

    def test_stale_order_revision_is_denied(self):
        with self.assertRaises(PermissionError):
            self.check(order=replace(self.order, revision=9))

    def test_approval_cannot_move_between_actors(self):
        with self.assertRaises(PermissionError):
            self.check(actor=replace(self.actor, id='support-2'))

    def test_expiration_boundary(self):
        self.assertEqual(self.check(now=199), self.proposal)
        with self.assertRaises(PermissionError):
            self.check(now=200)

    def test_invalid_amounts_and_currency(self):
        for amount in [0, -1, 3000, True, 7.5]:
            with self.assertRaises(ValueError):
                self.check(proposal=replace(self.proposal, amount_minor=amount))
        with self.assertRaises(ValueError):
            self.check(proposal=replace(self.proposal, currency='EUR'))


if __name__ == '__main__':
    unittest.main()
