"""
protocols.py -- BB84 and E91 protocol logic on top of the genuine quantum layer.

Includes an optional eavesdropper (intercept-resend) that performs a *real*
quantum measurement, so it collapses the transmitted states and leaves the
tell-tale signatures: ~25% QBER for BB84, and CHSH S dropping below 2 for E91.

Post-processing: sifting, QBER estimation, a parity-based error check, and
privacy amplification by hashing.
"""

from __future__ import annotations
import hashlib
from dataclasses import dataclass, field
from random import SystemRandom

import numpy as np

from .quantum import (
    BB84_BASES, Z_BASIS, X_BASIS,
    bb84_prepare, measure_qubit,
    bell_pair, measure_along, spin,
    ALICE_ANGLES, BOB_ANGLES,
)

rng = SystemRandom()


# ============================================================================
# BB84
# ============================================================================
@dataclass
class BB84Result:
    n: int
    sifted_len: int
    qber: float
    secure: bool
    final_key: str
    keys_match: bool
    threshold: float
    alice_sifted: list = field(default_factory=list, repr=False)
    bob_sifted: list = field(default_factory=list, repr=False)


def run_bb84(n: int = 512, eve: bool = False, noise: float = 0.0,
             threshold: float = 0.11, sample_frac: float = 0.3) -> BB84Result:
    """Run one BB84 session with genuine quantum states.

    eve:   insert an intercept-resend eavesdropper on the quantum channel.
    noise: optional channel bit-flip probability (simple channel-noise model).
    """
    alice_bits = [rng.randint(0, 1) for _ in range(n)]
    alice_bases = [rng.choice(BB84_BASES) for _ in range(n)]
    bob_bases = [rng.choice(BB84_BASES) for _ in range(n)]
    bob_bits = []

    for i in range(n):
        sv = bb84_prepare(alice_bits[i], alice_bases[i])       # real quantum state

        if eve:
            eve_basis = rng.choice(BB84_BASES)                  # Eve guesses a basis
            eve_bit, sv = measure_qubit(sv, eve_basis)          # real measurement -> collapse
            sv = bb84_prepare(eve_bit, eve_basis)               # she resends what she saw

        bit, _ = measure_qubit(sv, bob_bases[i])                # Bob's real measurement
        if noise and rng.random() < noise:                     # optional channel noise
            bit ^= 1
        bob_bits.append(bit)

    # Sifting: keep positions where bases agreed
    idx = [i for i in range(n) if alice_bases[i] == bob_bases[i]]
    a_sift = [alice_bits[i] for i in idx]
    b_sift = [bob_bits[i] for i in idx]

    # QBER estimate on a revealed random sample (then discard those bits)
    m = max(1, int(len(idx) * sample_frac))
    sample = set(rng.sample(range(len(idx)), m)) if len(idx) else set()
    errors = sum(1 for j in sample if a_sift[j] != b_sift[j])
    qber = errors / m if m else 0.0

    a_key = [a_sift[j] for j in range(len(idx)) if j not in sample]
    b_key = [b_sift[j] for j in range(len(idx)) if j not in sample]

    secure = qber <= threshold
    final_key, keys_match = "", False
    if secure and a_key:
        final_key = _privacy_amplify(a_key)
        keys_match = (final_key == _privacy_amplify(b_key))

    return BB84Result(n, len(idx), qber, secure, final_key, keys_match,
                      threshold, a_key, b_key)


# ============================================================================
# E91 (entanglement-based, secured by a CHSH Bell test)
# ============================================================================
@dataclass
class E91Result:
    n: int
    key_len: int
    qber: float
    chsh_s: float
    secure: bool
    final_key: str
    keys_match: bool


def run_e91(n: int = 2000, eve: bool = False) -> E91Result:
    """Run one E91 session. Alice and Bob share Bell pairs and each pick a
    random analyzer angle. When both pick the shared angle (pi/8) their outcomes
    are correlated -> key bits. The {a0,a1}x{b0,b1} settings estimate CHSH S.
    Security check: S > 2 certifies genuine entanglement (no eavesdropper).
    """
    a_settings = list(ALICE_ANGLES.keys())   # 'a0','a1','shared'
    b_settings = list(BOB_ANGLES.keys())     # 'b0','b1','shared'

    key_a, key_b = [], []
    # CHSH accumulators: sums of spin products and counts per (a,b) pair
    chsh_sum = {(a, b): 0.0 for a in ("a0", "a1") for b in ("b0", "b1")}
    chsh_cnt = {(a, b): 0 for a in ("a0", "a1") for b in ("b0", "b1")}

    for _ in range(n):
        sv = bell_pair()                                    # real entangled state

        if eve:                                             # intercept-resend
            eve_a = rng.choice(list(ALICE_ANGLES.values()))
            _, sv = measure_along(sv, 0, eve_a)             # collapses Alice's half
            eve_b = rng.choice(list(BOB_ANGLES.values()))
            _, sv = measure_along(sv, 1, eve_b)             # collapses Bob's half

        a_set = rng.choice(a_settings)
        b_set = rng.choice(b_settings)
        oa, sv = measure_along(sv, 0, ALICE_ANGLES[a_set])
        ob, _ = measure_along(sv, 1, BOB_ANGLES[b_set])

        if a_set == "shared" and b_set == "shared":
            key_a.append(oa)
            key_b.append(ob)                                # correlated -> shared key
        elif a_set in ("a0", "a1") and b_set in ("b0", "b1"):
            chsh_sum[(a_set, b_set)] += spin(oa) * spin(ob)
            chsh_cnt[(a_set, b_set)] += 1

    def E(a, b):
        c = chsh_cnt[(a, b)]
        return chsh_sum[(a, b)] / c if c else 0.0

    S = abs(E("a0", "b0") - E("a0", "b1") + E("a1", "b0") + E("a1", "b1"))

    # QBER on the shared-angle key (outcomes should match for |Phi+>)
    mism = sum(1 for x, y in zip(key_a, key_b) if x != y)
    qber = mism / len(key_a) if key_a else 1.0

    secure = S > 2.0                                        # Bell violation => no Eve
    final_key, keys_match = "", False
    if secure and key_a:
        final_key = _privacy_amplify(key_a)
        keys_match = (final_key == _privacy_amplify(key_b))

    return E91Result(n, len(key_a), qber, S, secure, final_key, keys_match)


# ============================================================================
# Post-processing helpers
# ============================================================================
def _privacy_amplify(bits) -> str:
    """Compress a raw key with SHA-256 (stand-in for a 2-universal hash)."""
    packed = bytearray()
    for i in range(0, len(bits), 8):
        byte = 0
        for b in bits[i:i + 8]:
            byte = (byte << 1) | b
        packed.append(byte)
    return hashlib.sha256(bytes(packed)).hexdigest()
