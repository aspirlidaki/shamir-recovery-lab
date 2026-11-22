"""Show recovery outcomes on a synthetic secret with controlled share faults."""

from dataclasses import replace
from functools import partial

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from shamir import recover_robust, recover_secret
from signed_shares import recover_signed, split_signed


def describe(recovery, secret):
    try:
        candidate = recovery()
    except ValueError:
        return "rejected"
    return "correct" if candidate == secret else "wrong secret"


def main():
    secret, n, k, p = 42, 11, 5, 2**127 - 1
    dealer = Ed25519PrivateKey.generate()
    public_key = dealer.public_key()
    context, shares = split_signed(secret, n, k, p, dealer)

    print(f"Synthetic secret = {secret}, issued shares = {n}, threshold = {k}")
    print("The experiment knows the original secret and can label wrong recovery.")
    print()
    print(f"{'Missing':>7} {'Corrupted':>9}  {'Lagrange':<14} {'Berlekamp-Welch':<17} Ed25519")
    for missing, corrupted in ((0, 0), (0, 3), (0, 4), (0, 6), (6, 1)):
        received = shares[:n - missing]
        for i in range(corrupted):
            received[i] = replace(received[i], y=(received[i].y + 2**i) % p)
        points = [(share.x, share.y) for share in received]
        outcomes = (
            describe(partial(recover_secret, points, k, p), secret),
            describe(partial(recover_robust, points, k, p), secret),
            describe(partial(recover_signed, received, context, public_key), secret),
        )
        print(f"{missing:>7} {corrupted:>9}  {outcomes[0]:<14} {outcomes[1]:<17} {outcomes[2]}")


if __name__ == "__main__":
    main()
