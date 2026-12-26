import unittest
from decimal import Decimal as D
from cloud_path_models import Route, PathFee, aws_ipv4_slots, peak_addresses, validate_subnets, select_prefix, byte_charge, path_total


class CloudPathTests(unittest.TestCase):
    def test_aws_reserved_addresses(self):
        self.assertEqual(aws_ipv4_slots('10.0.0.0/28'), 11)
        self.assertEqual(aws_ipv4_slots('10.0.0.0/24'), 251)

    def test_aws_scope_refuses_ipv6_and_invalid_prefix(self):
        for cidr in ['2001:db8::/64', '10.0.0.0/29', '10.0.0.0/15']:
            with self.assertRaises(ValueError): aws_ipv4_slots(cidr)

    def test_surge_rounds_up(self):
        self.assertEqual(peak_addresses(21, '.25', 2), 29)

    def test_rollout_capacity_differs_from_steady(self):
        peak = peak_addresses(24, '.25', 5)
        self.assertEqual(peak, 35)
        self.assertGreater(peak, aws_ipv4_slots('10.0.0.0/27'))
        self.assertLessEqual(peak, aws_ipv4_slots('10.0.0.0/26'))

    def test_invalid_capacity_population(self):
        for args in [(-1, '.2', 0), (2, '-.1', 0), (2, 'NaN', 0), (2, '.2', -1), (1.5, '.2', 0)]:
            with self.assertRaises(ValueError): peak_addresses(*args)

    def test_nonoverlapping_children(self):
        self.assertEqual(len(validate_subnets('10.0.0.0/16', ['10.0.1.0/24', '10.0.2.0/24'])), 2)

    def test_nested_overlap_refused(self):
        with self.assertRaises(ValueError): validate_subnets('10.0.0.0/16', ['10.0.1.0/24', '10.0.1.0/25'])

    def test_outside_parent_and_wrong_family(self):
        for child in ['10.1.0.0/24', '2001:db8::/64']:
            with self.assertRaises(ValueError): validate_subnets('10.0.0.0/16', [child])

    def test_longest_prefix_ignores_list_order(self):
        routes = [Route('0.0.0.0/0', 'egress'), Route('10.0.0.0/8', 'transit'), Route('10.1.0.0/16', 'local')]
        self.assertEqual(select_prefix('10.1.2.3', routes), 'local')
        self.assertEqual(select_prefix('10.1.2.3', list(reversed(routes))), 'local')

    def test_default_and_no_route(self):
        self.assertEqual(select_prefix('203.0.113.9', [Route('0.0.0.0/0', 'egress')]), 'egress')
        self.assertIsNone(select_prefix('203.0.113.9', [Route('10.0.0.0/8', 'local')]))

    def test_blackhole_is_selected_not_skipped(self):
        self.assertEqual(select_prefix('10.1.2.3', [Route('0.0.0.0/0', 'egress'), Route('10.1.0.0/16', 'blackhole')]), 'blackhole')

    def test_duplicate_longest_is_not_arbitrary(self):
        with self.assertRaises(ValueError): select_prefix('10.1.2.3', [Route('10.0.0.0/8', 'a'), Route('10.0.0.0/8', 'b')])

    def test_route_families_are_separate(self):
        self.assertEqual(select_prefix('2001:db8::1', [Route('0.0.0.0/0', 'v4'), Route('::/0', 'v6')]), 'v6')

    def test_decimal_and_binary_billing_units(self):
        self.assertEqual(byte_charge(10**9, 10**9, '.07'), D('.07'))
        self.assertNotEqual(byte_charge(10**9, 2**30, '.07'), D('.07'))

    def test_invalid_cost_inputs(self):
        for args in [(-1, 10**9, '.1'), (1, 0, '.1'), (1, 10**9, '-.1'), (1, 10**9, 'Infinity')]:
            with self.assertRaises(ValueError): byte_charge(*args)

    def test_path_components_have_independent_populations(self):
        fees = [PathFee('gateway', D(10), D('.02'), 2*10**9, 10**9, D('.03')),
                PathFee('transfer', D(0), D(0), 10**9, 10**9, D('.08'))]
        self.assertEqual(path_total(fees), D('.34'))

    def test_idle_hour_floor_and_duplicate_hop(self):
        fee = PathFee('gateway', D(10), D('.02'), 0, 10**9, D('.03'))
        self.assertEqual(path_total([fee]), D('.20'))
        self.assertEqual(path_total([fee, fee]), D('.40'))

    def test_negative_hours_refused_and_empty_path_zero(self):
        with self.assertRaises(ValueError): PathFee('x', D(-1), D('.02'), 0, 10**9, D(0)).amount()
        self.assertEqual(path_total([]), D(0))


if __name__ == '__main__': unittest.main()
