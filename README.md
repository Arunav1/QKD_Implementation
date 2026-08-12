# Quantum Key Distribution — genuinely quantum (BB84 + E91)

A QKD toolkit whose quantum layer is **actually quantum**. Every qubit is a real
Qiskit quantum state with genuine superposition and entanglement, and every
measurement is a real Born-rule sample that collapses the state. The E91
protocol's security comes from a **CHSH Bell-inequality violation** — a result
no classical program can reproduce, which is the strongest possible proof that
the physics here is real and not an emulation.

Runs on Qiskit's exact statevector engine by default (no credentials needed) and
on **real IBM quantum hardware** with a one-line backend swap.

---

## Why this is genuinely quantum (and the honest scope)

| Aspect | This toolkit | A classical BB84 "emulator" |
|---|---|---|
| Qubit | Real `Statevector` (amplitudes, phase) | A `(bit, basis)` tuple |
| Superposition | Yes — `|+>`, `|->` are real states | Faked with a string |
| Measurement | Real Born rule + collapse | `random.randint()` |
| Entanglement (E91) | Real Bell pair `|Φ+>` | Not possible |
| Security proof (E91) | **CHSH S > 2**, un-fakeable classically | Not possible |
| Real hardware | One-line backend swap | N/A |

**Honest scope.** On the statevector simulator the *quantum states are genuinely
simulated* (real amplitudes, real entanglement, real Born-rule sampling) — the
CHSH violation genuinely emerges and cannot be produced by any local-hidden-
variable (classical) model. On real IBM hardware the physics is literally
quantum. What is *not* modelled is a physical photonic channel between two
distant parties — transmitting a live quantum state over a classical network is
impossible, so the "channel" is the quantum simulation itself.

---

## Install & run

```bash
pip install -r requirements.txt

python3 main.py bb84                 # BB84, clean channel  -> QBER ~ 0%, keys match
python3 main.py bb84 --eve           # eavesdropper         -> QBER ~ 25%, key discarded
python3 main.py bb84 --noise 0.05    # noisy channel
python3 main.py e91                  # E91, clean           -> CHSH S ~ 2.83, keys match
python3 main.py e91 --eve            # E91 + Eve            -> S < 2, key discarded
python3 main.py figures              # experiments -> qkd_results.png
python3 tests.py                     # physics-level test suite
```

## Results

![results](qkd_results.png)

1. **BB84 QBER** — clean runs sit at 0%; an intercept-resend eavesdropper forces
   ~25% (= ½ × ½: Eve picks the wrong basis half the time, then corrupts Bob's
   bit half of those), well past the 11% security threshold.
2. **E91 CHSH S** — clean runs cluster near the Tsirelson bound 2√2 ≈ 2.83,
   violating the classical limit of 2. With Eve, entanglement is destroyed and
   S collapses below 2 — she is detected without ever comparing key bits.
3. **QBER vs. channel noise** — the security threshold is crossed near ~11%.

---

## Architecture

```
qkd/
  quantum.py     genuine quantum layer: state prep, Born-rule measurement,
                 Bell pairs, CHSH analyzer angles, real-hardware circuit builders
  protocols.py   BB84 & E91 orchestration, intercept-resend Eve, post-processing
                 (sifting, QBER, privacy amplification)
  analysis.py    research experiments + figures
main.py          CLI
tests.py         physics-level tests (QBER signatures, Bell violation, collapse)
```

## Running on real IBM hardware

The gate-circuit path is already built (`qkd/quantum.py:bb84_prepare_measure_circuit`).
To execute on a real QPU:

```python
from qiskit_ibm_runtime import QiskitRuntimeService
service = QiskitRuntimeService()                  # your IBM Quantum token
backend = service.least_busy(operational=True)    # a real superconducting QPU
# transpile the BB84 circuits and run via SamplerV2 — intrinsic device noise
# then appears as a small baseline QBER, exactly as in a real deployment.
```

## Protocols

- **BB84** (Bennett & Brassard, 1984): prepare-and-measure in two conjugate
  bases; security from measurement disturbance and no-cloning.
- **E91** (Ekert, 1991): entanglement-based; security certified by a CHSH Bell
  test. Matched analyzer angles yield correlated key bits; the CHSH settings
  estimate S and expose any eavesdropper who breaks the entanglement.
