#!/usr/bin/env python3
"""
tests.py -- lightweight test suite (run: python3 tests.py).

Verifies the physics is behaving correctly rather than just that code runs:
  * BB84 clean channel has near-zero QBER and matching keys.
  * BB84 with Eve produces ~25% QBER (intercept-resend signature).
  * E91 clean channel violates the CHSH bound (S > 2).
  * E91 with Eve breaks the violation (S < 2).
  * Matched-basis BB84 measurement is deterministic (single-qubit sanity).
"""
import statistics as st
from qkd import run_bb84, run_e91
from qkd.quantum import bb84_prepare, measure_qubit, Z_BASIS, X_BASIS

PASS, FAIL = "\033[92mPASS\033[0m", "\033[91mFAIL\033[0m"


def check(name, cond):
    print(f"  [{PASS if cond else FAIL}] {name}")
    return cond


def main():
    ok = True
    print("BB84 -------------------------------------------------")
    r = run_bb84(n=600, eve=False)
    ok &= check("clean QBER ~ 0%", r.qber < 0.02)
    ok &= check("clean keys match", r.keys_match)
    ok &= check("clean channel deemed secure", r.secure)

    qbers = [run_bb84(n=400, eve=True).qber for _ in range(8)]
    mean_q = st.mean(qbers)
    ok &= check(f"Eve QBER ~ 25% (got {mean_q:.1%})", 0.18 < mean_q < 0.32)
    ok &= check("Eve channel deemed insecure", not run_bb84(n=600, eve=True).secure)

    print("E91 --------------------------------------------------")
    e = run_e91(n=2000, eve=False)
    ok &= check(f"clean CHSH S > 2 (got {e.chsh_s:.2f})", e.chsh_s > 2.0)
    ok &= check("clean keys match", e.keys_match)
    ee = run_e91(n=2000, eve=True)
    ok &= check(f"Eve CHSH S < 2 (got {ee.chsh_s:.2f})", ee.chsh_s < 2.0)
    ok &= check("Eve channel deemed insecure", not ee.secure)

    print("Quantum layer ----------------------------------------")
    # Matched-basis measurement must be deterministic (10 repeats, same result)
    det = all(measure_qubit(bb84_prepare(1, Z_BASIS), Z_BASIS)[0] == 1 for _ in range(10))
    ok &= check("matched-basis measurement deterministic", det)
    # Conjugate-basis measurement must be random-ish over many shots
    outs = [measure_qubit(bb84_prepare(0, Z_BASIS), X_BASIS)[0] for _ in range(200)]
    frac = sum(outs) / len(outs)
    ok &= check(f"conjugate-basis measurement ~50/50 (got {frac:.0%})", 0.35 < frac < 0.65)

    print("-" * 54)
    print("ALL TESTS PASSED" if ok else "SOME TESTS FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
