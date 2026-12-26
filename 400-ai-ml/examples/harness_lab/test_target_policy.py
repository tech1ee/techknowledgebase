from __future__ import annotations

import unittest
from target_policy import search_policies


class TargetPolicyTests(unittest.TestCase):
    def test_tenant_isolation(self) -> None:
        hits = search_policies("org_a", "returned unopened")
        self.assertEqual([d["id"] for d in hits], ["a-return"])
        self.assertTrue(all(d["tenant"] == "org_a" for d in hits))

    def test_unknown_tenant_returns_empty(self) -> None:
        self.assertEqual(search_policies("org_c", "returned"), [])


if __name__ == "__main__":
    unittest.main()
