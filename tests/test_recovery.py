"""Regression checks for field arithmetic, recovery, and authenticated shares."""

from collections import Counter
from dataclasses import replace
from fractions import Fraction
from itertools import combinations, permutations, product
from random import Random
import unittest
from unittest.mock import patch

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from berlekamp_welch import decode_polynomial
from exact_analysis import enumerate_small_field, lagrange_success
from experiment import compare
from field import evaluate, interpolate_at_zero
from shamir import recover_robust, recover_secret, split_secret
from signed_shares import SignedShare, SplitContext, recover_signed, split_signed


class FieldTests(unittest.TestCase):
    def test_horner_matches_direct_evaluation(self):
        for p in (2, 5, 17):
            for degree in range(4):
                for coefficients in product(range(-2, 3), repeat=degree + 1):
                    for x in (-1, 0, 1, p + 1):
                        expected = sum(a * x**i for i, a in enumerate(coefficients)) % p
                        self.assertEqual(evaluate(coefficients, x, p), expected)
        self.assertEqual(evaluate([], 3, 17), 0)

    def test_interpolation_is_independent_of_share_order(self):
        for shares in permutations([(1, 10), (2, 2), (3, 15)]):
            self.assertEqual(interpolate_at_zero(shares, 17), 5)
        self.assertEqual(interpolate_at_zero([(18, 10), (-15, 2), (3, 15)], 17), 5)

    def test_field_input_errors(self):
        for p in (0, 1, -17):
            with self.subTest(p=p):
                with self.assertRaises(ValueError):
                    evaluate([1], 1, p)
                with self.assertRaises(ValueError):
                    interpolate_at_zero([(1, 1)], p)
        for shares in ([], [(1, 10), (18, 2)]):
            with self.assertRaises(ValueError):
                interpolate_at_zero(shares, 17)


class ShamirTests(unittest.TestCase):
    def test_every_threshold_subset_recovers(self):
        rng = Random(2027)
        with patch("shamir.randbelow", side_effect=rng.randrange):
            for secret in range(17):
                for k in range(1, 6):
                    shares = split_secret(secret, 5, k, 17)
                    self.assertEqual(recover_secret(shares[::-1], k, 17), secret)
                    for subset in combinations(shares, k):
                        self.assertEqual(recover_secret(subset, k, 17), secret)

    def test_zero_coefficients_are_allowed(self):
        with patch("shamir.randbelow", return_value=0) as random_coefficient:
            shares = split_secret(0, 5, 3, 17)
        self.assertEqual(random_coefficient.call_count, 2)
        self.assertEqual(shares, [(i, 0) for i in range(1, 6)])
        self.assertEqual(recover_secret(shares[:3], 3, 17), 0)

    def test_insufficient_and_malformed_shares(self):
        invalid = ([], [(1, 10)], [(1, 10), (1, 2)],
                   [(0, 5), (2, 2)], [(1, 10), (2, 17)])
        for recover in (recover_secret, recover_robust):
            for shares in invalid:
                with self.subTest(recover=recover.__name__, shares=shares):
                    with self.assertRaises(ValueError):
                        recover(shares, 2, 17)

    def test_invalid_splitting_parameters(self):
        for parameters in ((17, 5, 3, 17), (-1, 5, 3, 17),
                           (5, 5, 0, 17), (5, 17, 3, 17), (5, 3, 4, 17)):
            with self.assertRaises(ValueError):
                split_secret(*parameters)

    def test_small_field_privacy_by_enumeration(self):
        # Every pair of observed values occurs once for each fixed secret.
        for secret in range(7):
            views = Counter(
                ((secret + a + b) % 7, (secret + 3*a + 9*b) % 7)
                for a, b in product(range(7), repeat=2)
            )
            self.assertEqual(views, dict.fromkeys(product(range(7), repeat=2), 1))


