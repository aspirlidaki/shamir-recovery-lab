# Shamir Recovery Lab

How do missing and corrupted shares affect secret recovery, and what does
authenticating each share cost in recovery time and signature bytes?

This research implementation compares Lagrange interpolation,
Berlekamp–Welch decoding, and interpolation after Ed25519 verification.
The methods receive identical values, coordinates, and ordering. Each
attempt is classified as correct recovery, rejection, or incorrect recovery.

![Recovery outcomes with 11 issued shares and a threshold of 5](results/recovery.png)

## Run the demo

Use Python 3.9 or newer. Run commands from the repository root.

```sh
git clone https://github.com/aspirlidaki/shamir-recovery-lab.git
cd shamir-recovery-lab
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python demo.py
```

The repository currently requires GitHub access as it is private.
On Windows, activate the environment with `.venv\Scripts\activate`.

The demo generates a synthetic secret, issues 11 shares with a threshold of
5, and compares recovery under controlled alterations. It also shows the
case with six missing shares and one corrupted share, where plain
interpolation and bounded-distance decoding return a different secret.
The experiment knows the original secret, which lets it identify this
otherwise silent error.

## Reproduce the results

```sh
python -m unittest discover -s tests -v
python experiment.py --timing --output results/local
python exact_analysis.py --output results/local/exact_small_field.csv
python -m pip install -r requirements-figures.txt
python plot.py --input results/local/recovery.csv --output results/local/recovery.png
```

The benchmark uses seed 2027 and 80 trials for each of 214 scenarios.
It enumerates every feasible pair of missing and corrupted share counts
for `(n, k) = (11, 5)` and `(15, 7)`, over the field with modulus
`2**127 - 1`. Each trial samples a polynomial, shuffles and removes shares,
then adds a uniformly sampled nonzero field element at each randomly chosen
corrupted position. The authenticated method additionally receives the
original dealer signatures. The random faults model value corruption at
fixed, known coordinates.

[Recovery counts](results/recovery.csv) and
[exact small-field counts](results/exact_small_field.csv) are the reference
data. Re-running with the same Python version, seed, and parameters
reproduces these counts. The experiment uses a seeded RNG only for synthetic
data. The public sharing functions use system randomness. Execution order
rotates between methods to spread first-call effects.

[Reference timings](results/timing.csv) report the median elapsed time per
recovery attempt on the recorded machine and software versions. They
include signature verification, reconstruction, and outcome classification.
They exclude share generation, signing, and I/O. Each of the 80 samples is
one attempt on a different input in the same fault scenario. Timings vary
across runs and have no universal ordering guarantee between methods.

The signature-size metric counts 64 bytes per received share, including
invalid signatures. With 11 received shares, that is 704 extra bytes. It
excludes the public key, split context, values, coordinates, encoding, and
transport overhead. Signing time and full protocol storage are outside
these measurements.

## Results at the recovery boundary

Each entry below gives counts out of 80 trials for 11 issued shares and a
threshold of 5.

| Missing | Corrupted | Lagrange | Berlekamp–Welch | Ed25519 + interpolation |
| ---: | ---: | :--- | :--- | :--- |
| 0 | 3 | 10 correct, 70 incorrect | 80 correct | 80 correct |
| 0 | 4 | 1 correct, 79 incorrect | 80 rejected | 80 correct |
| 0 | 6 | 80 incorrect | 80 rejected | 80 correct |
| 6 | 1 | 80 incorrect | 80 incorrect | 80 rejected |

With exactly five shares left, any five distinct points determine a
degree-<5 polynomial. There is no redundancy left to identify a wrong
value. If exactly one value is altered, its nonzero Lagrange weight
guarantees a different recovered secret. Signature verification instead
discards the altered share and rejects because only four genuine ones remain.

For `e` corrupted values and `s` missing shares, the mathematical guarantees
are `2e + s <= n - k` for bounded-distance decoding and
`e + s <= n - k` for recovery after successful authentication. The second
bound assumes an honest dealer, a trusted public key, an authentic split
context, and no successful signature forgery.

## Mathematical analysis

The [foundations](docs/foundations.md) derive reconstruction, privacy below
the threshold, and the two recovery bounds. The
[exact probability analysis](docs/recovery-analysis.md) includes the chance
that weighted errors cancel during Lagrange interpolation.

In a four-share instance with threshold two over the field of size five,
the analysis enumerates all 1,296 possible received inputs, including
missing shares. It compares the decoder against all 25 candidate
polynomials and checks the exact Lagrange success rate in every scenario.
With no missing shares and two corrupted values, the decoder rejects 48
of 96 possible vectors and returns the wrong secret for the other 48.
These rates are specific to that field and fault model.

## API and verification

- `field.py` evaluates polynomials and interpolates their constant term.
- `shamir.py` splits secrets, reconstructs valid shares, and calls robust recovery.
- `berlekamp_welch.py` solves and checks the decoding equations.
- `signed_shares.py` binds each share to a split and verifies dealer signatures.
- `tests/test_recovery.py` checks arithmetic, threshold subsets, privacy in a
  small field, fault locations, the decoding oracle, signature tampering,
  cross-split mixing, duplicates, and an Ed25519 test vector from RFC 8032.

The [GitHub workflow](.github/workflows/verify.yml) runs the tests and demo,
regenerates both numeric datasets, compares them with the reference files,
and renders the figure on Python 3.9 and 3.12.

This is a research prototype using established cryptographic methods.
Callers must provide a prime modulus, canonical integer share coordinates
and values, and trusted signature context. Primality testing, constant-time
field arithmetic, private-key storage, secret erasure, and network
distribution are outside the implementation. A signature authenticates its
issuer but does not establish consistency against a malicious dealer.
