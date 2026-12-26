"""Analytical serving fixtures, not a GPU benchmark or capacity guarantee."""
from dataclasses import dataclass
from math import isclose, isfinite


def positive_integer(value, name):
    if type(value) is not int or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def weight_payload_bytes(parameters, bits):
    positive_integer(parameters, "parameters")
    positive_integer(bits, "bits")
    return (parameters * bits + 7) // 8


def kv_bytes(layers, kv_heads, head_dim, bytes_per_element, sequence_lengths):
    for name, value in (("layers", layers), ("kv_heads", kv_heads),
                        ("head_dim", head_dim), ("bytes_per_element", bytes_per_element)):
        positive_integer(value, name)
    if not sequence_lengths or any(type(n) is not int or n < 0 for n in sequence_lengths):
        raise ValueError("provide nonnegative integer token counts")
    return 2 * layers * kv_heads * head_dim * bytes_per_element * sum(sequence_lengths)


def paged_token_slots(sequence_lengths, block_tokens):
    positive_integer(block_tokens, "block_tokens")
    if any(type(n) is not int or n < 0 for n in sequence_lengths):
        raise ValueError("lengths must be nonnegative integers")
    return sum(((n + block_tokens - 1) // block_tokens) * block_tokens for n in sequence_lengths)


def distribution(values):
    if not values or any(not isfinite(x) or x < 0 for x in values):
        raise ValueError("probabilities must be finite and nonnegative")
    if not isclose(sum(values), 1.0, abs_tol=1e-12, rel_tol=0):
        raise ValueError("probabilities must sum to one")
    return tuple(values)


def speculative_marginal(target, draft):
    """Single proposal token: exact accepted mass plus rejection correction.

    This is the probability calculation, not an autoregressive decoder.
    """
    p, q = distribution(target), distribution(draft)
    if len(p) != len(q):
        raise ValueError("target and draft need the same vocabulary")
    accepted = tuple(min(pi, qi) for pi, qi in zip(p, q))
    rejection = 1.0 - sum(accepted)
    positive_difference = tuple(max(pi - qi, 0.0) for pi, qi in zip(p, q))
    residual_mass = sum(positive_difference)
    if residual_mass == 0:
        return accepted, 0.0
    corrected = tuple(a + rejection * r / residual_mass
                      for a, r in zip(accepted, positive_difference))
    return corrected, rejection


@dataclass(frozen=True)
class Latency:
    ttft_seconds: float
    total_seconds: float
    mean_after_first_seconds: float | None


def latency(arrival, token_times, completion):
    # Each item must be one token timestamp, not an arbitrary streamed chunk.
    if not token_times:
        raise ValueError("no token arrived; record this as a separate outcome")
    points = [arrival, *token_times, completion]
    if any(not isfinite(t) for t in points) or any(b < a for a, b in zip(points, points[1:])):
        raise ValueError("timestamps must be finite and monotonic")
    gap = ((token_times[-1] - token_times[0]) / (len(token_times) - 1)
           if len(token_times) > 1 else None)
    return Latency(token_times[0] - arrival, completion - arrival, gap)


def main():
    print("70B four-bit weight payload GiB:", weight_payload_bytes(70_000_000_000, 4) / 2**30)
    print("Example GQA KV GiB:", kv_bytes(32, 8, 128, 2, [8192]) / 2**30)
    print("Paged slots for 17 and 31 tokens, 16-token blocks:", paged_token_slots([17, 31], 16))
    print("Corrected marginal and rejection:", speculative_marginal((.2, .3, .5), (.6, .3, .1)))
    print("Synthetic latency:", latency(0, [.30, .36, .42], .44))


if __name__ == "__main__":
    main()
