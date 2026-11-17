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
