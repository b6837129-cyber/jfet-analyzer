"""CLI for Lab 05 JFET Analyzer (N-channel, DC).

Examples:
  python src/main.py transfer --idss-ma 8 --vp-v -4 --out outputs/transfer_curve.png
  python src/main.py self-bias --vdd 15 --rd-kohm 2 --rs-kohm 1 --idss-ma 8 --vp-v -4
"""

from __future__ import annotations

import argparse
import os
import sys
from typing import List

try:  # package import (tests, imports from repo root)
    from .jfet_model import TransferPoint, ValidationError, generate_transfer_curve, shockley_id_a
    from .self_bias import solve_self_bias
except ImportError:  # direct execution: python src/main.py
    from jfet_model import TransferPoint, ValidationError, generate_transfer_curve, shockley_id_a
    from self_bias import solve_self_bias


def _print_header(title: str) -> None:
    print("=" * 60)
    print(title)
    print("=" * 60)


def cmd_transfer(args: argparse.Namespace) -> int:
    idss_ma = args.idss_ma
    vp_v = args.vp_v
    points_n = args.points
    out_path = args.out

    _print_header("JFET Transfer Characteristic (N-channel, Shockley)")
    print(f"Input: IDSS = {idss_ma} mA, VP = {vp_v} V, points = {points_n}")
    print("Model: ID = IDSS * (1 - VGS/VP)^2 for VP <= VGS <= 0; cutoff when VGS <= VP")

    if args.vgs_v is not None:
        vgs_v = args.vgs_v
        id_a = shockley_id_a(vgs_v, idss_ma, vp_v)
        print("\nSingle-point calculation:")
        print(f"  VGS = {vgs_v:.6g} V")
        print(f"  ID  = {id_a * 1000.0:.6g} mA")

    curve: List[TransferPoint] = generate_transfer_curve(idss_ma, vp_v, points=points_n)

    print("\nSample points (mA):")
    sample_indexes = [0, points_n // 4, points_n // 2, (3 * points_n) // 4, points_n - 1]
    seen = set()
    for idx in sample_indexes:
        idx = max(0, min(points_n - 1, idx))
        if idx in seen:
            continue
        seen.add(idx)
        p = curve[idx]
        print(f"  VGS = {p.vgs_v:8.4f} V -> ID = {p.id_ma:8.4f} mA")

    # Plot
    out_dir = os.path.dirname(out_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    try:
        import matplotlib.pyplot as plt
    except Exception as e:
        print("\nERROR: matplotlib is required to plot the transfer curve.")
        print(f"Detail: {e}")
        return 2

    x = [p.vgs_v for p in curve]
    y = [p.id_ma for p in curve]
    plt.figure(figsize=(7, 4.5))
    plt.plot(x, y, "-", label="Shockley model")
    plt.scatter([x[0], x[-1]], [y[0], y[-1]], color="tab:red", zorder=3, label="Endpoints")
    plt.title(f"N-channel JFET Transfer Curve (IDSS={idss_ma:g} mA, VP={vp_v:g} V)")
    plt.xlabel("VGS (V)")
    plt.ylabel("ID (mA)")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()

    print(f"\nSaved plot: {out_path}")
    return 0


def cmd_self_bias(args: argparse.Namespace) -> int:
    result = solve_self_bias(
        vdd_v=args.vdd,
        rd_kohm=args.rd_kohm,
        rs_kohm=args.rs_kohm,
        idss_ma=args.idss_ma,
        vp_v=args.vp_v,
    )

    _print_header("JFET Self-Bias Q-Point (N-channel, DC)")
    print("Inputs:")
    print(f"  VDD  = {args.vdd} V")
    print(f"  RD   = {args.rd_kohm} kOhm")
    print(f"  RS   = {args.rs_kohm} kOhm")
    print(f"  IDSS = {args.idss_ma} mA")
    print(f"  VP   = {args.vp_v} V")
    print("\nAssumptions: VG ~ 0 V, VGS = -ID*RS, Shockley model in saturation assumption")

    print("\nResults:")
    print(f"  VGSQ = {result.vgs_v:.6g} V")
    print(f"  IDQ  = {result.id_ma:.6g} mA")
    print(f"  VDSQ = {result.vds_v:.6g} V")
    print(f"  Status = {result.status}")
    print(f"  Note   = {result.message}")

    # Extra diagnostic values
    vds_limit = result.vgs_v - result.vp_v
    print("\nChecks:")
    print(f"  Saturation limit (VGS - VP) = {vds_limit:.6g} V")
    print(f"  Condition VDS >= VGS - VP   = {result.vds_v >= vds_limit}")

    return 0 if result.status == "VALID_SATURATION" else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="JFET Analyzer (Lab 05, N-channel DC)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_transfer = sub.add_parser("transfer", help="Compute/plot JFET transfer characteristic")
    p_transfer.add_argument("--idss-ma", type=float, required=True, help="IDSS in mA (> 0)")
    p_transfer.add_argument("--vp-v", type=float, required=True, help="VP in V (< 0 for N-channel)")
    p_transfer.add_argument("--vgs-v", type=float, default=None, help="Optional single VGS value (V)")
    p_transfer.add_argument("--points", type=int, default=100, help="Number of curve points (>=2)")
    p_transfer.add_argument("--out", default="outputs/transfer_curve.png", help="Output PNG path")
    p_transfer.set_defaults(func=cmd_transfer)

    p_bias = sub.add_parser("self-bias", help="Solve self-bias Q-point")
    p_bias.add_argument("--vdd", type=float, required=True, help="VDD in V (> 0)")
    p_bias.add_argument("--rd-kohm", type=float, required=True, help="RD in kOhm (>= 0)")
    p_bias.add_argument("--rs-kohm", type=float, required=True, help="RS in kOhm (> 0)")
    p_bias.add_argument("--idss-ma", type=float, required=True, help="IDSS in mA (> 0)")
    p_bias.add_argument("--vp-v", type=float, required=True, help="VP in V (< 0)")
    p_bias.set_defaults(func=cmd_self_bias)

    return parser


def main(argv: List[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except ValidationError as e:
        print(f"INPUT ERROR: {e}")
        return 2
    except Exception as e:
        print(f"ERROR: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
