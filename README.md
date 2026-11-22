# Shamir Recovery Lab

How do missing and corrupted shares affect the recovery of a Shamir secret, and what does authenticating each share cost in time and storage?

This project will compare three ways to reconstruct a Shamir secret: Lagrange interpolation, Berlekamp–Welch decoding, and interpolation after verifying signatures from a trusted dealer. The same fault scenarios will be used for all three methods, with separate counts for correct recovery, rejection, and incorrect recovery.

## Authenticated shares

Install the signature dependency with `python3 -m pip install -r requirements.txt`.
The authenticated variant uses Ed25519 to bind each share to its coordinates,
field, threshold, and split identifier. The verifier must already know the
expected split context and the dealer's public key. With an honest dealer and
valid signatures, recovery succeeds whenever at least the threshold number of
distinct genuine shares remain. Each signature occupies 64 bytes, before
counting any encoding or split metadata.

This comparison uses a trusted dealer. A dealer signature authenticates who
issued a share and does not prove that a dishonest dealer issued consistent
shares. See [RFC 8032](https://www.rfc-editor.org/rfc/rfc8032.html) for Ed25519.

## Reproduce the experiment

From the repository root, run:

```sh
python3 -m pip install -r requirements.txt
python3 experiment.py --timing
```

The default run uses seed 2027 and 80 trials for each of 214 fault scenarios.
It tests every feasible pair of missing and corrupted share counts for
`(n, k) = (11, 5)` and `(15, 7)` over the prime field with modulus
`2**127 - 1`. Each trial draws a polynomial, shuffles and drops shares,
then adds a uniformly drawn nonzero field element to each selected corrupted
value. All three methods see the same share coordinates, values, and order.
The authenticated method also receives the original dealer signatures.
These are synthetic random faults. The observed rates apply to this model.

[Recovery outcomes](results/recovery.csv) record correct recovery, rejection,
and incorrect recovery separately. [Recovery timings](results/timing.csv)
show the median elapsed time per attempt for this implementation and machine.
Timing includes reconstruction and, for signed shares, signature verification.
It excludes share generation, signing, and I/O. The signature byte count is
64 times the number of received shares. It excludes the public key, split
context, encoding, and sharing of the original values.

![Outcome rates for three recovery methods as the number of corrupted shares rises](results/recovery.png)

The figure shows one slice of the experiment, with 11 issued shares, a
threshold of 5, and no missing shares. Rebuild it with
`python3 -m pip install -r requirements-figures.txt` and `python3 plot.py`.

## Results at the recovery boundary

Each table entry gives counts out of 80 trials for 11 issued shares and a
threshold of 5.

| Missing | Corrupted | Lagrange | Berlekamp–Welch | Ed25519 + interpolation |
| ---: | ---: | :--- | :--- | :--- |
| 0 | 3 | 10 correct, 70 incorrect | 80 correct | 80 correct |
| 0 | 4 | 1 correct, 79 incorrect | 80 rejected | 80 correct |
| 0 | 6 | 80 incorrect | 80 rejected | 80 correct |
| 6 | 1 | 80 incorrect | 80 incorrect | 80 rejected |

For Berlekamp–Welch, the guarantee is `2e + s <= n - k`, where `e` counts
incorrect values and `s` counts missing shares. Six missing shares leave
exactly five points. Any five distinct points determine a polynomial of
degree at most four, so the decoder has no redundancy left to identify an
incorrect value. With one incorrect value, the secret must change in this
case because the corresponding Lagrange weight at zero is nonzero.
Signature verification identifies the incorrect share and leaves only four
genuine ones, so it rejects recovery. With an honest dealer and authentic
split context, verified recovery instead has the bound `e + s <= n - k`.

## Exact analysis in a small field

The [mathematical analysis](docs/recovery-analysis.md) derives the exact
Lagrange success probability, including the chance that errors cancel.
It also checks Berlekamp–Welch against a brute-force oracle. In the
four-share example over the field of size five, exactly half of the 96
vectors with two corruptions caused a wrong recovery, and half were rejected.
Run `python3 exact_analysis.py` to reproduce the exact counts.
