"""Polynomial arithmetic over a prime field."""

from typing import Sequence


def evaluate(coefficients: Sequence[int], x: int, p: int) -> int:
    """Evaluate a polynomial modulo prime p, with the constant term first."""
    if p < 2:
        raise ValueError("field modulus must be at least 2")
    result = 0
    for coefficient in reversed(coefficients):
        result = (result * x + coefficient) % p
    return result


def interpolate_at_zero(shares: Sequence[tuple[int, int]], p: int) -> int:
    """Return f(0) for the interpolating polynomial over the prime field."""
    if p < 2:
        raise ValueError("field modulus must be at least 2")
    if not shares:
        raise ValueError("at least one share is required")

    coordinates = [x % p for x, _ in shares]
    if len(set(coordinates)) != len(coordinates):
        raise ValueError("share coordinates must be distinct modulo p")

    secret = 0
    for i, (x, y) in enumerate(shares):
        numerator = denominator = 1
        for j, other_x in enumerate(coordinates):
            if i != j:
                numerator = (numerator * -other_x) % p
                denominator = (denominator * (x - other_x)) % p
        weight = numerator * pow(denominator, -1, p) % p
        secret = (secret + y * weight) % p
    return secret
