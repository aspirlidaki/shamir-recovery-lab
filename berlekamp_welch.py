"""Bounded-distance decoding of polynomial evaluations over a prime field."""

from typing import Optional, Sequence

from field import evaluate


def decode_polynomial(
    shares: Sequence[tuple[int, int]], k: int, p: int
) -> Optional[list[int]]:
    """Find a degree < k polynomial within the decoding radius, if one exists.

    Expects at least k points with distinct field coordinates and a prime p.
    Coefficients are returned in ascending order.
    """
    if not 1 <= k <= len(shares) <= p:
        raise ValueError("expected 1 <= k <= number of points <= p")
    if p < 2 or any(not (0 <= x < p and 0 <= y < p) for x, y in shares):
        raise ValueError("points must be canonical elements of a prime field")
    if len({x for x, _ in shares}) != len(shares):
        raise ValueError("point coordinates must be distinct")

    radius = (len(shares) - k) // 2
    numerator_size = k + radius
    variable_count = numerator_size + radius
    rows = []

    # For a monic error locator E, solve Q(x_i) = y_i E(x_i).
    for x, y in shares:
        powers = [1]
        for _ in range(1, numerator_size):
            powers.append(powers[-1] * x % p)
        locator_terms = [(-y * power) % p for power in powers[:radius]]
        rows.append(powers + locator_terms + [y * powers[radius] % p])

    solution = _solve(rows, variable_count, p)
    if solution is None:
        return None

    locator = solution[numerator_size:] + [1]
    polynomial = _divide_monic(solution[:numerator_size], locator, p)
    if polynomial is None:
        return None

    mismatches = sum(evaluate(polynomial, x, p) != y for x, y in shares)
    return polynomial if mismatches <= radius else None


def _solve(
    rows: list[list[int]], variable_count: int, p: int
) -> Optional[list[int]]:
    """Solve an augmented system over the field, setting free variables to zero."""
    pivot_columns = []
    for column in range(variable_count):
        rank = len(pivot_columns)
        pivot = next((i for i in range(rank, len(rows)) if rows[i][column]), None)
        if pivot is None:
            continue

        rows[rank], rows[pivot] = rows[pivot], rows[rank]
        inverse = pow(rows[rank][column], -1, p)
        rows[rank] = [value * inverse % p for value in rows[rank]]
        for i, row in enumerate(rows):
            if i != rank and row[column]:
                factor = row[column]
                rows[i] = [
                    (value - factor * pivot_value) % p
                    for value, pivot_value in zip(row, rows[rank])
                ]
        pivot_columns.append(column)

    if any(row[-1] for row in rows[len(pivot_columns):]):
        return None

    solution = [0] * variable_count
    for row, column in zip(rows, pivot_columns):
        solution[column] = row[-1]
    return solution


def _divide_monic(
    numerator: list[int], divisor: list[int], p: int
) -> Optional[list[int]]:
    """Divide by a monic polynomial and return the quotient if exact."""
    remainder = numerator.copy()
    degree = len(divisor) - 1
    quotient = [0] * (len(numerator) - degree)
    for offset in reversed(range(len(quotient))):
        factor = remainder[offset + degree]
        quotient[offset] = factor
        for i, coefficient in enumerate(divisor):
            remainder[offset + i] = (remainder[offset + i] - factor * coefficient) % p

    return quotient if not any(remainder) else None
