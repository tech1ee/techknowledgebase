from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import numpy as np


def train_bpe(words: list[str], num_merges: int) -> list[tuple[str, str]]:
    vocab: list[list[str]] = [list(w) + ["</w>"] for w in words]
    merges: list[tuple[str, str]] = []
    for _ in range(num_merges):
        pairs: Counter[tuple[str, str]] = Counter()
        for syms in vocab:
            for a, b in zip(syms, syms[1:]):
                pairs[(a, b)] += 1
        if not pairs:
            break
        best = max(pairs.items(), key=lambda item: (item[1], item[0]))[0]
        merges.append(best)
        merged = best[0] + best[1]
        next_vocab: list[list[str]] = []
        for syms in vocab:
            out: list[str] = []
            i = 0
            while i < len(syms):
                if i + 1 < len(syms) and syms[i] == best[0] and syms[i + 1] == best[1]:
                    out.append(merged)
                    i += 2
                else:
                    out.append(syms[i])
                    i += 1
            next_vocab.append(out)
        vocab = next_vocab
    return merges


def apply_bpe(word: str, merges: list[tuple[str, str]]) -> list[str]:
    syms = list(word) + ["</w>"]
    for a, b in merges:
        out: list[str] = []
        i = 0
        while i < len(syms):
            if i + 1 < len(syms) and syms[i] == a and syms[i + 1] == b:
                out.append(a + b)
                i += 2
            else:
                out.append(syms[i])
                i += 1
        syms = out
    return syms


def softmax(x: np.ndarray, axis: int = -1) -> np.ndarray:
    shifted = x - np.max(x, axis=axis, keepdims=True)
    ex = np.exp(shifted)
    return ex / np.sum(ex, axis=axis, keepdims=True)


def rms_norm(x: np.ndarray, weight: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    rms = np.sqrt(np.mean(x * x, axis=-1, keepdims=True) + eps)
    return (x / rms) * weight


def silu(x: np.ndarray) -> np.ndarray:
    return x / (1.0 + np.exp(-x))


def cross_entropy_gradient_step(
    x: np.ndarray, w: np.ndarray, target_idx: int, lr: float
) -> tuple[float, float, np.ndarray]:
    logits_before = x @ w
    probs_before = softmax(logits_before)
    loss_before = float(-np.log(probs_before[target_idx]))
    grad_logits = probs_before.copy()
    grad_logits[target_idx] -= 1.0
    grad_w = np.outer(x, grad_logits)
    w_new = w - lr * grad_w
    probs_after = softmax(x @ w_new)
    loss_after = float(-np.log(probs_after[target_idx]))
    return loss_before, loss_after, w_new


def apply_temperature_top_p(logits: np.ndarray, temperature: float, top_p: float) -> np.ndarray:
    if temperature <= 0:
        out = np.zeros_like(logits, dtype=float)
        out[int(np.argmax(logits))] = 1.0
        return out
    probs = softmax(logits / temperature)
    order = np.argsort(-probs)
    sorted_probs = probs[order]
    cumulative = np.cumsum(sorted_probs)
    keep_count = int(np.searchsorted(cumulative, top_p, side="left")) + 1
    keep_indices = order[: min(keep_count, len(probs))]
    filtered = np.zeros_like(probs)
    filtered[keep_indices] = probs[keep_indices]
    return filtered / np.sum(filtered)


@dataclass
class MicroTransformer:
    vocab_size: int
    d_model: int
    d_ff: int
    w_embed: np.ndarray
    norm1_w: np.ndarray
    w_q: np.ndarray
    w_k: np.ndarray
    w_v: np.ndarray
    w_o: np.ndarray
    norm2_w: np.ndarray
    w_gate: np.ndarray
    w_up: np.ndarray
    w_down: np.ndarray
    norm_f_w: np.ndarray
    w_lm: np.ndarray

    @classmethod
    def from_seed(cls, vocab_size: int = 8, d_model: int = 4, d_ff: int = 8, seed: int = 42) -> MicroTransformer:
        rng = np.random.default_rng(seed)
        scale = 0.4
        return cls(
            vocab_size=vocab_size,
            d_model=d_model,
            d_ff=d_ff,
            w_embed=rng.normal(0, scale, (vocab_size, d_model)),
            norm1_w=np.ones(d_model),
            w_q=rng.normal(0, scale, (d_model, d_model)),
            w_k=rng.normal(0, scale, (d_model, d_model)),
            w_v=rng.normal(0, scale, (d_model, d_model)),
            w_o=rng.normal(0, scale, (d_model, d_model)),
            norm2_w=np.ones(d_model),
            w_gate=rng.normal(0, scale, (d_model, d_ff)),
            w_up=rng.normal(0, scale, (d_model, d_ff)),
            w_down=rng.normal(0, scale, (d_ff, d_model)),
            norm_f_w=np.ones(d_model),
            w_lm=rng.normal(0, scale, (d_model, vocab_size)),
        )

    def forward(
        self,
        token_ids: list[int],
        kv_cache: tuple[np.ndarray, np.ndarray] | None = None,
    ) -> tuple[np.ndarray, np.ndarray, tuple[np.ndarray, np.ndarray]]:
        x = self.w_embed[token_ids]
        h = rms_norm(x, self.norm1_w)
        q = h @ self.w_q
        k_new = h @ self.w_k
        v_new = h @ self.w_v

        if kv_cache is not None:
            k_all = np.concatenate([kv_cache[0], k_new], axis=0)
            v_all = np.concatenate([kv_cache[1], v_new], axis=0)
            past_len = kv_cache[0].shape[0]
        else:
            k_all, v_all, past_len = k_new, v_new, 0

        t_new, t_total = q.shape[0], k_all.shape[0]
        scores = (q @ k_all.T) / np.sqrt(self.d_model)
        query_positions = np.arange(past_len, past_len + t_new)[:, None]
        key_positions = np.arange(t_total)[None, :]
        causal_mask = np.where(key_positions > query_positions, -1e9, 0.0)
        weights = softmax(scores + causal_mask, axis=-1)
        attn_out = (weights @ v_all) @ self.w_o
        x = x + attn_out

        h2 = rms_norm(x, self.norm2_w)
        ffn_out = (silu(h2 @ self.w_gate) * (h2 @ self.w_up)) @ self.w_down
        x = x + ffn_out

        logits = rms_norm(x, self.norm_f_w) @ self.w_lm
        return logits, weights, (k_all, v_all)


def kv_cache_gib(layers: int, n_kv_heads: int, d_head: int, seq_len: int, bytes_per_elem: int, batch: int = 1) -> float:
    total_bytes = 2 * layers * n_kv_heads * d_head * seq_len * bytes_per_elem * batch
    return total_bytes / (1024**3)


def main() -> None:
    merges = train_bpe(["return", "return", "returns", "returned"], num_merges=6)
    print("BPE merges:", merges)
    print("Tokenize unseen 'nonreturnable':", apply_bpe("nonreturnable", merges))

    model = MicroTransformer.from_seed()
    logits_full, weights_full, _ = model.forward([1, 2, 3, 4])
    _, _, cache = model.forward([1, 2, 3])
    logits_step4, _, _ = model.forward([4], kv_cache=cache)
    max_diff = float(np.max(np.abs(logits_full[-1] - logits_step4[-1])))
    print("Last-token causal weights:", np.round(weights_full[-1], 3).tolist())
    print(f"KV-cache decode max abs diff: {max_diff:.2e}")
    print(f"Illustrative 8B GQA FP16 KV @ 128K: {kv_cache_gib(32, 8, 128, 131072, 2):.1f} GiB")


if __name__ == "__main__":
    main()
