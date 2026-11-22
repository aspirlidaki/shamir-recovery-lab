"""Authenticate shares issued by a trusted dealer for a specific split."""

from dataclasses import dataclass
from secrets import token_bytes
from typing import Sequence

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from shamir import Share, recover_secret, split_secret

_DOMAIN = b"shamir-recovery-lab:share:v1\x00"


@dataclass(frozen=True)
class SplitContext:
    """Parameters and identifier that the verifier expects for this split."""

    split_id: bytes
    n: int
    k: int
    p: int

    def __post_init__(self) -> None:
        if not isinstance(self.split_id, bytes) or len(self.split_id) != 16:
            raise ValueError("split identifier must be 16 bytes")
        if not 1 <= self.k <= self.n < self.p:
            raise ValueError("expected 1 <= k <= n < p")

    def message(self, x: int, y: int) -> bytes:
        """Encode the context and share unambiguously for signing."""
        width = (self.p.bit_length() + 7) // 8
        fields = (self.p, self.n, self.k, x, y)
        return (
            _DOMAIN + self.split_id + width.to_bytes(4, "big")
            + b"".join(value.to_bytes(width, "big") for value in fields)
        )


@dataclass(frozen=True)
class SignedShare:
    x: int
    y: int
    signature: bytes


def split_signed(
    secret: int, n: int, k: int, p: int, dealer_key: Ed25519PrivateKey
) -> tuple[SplitContext, list[SignedShare]]:
    """Split a secret over prime p and sign each share with the dealer key."""
    context = SplitContext(token_bytes(16), n, k, p)
    shares = [
        SignedShare(x, y, dealer_key.sign(context.message(x, y)))
        for x, y in split_secret(secret, n, k, p)
    ]
    return context, shares


def recover_signed(
    shares: Sequence[SignedShare],
    context: SplitContext,
    dealer_key: Ed25519PublicKey,
) -> int:
    """Recover from k distinct valid shares using a trusted context and key."""
    verified: dict[int, int] = {}
    for share in shares:
        if not isinstance(share.signature, bytes) or len(share.signature) != 64:
            continue
        if not (1 <= share.x <= context.n and 0 <= share.y < context.p):
            continue
        try:
            dealer_key.verify(share.signature, context.message(share.x, share.y))
        except InvalidSignature:
            continue
        if share.x in verified and verified[share.x] != share.y:
            raise ValueError("dealer signed conflicting values for one coordinate")
        verified[share.x] = share.y

    if len(verified) < context.k:
        raise ValueError("fewer than k distinct authenticated shares")
    points: list[Share] = list(verified.items())
    return recover_secret(points, context.k, context.p)
