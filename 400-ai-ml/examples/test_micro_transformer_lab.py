from __future__ import annotations

import unittest
import numpy as np
from micro_transformer_lab import (
    MicroTransformer,
    apply_bpe,
    apply_temperature_top_p,
    cross_entropy_gradient_step,
    kv_cache_gib,
    train_bpe,
)


class MicroTransformerTests(unittest.TestCase):
    def test_bpe_learns_return_stem_and_splits_unseen_word(self) -> None:
        merges = train_bpe(["return", "return", "returns", "returned"], num_merges=6)
        tokens = apply_bpe("nonreturnable", merges)
        self.assertEqual(tokens, ["n", "o", "n", "return", "a", "b", "l", "e", "</w>"])

    def test_causal_mask_blocks_future_tokens(self) -> None:
        model = MicroTransformer.from_seed(seed=7)
        _, weights, _ = model.forward([1, 2, 3, 4])
        upper = np.triu(weights, k=1)
        self.assertTrue(np.allclose(upper, 0.0, rtol=0.0, atol=1e-9))
        self.assertTrue(np.allclose(weights.sum(axis=-1), np.ones(4), rtol=0.0, atol=1e-9))

    def test_kv_cache_matches_full_recompute_strict_multi_step_and_seed(self) -> None:
        for seed in (11, 29, 42):
            model = MicroTransformer.from_seed(seed=seed)
            seq = [1, 2, 3, 4, 5]
            logits_full, _, _ = model.forward(seq)
            logits_prefix, _, cache = model.forward(seq[:3])
            logits_step4, _, cache4 = model.forward([seq[3]], kv_cache=cache)
            logits_step5, _, cache5 = model.forward([seq[4]], kv_cache=cache4)
            self.assertEqual(cache5[0].shape[0], 5)
            self.assertTrue(np.allclose(logits_full[:3], logits_prefix, rtol=0.0, atol=1e-10))
            self.assertTrue(np.allclose(logits_full[3], logits_step4[0], rtol=0.0, atol=1e-10))
            self.assertTrue(np.allclose(logits_full[4], logits_step5[0], rtol=0.0, atol=1e-10))

    def test_gradient_step_reduces_cross_entropy_loss(self) -> None:
        x = np.array([1.0, -0.5, 0.8])
        w = np.zeros((3, 4))
        loss0, loss1, _ = cross_entropy_gradient_step(x, w, target_idx=2, lr=0.2)
        self.assertAlmostEqual(loss0, float(np.log(4.0)), places=6)
        self.assertAlmostEqual(loss1, 1.117006, places=5)
        self.assertLess(loss1, loss0)

    def test_temperature_and_top_p_behave_monotonically(self) -> None:
        logits = np.array([2.4, 1.2, 0.3, -0.5])
        p_cold = apply_temperature_top_p(logits, temperature=0.3, top_p=1.0)
        p_warm = apply_temperature_top_p(logits, temperature=2.0, top_p=1.0)
        p_greedy = apply_temperature_top_p(logits, temperature=0.0, top_p=1.0)
        p_nucleus = apply_temperature_top_p(logits, temperature=1.0, top_p=0.7)
        self.assertGreater(p_cold[0], p_warm[0])
        self.assertEqual(p_greedy[0], 1.0)
        self.assertEqual(p_nucleus[-1], 0.0)
        self.assertAlmostEqual(float(p_nucleus.sum()), 1.0, places=9)

    def test_kv_cache_sizing_formula(self) -> None:
        self.assertAlmostEqual(kv_cache_gib(32, 32, 128, 131072, 2), 64.0, places=6)
        self.assertAlmostEqual(kv_cache_gib(32, 8, 128, 131072, 2), 16.0, places=6)
        self.assertAlmostEqual(kv_cache_gib(32, 8, 128, 131072, 1), 8.0, places=6)


if __name__ == "__main__":
    unittest.main()
