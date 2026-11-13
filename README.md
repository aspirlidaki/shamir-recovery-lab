# Shamir Recovery Lab

How do missing and corrupted shares affect the recovery of a Shamir secret, and what does authenticating each share cost in time and storage?

This project will compare three ways to reconstruct a Shamir secret: Lagrange interpolation, Berlekamp–Welch decoding, and interpolation after verifying signatures from a trusted dealer. The same fault scenarios will be used for all three methods, with separate counts for correct recovery, rejection, and incorrect recovery.
