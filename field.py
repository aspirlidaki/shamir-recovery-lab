"""Polynomial arithmetic over a prime field."""

from typing import Sequence


def evaluate(coefficients: Sequence[int], x: int, p: int) -> int:
    """Evaluate a polynomial modulo prime p, with the constant term first."""
    result = 0
    for coefficient in reversed(coefficients):
        result = (result * x + coefficient) % p
    return result