class DecoderTests(unittest.TestCase):
    def test_all_fault_locations_within_the_guarantee(self):
        shares = [(x, (2 + 3*x + 4*x*x) % 17) for x in range(1, 8)]
        for missing in range(5):
            for erased in combinations(range(7), missing):
                kept = [share for i, share in enumerate(shares) if i not in erased]
                for errors in range((len(kept) - 3) // 2 + 1):
                    for changed in combinations(range(len(kept)), errors):
                        received = [(x, (y + 2*x) % 17 if i in changed else y)
                                    for i, (x, y) in enumerate(kept)]
                        self.assertEqual(recover_robust(received, 3, 17), 2)

    def test_fewer_errors_than_the_radius_and_constant_polynomials(self):
        for k in (1, 3, 5):
            shares = [(x, 0) for x in range(1, 12)]
            self.assertEqual(recover_robust(shares, k, 17), 0)
            shares[0] = (1, 1)
            self.assertEqual(recover_robust(shares, k, 17), 0)

    def test_rejects_vector_without_a_nearby_polynomial(self):
        with self.assertRaisesRegex(ValueError, "decoding radius"):
            recover_robust([(1, 0), (2, 0), (3, 1), (4, 1)], 2, 5)

    def test_beyond_the_radius_can_return_another_secret(self):
        points = [(1, 0), (2, 0), (3, 1), (4, 2)]
        self.assertEqual(decode_polynomial(points, 2, 5), [3, 1])
        self.assertEqual(recover_robust(points, 2, 5), 3)

    def test_zero_coordinate_is_valid_for_general_polynomial_decoding(self):
        self.assertEqual(decode_polynomial([(0, 1), (1, 0)], 2, 2), [1, 1])

    def test_decoder_rejects_invalid_points_and_thresholds(self):
        cases = (([], 1, 5), ([(1, 0)], 2, 5), ([(1, 0)], 0, 5),
                 ([(1, 0), (1, 1)], 1, 5), ([(5, 0)], 1, 5),
                 ([(1, 5)], 1, 5), ([(0, 0)], 1, 1))
        for points, k, p in cases:
            with self.assertRaises(ValueError):
                decode_polynomial(points, k, p)


class SignatureTests(unittest.TestCase):
    def setUp(self):
        self.dealer = Ed25519PrivateKey.generate()
        self.public_key = self.dealer.public_key()
        self.context, self.shares = split_signed(7, 11, 5, 17, self.dealer)

    def test_all_genuine_five_share_subsets_survive_six_alterations(self):
        for genuine in combinations(self.shares, 5):
            coordinates = {share.x for share in genuine}
            corrupted = [replace(share, y=(share.y + 1) % 17)
                         for share in self.shares if share.x not in coordinates]
            self.assertEqual(recover_signed(corrupted + list(genuine),
                                           self.context, self.public_key), 7)

    def test_wrong_key_and_each_context_field_are_bound(self):
        with self.assertRaises(ValueError):
            recover_signed(self.shares, self.context,
                           Ed25519PrivateKey.generate().public_key())
        changed_id = bytes([self.context.split_id[0] ^ 1]) + self.context.split_id[1:]
        contexts = (replace(self.context, split_id=changed_id),
                    replace(self.context, n=10), replace(self.context, k=4),
                    replace(self.context, p=19))
        for context in contexts:
            with self.assertRaises(ValueError):
                recover_signed(self.shares, context, self.public_key)

    def test_shares_from_a_different_split_are_rejected(self):
        _, other = split_signed(7, 11, 5, 17, self.dealer)
        with self.assertRaises(ValueError):
            recover_signed(self.shares[:4] + other[4:], self.context, self.public_key)

    def test_invalid_signatures_and_coordinates_are_discarded(self):
        original = self.shares[4]
        changed = (replace(original, x=12), replace(original, x=0),
                   replace(original, y=17), replace(original, y=-1),
                   replace(original, signature=b""), replace(original, signature=None),
                   replace(original, signature=bytes(64)))
        for invalid in changed:
            with self.assertRaises(ValueError):
                recover_signed(self.shares[:4] + [invalid], self.context, self.public_key)
            self.assertEqual(recover_signed([invalid] + self.shares[:5],
                                           self.context, self.public_key), 7)

    def test_duplicates_do_not_count_twice(self):
        with self.assertRaises(ValueError):
            recover_signed(self.shares[:4] + [self.shares[0]] * 10,
                           self.context, self.public_key)
        self.assertEqual(recover_signed(self.shares[:5] + self.shares,
                                       self.context, self.public_key), 7)

    def test_conflicting_dealer_signatures_are_rejected(self):
        y = (self.shares[0].y + 1) % 17
        conflict = SignedShare(1, y, self.dealer.sign(self.context.message(1, y)))
        with self.assertRaisesRegex(ValueError, "conflicting"):
            recover_signed(self.shares + [conflict], self.context, self.public_key)

    def test_split_identifier_has_a_fixed_immutable_encoding(self):
        for identifier in (b"short", bytearray(16)):
            with self.assertRaises(ValueError):
                SplitContext(identifier, 11, 5, 17)

    def test_ed25519_rfc8032_test_vector_one(self):
        # RFC 8032 section 7.1, empty-message vector.
        seed = bytes.fromhex(
            "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60"
        )
        expected_public = bytes.fromhex(
            "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
        )
        expected_signature = bytes.fromhex(
            "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
            "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"
        )
        dealer = Ed25519PrivateKey.from_private_bytes(seed)
        public = dealer.public_key()
        self.assertEqual(public.public_bytes(serialization.Encoding.Raw,
                                            serialization.PublicFormat.Raw),
                         expected_public)
        self.assertEqual(dealer.sign(b""), expected_signature)
        public.verify(expected_signature, b"")


class AnalysisTests(unittest.TestCase):
    def test_exact_counts_and_probabilities(self):
        rows = list(enumerate_small_field())
        self.assertEqual(len(rows), 30)
        self.assertEqual(sum(row[6] for row in rows if row[5] == "lagrange"), 1296)
        self.assertEqual(lagrange_success(5, 4, 2, 2), Fraction(5, 24))
        self.assertEqual(lagrange_success(5, 2, 2, 2), Fraction(1, 4))
        self.assertEqual(lagrange_success(5, 1, 2, 0), 0)

    def test_shared_fault_experiment_counts_and_seed_reproduction(self):
        with patch("experiment.CONFIGURATIONS", ((5, 3),)):
            first = list(compare(2027, 2))
            second = list(compare(2027, 2))
        self.assertEqual(first, second)
        self.assertEqual(len(first), 21 * 3)
        for row, elapsed in first:
            self.assertEqual(sum(row[7:10]), 2)
            self.assertIsNone(elapsed)
            expected_bytes = 64 * (row[1] - row[3]) if row[5] == "ed25519" else 0
            self.assertEqual(row[10], expected_bytes)


if __name__ == "__main__":
    unittest.main()
