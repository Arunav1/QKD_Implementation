#!/usr/bin/env python3
"""
Genuinely-quantum QKD toolkit -- command line.

Examples:
    python3 main.py bb84                 # BB84, clean channel
    python3 main.py bb84 --eve           # BB84 with an eavesdropper (~25% QBER)
    python3 main.py bb84 --noise 0.05    # BB84 over a noisy channel
    python3 main.py e91                  # E91, clean (CHSH S ~ 2.83)
    python3 main.py e91 --eve            # E91 with Eve (S drops below 2)
    python3 main.py figures              # run experiments, save qkd_results.png
"""
import argparse
from qkd import run_bb84, run_e91


def _print_bb84(r):
    print(f"  qubits sent ............ {r.n}")
    print(f"  sifted key length ...... {r.sifted_len}")
    print(f"  QBER ................... {r.qber:.2%}  (threshold {r.threshold:.0%})")
    print(f"  channel secure ......... {r.secure}")
    if r.secure:
        print(f"  final 256-bit key ...... {r.final_key}")
        print(f"  Alice/Bob keys match ... {r.keys_match}")
    else:
        print("  -> Eavesdropping suspected. Key discarded.")


def _print_e91(r):
    print(f"  entangled pairs ........ {r.n}")
    print(f"  CHSH S value ........... {r.chsh_s:.3f}  (classical bound 2.0)")
    print(f"  Bell violation ......... {r.chsh_s > 2.0}")
    print(f"  key length ............. {r.key_len}")
    print(f"  key QBER ............... {r.qber:.2%}")
    print(f"  channel secure ......... {r.secure}")
    if r.secure:
        print(f"  final 256-bit key ...... {r.final_key}")
        print(f"  Alice/Bob keys match ... {r.keys_match}")
    else:
        print("  -> Bell inequality NOT violated: entanglement broken. Key discarded.")


def main():
    p = argparse.ArgumentParser(description="Genuinely-quantum QKD (BB84 + E91).")
    sub = p.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("bb84")
    b.add_argument("--n", type=int, default=512)
    b.add_argument("--eve", action="store_true")
    b.add_argument("--noise", type=float, default=0.0)

    e = sub.add_parser("e91")
    e.add_argument("--n", type=int, default=2000)
    e.add_argument("--eve", action="store_true")

    f = sub.add_parser("figures")
    f.add_argument("--out", default="qkd_results.png")

    args = p.parse_args()
    if args.cmd == "bb84":
        print("=" * 60)
        print(f"  BB84  {'(with Eve)' if args.eve else '(clean channel)'}")
        print("=" * 60)
        _print_bb84(run_bb84(n=args.n, eve=args.eve, noise=args.noise))
    elif args.cmd == "e91":
        print("=" * 60)
        print(f"  E91 (entanglement-based)  {'(with Eve)' if args.eve else '(clean channel)'}")
        print("=" * 60)
        _print_e91(run_e91(n=args.n, eve=args.eve))
    elif args.cmd == "figures":
        from qkd.analysis import make_figures
        print("Running experiments (this takes a minute)...")
        out = make_figures(args.out)
        print(f"Saved figures to {out}")


if __name__ == "__main__":
    main()
