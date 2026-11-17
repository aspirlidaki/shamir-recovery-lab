"""Compare three recovery methods on identical synthetic fault scenarios."""

import argparse
import csv
import platform
from collections import Counter
from dataclasses import replace
from functools import partial
from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter_ns
from typing import Callable

import cryptography
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from field import evaluate
from shamir import recover_robust, recover_secret
from signed_shares import SignedShare, SplitContext, recover_signed

PRIME = 2**127 - 1
CONFIGURATIONS = ((11, 5), (15, 7))
METHODS = ("lagrange", "berlekamp_welch", "ed25519")
RESULT_FIELDS = (
    "seed", "n", "k", "missing", "corrupted", "method", "trials",
    "correct", "rejected", "incorrect", "signature_bytes_received",
)


def _trial(rng, n, k, missing, corrupted, signer):
    coefficients = [rng.randrange(PRIME) for _ in range(k)]
    # The RNG and all the shares in this experiment are for synthetic data.
    context = SplitContext(rng.getrandbits(128).to_bytes(16, "big"), n, k, PRIME)
    signed = []
    for x in range(1, n + 1):
        y = evaluate(coefficients, x, PRIME)
        signed.append(SignedShare(x, y, signer.sign(context.message(x, y))))

    rng.shuffle(signed)
    received = signed[missing:]
    for index in rng.sample(range(len(received)), corrupted):
        share = received[index]
        changed_y = (share.y + rng.randrange(1, PRIME)) % PRIME
        received[index] = replace(share, y=changed_y)

    return coefficients[0], context, received


def _classify(recover: Callable[[], int], secret: int) -> str:
    try:
        candidate = recover()
    except ValueError:
        return "rejected"
    return "correct" if candidate == secret else "incorrect"


def compare(seed: int, trials: int, timing: bool = False):
    """Yield outcome and optional timing rows for each configuration."""
    rng = Random(seed)
    signer = Ed25519PrivateKey.generate()
    public_key = signer.public_key()
    for n, k in CONFIGURATIONS:
        for missing in range(n + 1):
            remaining = n - missing
            for corrupted in range(remaining + 1):
                outcomes = {method: Counter() for method in METHODS}
                durations = {method: [] for method in METHODS}
                for trial in range(trials):
                    secret, context, received = _trial(rng, n, k, missing, corrupted, signer)
                    points = [(share.x, share.y) for share in received]
                    calls = (
                        partial(recover_secret, points, k, PRIME),
                        partial(recover_robust, points, k, PRIME),
                        partial(recover_signed, received, context, public_key),
                    )
                    # Rotate execution order to spread any first-call effect.
                    for offset in range(len(METHODS)):
                        i = (trial + offset) % len(METHODS)
                        method = METHODS[i]
                        start = perf_counter_ns() if timing else 0
                        outcome = _classify(calls[i], secret)
                        if timing:
                            durations[method].append(perf_counter_ns() - start)
                        outcomes[method][outcome] += 1

                expected_signed = "correct" if remaining - corrupted >= k else "rejected"
                if outcomes["ed25519"][expected_signed] != trials:
                    raise RuntimeError(f"signature-filtering expectation failed at {(n, k, missing, corrupted)}")
                if 2 * corrupted + missing <= n - k and outcomes["berlekamp_welch"]["correct"] != trials:
                    raise RuntimeError(f"decoding guarantee failed at {(n, k, missing, corrupted)}")

                for method in METHODS:
                    counts = outcomes[method]
                    signature_bytes = 64 * remaining if method == "ed25519" else 0
                    row = (seed, n, k, missing, corrupted, method, trials,
                           counts["correct"], counts["rejected"], counts["incorrect"],
                           signature_bytes)
                    elapsed = median(durations[method]) if timing else None
                    yield row, elapsed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=2027)
    parser.add_argument("--trials", type=int, default=80, help="trials per fault scenario")
    parser.add_argument("--output", type=Path, default=Path("results"), help="output directory")
    parser.add_argument("--timing", action="store_true", help="also write median recovery timings")
    args = parser.parse_args()
    if args.trials < 1:
        parser.error("--trials must be positive")

    rows = list(compare(args.seed, args.trials, args.timing))
    args.output.mkdir(parents=True, exist_ok=True)
    outcomes_path = args.output / "recovery.csv"
    with outcomes_path.open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(RESULT_FIELDS)
        writer.writerows(row for row, _ in rows)
    print(outcomes_path)

    if args.timing:
        timing_path = args.output / "timing.csv"
        with timing_path.open("w", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow((*RESULT_FIELDS[:7], "median_recovery_ns",
                             "python", "cryptography", "system", "architecture"))
            environment = (platform.python_version(), cryptography.__version__,
                           platform.system(), platform.machine())
            writer.writerows(
                (*row[:7], elapsed, *environment) for row, elapsed in rows
            )
        print(timing_path)


if __name__ == "__main__":
    main()
