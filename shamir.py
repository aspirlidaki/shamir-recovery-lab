"""Threshold secret sharing over a prime field."""

from secrets import randbelow
from typing import Sequence

from field import evaluate, interpolate_at_zero

Share = tuple[int, int]


def split_secret(secret: int, n: int, k: int, p: int) -> list[Share]:
    """Create n shares with threshold k, assuming p is prime."""
    if not 1 <= k <= n < p:
        raise ValueError("expected 1 <= k <= n < p")
    if not 0 <= secret < p:
        raise ValueError("secret must be a field element in [0, p)")

    # Sample every nonconstant coefficient independently, including zero.
    coefficients = [secret] + [randbelow(p) for _ in range(k - 1)]
    return [(x, evaluate(coefficients, x, p)) for x in range(1, n + 1)]


def recover_secret(shares: Sequence[Share], k: int, p: int) -> int:
    """Recover from at least k valid shares, assuming p is prime."""
    if not 1 <= k <= len(shares) < p:
        raise ValueError("expected at least k and fewer than p shares")
    if any(not (1 <= x < p and 0 <= y < p) for x, y in shares):
        raise ValueError("shares require 1 <= x < p and 0 <= y < p")
    if len({x for x, _ in shares}) != len(shares):
        raise ValueError("share coordinates must be distinct")

    # Any k valid shares determine the polynomial and its constant term.
    return interpolate_at_zero(shares[:k], p)
