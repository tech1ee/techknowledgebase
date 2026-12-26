import unittest
from embedding_geometry import cosine, dot, normalize, rank, squared_distance


class GeometryTests(unittest.TestCase):
    def test_dot_and_cosine_can_rank_differently(self):
        docs = {"aligned": (0.9, 0.0), "large_norm": (100.0, 100.0)}
        self.assertEqual(rank((1, 0), docs, dot), ["large_norm", "aligned"])
        self.assertEqual(rank((1, 0), docs, cosine), ["aligned", "large_norm"])

    def test_positive_scale_does_not_change_cosine(self):
        self.assertAlmostEqual(cosine((1, 2), (3, 1)), cosine((10, 20), (3, 1)))

    def test_unit_vector_distance_identity(self):
        a, b = normalize((1, 2, 3)), normalize((-2, 1, 4))
        self.assertAlmostEqual(squared_distance(a, b), 2 - 2 * dot(a, b))

    def test_rotation_preserves_similarity(self):
        # A 90-degree rotation changes coordinates without changing their geometry.
        a, b = (1, 2), (3, 1)
        rotate = lambda v: (-v[1], v[0])
        self.assertAlmostEqual(cosine(a, b), cosine(rotate(a), rotate(b)))

    def test_truncation_can_destroy_information(self):
        a, b = (1, 0, 5), (1, 0, -5)
        self.assertLess(cosine(a, b), 0)
        self.assertEqual(cosine(a[:2], b[:2]), 1)

    def test_zero_nonfinite_and_mismatched_vectors_rejected(self):
        for a, b in [((0, 0), (1, 0)), ((float('nan'), 1), (1, 0)),
                     ((float('inf'), 1), (1, 0)), ((1, 0), (1,)), ((), ())]:
            with self.subTest(a=a, b=b), self.assertRaises(ValueError):
                cosine(a, b)

    def test_equal_dimension_does_not_imply_compatible_spaces(self):
        # Rotating only the document changes its relationship to the unrotated query.
        self.assertEqual(cosine((1, 0), (1, 0)), 1)
        self.assertEqual(cosine((1, 0), (0, 1)), 0)


if __name__ == '__main__':
    unittest.main()
