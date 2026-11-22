"""Check Lagrange probabilities and decoder outcomes by exhaustive enumeration."""

import argparse
import csv
from collections import Counter
from fractions import Fraction
from itertools import combinations, product
from math import comb
from pathlib import Path

from berlekamp_welch import decode_polynomial
from shamir import Share, recover_secret


def lagrange_success(p: int, m: int, k: int, e: int) -> Fraction:
    """Return the exact success probability for randomly placed nonzero errors.

    The field modulus p is prime. There are m received shares, threshold k,
    and exactly e independently perturbed values. Every k-subset sees the
    same distribution if the e corrupted positions are uniformly selected.
    """
    if not (p >= 2 and 1 <= k < p and 0 <= e <= m < p):
        raise ValueError("expected 1 <= k < p and 0 <= e <= m < p")
    if m < k:
        return Fraction(0)

    probability = Fraction(0)
    cancellation = Fraction(1)
    for j in range(min(k, e) + 1):
        # j is the number of corrupted values among the k used shares.
        if 0 <= k - j <= m - e:
            ways = comb(e, j) * comb(m - e, k - j)
            probability += ways * cancellation
        cancellation = (1 - cancellation) / (p - 1)
    return probability / comb(m, k)


def _lagrange_outcome(points: list[Share], k: int, p: int) -> str:
    try:
        return "correct" if recover_secret(points, k, p) == 0 else "incorrect"
    except ValueError:
        return "rejected"


def enumerate_small_field():
    """Enumerate an F_5 instance with four issued shares and threshold two."""
    p, n, k = 5, 4, 2
    all_coordinates = range(1, n + 1)
    for m in range(n, -1, -1):
        counts = {"lagrange": Counter(), "berlekamp_welch": Counter()}
        radius = (m - k) // 2
        for coordinates in combinations(all_coordinates, m):
            # Enumerate linear polynomials independently of the decoder.
            codewords = [
                ((a, b), tuple((a + b * x) % p for x in coordinates))
                for a, b in product(range(p), repeat=k)
            ]
            for received in product(range(p), repeat=m):
                # A clean zero polynomial allows Hamming weight to count errors.
                e = sum(y != 0 for y in received)
                points: list[Share] = list(zip(coordinates, received))
                counts["lagrange"][e, _lagrange_outcome(points, k, p)] += 1

                if m < k:
                    classification = "rejected"
                else:
                    matches = [
                        coefficients for coefficients, word in codewords
                        if sum(a != b for a, b in zip(word, received)) <= radius
                    ]
                    if len(matches) > 1:
                        raise RuntimeError("bounded-distance oracle found multiple candidates")
                    expected = list(matches[0]) if matches else None
                    decoded = decode_polynomial(points, k, p)
                    if decoded != expected:
                        raise RuntimeError(f"decoder disagrees with the oracle at {points}")
                    if decoded is None:
                        classification = "rejected"
                    else:
                        classification = "correct" if decoded[0] == 0 else "incorrect"
                counts["berlekamp_welch"][e, classification] += 1

        for e in range(m + 1):
            trials = comb(n, m) * comb(m, e) * (p - 1)**e
            predicted = lagrange_success(p, m, k, e)
            if Fraction(counts["lagrange"][e, "correct"], trials) != predicted:
                raise RuntimeError(f"Lagrange formula disagrees at m={m}, e={e}")
            for method, outcomes in counts.items():
                correct, rejected, incorrect = (
                    outcomes[e, status] for status in ("correct", "rejected", "incorrect")
                )
                if correct + rejected + incorrect != trials:
                    raise RuntimeError(f"incomplete enumeration at m={m}, e={e}")
                yield (p, n, k, n - m, e, method, trials, correct, rejected, incorrect,
                       str(predicted) if method == "lagrange" else "")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results/exact_small_field.csv"))
    args = parser.parse_args()

    rows = list(enumerate_small_field())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(("p", "n", "k", "missing", "corrupted", "method", "vectors",
                         "correct", "rejected", "incorrect", "predicted_lagrange_success"))
        writer.writerows(rows)
    print(args.output)


if __name__ == "__main__":
    main()
