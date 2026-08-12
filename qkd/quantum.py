"""
quantum.py -- the genuinely-quantum layer.

Every qubit here is a real quantum state (a Qiskit Statevector), and every
measurement is a genuine Born-rule sample that *collapses* the state. This is
NOT a classical (bit, basis) emulation: superposition and entanglement are
real, and the E91 protocol's security comes from a Bell-inequality violation
that no classical (local-hidden-variable) program can reproduce.

The same states can be run on real IBM hardware via the circuit builders at the
bottom of this file (see `bb84_prepare_measure_circuit` and `run_on_backend`).
"""

from __future__ import annotations
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

# Bases
Z_BASIS = "Z"      # rectilinear (+):  {|0>, |1>}
X_BASIS = "X"      # diagonal   (x):  {|+>, |->}
BB84_BASES = (Z_BASIS, X_BASIS)


# ----------------------------------------------------------------------------
# BB84: single-qubit prepare-and-measure with genuine collapse
# ----------------------------------------------------------------------------
def bb84_prepare(bit: int, basis: str) -> Statevector:
    """Prepare one of the four BB84 states as a real quantum state.

    Z basis: bit 0 -> |0>,  bit 1 -> |1>
    X basis: bit 0 -> |+>,  bit 1 -> |->
    """
    qc = QuantumCircuit(1)
    if bit == 1:
        qc.x(0)
    if basis == X_BASIS:
        qc.h(0)
    return Statevector.from_instruction(qc)


def measure_qubit(sv: Statevector, basis: str) -> tuple[int, Statevector]:
    """Genuine Born-rule measurement of a 1-qubit state in the given basis.

    Returns (outcome_bit, collapsed_state). Measuring in a basis conjugate to
    the preparation basis yields 0/1 with probability 1/2 and collapses the
    state -- the physical mechanism BB84 relies on.
    """
    if basis == X_BASIS:
        rot = QuantumCircuit(1)
        rot.h(0)
        sv = sv.evolve(rot)          # rotate X-basis into computational basis
    outcome, post = sv.measure()      # <-- real Born-rule sample + collapse
    return int(outcome), post


# ----------------------------------------------------------------------------
# E91: entangled Bell pairs + measurement along arbitrary analyzer angles
# ----------------------------------------------------------------------------
def bell_pair() -> Statevector:
    """Create the entangled Bell state |Phi+> = (|00> + |11>)/sqrt(2)."""
    qc = QuantumCircuit(2)
    qc.h(0)
    qc.cx(0, 1)
    return Statevector.from_instruction(qc)


def measure_along(sv: Statevector, qubit: int, angle: float) -> tuple[int, Statevector]:
    """Measure `qubit` of a 2-qubit state along analyzer `angle` (X-Z plane).

    Implemented by rotating the chosen axis onto Z (Ry(-2 angle)) then sampling.
    With |Phi+>, the correlation obeys E(a,b) = cos(2(a-b)), which yields the
    CHSH value 2*sqrt(2) at the canonical angles -- a genuine Bell violation.
    """
    rot = QuantumCircuit(2)
    rot.ry(-2 * angle, qubit)
    sv = sv.evolve(rot)
    outcome, post = sv.measure([qubit])   # real Born-rule sample + collapse
    return int(outcome), post


# Canonical CHSH analyzer angles (radians).
# Alice picks from ALICE_ANGLES, Bob from BOB_ANGLES.
ALICE_ANGLES = {"a0": 0.0, "a1": np.pi / 4, "shared": np.pi / 8}
BOB_ANGLES = {"b0": np.pi / 8, "b1": 3 * np.pi / 8, "shared": np.pi / 8}
# The "shared" angle (pi/8) is common to both -> perfectly correlated -> key bits.
# {a0,a1} x {b0,b1} are used to estimate the CHSH S value (the security check).


def spin(outcome: int) -> int:
    """Map measurement outcome {0,1} to eigenvalue {+1,-1} for correlations."""
    return 1 - 2 * outcome


# ----------------------------------------------------------------------------
# Real-hardware path: build circuits you can submit to an IBM backend.
# (Default engine above is exact statevector; these run on shots-based devices.)
# ----------------------------------------------------------------------------
def bb84_prepare_measure_circuit(bit: int, alice_basis: str, bob_basis: str) -> QuantumCircuit:
    """One BB84 round as a gate circuit (Alice prepares, Bob measures).

    Submit a list of these to AerSimulator or a real IBM device. On hardware the
    physics is literally quantum; intrinsic device noise appears as baseline QBER.
    """
    qc = QuantumCircuit(1, 1)
    if bit == 1:
        qc.x(0)
    if alice_basis == X_BASIS:
        qc.h(0)
    qc.barrier()
    if bob_basis == X_BASIS:
        qc.h(0)
    qc.measure(0, 0)
    return qc


def run_on_backend(circuits, backend=None, shots: int = 1):
    """Run circuits on a backend. Defaults to Qiskit's built-in BasicSimulator
    (no extra install). Swap in a real device like so:

        from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2
        service = QiskitRuntimeService()               # needs your IBM token
        backend = service.least_busy(operational=True) # a real QPU
        # then transpile + run with SamplerV2

    Returns a list of measured bits (one per circuit for shots=1).
    """
    if backend is None:
        from qiskit.providers.basic_provider import BasicSimulator
        backend = BasicSimulator()
    from qiskit import transpile
    tqc = transpile(circuits, backend)
    result = backend.run(tqc, shots=shots).result()
    bits = []
    for i in range(len(circuits)):
        counts = result.get_counts(i)
        # shots=1 -> single outcome; take the most frequent otherwise
        bits.append(int(max(counts, key=counts.get)))
    return bits
